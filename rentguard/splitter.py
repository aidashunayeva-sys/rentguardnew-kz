"""Split a lease contract into numbered clauses.

Most Kazakhstani lease templates number their clauses ("1.", "2.3.", "п. 4)").
We split on those numbers with a regular expression. If a contract has no
numbering at all, we fall back to one clause per non-empty paragraph.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# A clause starts at the beginning of a line with a number like 1. / 2.1 / 3.1.2 / 4)
# optionally preceded by "п." or "пункт". Section headings such as "1. ПРЕДМЕТ ДОГОВОРА"
# (all capitals, short) are skipped.
_CLAUSE_START = re.compile(
    r"^[ \t]*(?:"
    r"(?:п\.|пункт|clause)\s*(\d+(?:\.\d+)*)[.)]?"  # п. 3 / пункт 2. / п. 1)
    r"|(\d+(?:\.\d+)+)\.?"                          # 2.1 / 2.1. / 3.1.2
    r"|(\d+)\."                                       # 4.  (a bare "180 000" or "1)" is NOT a clause)
    r")[ \t]+(?=\S)",
    re.IGNORECASE | re.MULTILINE,
)


@dataclass(frozen=True)
class Clause:
    id: str  # the number as written in the contract, e.g. "3" or "2.1"
    text: str


def _is_heading(text: str) -> bool:
    letters = [c for c in text if c.isalpha()]
    return bool(letters) and len(text) < 60 and all(c.isupper() for c in letters)


def split_clauses(contract: str) -> list[Clause]:
    contract = contract.replace("\r\n", "\n").strip()
    matches = list(_CLAUSE_START.finditer(contract))
    clauses: list[Clause] = []
    if matches:
        for i, m in enumerate(matches):
            end = matches[i + 1].start() if i + 1 < len(matches) else len(contract)
            body = " ".join(contract[m.end():end].split())
            if not body or _is_heading(body):
                continue
            clauses.append(Clause(id=next(g for g in m.groups() if g), text=body))
    if not clauses:  # no numbering: one clause per paragraph
        paras = [" ".join(p.split()) for p in re.split(r"\n\s*\n", contract) if p.strip()]
        clauses = [Clause(id=str(i + 1), text=p) for i, p in enumerate(paras)]
    # make ids unique if the contract repeats a number
    seen: dict[str, int] = {}
    unique = []
    for c in clauses:
        n = seen.get(c.id, 0)
        seen[c.id] = n + 1
        unique.append(c if n == 0 else Clause(id=f"{c.id}#{n + 1}", text=c.text))
    return unique
