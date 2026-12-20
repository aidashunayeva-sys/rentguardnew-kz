# Session 1: RAG pipeline (Aida)

- Date: 20 Dec 2026, 23:53 – 21 Dec 2026, 02:22 (Asia/Qyzylorda)
- Tool: Claude (paid, claude.ai, model Opus 5.5), connected to the GitHub repository
- Task: review the project state, finish Aida's part (RAG pipeline), fix tests, check the corpus against
  adilet.zan.kz, first run on a real model.

**How this file was made.** claude.ai has no transcript export for this kind of session, so the agent wrote this log
from the conversation at the user's request. Aida's messages are verbatim (in Russian, as written). The agent's
actions (commands, results) are listed step by step. Long instructions from the agent are shortened and marked
`[...]`. Screenshots that Aida sent are described in brackets. Nothing was changed to look better: the agent's
mistakes are kept.

---

## 1. Review of the repository

**Aida:** [attached the full course requirements page] помоги выполнить проект RentGuard KZ: AI Lease Contract Checker
for Students [pasted the whole approved proposal] это наша тема нас двое в группе
aidashunayeva-sys/rentguardnew-kz пока что выполнили только это я уже связала клуад с гитхаб обьясни правильно ли
мы делаем и что дальше

**Agent actions:**
- `git clone` of the repository; `git log`: 3 commits, all by aidashunayeva-sys on 19 Dec.
- Files: README.md (empty), PLAN.md, AGENTS.md, corpus/civil_code.jsonl (37 articles), rentguard/{corpus, llm,
  retriever, splitter}.py, tests/test_pipeline.py, agent-logs/README.md (instructions only).
- `pytest` → **ERROR: ModuleNotFoundError: No module named 'eval'** (the test file imported code that did not exist).

**Agent answer (summary):**
- Main problem: by the course page, the checkpoint (16 Nov), code freeze (6 Dec) and defenses (7–19 Dec) have
  passed. Advised to write to the instructors today.
- Good: the topic and proposal, PLAN.md, AGENTS.md, corpus, splitter, BM25 retriever, LLM client, key in `.env`.
- Missing: working tests, analyzer, interface, 15 labelled contracts, evaluation, README, DECISIONS.md,
  REFLECTION.md, agent logs. All commits are from Aida's account: Aruzhan must commit her own part.

## 2. Aida's part: the RAG analyzer

**Aida:** сделай часть аиды полностью и обьясни и еще какой api у нас

**Agent actions:**
1. Read all source files. Checked the retriever on 4 test queries: it finds 338-6, 546, 552, 297 in the top 3.
2. Wrote `rentguard/analyzer.py`: retrieval of top-3 articles per clause → one LLM call per contract with
   LEGAL CONTEXT (mode `rag`) or without it (mode `baseline`) → JSON parsing → each citation checked:
   `in_corpus` (exists in our Civil Code copy) and `in_context` (was given to the model).
3. Wrote `rentguard/__main__.py` (CLI) and `examples/sample_lease.txt` (fictional contract, 12 clauses, 8 risky).
4. Split tests by owner: `test_splitter_retriever.py` (Aida), `test_analyzer.py` (pipeline), `test_eval.py`
   (Aruzhan, skipped until `eval/` exists); added `conftest.py` with a FakeLLM. → `27 passed, 1 skipped`.
5. Ran the whole pipeline on the sample contract with a fake model and printed the retrieved articles per clause.

**Agent mistake found by this check:**
- Clause 2.2 ("Наймодатель вправе в одностороннем порядке повышать плату в любое время") retrieved only
  Art. 273/404/401, not Art. 546 (rent may change at most once a year).
- The context limit of 12 articles ("best scores over all clauses") dropped Art. 546 completely.
- Fix: query expansion for "повыш"/"увелич" → Art. 546 wording; the context first takes the best article of every
  clause, then fills by score. Two regression tests. → `29 passed, 1 skipped`.

6. Wrote README.md (setup from a clean machine, run, tests) and DECISIONS.md (decisions 1–7).
7. Commit `dc3f541` as aidashunayeva-sys, pushed to `main`.

**Agent answer about the API (summary):** no real key is connected yet. `llm.py` is a client for any
OpenAI-compatible API, by default OpenRouter; the model in `.env.example` is not chosen. Steps: create a key on
openrouter.ai, copy `.env.example` to `.env`, set `OPENROUTER_API_KEY` and a free `RENTGUARD_MODEL`. Never commit
`.env`. Alternative: Ollama locally.

## 3. Questions about logs and the project

**Aida:** мы должны чат отправлять еще чтоли как мы с тобой работали

**Agent:** yes, section 5 requires `agent-logs/` with 3–5 key sessions; they count in "Agentic process" (20 points)
and in personal contribution (15 points each). This chat is a good log for Aida. Aruzhan needs her own sessions.

**Aida:** обьясни наш проект

**Agent:** [explanation of the product, the pipeline splitter → retriever → LLM → citation check, the evaluation
(precision, recall, RAG vs baseline), who does what, and short answers to "why BM25", "why one call per contract",
"why not trust the model's citations"]

**Aida:** теперь пошагово обьясни что мы сделали и что осталось ты же подключен к гитхабу аиды

**Agent actions:** `git fetch`: nothing new on GitHub, 4 commits, all by Aida, none by Aruzhan.
**Agent:** [table of done steps by PLAN.md; list of remaining steps 1–9; main risk: Aruzhan has 0 commits]

**Aida:** давай закончим часть аиды потом уже аружан пошагово обьясни что делать аиде

**Agent actions:** tried to fetch adilet.zan.kz to check the corpus → the page needs JavaScript, empty answer.
**Agent:** [steps for Aida: clone, venv, pytest, OpenRouter key, `.env`, run on a real model, check the corpus,
save the log, commit, read the code, REFLECTION]

## 4. Checking the corpus against adilet.zan.kz

**Aida:** adilet.zan.kz как проверить сравнить

**Agent actions:**
- Opened the Special Part (K990000409_) and the General Part (K940001000_) in a cloud browser (with JavaScript).
- Searched the official pages for phrases from our corpus and compared the paragraphs.
- Identical: Art. 545 p.2, 546 p.3, 552 p.1, 561 p.1, 8, 297, 338-6 p.1–2.
- Found a footnote: the Law of 11.06.2026 No. 306-VIII replaced "законодательными актами" with "законами" in the
  General Part from 01.07.2026. Checked our General Part articles: they already use the new wording.
- Added decision 8 to DECISIONS.md, commit `d9476be`, pushed.

**Agent:** [how Aida checks the remaining articles 540–563 herself with Ctrl+F]

## 5. Running it on Aida's computer

**Aida:** каждый шаг четко обьясни
**Agent:** [steps 0–10 with commands and "how to know it worked" for each]

**Aida:** [screenshot: interactive Python window with `>>>`] подойдет ли этот
**Agent:** this is the Python interpreter, not the command line. Open cmd. [...]

**Aida:** [screenshot: MSYS2 UCRT64 terminal]
**Agent:** this is MSYS2, it may use another Python. Use Win+R → cmd. [...]

**Aida:** [screenshot: cmd, `Python 3.13.15`, `git version 2.56.1.windows.2`]
**Agent:** correct window. Steps: `git clone`, `cd rentguardnew-kz`, `python -m venv .venv`,
`.venv\Scripts\activate`, `pip install -r requirements.txt`, `pytest`.

**Aida:** [screenshot: `29 passed, 1 skipped in 2.69s`]
**Agent actions:** checked the current free models on openrouter.ai/models?q=free.
**Agent:** recommended `google/gemma-4-31b-it:free`, backup `z-ai/glm-5.3:free`. [steps to create the key and
edit `.env`]

**Aida:** ты делаешь часть аиды или чей
**Agent:** Aida's part. Asked whose computer this is: commits must go from the account of the person who did the work.

**Aida:** [screenshot: file `.env.txt` in Explorer] потом что
**Agent:** Notepad saved the file as `.env.txt`. Two problems: the program does not read it, and `.gitignore` does
not ignore it, so the key could be committed. [how to check with `dir /a .env*`]

**Aida:** [screenshot: `.env` 509 bytes, `.env.example` 509 bytes, `.env.txt` 478 bytes]
**Agent:** `.env` is the empty copy, `.env.txt` has the key → `move /y .env.txt .env`.

**Aida:** [screenshot: `.env` 478 bytes, `git status` → `nothing to commit, working tree clean`]
**Agent:** correct, git does not see the key. Run `python -m rentguard examples/sample_lease.txt --lang ru`.

## 6. First real runs: problems with free models

**Aida:** [screenshot: `Error: LLM API error 429 ... google/gemma-4-31b-it:free is temporarily rate-limited
upstream ... Google AI Studio`]
**Agent:** the key works (otherwise 401); the free Gemma is overloaded for everyone. Switch to `z-ai/glm-5.3:free`.

**Aida:** [screenshot: the command runs, no output] долго стоит
**Agent:** wait; check that `.env` was saved with `findstr MODEL .env`.

**Aida:** [screenshot: long Python traceback ending in `read_chunked`]
**Agent:** the run was interrupted while the model was answering. The program printed nothing while waiting, so it
looked frozen.
**Agent actions:** `llm.py`: network errors become a short `LLMError`; `__main__.py`: prints
"Asking <model>... please wait" and handles Ctrl+C. Test added. Decision 9. Commit `e58b590`, pushed.

**Aida:** [screenshot: `git pull`, then `Asking z-ai/glm-5.3:free (rag mode)...`] что то долго
**Agent:** wait up to 5 minutes; GLM is a reasoning model.

**Aida:** [screenshot of the end of the result] ура
**Aida:** [full result as a text file]

```
Model: z-ai/glm-5.3:free | mode: rag | clauses: 12 | risky: 8
[HIGH] 2.3 deposit — Art. 338-6
[HIGH] 3.1 landlord_entry — Art. 540, Art. 563
[HIGH] 4.2 eviction — Art. 404
[HIGH] 4.3 liability — Art. 563, Art. 8
[MEDIUM] 2.2 rent_increase — Art. 546
[MEDIUM] 2.4 penalty — Art. 297
[MEDIUM] 3.2 repairs — Art. 552
[MEDIUM] 4.1 early_termination — Art. 297
```
(Full explanations and suggestions are in the run output; shortened here.)

**Agent actions:** checked the claim "warn not later than a month" against Art. 404 p.4 in the corpus: correct.
**Agent:** 8 of 8 risky clauses found, 0 false positives, 0 citations outside the corpus. But: one contract that we
wrote ourselves is a demo, not proof; the proof is the evaluation on 15 contracts. Some risk levels are debatable
(2.2 MEDIUM). Next: run baseline with the same model.

**Aida:** лог чата обязательно или нет
**Agent:** yes, required by section 5; this chat is the best log for Aida.

**Aida:** [screenshot: RAG run finished at once (from cache), baseline run waiting] долгоо
**Agent:** RAG came from the cache; baseline is a new request, wait.

**Aida:** [screenshot: baseline still waiting after ~30 minutes] не работает

**Agent mistake found:** the `requests` timeout (180 s) limits each read, not the whole request. While a reasoning
model thinks, OpenRouter sends empty keep-alive bytes, so the timer restarted and the call could hang forever.
**Agent actions:** `ChatAPI._post` reads the answer in chunks and stops after a total limit (300 s, setting
`RENTGUARD_TIMEOUT_S`). Two tests. Decision 10, including the rule: RAG and baseline must use the same model.
`32 passed, 1 skipped`. Commit `ba5a676`, pushed.

**Aida:** [screenshot: `git pull`, baseline started] снова долго
**Aida:** [screenshot: `Error: The model did not answer within 5 minutes...`]
**Agent:** the limit works. The first RAG run took about 7 minutes, so 5 minutes is too short for GLM: add
`RENTGUARD_TIMEOUT_S=600` to `.env`.

**Aida:** [screenshot: `Error: Network problem while calling the model: ConnectionError`]
**Agent:** the connection dropped (internet or the free server at 2 a.m.). Try once more, otherwise repeat in the
daytime with the same command.

**Aida:** [screenshot: baseline running again] долго / все еще стоит
**Agent:** wait until about 02:27 (10-minute limit).

**Aida:** как чат сохранить / отправь в гитхаб аиды сам
**Agent actions:** wrote this file and pushed it.

---

## What this session shows (for REFLECTION.md)
- Delegated to the agent: the analyzer, the CLI, tests, README, DECISIONS, the corpus check.
- The agent made mistakes and they were found by checking results, not by trusting the agent:
  broken tests (imported a module that did not exist), Art. 546 missing from the context, no waiting message,
  a timeout that did not limit the whole request.
- Free models: 429 from Gemma, very slow GLM at night, a dropped connection. For the demo we need answers cached
  in advance and a backup video.
- Still open at the end of the session: the baseline result (to repeat in the daytime).
