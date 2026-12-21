# Evaluation results

Run: 2026-12-21 13:27. Model: `-`. Dataset: 15 synthetic contracts, 218 clauses, 62 labelled risky.

## Retrieval alone (BM25, no LLM)

Share of risky clauses where at least one gold article is in the top-k retrieved articles.

| Retriever | hit@1 | hit@3 | hit@5 |
|---|---|---|---|
| plain BM25 | 0.532 | 0.629 | 0.742 |
| BM25 + query expansion (used) | 0.806 | 1.0 | 1.0 |
