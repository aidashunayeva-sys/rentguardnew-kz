# DECISIONS

Important decisions, newest last. "Agent" = the coding agent we used in that session.

## 1. BM25 instead of embeddings (Aida, 19 Dec)
The corpus is 37 articles. BM25 with Russian stemming runs offline, costs no API requests (we only have 50
free requests a day), and every ranking can be explained by hand at the defense. Embeddings would need another
API or a local model. If retrieval quality turns out to be the bottleneck in the evaluation, we reconsider.

## 2. Query expansion from everyday words to legal terms (Aida, 19 Dec)
Contracts say "депозит", the Civil Code says "обеспечительная плата" / "задаток". Pure BM25 misses this.
`QUERY_EXPANSION` in `retriever.py` adds legal terms when a clause contains an everyday word.
Risk: we wrote both this list and our test contracts, so the gain can be optimistic on real contracts.
We say so in REFLECTION.md and in the evaluation.

## 3. One LLM call per contract, not per clause (Aida, 20 Dec)
A contract has 10-20 clauses. One call per clause would use the free daily limit after 3 contracts.
All clauses and the retrieved articles go into one prompt; the model answers with JSON.

## 4. We do not trust the model's citations (Aida, 20 Dec)
Every cited article is checked: `in_corpus` (does this article exist in our copy of the Code?) and
`in_context` (did we give it to the model?). Invented articles are shown to the user as
"NOT FOUND in the Civil Code corpus". The same flags give us the evaluation metric "share of citations
that are real" for RAG vs baseline.

## 5. Agent mistake: the context limit dropped the key article (Aida, 20 Dec)
The agent first built the LEGAL CONTEXT as "the 12 articles with the highest BM25 score over all clauses".
On `examples/sample_lease.txt` this removed Art. 546 (rent: changed at most once a year) completely, so the
model could not cite it for the clause "the landlord may raise the rent at any time".
How we noticed: we printed the retrieved articles per clause for the sample contract and read them.
Fix: the context first takes the best article of every clause, then fills up by score
(`Analyzer.retrieve`), test `test_context_keeps_the_best_article_of_every_clause`.

## 6. Agent mistake: "повышать плату" did not reach Art. 546 (Aida, 20 Dec)
Same check: clause 2.2 ("Наймодатель вправе в одностороннем порядке повышать плату") retrieved only
Art. 273/401/404 (general rules on one-sided change). Fix: expansion entries for "повыш" and "увелич",
regression test `test_rent_increase_reaches_article_546`.

## 7. Tests split by owner (Aida, 20 Dec)
The first test file imported `eval/`, which did not exist yet, so `pytest` failed completely.
Now: `test_splitter_retriever.py` (Aida), `test_analyzer.py` (pipeline), `test_eval.py` (Aruzhan;
skipped until `eval/run_eval.py` exists).

## 8. Corpus checked against adilet.zan.kz (Aida, 21 Dec)
adilet.zan.kz loads the text with JavaScript, so a plain download gives an empty page; the check was done in a
browser. Method: for each article, search the official page (Ctrl+F) for a phrase from our corpus and compare
the whole paragraph word by word.
Checked, identical to the official text: Art. 545 p.2, 546 p.3, 552 p.1, 561 p.1 (Special Part, K990000409_);
Art. 8, 297, 338-6 p.1-2 (General Part, K940001000_).
Note 1: the Law of 11.06.2026 No. 306-VIII (in force 01.07.2026) replaced "законодательными актами" with "законами"
everywhere in the General Part. Our General Part articles already use the new wording.
Note 2: some articles are included only partly, with the paragraphs that matter for housing leases
(for example Art. 8 without p.2 and p.7, Art. 544 without p.2). This is on purpose: shorter context, fewer tokens.
Still to check by hand: the remaining Special Part articles (540-563).

## 9. Free models are slow and sometimes unavailable (Aida, 21 Dec)
First real run: `google/gemma-4-31b-it:free` answered 429 "temporarily rate-limited upstream" (Google AI Studio),
three times in a row. Switched to `z-ai/glm-5.3:free`, a reasoning model: it worked but took minutes, and with no
output on the screen it looked frozen, so the run was stopped with Ctrl+C and Python printed a long traceback.
Fix: the CLI now prints "Asking <model>... please wait", network errors and Ctrl+C give a short message.
Consequence for the demo: run the demo contract before the defense so the answer is in `.cache/llm/`,
and record the backup video.

## 10. Agent mistake: the timeout did not limit the whole request (Aida, 21 Dec)
The baseline run with `z-ai/glm-5.3:free` hung for more than 30 minutes. Reason: `requests` timeout=180 limits the
wait for each piece of data, and OpenRouter sends empty keep-alive bytes while a reasoning model thinks, so the
timer kept restarting. Fix: `ChatAPI._post` reads the answer in chunks and stops after 300 s in total
(`RENTGUARD_TIMEOUT_S`), with a clear error. Test: `test_whole_request_has_a_time_limit`.
Rule for the evaluation: RAG and baseline must use the SAME model, otherwise the comparison is unfair.
If we change the model, we rerun both modes.

## 11. Short reasoning for the reasoning model (Aida, 21 Dec)
With `z-ai/glm-5.3:free` one contract took about 7 minutes (RAG) and the baseline did not finish in 10 minutes.
The evaluation needs 30 requests, which would take hours. Optional setting `RENTGUARD_REASONING_EFFORT=low`
sends OpenRouter's `reasoning: {effort: low}`. Note: the effort changes the model's behaviour, so RAG and baseline
in the evaluation must be run with the same setting.

## 12. Agent mistake: query expansion matched parts of words (Aida, 21 Dec)
`expand_query` looked for each key as a substring, so the key "ключ" (keys, landlord entry) matched inside
"заключен" and "исключает", and "входит" matched "в плату входит интернет". "Договор заключен" is in almost every
contract, so legal terms about landlord entry were added to unrelated clauses.
How we noticed: a code review that ran `expand_query` on ordinary sentences.
Fix: a key must start a word (regex `(?<![а-яёa-z])key`); the key "входит" became "входить".
Test: `test_expansion_key_must_start_a_word`.

## 13. Agent mistake: a number at the start of a line became a clause (Aida, 21 Dec)
A clause broken over two lines, "2.1. Плата составляет / 180 000 тенге в месяц", became two clauses, "2.1" and
"180". Sub-items "1) ... 2) ..." inside a clause also became separate clauses and lost their parent.
Contracts copied from PDF break lines like this often.
Fix: a clause starts only with "п./пункт N", a dotted number "2.1"/"3.1.2", or "N." A bare "180 000" or "1)"
is not a clause start. The sample contract still splits into the same 12 clauses.
Test: `test_splitter_number_at_line_start_inside_a_clause`.

## 14. Agent mistake: "п. 3 ст. 546" was read as Art. 3 (Aida, 21 Dec)
`normalize_article` took the first number in the citation. We ask the model for numbers only, but models do not
always obey. Fix: the number after "ст."/"статья"/"Article" wins, otherwise the first number.
Test: `test_normalize_article` (6 cases).

## 15. Agent mistake: decision 5 did not hold for long contracts (Aida, 21 Dec)
The fix in No. 5 put the best article of every clause first, but still cut the list at 12 articles. With 15
clauses, 3 clauses lost their best article again. Fix: the best article of every clause is always kept; only the
other articles are cut to 12. The corpus has 37 articles, so the prompt stays small.
Test: `test_long_contract_keeps_best_article_of_every_clause`.

## 16. Answers that are not JSON are not cached (Aida, 21 Dec)
Every answer was cached, including broken ones, so rerunning a contract after a bad answer returned the same
broken answer forever. Now an answer without "{" is not written to `.cache/llm/`.

## 17. Synthetic evaluation contracts (Aruzhan, 21 Dec)
We could not collect 15 real lease contracts without personal data in time. `eval/build_dataset.py` builds
15 contracts (218 clauses, 62 risky) from a bank of clauses written in the style of Almaty lease templates,
with a fixed random seed, so the dataset is reproducible. Contract c01 has no risky clauses: it is a control
that shows whether the model flags normal clauses. Risk: the same agent wrote the clauses and the labels, so
the labels had to be checked by a person (see 21).

## 18. Metrics: recall matters more than precision (Aruzhan, 21 Dec)
A clause is "flagged" if the model gives it high or medium risk. Precision = flagged clauses that are really
risky; recall = risky clauses that were flagged. For a student a missed unfair clause costs more than one
extra warning, so we look at recall first. Citation accuracy = among correctly flagged clauses, the share that
cite at least one gold article. Out-of-corpus citations show articles the model invented or took from outside
our corpus.

## 19. Streamlit for the interface (Aruzhan, 21 Dec)
A Python-only web page: no separate frontend, runs locally with `streamlit run app.py`, which is enough for the
course ("a locally runnable product"). Risky clauses are shown as coloured cards; the cited article opens with
its full text, so the user can check the law herself.

## 20. My files adapted to the new analyzer (Aruzhan, 21 Dec)
Aida rewrote `analyzer.py` in her session. My first version of `app.py` and `run_eval.py` called it with
`language=` and imported a `report.py` that no longer existed. The agent found this by running my files
together with her code and changed them to `lang=` and `report.disclaimer` before I uploaded them.
Lesson: when two people use two agents on one codebase, they must agree on the interfaces first.

## 21. Label review (Aruzhan, 21 Dec)
I independently labelled contracts c01, c06 and c07 (42 clauses) and compared my labels with labels.json:
risky/normal matched in all 42 clauses. Borderline cases: c06 clause 5 (security payment with no deadline for
its return) and c07 clause 8 (small fixed fine); I kept both as normal.
I then checked the gold articles against the Civil Code on adilet.zan.kz. Art. 558 (renewal of the lease for an
indefinite term) was a gold article for "eviction without notice" in c02/9, c03/9, c14/10 and c15/9. It does not
fit this clause, and the README already says so. I removed 558 from the gold articles. This lowers citation
accuracy for any run that cited 558: the earlier number was inflated.

## 22. Tools: only Claude, not OpenCode or Copilot Free (group, 21 Dec)
The proposal planned Claude Code (paid) for the hard parts and OpenCode with free OpenRouter models plus GitHub
Copilot Free for routine edits, tests and docs. In practice we used only Claude for all parts of the project:
code, tests, evaluation, interface and documentation. Each of us worked in her own Claude chat connected to our
GitHub repository.
Why we did not switch to the free tools:
- The free OpenRouter models were the bottleneck already for our product (decisions 9-11): `gemma-4-31b-it:free`
  answered 429, `glm-5.3:free` needed minutes per request. OpenCode on the same free models, with 50 requests a
  day, would have been slower and would have used the requests we needed for the evaluation (30 requests).
- We worked under time pressure and did not want to spend it on setting up and learning a second tool.
What we lost: we cannot compare the paid and the free agent from our own experience, which was one of our goals.
This is a change from the proposal, so we record it here (course rule: "record the switch in DECISIONS.md").

## 23. Full evaluation: which free model worked (Aruzhan, 21 Dec)
I ran `python -m eval.run_eval full` on my laptop on 21 Dec, during the day. Free models failed one after another:
- `z-ai/glm-5.3:free` (the model Aida used for the sample contract): error 429 "temporarily rate-limited
  upstream" twice. The second time it waited about 15 minutes and produced no answer at all.
- `nvidia/nemotron-3-ultra-550b-a55b:free`: error 400 "DEGRADED function cannot be invoked" (provider outage).
- `prime-intellect/intellect-4:free`: error 429, rate-limited upstream.
- `nvidia/nemotron-3.5-lightning:free`: worked, about 2 minutes per contract, with
  `RENTGUARD_REASONING_EFFORT=low`. All numbers below come from this model.

During the run my Wi-Fi dropped twice (ConnectionResetError, then "Failed to resolve openrouter.ai").
The run continued from the cache after each retry, so no answer was lost.

Both modes were run with the same model and the same setting, so the comparison is fair. It is a different and
smaller model (30B, 3B active) than GLM-5.3, so these numbers cannot be compared directly with Aida's
sample-contract result.

Results on 15 contracts (218 clauses, 62 risky), after the label fix in 21:

| Mode | Precision | Recall | F1 | Citation accuracy | Out-of-corpus citations |
|---|---|---|---|---|---|
| RAG | 0.833 | 0.968 | 0.896 | 0.933 | 0 |
| baseline | 0.925 | 1.0 | 0.961 | 0.048 | 27 |

Both modes find almost all risky clauses, and the baseline even has fewer false alarms. The difference is the
law: with RAG almost every explanation cites a correct article and nothing outside our corpus; without RAG
the model cites wrong articles. So retrieval does not help to find risky clauses, it makes the explanation
legally correct. An out-of-corpus citation is not always invented: it may be a real article we did not include.

Setup problems on my computer: `python` opened the Microsoft Store stub, and `py` started Python 3.14 while
pip had installed the packages into Python 3.15, so I ran everything with the full path to Python 3.15. My API
key has a 7-day expiry and a $1 credit limit.

Lesson: free models are the least reliable part of the project. For the defense we keep the cached answers
