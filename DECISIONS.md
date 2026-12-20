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
