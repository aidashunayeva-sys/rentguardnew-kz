# Evaluation results

Run: 2026-12-21 00:42. Model: `-`. Dataset: 15 synthetic contracts, 218 clauses, 62 labelled risky.

## Retrieval alone (BM25, no LLM)

Share of risky clauses where at least one gold article is in the top-k retrieved articles.

| Retriever | hit@1 | hit@3 | hit@5 |
|---|---|---|---|
| plain BM25 | 0.565 | 0.661 | 0.742 |
| BM25 + query expansion (used) | 0.839 | 1.0 | 1.0 |
