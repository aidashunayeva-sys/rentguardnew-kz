"""The RAG pipeline (analyzer.py) with a fake LLM: prompts, JSON parsing, citation checks."""
import json

import pytest
from conftest import FakeLLM

from rentguard.analyzer import Analyzer, extract_json, normalize_article


def test_normalize_article():
    assert normalize_article("ст. 546 ГК РК") == "546"
    assert normalize_article("Article 338-6") == "338-6"
    assert normalize_article(546) == "546"
    assert normalize_article("no number") is None


def test_extract_json_variants():
    assert extract_json('Here:\n```json\n{"risky_clauses": []}\n```') == {"risky_clauses": []}
    assert extract_json('{"a": 1}') == {"a": 1}
    assert extract_json("no json here") is None
    assert extract_json("{broken json") is None


def test_analyzer_parses_and_checks_citations(contract):
    answer = json.dumps({"risky_clauses": [
        {"id": "2", "risk": "high", "category": "deposit", "explanation": "x",
         "citations": ["338-6", "ст. 999"], "suggestion": "y"},
        {"id": "77", "risk": "high", "category": "other", "explanation": "", "citations": []},
        {"id": "1.2", "risk": "none", "category": "payment", "explanation": "", "citations": []},
    ]})
    report = Analyzer(FakeLLM("```json\n" + answer + "\n```")).analyze(contract, mode="rag")
    assert [f.clause_id for f in report.findings] == ["2"]
    cites = {c.article: c for c in report.findings[0].citations}
    assert cites["338-6"].in_corpus and cites["338-6"].in_context
    assert not cites["999"].in_corpus  # an invented article is marked
    assert any("unknown clause id" in w for w in report.warnings)
    assert report.risk_of("1.1") == "none" and report.risk_of("2") == "high"


def test_rag_prompt_has_legal_context_and_baseline_does_not(contract):
    llm = FakeLLM('{"risky_clauses": []}')
    a = Analyzer(llm)
    rag = a.analyze(contract, mode="rag")
    base = a.analyze(contract, mode="baseline")
    assert "LEGAL CONTEXT" in llm.calls[0] and "[Art. 338-6]" in llm.calls[0]
    assert "LEGAL CONTEXT" not in llm.calls[1]
    assert "338-6" in rag.retrieved["2"] and base.retrieved == {}
    assert len(llm.calls) == 2  # exactly one LLM call per contract


def test_baseline_citations_are_never_in_context(contract):
    answer = '{"risky_clauses": [{"id": "2", "risk": "high", "citations": ["338-6"]}]}'
    report = Analyzer(FakeLLM(answer)).analyze(contract, mode="baseline")
    c = report.findings[0].citations[0]
    assert c.in_corpus and not c.in_context


def test_bad_values_are_cleaned(contract):
    answer = json.dumps({"risky_clauses": [
        {"id": "[2]", "risk": "HIGH", "category": "weird", "citations": ["546", "ст. 546", None]},
        {"id": "1.1", "risk": "critical"},
        "not an object",
    ]})
    report = Analyzer(FakeLLM(answer)).analyze(contract)
    f2, f11 = report.findings
    assert (f2.clause_id, f2.risk, f2.category) == ("2", "high", "other")
    assert [c.article for c in f2.citations] == ["546"]  # duplicates and junk removed
    assert f11.risk == "medium"
    assert len(report.warnings) == 2


def test_unparseable_answer_gives_warning_not_crash(contract):
    report = Analyzer(FakeLLM("Sorry, I cannot help.")).analyze(contract)
    assert report.findings == [] and report.warnings


def test_empty_contract_makes_no_llm_call():
    llm = FakeLLM("{}")
    report = Analyzer(llm).analyze("   ")
    assert llm.calls == [] and report.warnings


def test_language_and_disclaimer(contract):
    llm = FakeLLM('{"risky_clauses": []}')
    report = Analyzer(llm).analyze(contract, lang="ru")
    assert "plain Russian" in llm.systems[0]
    assert "не юридическая консультация" in report.disclaimer
    with pytest.raises(ValueError):
        Analyzer(llm).analyze(contract, mode="magic")


def test_report_is_json_serializable(contract):
    answer = '{"risky_clauses": [{"id": "2", "risk": "high", "citations": ["338-6"]}]}'
    report = Analyzer(FakeLLM(answer)).analyze(contract)
    json.dumps(report.to_dict(), ensure_ascii=False)


def test_context_keeps_the_best_article_of_every_clause():
    from rentguard.splitter import split_clauses
    text = open("examples/sample_lease.txt", encoding="utf-8").read()
    a = Analyzer(FakeLLM("{}"))
    per_clause, context = a.retrieve(split_clauses(text))
    ids = {x.article for x in context}
    assert len(context) <= 12
    assert all(top[0] in ids for top in per_clause.values() if top)
    assert "546" in ids


def test_network_error_becomes_llm_error(monkeypatch):
    import requests

    from rentguard.llm import ChatAPI, LLMError

    def boom(*a, **k):
        raise requests.ConnectionError("down")

    monkeypatch.setattr(requests, "post", boom)
    llm = ChatAPI(model="m", api_key="k", use_cache=False, min_interval_s=0)
    with pytest.raises(LLMError, match="Network problem"):
        llm.complete("s", "u")


class _SlowResponse:
    """Imitates a server that keeps sending empty bytes and never finishes."""
    status_code = 200

    def iter_content(self, chunk_size):
        while True:
            yield b" "

    def close(self):
        pass


def test_whole_request_has_a_time_limit(monkeypatch):
    import requests

    from rentguard import llm as llm_mod
    from rentguard.llm import ChatAPI, LLMError

    monkeypatch.setattr(requests, "post", lambda *a, **k: _SlowResponse())
    clock = iter(range(0, 10_000, 50))  # every call to time.time() moves 50 s forward
    monkeypatch.setattr(llm_mod.time, "time", lambda: next(clock))
    api = ChatAPI(model="m", api_key="k", use_cache=False, min_interval_s=0, total_timeout_s=300)
    with pytest.raises(LLMError, match="did not answer within 5 minutes"):
        api.complete("s", "u")


def test_post_returns_normal_json(monkeypatch):
    import json as _json

    import requests

    from rentguard.llm import ChatAPI

    class _Ok:
        status_code = 200

        def iter_content(self, chunk_size):
            yield _json.dumps({"choices": [{"message": {"content": "hi"}}]}).encode()

    real = requests.Response
    monkeypatch.setattr(requests, "post", lambda *a, **k: _wrap(real, _Ok()))
    api = ChatAPI(model="m", api_key="k", use_cache=False, min_interval_s=0)
    assert api.complete("s", "u") == "hi"


def _wrap(real_cls, fake):
    r = real_cls()
    r.status_code = 200
    r.iter_content = fake.iter_content
    return r


def test_reasoning_effort_is_sent_only_when_set(monkeypatch):
    import requests

    from rentguard.llm import ChatAPI

    sent = []

    def fake_post(url, headers, json, **k):
        sent.append(json)
        r = requests.Response()
        r.status_code = 200
        r.iter_content = lambda chunk_size: iter([b'{"choices": [{"message": {"content": "ok"}}]}'])
        return r

    monkeypatch.setattr(requests, "post", fake_post)
    monkeypatch.setenv("RENTGUARD_REASONING_EFFORT", "low")
    ChatAPI(model="m", api_key="k", use_cache=False, min_interval_s=0).complete("s", "u")
    monkeypatch.setenv("RENTGUARD_REASONING_EFFORT", "")
    ChatAPI(model="m", api_key="k", use_cache=False, min_interval_s=0).complete("s", "u")
    assert sent[0]["reasoning"] == {"effort": "low"} and "reasoning" not in sent[1]


def test_cache_key_depends_on_reasoning_effort(monkeypatch):
    from rentguard.llm import ChatAPI

    monkeypatch.setenv("RENTGUARD_REASONING_EFFORT", "")
    a = ChatAPI(model="m", api_key="k")._cache_path("s", "u")
    monkeypatch.setenv("RENTGUARD_REASONING_EFFORT", "low")
    b = ChatAPI(model="m", api_key="k")._cache_path("s", "u")
    assert a != b


# ---------------- regressions found on 21 Dec ----------------
@pytest.mark.parametrize("raw, num", [("546", "546"), ("ст. 546", "546"), ("п. 3 ст. 546", "546"),
                                      ("Статья 338-6 ГК", "338-6"), ("546 п.3", "546"), ("нет номера", None)])
def test_normalize_article(raw, num):
    assert normalize_article(raw) == num


def test_long_contract_keeps_best_article_of_every_clause():
    from rentguard.splitter import Clause
    texts = ["депозит не возвращается", "повышать плату", "штраф 10%", "капитальный ремонт", "выселить за 1 день",
             "входить без предупреждения", "отказ от суда", "досрочный выезд", "улучшения квартиры",
             "субаренда запрещена", "недостатки квартиры", "возврат при износе", "преимущественное право продлить",
             "продажа квартиры новому собственнику", "форма договора письменная"]
    clauses = [Clause(str(i), t) for i, t in enumerate(texts)]
    per_clause, context = Analyzer(FakeLLM("{}")).retrieve(clauses)
    ids = {a.article for a in context}
    assert all(arts[0] in ids for arts in per_clause.values() if arts)
