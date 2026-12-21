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
(Special Part, Chapter 29 §1, Art. 540-563 except 554, 560 and 562, which are not in the corpus yet; General Part articles on penalty, deposit, security payment,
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
Web interface (opens http://localhost:8501 in the browser; stop with Ctrl+C):
```bash
streamlit run app.py
```
Evaluation (see below):
```bash
python -m eval.run_eval retrieval    # retrieval only, no LLM, no key needed
python -m eval.run_eval full         # RAG vs baseline on 15 contracts: 30 LLM requests
```
Answers are cached in `.cache/llm/`, so running the same contract again costs no request.
Tip for free models: set `RENTGUARD_REASONING_EFFORT=low` in `.env` (see `.env.example`), otherwise reasoning
models can take minutes per contract.

## Scope
- MVP (done): paste or upload a contract as text, split into clauses, flag risky clauses with an explanation and
  a Civil Code reference; command line and web page.
- Stretch goal "PDF upload": not done (text and .txt only).
- Stretch goal "Kazakh output": available as a beta option (`--lang kk`), not evaluated.

## Tests
```bash
pytest
```
Tests use a fake LLM and need no key and no network.

## Demo video
Backup demo (2–3 min): [watch on YouTube](https://youtu.be/FNgCG5whRRg)

## Evaluation
### Full evaluation: 15 labelled contracts (21 Dec 2026, run by Aruzhan)
`python -m eval.run_eval full`. 15 synthetic contracts, 218 clauses, 62 labelled risky.
Model `nvidia/nemotron-3.5-lightning:free`, `RENTGUARD_REASONING_EFFORT=low`, the same model and settings in both modes.
Full outputs: `eval/results/`.

| Mode | Precision | Recall | F1 | Citation accuracy | Citations outside our corpus |
|---|---|---|---|---|---|
| RAG | 0.833 | 0.968 | 0.896 | **0.933** | **0** |
| Baseline (no legal context) | 0.925 | 1.0 | 0.961 | **0.048** | **27** |

What it shows: both modes find almost all risky clauses; the baseline even has fewer false alarms. The
difference is the law: with retrieval 93% of correctly flagged clauses cite a correct article and no citation is
outside the corpus; without it only 5% do, and 27 citations are outside our corpus. So retrieval does not help
to *find* risky clauses, it makes the *explanation* legally correct. A citation outside the corpus is not always
invented: it may be a real article we did not include. The dataset is synthetic and labelled by us (DECISIONS 17, 21).

Limits of these numbers:
- The 15 contracts are built by `eval/build_dataset.py` from a bank of clause texts, so clauses repeat:
  218 clauses but only 84 different texts; 62 risky clauses but only 30 different texts (15 kinds of risky term).
  The real sample is smaller than "62 risky clauses" suggests.
- The query expansion in `retriever.py` and the clause bank were written at the same time, so retrieval
  hit@3 = 1.0 is optimistic; on real contracts it will be lower (DECISIONS 2).
- Citation accuracy counts a citation as correct only if it is one of our gold articles from the corpus. The
  baseline never sees the corpus, so a real but different article also counts as wrong.
- The evaluation used `nvidia/nemotron-3.5-lightning:free`; the sample contract below used `z-ai/glm-5.3:free`.
  Results of different free models are not directly comparable.

### First result: one sample contract (21 Dec 2026)
`examples/sample_lease.txt`, 12 clauses, 8 of them risky (written by us). Model `z-ai/glm-5.3:free`,
`RENTGUARD_REASONING_EFFORT=low`, the same model and settings in both modes. Full outputs: `examples/results/`.

| | RAG | Baseline (no legal context) |
|---|---|---|
| Risky clauses found | 8 / 8 | 8 / 8 |
| False alarms (normal clauses flagged) | 0 | 0 |
| Citations | 13 | 15 |
| Citations not in our Civil Code corpus | **0** | **11** (73%) |

What it shows: without retrieval the model still *finds* the bad clauses, but it cites the wrong law. It gives
Art. 610, 611, 616, 617 for rent, eviction and repairs. In the Civil Code of Kazakhstan the lease articles are
540-563; these numbers look like lease articles of another country's civil code. It also cites Art. 546 (rent
payment) for the deposit, landlord entry and repairs. With RAG every citation is one of the retrieved articles.

Limits: one contract, written by us, so this is a demo, not proof. "Not in corpus" means "not one of our 37
articles", not always "does not exist" (e.g. Art. 9 exists but is not in the corpus). Risk levels differ between
runs (clause 2.2 was MEDIUM in an earlier run, HIGH here). The 15-contract evaluation is the real measurement.

"0 citations outside the corpus" does not mean "every citation is correct". Example: for clause 4.2 (eviction
with 1 day notice) the RAG run cites Art. 558 (renewal of the lease), which does not fit. Whether a citation is
the *right* article is measured only by the evaluation against hand-labelled `gold_articles`.

The corpus covers the Civil Code only. Residential leases are also governed by the Law of RK "On housing
relations", which is not in the corpus, so some housing-specific rules may be missed.

## Third-party components
- Civil Code of the Republic of Kazakhstan, official text: https://adilet.zan.kz
- rank-bm25 (Apache-2.0), snowballstemmer (BSD), requests, python-dotenv, streamlit, pytest.
