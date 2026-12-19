# Instructions for coding agents (Claude Code, OpenCode, Copilot agent mode)

This file is read by our agents at the start of each session. Keep it short and true.

## Project
RentGuard KZ: flags risky clauses in Kazakhstani lease contracts with RAG over the Civil Code of RK.
Python 3.10+. Entry points: `app.py` (Streamlit), `python -m rentguard` (CLI), `python -m eval.run_eval`.

## Rules
1. Never put API keys in code, tests, logs or commits. Keys live in `.env` (git-ignored). Use `.env.example` for names only.
2. Never invent Civil Code text or article numbers. The corpus in `corpus/civil_code.jsonl` is copied from
   adilet.zan.kz by `scripts/build_corpus.py`. To add an article, copy the official text and give the URL.
3. Do not change `eval/data/labels.json` to make a metric look better. Label changes are decided by a person
   and written in DECISIONS.md with the reason.
4. Every LLM call goes through `rentguard/llm.py` (cache + rate limit). Free tier: 50 requests/day. Do not add
   per-clause LLM calls.
5. Tests must pass without network: use the `FakeLLM` pattern from `tests/test_pipeline.py`.
6. Run `pytest` before you say a task is done, and show the output.
7. Keep functions small and explain non-obvious choices in a comment. Both group members must be able to
   explain every line at the defense.
8. Explanations shown to users are plain English (or Russian/Kazakh if asked) and always end with the
   "not legal advice" disclaimer.

## Ownership
- Aida: `rentguard/splitter.py`, `rentguard/retriever.py`, `rentguard/corpus.py`, `scripts/build_corpus.py`,
  tests for these.
- Aruzhan: `eval/` (dataset, labels, run_eval.py), `app.py`, `rentguard/report.py`.
- Shared: `rentguard/analyzer.py`, `rentguard/llm.py`, docs.
