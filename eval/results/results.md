# Evaluation results

Run: 2026-12-21 13:13. Model: `nvidia/nemotron-3.5-lightning:free`. Dataset: 15 synthetic contracts, 218 clauses, 62 labelled risky.

## Retrieval alone (BM25, no LLM)

Share of risky clauses where at least one gold article is in the top-k retrieved articles.

| Retriever | hit@1 | hit@3 | hit@5 |
|---|---|---|---|
| plain BM25 | 0.532 | 0.629 | 0.742 |
| BM25 + query expansion (used) | 0.806 | 1.0 | 1.0 |

## RAG vs baseline (same model, same prompt, with / without retrieved articles)

| Mode | Precision | Recall | F1 | Citation accuracy | Out-of-corpus citations |
|---|---|---|---|---|---|
| rag | 0.833 | 0.968 | 0.896 | 0.933 | 0 of 74 (0.0) |
| baseline | 0.925 | 1.0 | 0.961 | 0.048 | 27 of 67 (0.403) |

Confusion counts:

- rag: TP=60 FP=12 FN=2 TN=144, unparseable answers=0
- baseline: TP=62 FP=5 FN=0 TN=151, unparseable answers=0
