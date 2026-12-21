# Agent log 03 — Aruzhan: understanding app.py

Tool: Claude (chat connected to our GitHub repository), 21 Dec 2026.
Goal: understand my own web interface before the defense.

**Aruzhan:** Explain app.py: what happens when I press Check contract

**Claude:**
First, one Streamlit idea that makes the rest clear: **every time you click or change anything, Streamlit runs the whole `app.py` again from line 1 to the end.** There are no separate "click handler" functions. The page is simply drawn again, and `st.button(...)` returns `True` only in the run that started from the click.

---

## Before the click: what is already on the page (lines 1–37)

- **Lines 8–9** import our pipeline (`Analyzer`) and the LLM client (`ChatAPI`). `LLMError` is the error we show when the model cannot be reached.
- **Line 11**: `SAMPLES` is the folder `eval/data/contracts/`, so the 15 test contracts can be loaded as samples.
- **Line 12**: colours for the cards, red for high risk and orange for medium.
- **Lines 14–16**: page title and subtitle.
- **Lines 19–21**: `get_analyzer()` creates the analyzer. `@st.cache_resource` means it is created **only once**. Because Streamlit reruns the script on every click, without the cache it would reload the corpus and rebuild the BM25 index each time.
- **Lines 24–31** build the sidebar:
  - `mode`: RAG (with the Civil Code) or Baseline (LLM only);
  - `lang`: English, Russian or Kazakh (beta);
  - `sample`: a dropdown with the 15 contracts, or "-" for none.
- **Line 33**: if a sample is chosen, its text is read from the file. Otherwise the text is empty.
- **Lines 34–36**: if you upload a `.txt` file, its text replaces the sample. `errors="replace"` keeps the app from crashing on a badly encoded file.
- **Line 37**: the big text box. You can still edit the text by hand, and whatever is in the box is what gets checked.

## The click: line 39
```python
if st.button("Check contract", type="primary", disabled=not text.strip()):
```
- `disabled=not text.strip()`: the button is grey and cannot be clicked while the text box is empty or only spaces.
- In the run started by the click, `st.button` returns `True`, so everything below executes.

## Step 1: analyse the contract (lines 40–45)
- **Line 41** shows a spinner, "Reading the contract and the Civil Code...", because a free model can take a while.
- **Line 42** is the core call: `analyze(text, mode, lang)`. Inside the analyzer (Aida's part):
  1. the contract is split into clauses;
  2. in RAG mode, the top Civil Code articles are retrieved for each clause;
  3. **one** LLM request is sent with the clauses and the articles;
  4. the JSON answer is parsed and every citation is checked against our corpus.
  It returns a `report`.
- **Lines 43–45**: if the model is unavailable (no key, no internet, rate limit), the page shows a red error and `st.stop()` ends this run, so nothing half-finished is drawn.

## Step 2: the summary numbers (lines 47–51)
- **Line 47** counts the high-risk findings.
- **Lines 48–51** show three counters: clauses checked, high risk, and medium risk (all findings minus the high ones).

## Step 3: one card per risky clause (lines 53–73)
- **Lines 53–54**: if nothing is risky, a green "No risky clauses found."
- **For each finding:**
  - **lines 56–61**: a coloured header such as **HIGH** · Clause 9 · termination. `unsafe_allow_html=True` lets us use a small piece of HTML for the coloured left border;
  - **line 62**: the clause text as a quote;
  - **line 63**: the model's plain-language explanation;
  - **lines 64–71**: the citations. This is where the citation check becomes visible to the user:
    - if the article **is in our corpus** (`c.in_corpus`), an expandable block shows the **full official text** of the article and the adilet.zan.kz link, so the student can read the law herself;
    - if it is **not** in our corpus, a yellow warning says "the model may be wrong, check it yourself". This is how invented articles from the baseline become visible;
  - **lines 72–73**: a blue "Ask the landlord: …" box with the suggested change.

## Step 4: transparency and disclaimer (lines 74–82)
- **Lines 74–75**: any warnings from the analyzer, for example "could not parse the model answer as JSON".
- **Lines 76–79**: in RAG mode only, a collapsible list of the articles retrieved for each clause. This shows *why* the model saw those articles, and it is how Aida found the bug where Art. 546 was missing.
- **Lines 81–82**: a line, then the disclaimer "This is information, not legal advice…" in the chosen language.

---

## Short version for the defense
> "When you press *Check contract*, Streamlit reruns the script. The button returns True, and we call `analyze()` once: split, retrieve, one LLM call, check citations. Then we draw three counters and one coloured card per risky clause. Real articles open with their official text; articles outside our corpus get a warning. At the end we show what was retrieved and the disclaimer."

## Questions you may get
- **Why `@st.cache_resource`?** Streamlit reruns the whole script on every click. Without the cache the corpus and the BM25 index would be rebuilt every time.
- **What happens if the free model is down?** `LLMError` is caught, a red message is shown and the run stops cleanly. The demo still works for contracts that are already in the LLM cache (`.cache/llm/`).
- **Why show the article text?** We do not ask the user to trust the model. She can read the law herself.
