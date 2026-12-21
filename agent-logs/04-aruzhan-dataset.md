# Agent log 04 — Aruzhan: understanding eval/build_dataset.py

Tool: Claude (chat connected to our GitHub repository), 21 Dec 2026.
Goal: understand how our evaluation dataset and its labels are built, before the defense.

**Aruzhan:** Explain eval/build_dataset.py: how are the 15 contracts and their labels created?

**Claude:**
`eval/build_dataset.py` does not collect real contracts. It **assembles** 15 contracts from a bank of ready-made clauses. Each clause already carries its correct answer, so the labels are created together with the text. Below are the parts in order, with line numbers from the file in the repository.

---

## Lines 1–15: the docstring
It says what the file does and warns honestly that the contracts are **synthetic**: written by us, in the style of Almaty lease templates, with placeholders instead of names, so there is no real personal data. It also asks the group to check the labels themselves, which you did.

## Lines 22–23: where results go
- `OUT_CONTRACTS` is `eval/data/contracts/`, one `.txt` file per contract.
- `OUT_LABELS` is `eval/data/labels.json`, the correct answers.

## Lines 26–27: two short names
`N = False` (normal) and `R = True` (risky). They only make the bank easier to read.

## Lines 28–199: `BANK`, the clause bank (the heart of the file)
The bank is a dictionary of **topics**: `payment`, `rent_change`, `deposit`, `access`, `repairs`, `defects`, `penalty`, `landlord_termination`, `tenant_termination`, `return`, `improvements`, `disputes` and others.

Each topic has one or more **variants**, and each variant is a tuple of five things:
```python
("deposit_nonrefundable", R, "deposit", ["338-6", "338-5", "389", "8"], [phrasing 1, phrasing 2])
```
1. **name**, e.g. `deposit_nonrefundable`;
2. **risky?** `R` or `N`;
3. **category**: the same categories the model uses;
4. **gold articles**: the Civil Code articles a correct explanation should cite. For normal clauses the list is empty `[]`;
5. **phrasings**: one or two different wordings of the same clause, so the contracts do not all look alike.

Example from the `deposit` topic:
- `deposit_normal` (N): the deposit is returned within 7 days minus documented damage → gold `[]`;
- `deposit_nonrefundable` (R): the deposit is never returned → gold 338-6, 338-5, 389, 8;
- `deposit_forfeit_early` (R): the deposit is lost if the tenant leaves early, even with notice.

Some phrasings contain placeholders like `{rent}`, `{deposit}`, `{addr}`. They are filled in later.

Line 134 is the variant you fixed: `evict_without_notice` no longer has Art. 558 in its gold list.

## Lines 200–205: order, addresses, titles
- `ORDER`: the order of topics in a contract (subject → term → payment → … → disputes → copies), like a real lease.
- `ADDRESSES`: invented Almaty addresses.
- `TITLES`: three typical contract titles.

## Lines 208–237: `build()`, assembling the contracts
- **Line 209**: `random.Random(seed=2026)`. A **fixed seed** means the "random" choices are the same every time, so anyone who runs the script gets exactly the same 15 contracts. That is what makes the dataset **reproducible**.
- **Loop over 15 contracts.** For each one:
  - **lines 214–217**: choose a rent (120 000–250 000 tenge), an address and an area, and put them into `fill`. The deposit equals one month's rent;
  - **line 218**: decide **how many risky clauses** the contract gets. **c01 gets 0**: it is the clean control contract. The others get 3 to 6 at random;
  - **lines 219–220**: pick **which topics** will be risky (`chosen_risky`), only from topics that have a risky variant;
  - **lines 221–222**: decide which topics appear at all. `subject`, `term`, `payment`, `deposit` and `copies` are always included, risky topics are always included, and every other topic is included with 60% probability. That is why contracts have different lengths (10 to 18 clauses);
  - **lines 223–227**: the header: title, "г. Алматы", and the parties as placeholders (`[ФИО Наймодателя]`);
  - **lines 228–234**: for each topic:
    - if the topic was chosen as risky, choose among its **risky** variants, otherwise among its **normal** ones (line 229);
    - choose a variant and one of its phrasings, then fill in rent, address and area (lines 230–231);
    - write the clause as `"N. text"`, with numbering so the splitter can find it;
    - write its label under the same number: `{"variant", "risky", "category", "gold_articles"}`;
  - **line 235**: save the contract as `cXX.txt`.
- **Line 237**: save all labels into `labels.json`.

Because the text and the label come from the **same tuple**, they can never disagree, and the clause numbers in `labels.json` always match what the splitter finds. A test checks this (`test_dataset_labels_match_splitter`).

## Lines 241–245: running it
```
python eval/build_dataset.py
```
prints `15 contracts, 218 clauses, 62 labelled risky`.

---

## Short version for the defense
> "We wrote a bank of normal and risky clauses for each topic of a lease. Each clause carries its label and the articles a correct answer should cite. A script with a fixed seed picks topics and variants and builds 15 contracts, 218 clauses, 62 risky. c01 has no risky clauses as a control. Because label and text come from the same entry, they always match."

## Weak points you should name yourself
- **The same author wrote the clauses, the labels and the retriever's word list**, so results can be optimistic. That is why you checked c01, c06 and c07 by hand and found the Art. 558 error.
- **Real contracts are messier**: long sentences, several rules in one clause, text copied from PDF.
- **Every risky clause is clearly risky.** There are few borderline cases, like your c06 clause 5.
