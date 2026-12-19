# PLAN

Written on 19 Dec 2026, before the code of this repository, from our approved proposal.

## Goal
A student pastes a lease contract and gets the risky clauses, each with a plain-language explanation
and a reference to the Civil Code of RK. We measure how well this works and compare it with an LLM
that has no retrieval.

## Architecture
```
contract text
   -> splitter: numbered clauses
   -> retriever: top-3 Civil Code articles per clause (BM25, Russian stemming)
   -> analyzer: one LLM call with clauses + retrieved articles -> JSON (id, risk, category, explanation, citations)
   -> citation check against the corpus
   -> report: CLI text or Streamlit page
```

## Steps
1. Corpus: copy Chapter 29 Paragraph 1 (Art. 540-563) of the Special Part and the General Part articles on
   penalty, deposit (задаток), security payment (обеспечительная плата), adhesion contracts and contract
   change/termination from adilet.zan.kz into `corpus/civil_code.jsonl`.
2. Splitter for numbered clauses, with a fallback to paragraphs.
3. BM25 retriever; measure hit@k on the labelled risky clauses before any LLM work.
4. LLM client for OpenAI-compatible APIs with disk cache and rate limiting (free tier: 50 requests/day).
5. Analyzer with RAG and baseline modes; strict JSON output; citation validation.
6. CLI and Streamlit interface.
7. Dataset: 15 contracts with clause labels (risky/normal, category, gold articles).
8. Evaluation script: precision, recall, F1, citation accuracy, out-of-corpus citations, RAG vs baseline.
9. Tests that run without an API key.
10. Docs: README, DECISIONS, REFLECTION; agent logs.

## Request budget
Evaluation = 15 contracts x 2 modes = 30 requests. Demo = a few requests. Everything is cached.
If the free limit runs out: switch to Ollama locally (same code, other `.env`).

## Division of work
- Aida: steps 1-3 (corpus, splitter, retriever) and their tests.
- Aruzhan: steps 6-8 (interface, dataset and labels, evaluation).
- Together: steps 4-5, labels review, docs.

## Stretch goals (from the proposal)
- PDF upload: not done (text and .txt upload only).
- Kazakh output: available as a beta option (`--lang kk`), not evaluated.
