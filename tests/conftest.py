"""Shared test helpers. No test needs an API key or the network."""
import pytest

CONTRACT = """ДОГОВОР НАЙМА

1. ПРЕДМЕТ ДОГОВОРА
1.1. Наймодатель передает квартиру в г. Алматы.
1.2. Плата составляет 150 000 тенге в месяц.
2. Депозит не возвращается ни при каких обстоятельствах.
"""


class FakeLLM:
    """Stands in for the real model: returns a fixed answer and records the prompts."""
    name = "fake"

    def __init__(self, answer: str):
        self.answer = answer
        self.calls = []

    def complete(self, system, user):
        self.calls.append(user)
        self.systems = getattr(self, "systems", []) + [system]
        return self.answer


@pytest.fixture
def contract():
    return CONTRACT
