# Agent log 02 — Aruzhan: understanding eval/run_eval.py

Tool: Claude (chat connected to our GitHub repository), 21 Dec 2026.
Goal: understand my own evaluation script before the defense.

**Aruzhan:** Explain eval/run_eval.py line by line: precision, recall, citation accuracy

**Claude:**
Here is `eval/run_eval.py` block by block, with line numbers from the file in the repository. A worked example with numbers is at the end.

---

## Lines 1–15: what the file is for
The docstring explains how to run it:
- `python -m eval.run_eval retrieval` tests only the search part. It needs no LLM and no API key.
- `python -m eval.run_eval full` tests the whole system with the LLM in two modes, RAG and baseline. That is 15 contracts × 2 modes = 30 requests, and the answers are cached.

It also defines the metrics, which are explained in detail below.

## Lines 16–32: imports and paths
- Lines 24–27 import the project's own parts: `Analyzer` (asks the LLM), `load_corpus` (the 37 Civil Code articles), `Retriever` (BM25 search) and `split_clauses` (cuts a contract into clauses).
- Lines 29–32 set the folders. `ROOT` is the `eval/` folder. The contracts are in `eval/data/contracts/`, the correct answers in `eval/data/labels.json`, and results are written to `eval/results/`.

## Lines 35–41: `load_dataset()` reads the test set
- It reads `labels.json`, which has the correct answer for every clause of every contract.
- For each contract id (`c01` … `c15`) it reads the text file.
- It returns a list of `(id, text, labels)`. Every other function uses this list.

## Lines 44–48: `prf()`, the core formulas
It takes three counts:
- **tp (true positive):** the model flagged the clause, and it **is** risky. A correct alarm.
- **fp (false positive):** the model flagged the clause, but it is normal. A false alarm.
- **fn (false negative):** the clause is risky, but the model did **not** flag it. A missed danger.

Then it computes:
- **Precision** = tp / (tp + fp): "When the model says *risky*, how often is it right?"
- **Recall** = tp / (tp + fn): "Of all the really risky clauses, how many did the model find?"
- **F1** = 2·P·R / (P + R): one number that is high only when **both** precision and recall are high.

The `if ... else 0.0` parts stop a division by zero, for example when the model flagged nothing.

## Lines 52–72: `eval_retrieval()` tests the search without the LLM
- Line 53 creates the retriever with or without query expansion (the everyday-word → legal-term list).
- Lines 57–62 go through every clause of every contract and keep **only risky clauses**, because only they have gold articles.
- Line 63 asks the retriever for the top 5 articles.
- Lines 64–66 compute **hit@k**: is at least one gold article among the first k results? `set(...) & set(...)` is the overlap of two sets. If it is not empty, it counts as a hit.
- Lines 67–69 save the clauses where the top 3 did **not** contain a gold article (`misses_at_3`), so we can read them and see why.
- Line 71 gives hit@k as a share, for example 0.661 = 66.1%.

## Lines 76–123: `eval_mode()`, the full evaluation with the LLM
This runs once for `rag` and once for `baseline`.

- Line 84 sends one contract to the analyzer and gets a report back.
- Lines 85–86 count answers that were not valid JSON (`parse_failures`). Those contracts get no flags, which lowers recall, so we report how many there were.
- Line 87 builds `flagged`, the clauses the model marked high or medium. Clauses with risk "none" are not in the answer.
- Lines 88–102 compare each clause with the correct answer:

| Model flagged? | Label says risky? | Count |
|---|---|---|
| yes | yes | tp |
| yes | no | fp |
| no | yes | fn |
| no | no | tn (correctly left alone) |

- Lines 93–96 compute **citation accuracy**, but only for **tp** clauses (correct flags). It checks whether the articles the model cited overlap with our gold articles. `cited_ok` counts the clauses where at least one cited article is a gold article.
- Lines 103–106 count **out-of-corpus citations**: every cited article that is **not** in our 37-article corpus. In baseline mode the model cites from memory, so it can name wrong or invented articles. `c.in_corpus` is True or False, and `+= not c.in_corpus` adds 1 when it is False.
- Lines 107–112 save a row per clause in `per_clause`, so we can open `rag.json` and check each mistake by hand.
- Lines 113–123 return all the numbers.

## Lines 126–149: `write_markdown()` builds the results table
It writes `results.md` with a retrieval table (plain BM25 and with expansion) and a RAG vs baseline table, plus the confusion counts (TP, FP, FN, TN).

## Lines 152–183: `main()` runs everything
1. It reads the command, `retrieval` or `full`.
2. It always runs retrieval twice, without and with expansion, and saves `retrieval.json`.
3. With `full`, it creates the LLM client (key from `.env`), runs `eval_mode` for `rag` and for `baseline`, and saves `rag.json` and `baseline.json`.
4. It writes `results.md` (or `retrieval.md` if only retrieval was run).

---

## Example with numbers
These numbers are made up, only to show the formulas. They are not our results.

Our set has **62 risky clauses**. Suppose the model flags 70 clauses, and 55 of them are really risky.
- tp = 55, fp = 70 − 55 = 15, fn = 62 − 55 = 7
- **Precision** = 55 / 70 = 0.79: 79% of the alarms are correct.
- **Recall** = 55 / 62 = 0.89: the model found 89% of the dangers.
- **F1** = 2·0.79·0.89 / (0.79 + 0.89) ≈ 0.84

Suppose that among those 55 correct flags, 44 cite a gold article:
- **Citation accuracy** = 44 / 55 = 0.80

## Three questions you will likely get at the defense
- **Why does recall matter more for us?** A missed unfair clause can cost a student money. An extra warning only costs a minute of reading.
- **Why is citation accuracy counted only on tp?** On a normal clause there is no gold article, so there is nothing to compare with.
- **What does the baseline show?** The same model and prompt without the retrieved articles. If baseline has many out-of-corpus citations and RAG has almost none, retrieval is doing its job.

You can save this conversation as your agent log: `agent-logs/02-aruzhan-eval.md`.