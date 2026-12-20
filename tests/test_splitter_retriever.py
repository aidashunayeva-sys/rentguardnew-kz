"""Aida's part: splitting contracts into clauses, the Civil Code corpus, BM25 retrieval."""
import pytest

from rentguard.corpus import article_index, load_corpus
from rentguard.retriever import Retriever, expand_query, tokenize
from rentguard.splitter import split_clauses


# ---------------- splitter ----------------
def test_splitter_numbers_and_headings(contract):
    clauses = split_clauses(contract)
    assert [c.id for c in clauses] == ["1.1", "1.2", "2"]  # the heading "1. ПРЕДМЕТ ДОГОВОРА" is skipped
    assert clauses[2].text.startswith("Депозит")


def test_splitter_without_numbers_uses_paragraphs():
    clauses = split_clauses("Первый абзац договора.\n\nВторой абзац договора.")
    assert [c.id for c in clauses] == ["1", "2"]


def test_splitter_duplicate_numbers_get_unique_ids():
    clauses = split_clauses("1. Первый пункт.\n1. Опять первый.")
    assert [c.id for c in clauses] == ["1", "1#2"]


def test_splitter_other_numbering_styles_and_line_breaks():
    text = "п. 1) Плата вносится\nдо 5 числа.\r\nпункт 2. Депозит возвращается.\n3.1.2 Ключи передаются."
    clauses = split_clauses(text)
    assert [c.id for c in clauses] == ["1", "2", "3.1.2"]
    assert clauses[0].text == "Плата вносится до 5 числа."  # a clause can span several lines


def test_splitter_number_inside_sentence_is_not_a_clause():
    clauses = split_clauses("1. Плата 150 000 тенге, срок 11 месяцев.")
    assert len(clauses) == 1


def test_splitter_empty_text():
    assert split_clauses("   \n  ") == []


# ---------------- corpus ----------------
def test_corpus_is_loaded_and_unique():
    arts = load_corpus()
    numbers = [a.article for a in arts]
    assert len(numbers) == len(set(numbers)) >= 30
    assert all(a.source.startswith("https://adilet.zan.kz/") for a in arts)
    assert all(a.text.strip() and a.title.strip() for a in arts)


def test_corpus_has_lease_chapter_and_key_general_articles():
    idx = article_index(load_corpus())
    for n in ["540", "545", "546", "552", "556", "561", "293", "297", "338-6", "389", "401", "404"]:
        assert n in idx, n


# ---------------- retrieval ----------------
def test_tokenize_stems_and_drops_stop_words():
    assert tokenize("Договора и платы") == tokenize("платой")  # "договора", "и" dropped; stems equal


def test_expand_query_adds_legal_terms():
    assert "обеспечительная плата" in expand_query("Депозит не возвращается")
    assert expand_query("Квартира в Алматы") == "Квартира в Алматы "  # nothing to add


@pytest.mark.parametrize("query, expected", [
    ("Депозит не возвращается после окончания договора", "338-6"),
    ("Наймодатель может повысить арендную плату в любое время", "546"),
    ("Капитальный ремонт производит наниматель за свой счет", "552"),
    ("Штраф 50% месячной платы за каждый день просрочки", "297"),
    ("Наймодатель может выселить нанимателя, предупредив за 1 день", "545"),
    ("Наниматель отказывается от права предъявлять претензии в суде", "8"),
])
def test_retriever_finds_relevant_article(query, expected):
    top = [a.article for a, _ in Retriever(load_corpus()).search(query, k=3)]
    assert expected in top, top


def test_retriever_returns_nothing_for_unrelated_text():
    assert Retriever(load_corpus()).search("xyz qwerty", k=3) == []


def test_rent_increase_reaches_article_546():
    # regression: this clause used to retrieve only Art. 273/401/404 (see DECISIONS.md)
    q = "Наймодатель вправе в одностороннем порядке повышать плату в любое время, уведомив за 3 дня."
    assert "546" in [a.article for a, _ in Retriever(load_corpus()).search(q, k=3)]


# ---------------- regressions found on 21 Dec ----------------
def test_expansion_key_must_start_a_word():
    # "ключ" (keys) used to match inside "заключен" and "исключает"
    assert expand_query("Договор заключен на 11 месяцев") == "Договор заключен на 11 месяцев "
    assert expand_query("Сторона исключает ответственность") == "Сторона исключает ответственность "
    assert "владение" in expand_query("У наймодателя есть ключ от квартиры")


def test_splitter_number_at_line_start_inside_a_clause():
    text = "2.1. Плата за наем составляет\n180 000 тенге в месяц.\n2.2. Наниматель обязан:\n1) платить;\n2) не курить."
    clauses = split_clauses(text)
    assert [c.id for c in clauses] == ["2.1", "2.2"]
    assert clauses[0].text == "Плата за наем составляет 180 000 тенге в месяц."
    assert "1) платить; 2) не курить." in clauses[1].text  # sub-items stay inside their clause
