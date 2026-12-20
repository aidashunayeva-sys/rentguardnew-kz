"""Evaluation (Aruzhan's part). Skipped until eval/run_eval.py exists."""
import pytest

run_eval = pytest.importorskip("eval.run_eval")

from rentguard.splitter import split_clauses  # noqa: E402


def test_prf():
    assert run_eval.prf(8, 2, 2) == {"precision": 0.8, "recall": 0.8, "f1": 0.8, "tp": 8, "fp": 2, "fn": 2}
    assert run_eval.prf(0, 0, 0)["f1"] == 0.0


def test_dataset_labels_match_splitter():
    data = run_eval.load_dataset()
    assert len(data) == 15
    for cid, text, gold in data:
        assert [c.id for c in split_clauses(text)] == list(gold), cid
        for lab in gold.values():
            assert lab["risky"] == bool(lab["gold_articles"])
