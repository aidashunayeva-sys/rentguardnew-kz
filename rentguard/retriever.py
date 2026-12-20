"""BM25 retrieval over Civil Code articles, with Russian stemming.

We use BM25 (lexical search) instead of embeddings: the corpus is small (37
articles), it runs offline, it costs no API requests, and it is easy to explain.
Each article is indexed as its title plus its text.
"""
from __future__ import annotations

import re

import snowballstemmer
from rank_bm25 import BM25Okapi

from .corpus import Article

_stemmer = snowballstemmer.stemmer("russian")
_TOKEN = re.compile(r"[а-яёa-z0-9]+", re.IGNORECASE)

# Very common words that carry no meaning for retrieval.
_STOP = set(
    "и в во не на по с со к ко о об от до за из у же ли бы что как а но или если то это его ее их "
    "при для без над под также настоящего кодекса статьи статья пункт пункта иное иные иных "
    "договор договора договору договором стороны сторон сторона".split()
)


def tokenize(text: str) -> list[str]:
    words = [w.lower() for w in _TOKEN.findall(text)]
    return [_stemmer.stemWord(w) for w in words if w not in _STOP and len(w) > 1]


# Contracts use everyday words, the Civil Code uses legal terms. When a query contains
# an everyday word (left, matched by stem prefix), we add the legal terms (right).
# See DECISIONS.md No. 2. We wrote both this list and our test contracts, so any gain may be
# optimistic on real contracts. Its effect on retrieval (hit@3) is not measured yet.
# Keys are matched at the start of a word only (DECISIONS.md No. 12).
QUERY_EXPANSION = {
    "депозит": "обеспечительная плата задаток возврат",
    "гарантийн": "обеспечительная плата гарантийный взнос",
    "залог": "обеспечительная плата",
    "невозврат": "обеспечительная плата подлежит возврату",
    "аренд": "имущественный наем плата за пользование",
    "предоплат": "досрочного внесения платы",
    "вперед": "досрочного внесения платы два срока",
    "выселит": "расторжение отказаться от договора предупредив",
    "освободит": "расторжение отказаться от договора",
    "ключ": "владение пользование защита прав нанимателя",
    "входить": "владение пользование защита прав нанимателя",
    "посещат": "владение пользование защита прав нанимателя",
    "штраф": "неустойка уменьшение неустойки чрезмерно",
    "суд": "защита прав добросовестно исключена договором",
    "претензи": "недостатки ответственность",
    "одностороннем": "одностороннее изменение условий",
    # "повышать плату" must reach Art. 546 p.3 (rent changes at most once a year).
    # Added after the sample contract showed clause 2.2 retrieving only Art. 273/401/404.
    "повыш": "размеры платы за пользование имуществом изменяться не чаще одного раза в год",
    "увелич": "размеры платы за пользование имуществом изменяться не чаще одного раза в год",
    "своему усмотрению": "одностороннее изменение условий",
    "досрочн": "расторжение договора по требованию нанимателя",
    "износ": "нормального износа возврат имущества",
}


def expand_query(text: str) -> str:
    low = text.lower()
    # A key must start a word: "ключ" must not match inside "заключен" or "исключает".
    extra = [terms for key, terms in QUERY_EXPANSION.items()
             if re.search(r"(?<![а-яёa-z])" + re.escape(key), low)]
    return text + " " + " ".join(extra)


class Retriever:
    def __init__(self, articles: list[Article], expand: bool = True):
        self.articles = articles
        self.expand = expand
        self._bm25 = BM25Okapi([tokenize(a.title + " " + a.title + " " + a.text) for a in articles])

    def search(self, query: str, k: int = 3) -> list[tuple[Article, float]]:
        if self.expand:
            query = expand_query(query)
        scores = self._bm25.get_scores(tokenize(query))
        ranked = sorted(zip(self.articles, scores), key=lambda x: x[1], reverse=True)
        return [(a, float(s)) for a, s in ranked[:k] if s > 0]
