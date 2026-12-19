"""Loading the Civil Code corpus (articles copied from adilet.zan.kz)."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

DEFAULT_CORPUS = Path(__file__).resolve().parent.parent / "corpus" / "civil_code.jsonl"


@dataclass(frozen=True)
class Article:
    article: str  # article number as a string, e.g. "546" or "338-6"
    part: str  # "Special Part" or "General Part"
    title: str
    text: str
    source: str

    @property
    def label(self) -> str:
        return f"Art. {self.article} Civil Code RK ({self.part})"


def load_corpus(path: Path | str = DEFAULT_CORPUS) -> list[Article]:
    articles = []
    with Path(path).open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                articles.append(Article(**json.loads(line)))
    return articles


def article_index(articles: list[Article]) -> dict[str, Article]:
    return {a.article: a for a in articles}
