# RentGuard KZ: AI lease contract checker for students

Paste the text of a residential lease contract (Kazakhstan, Russian language) and get the risky clauses:
risk level, a plain-language explanation, a reference to the Civil Code of the Republic of Kazakhstan, and
what to ask the landlord to change. **This is information, not legal advice.**

Group: Aida Shunayeva, Aruzhan Kabdrassol (Narxoz University, Final Project).

## How it works
```
contract text
  -> splitter     rentguard/splitter.py    numbered clauses (1.1, 2, п. 3) ...), fallback: paragraphs
  -> retriever    rentguard/retriever.py   BM25 + Russian stemming, top-3 Civil Code articles per clause
  -> analyzer     rentguard/analyzer.py    ONE LLM call with clauses + LEGAL CONTEXT -> JSON
  -> checks                                every cited article: exists in corpus? was in the context?
  -> report       CLI (python -m rentguard) / Streamlit page
```
`--mode baseline` sends the same prompt without the legal context: the evaluation compares the two.

Corpus: `corpus/civil_code.jsonl`, 37 articles of the Civil Code of RK copied from adilet.zan.kz
(Special Part, Chapter 29 §1, Art. 540-563; General Part articles on penalty, deposit, security payment,
adhesion contracts, change and termination of contracts). Built by `scripts/build_corpus.py`.

## Setup (clean machine)
Python 3.10 or newer.
```bash
git clone https://github.com/aidashunayeva-sys/rentguardnew-kz.git
cd rentguardnew-kz
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env
```
Edit `.env`:
- **OpenRouter (free):** create a key at https://openrouter.ai/keys, put it in `OPENROUTER_API_KEY`, and set
  `RENTGUARD_MODEL` to a current free model id from https://openrouter.ai/models?q=free (it ends with `:free`).
- **Or Ollama (local, no key):** `ollama pull qwen2.5:7b`, then use the Option B lines in `.env.example`.

Never commit `.env`. It is in `.gitignore`.

## Run
```bash
python -m rentguard examples/sample_lease.txt              # RAG mode, English explanations
python -m rentguard examples/sample_lease.txt --lang ru    # explanations in Russian (kk: Kazakh, beta)
python -m rentguard examples/sample_lease.txt --mode baseline
python -m rentguard examples/sample_lease.txt --json       # full report as JSON
```
Answers are cached in `.cache/llm/`, so running the same contract again costs no request.

## Tests
```bash
pytest
```
Tests use a fake LLM and need no key and no network.

## Evaluation
_To be completed: `python -m eval.run_eval`, dataset of 15 labelled contracts, results table (RAG vs baseline)._

## Third-party components
- Civil Code of the Republic of Kazakhstan, official text: https://adilet.zan.kz
- rank-bm25 (Apache-2.0), snowballstemmer (BSD), requests, python-dotenv, streamlit, pytest.
