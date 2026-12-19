"""Tests that run without an API key: a fake LLM stands in for the real one."""
import json

import pytest

from eval.run_eval import load_dataset, prf
from rentguard.analyzer import Analyzer, extract_json, normalize_article
from rentguard.corpus import load_corpus
from rentguard.retriever import Retriever
from rentguard.splitter import split_clauses

CONTRACT = """ДОГОВОР НАЙМА

1. ПРЕДМЕТ ДОГОВОРА
1.1. Наймодатель передает квартиру в г. Алматы.
1.2. Плата составляет 150 000 тенге в месяц.
2. Депозит не возвращается ни при каких обстоятельствах.
"""


class FakeLLM:
    name = "fake"

    def __init__(self, answer: str):
        self.answer = answer
        self.calls = []

    def complete(self, system, user):
        self.calls.append(user)
        return self.answer


# ---------------- splitter ----------------
def test_splitter_numbers_and_headings():
    clauses = split_clauses(CONTRACT)
    assert [c.id for c in clauses] == ["1.1", "1.2", "2"]  # the heading "1. ПРЕДМЕТ ДОГОВОРА" is skipped
    assert clauses[2].text.startswith("Депозит")


def test_splitter_without_numbers_uses_paragraphs():
    clauses = split_clauses("Первый абзац договора.\n\nВторой абзац договора.")
    assert [c.id for c in clauses] == ["1", "2"]


def test_splitter_duplicate_numbers_get_unique_ids():
    clauses = split_clauses("1. Первый пункт.\n1. Опять первый.")
    assert [c.id for c in clauses] == ["1", "1#2"]


# ---------------- corpus and retrieval ----------------
def test_corpus_is_loaded_and_unique():
    arts = load_corpus()
    numbers = [a.article for a in arts]
    assert len(numbers) == len(set(numbers)) >= 30
    assert all(a.source.startswith("https://adilet.zan.kz/") for a in arts)


@pytest.mark.parametrize("query, expected", [
    ("Депозит не возвращается после окончания договора", "338-6"),
    ("Наймодатель может повысить арендную плату в любое время", "546"),
    ("Капитальный ремонт производит наниматель за свой счет", "552"),
    ("Штраф 50% месячной платы за каждый день просрочки", "297"),
])
def test_retriever_finds_relevant_article(query, expected):
    top = [a.article for a, _ in Retriever(load_corpus()).search(query, k=3)]
    assert expected in top


# ---------------- analyzer ----------------
def test_normalize_article():
    assert normalize_article("ст. 546 ГК РК") == "546"
    assert normalize_article("Article 338-6") == "338-6"
    assert normalize_article("no number") is None


def test_extract_json_from_fenced_answer():
    assert extract_json('Here:\n```json\n{"risky_clauses": []}\n```') == {"risky_clauses": []}


def test_analyzer_parses_and_checks_citations():
    answer = json.dumps({"risky_clauses": [
        {"id": "2", "risk": "high", "category": "deposit", "explanation": "x",
         "citations": ["338-6", "ст. 999"], "suggestion": "y"},
        {"id": "77", "risk": "high", "category": "other", "explanation": "", "citations": []},
        {"id": "1.2", "risk": "none", "category": "payment", "explanation": "", "citations": []},
    ]})
    llm = FakeLLM("```json\n" + answer + "\n```")
    report = Analyzer(llm).analyze(CONTRACT, mode="rag")
    assert [f.clause_id for f in report.findings] == ["2"]
    cites = {c.article: c for c in report.findings[0].citations}
    assert cites["338-6"].in_corpus and cites["338-6"].in_context
    assert not cites["999"].in_corpus  # an invented article is marked
    assert any("unknown clause id" in w for w in report.warnings)
    assert report.risk_of("1.1") == "none"


def test_rag_prompt_has_legal_context_and_baseline_does_not():
    llm = FakeLLM('{"risky_clauses": []}')
    a = Analyzer(llm)
    a.analyze(CONTRACT, mode="rag")
    a.analyze(CONTRACT, mode="baseline")
    assert "LEGAL CONTEXT" in llm.calls[0] and "[Art. 338-6]" in llm.calls[0]
    assert "LEGAL CONTEXT" not in llm.calls[1]


def test_unparseable_answer_gives_warning_not_crash():
    report = Analyzer(FakeLLM("Sorry, I cannot help.")).analyze(CONTRACT)
    assert report.findings == [] and report.warnings


# ---------------- evaluation ----------------
def test_prf():
    assert prf(8, 2, 2) == {"precision": 0.8, "recall": 0.8, "f1": 0.8, "tp": 8, "fp": 2, "fn": 2}
    assert prf(0, 0, 0)["f1"] == 0.0


def test_dataset_labels_match_splitter():
    data = load_dataset()
    assert len(data) == 15
    for cid, text, gold in data:
        assert [c.id for c in split_clauses(text)] == list(gold), cid
        for lab in gold.values():
            assert lab["risky"] == bool(lab["gold_articles"])
