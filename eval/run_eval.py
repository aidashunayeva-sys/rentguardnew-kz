"""Evaluation of RentGuard KZ on the 15 hand-labelled contracts.

  python -m eval.run_eval retrieval      # no LLM, no API key: how good is retrieval alone?
  python -m eval.run_eval full           # RAG vs baseline with the LLM (30 requests, cached)

Metrics (a clause counts as "flagged" when the model gives risk high or medium):
  precision  = flagged clauses that are really risky / all flagged clauses
  recall     = risky clauses that were flagged / all risky clauses
  F1         = harmonic mean of precision and recall
  citation accuracy = among correctly flagged risky clauses, the share whose citations
                      include at least one of our gold articles
  out-of-corpus citations = cited article numbers that are not in our corpus. In baseline
                      mode these may be wrong or non-existent; we check a sample by hand.
Results are written to eval/results/.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from rentguard.analyzer import Analyzer
from rentguard.corpus import load_corpus
from rentguard.retriever import Retriever
from rentguard.splitter import split_clauses

ROOT = Path(__file__).resolve().parent
CONTRACTS = ROOT / "data" / "contracts"
LABELS = ROOT / "data" / "labels.json"
RESULTS = ROOT / "results"


def load_dataset():
    labels = json.loads(LABELS.read_text(encoding="utf-8"))
    data = []
    for cid in sorted(labels):
        text = (CONTRACTS / f"{cid}.txt").read_text(encoding="utf-8")
        data.append((cid, text, labels[cid]))
    return data


def prf(tp: int, fp: int, fn: int) -> dict:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return {"precision": round(p, 3), "recall": round(r, 3), "f1": round(f, 3), "tp": tp, "fp": fp, "fn": fn}


# ------------------------------------------------------------------ retrieval only
def eval_retrieval(ks=(1, 3, 5), expand: bool = True) -> dict:
    retriever = Retriever(load_corpus(), expand=expand)
    hits = {k: 0 for k in ks}
    n = 0
    misses = []
    for cid, text, gold in load_dataset():
        for clause in split_clauses(text):
            lab = gold[clause.id]
            if not lab["risky"]:
                continue
            n += 1
            ranked = [a.article for a, _ in retriever.search(clause.text, k=max(ks))]
            for k in ks:
                if set(ranked[:k]) & set(lab["gold_articles"]):
                    hits[k] += 1
            if not set(ranked[:3]) & set(lab["gold_articles"]):
                misses.append({"contract": cid, "clause": clause.id, "variant": lab["variant"],
                               "gold": lab["gold_articles"], "retrieved_top3": ranked[:3]})
    result = {"query_expansion": expand, "risky_clauses": n,
              **{f"hit@{k}": round(hits[k] / n, 3) for k in ks}, "misses_at_3": misses}
    return result


# ------------------------------------------------------------------ full evaluation with the LLM
def eval_mode(analyzer: Analyzer, mode: str, language: str = "en") -> dict:
    tp = fp = fn = tn = 0
    cited_ok = cited_total = 0
    out_of_corpus = 0
    n_citations = 0
    per_clause = []
    parse_failures = 0
    for cid, text, gold in load_dataset():
        report = analyzer.analyze(text, mode=mode, lang=language)
        if report.warnings and not report.findings and "parse" in " ".join(report.warnings):
            parse_failures += 1
        flagged = {f.clause_id: f for f in report.findings}
        for clause in report.clauses:
            lab = gold[clause.id]
            pred = clause.id in flagged
            if pred and lab["risky"]:
                tp += 1
                cited_total += 1
                cites = {c.article for c in flagged[clause.id].citations}
                if cites & set(lab["gold_articles"]):
                    cited_ok += 1
            elif pred:
                fp += 1
            elif lab["risky"]:
                fn += 1
            else:
                tn += 1
            if pred:
                for c in flagged[clause.id].citations:
                    n_citations += 1
                    out_of_corpus += not c.in_corpus
            per_clause.append({
                "contract": cid, "clause": clause.id, "variant": lab["variant"], "gold_risky": lab["risky"],
                "pred_risk": flagged[clause.id].risk if pred else "none",
                "citations": [c.article for c in flagged[clause.id].citations] if pred else [],
                "gold_articles": lab["gold_articles"],
            })
    return {
        "mode": mode,
        **prf(tp, fp, fn),
        "tn": tn,
        "citation_accuracy": round(cited_ok / cited_total, 3) if cited_total else 0.0,
        "citations_total": n_citations,
        "out_of_corpus_citations": out_of_corpus,
        "out_of_corpus_share": round(out_of_corpus / n_citations, 3) if n_citations else 0.0,
        "parse_failures": parse_failures,
        "per_clause": per_clause,
    }


def write_markdown(plain: dict, retrieval: dict, modes: list[dict], model: str) -> str:
    lines = [f"# Evaluation results", "",
             f"Run: {datetime.now():%Y-%m-%d %H:%M}. Model: `{model}`. Dataset: 15 synthetic contracts, "
             f"{sum(len(g) for _, _, g in load_dataset())} clauses, {retrieval['risky_clauses']} labelled risky.", ""]
    lines += ["## Retrieval alone (BM25, no LLM)", "",
              "Share of risky clauses where at least one gold article is in the top-k retrieved articles.", "",
              "| Retriever | hit@1 | hit@3 | hit@5 |", "|---|---|---|---|",
              f"| plain BM25 | {plain['hit@1']} | {plain['hit@3']} | {plain['hit@5']} |",
              f"| BM25 + query expansion (used) | {retrieval['hit@1']} | {retrieval['hit@3']} | {retrieval['hit@5']} |",
              ""]
    if modes:
        lines += ["## RAG vs baseline (same model, same prompt, with / without retrieved articles)", "",
                  "| Mode | Precision | Recall | F1 | Citation accuracy | Out-of-corpus citations |",
                  "|---|---|---|---|---|---|"]
        for m in modes:
            lines.append(f"| {m['mode']} | {m['precision']} | {m['recall']} | {m['f1']} | "
                         f"{m['citation_accuracy']} | {m['out_of_corpus_citations']} of {m['citations_total']} "
                         f"({m['out_of_corpus_share']}) |")
        lines += ["", "Confusion counts:", ""]
        for m in modes:
            lines.append(f"- {m['mode']}: TP={m['tp']} FP={m['fp']} FN={m['fn']} TN={m['tn']}, "
                         f"unparseable answers={m['parse_failures']}")
        lines.append("")
    return "\n".join(lines)


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("what", choices=["retrieval", "full"])
    p.add_argument("--lang", default="en")
    args = p.parse_args(argv)
    RESULTS.mkdir(exist_ok=True)

    plain = eval_retrieval(expand=False)
    retrieval = eval_retrieval(expand=True)
    (RESULTS / "retrieval.json").write_text(
        json.dumps({"plain_bm25": plain, "with_expansion": retrieval}, ensure_ascii=False, indent=1), encoding="utf-8")
    for name, r in (("plain BM25", plain), ("BM25 + query expansion", retrieval)):
        print(f"Retrieval ({name}): hit@1={r['hit@1']} hit@3={r['hit@3']} hit@5={r['hit@5']} "
              f"over {r['risky_clauses']} risky clauses")
    modes, model = [], "-"
    if args.what == "full":
        from rentguard.llm import ChatAPI

        llm = ChatAPI()
        model = llm.name
        analyzer = Analyzer(llm)
        for mode in ("rag", "baseline"):
            print(f"Running {mode} on 15 contracts (cached answers are reused)...", flush=True)
            res = eval_mode(analyzer, mode, args.lang)
            (RESULTS / f"{mode}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"  {mode}: P={res['precision']} R={res['recall']} F1={res['f1']} "
                  f"citation_acc={res['citation_accuracy']} out_of_corpus={res['out_of_corpus_citations']}")
            modes.append(res)
    md = write_markdown(plain, retrieval, modes, model)
    (RESULTS / ("results.md" if modes else "retrieval.md")).write_text(md, encoding="utf-8")
    print(f"Written to {RESULTS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
