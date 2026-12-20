"""The RAG pipeline: contract text -> clauses -> retrieved Civil Code articles -> one LLM call -> checked findings.

Two modes, so we can compare them in the evaluation:
  rag       - the prompt contains the Civil Code articles found by the retriever (LEGAL CONTEXT)
  baseline  - the same prompt and the same model, but without any legal context

Design choices (see DECISIONS.md):
  * ONE LLM call per contract, not one per clause: the free tier allows 50 requests per day.
  * The model must answer in JSON. We never trust its citations: every cited article is checked
    against our corpus (does it exist?) and against the context we gave it (was it retrieved?).
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field

from .corpus import Article, article_index, load_corpus
from .llm import LLM
from .retriever import Retriever
from .splitter import Clause, split_clauses

RISK_LEVELS = ("high", "medium", "none")
CATEGORIES = (
    "deposit", "rent_increase", "penalty", "early_termination", "landlord_entry",
    "repairs", "liability", "eviction", "payment", "other",
)
LANGUAGES = {"en": "English", "ru": "Russian", "kk": "Kazakh"}
DISCLAIMER = {
    "en": "This is information, not legal advice. For a real dispute, consult a lawyer.",
    "ru": "Это справочная информация, а не юридическая консультация. В споре обратитесь к юристу.",
    "kk": "Бұл заңгерлік кеңес емес, анықтамалық ақпарат. Дау туындаса, заңгерге жүгініңіз.",
}

# How many articles we retrieve per clause, and the cap on the whole LEGAL CONTEXT
# (a long contract would otherwise put the whole corpus into the prompt).
TOP_K = 3
MAX_CONTEXT_ARTICLES = 12

SYSTEM_PROMPT = """You check residential lease contracts from Kazakhstan for clauses that are unfair or risky \
for the tenant (a student or young professional). Typical risks: a deposit that is never returned, \
rent that the landlord can raise at any time, large penalties, the landlord entering without notice, \
eviction without the notice period, the tenant paying for major repairs, the tenant giving up rights.

Rules:
1. Look at every clause. Report only clauses with risk "high" or "medium". Ordinary clauses are not reported.
2. "high": the clause contradicts the Civil Code or takes away a right of the tenant.
   "medium": legal, but clearly one-sided or unclear in a way that can cost the tenant money.
3. Cite articles of the Civil Code of the Republic of Kazakhstan by number only (for example "546" or "338-6").
   {citation_rule}
4. The explanation is 1-3 short sentences in plain {language}, without legal jargon.
5. Answer with JSON only, no other text, in exactly this form:
{{"risky_clauses": [{{"id": "<clause id as given>", "risk": "high|medium", "category": "<one of: {categories}>", \
"explanation": "...", "citations": ["546"], "suggestion": "how the tenant could ask to change the clause"}}]}}
If no clause is risky, answer {{"risky_clauses": []}}."""

CITE_RAG = "Cite ONLY articles from the LEGAL CONTEXT below. If none of them fits, give an empty citations list."
CITE_BASELINE = "Cite the articles you believe are relevant."


# ---------------------------------------------------------------- data classes
@dataclass
class Citation:
    article: str
    in_corpus: bool  # the article exists in our copy of the Civil Code
    in_context: bool  # the article was in the LEGAL CONTEXT we gave the model (always False in baseline)


@dataclass
class Finding:
    clause_id: str
    clause_text: str
    risk: str
    category: str
    explanation: str
    suggestion: str
    citations: list[Citation]


@dataclass
class Report:
    mode: str
    model: str
    lang: str
    clauses: list[Clause]
    findings: list[Finding]
    retrieved: dict[str, list[str]] = field(default_factory=dict)  # clause id -> article numbers
    warnings: list[str] = field(default_factory=list)
    disclaimer: str = DISCLAIMER["en"]

    def risk_of(self, clause_id: str) -> str:
        for f in self.findings:
            if f.clause_id == clause_id:
                return f.risk
        return "none"

    def to_dict(self) -> dict:
        return asdict(self)


# ---------------------------------------------------------------- helpers
_ARTICLE_NO = re.compile(r"\d+(?:-\d+)?")
_AFTER_ART = re.compile(r"(?:ст\.?|стать[яиьею]|art\.?|article)\s*(\d+(?:-\d+)?)", re.IGNORECASE)


def normalize_article(raw) -> str | None:
    """'ст. 546 ГК РК' -> '546', 'п. 3 ст. 546' -> '546', 'Article 338-6' -> '338-6', 'no number' -> None.
    The number after "ст."/"Article" wins; otherwise the first number (the model was asked for numbers only)."""
    m = _AFTER_ART.search(str(raw)) or _ARTICLE_NO.search(str(raw))
    return (m.group(1) if m.re is _AFTER_ART else m.group(0)) if m else None


def extract_json(answer: str) -> dict | None:
    """Models often wrap JSON in ```json fences or add a sentence before it.
    We take the text between the first '{' and the last '}' and parse that."""
    start, end = answer.find("{"), answer.rfind("}")
    if start == -1 or end <= start:
        return None
    try:
        data = json.loads(answer[start:end + 1])
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


# ---------------------------------------------------------------- analyzer
class Analyzer:
    def __init__(self, llm: LLM, articles: list[Article] | None = None, top_k: int = TOP_K):
        self.llm = llm
        self.articles = articles if articles is not None else load_corpus()
        self.index = article_index(self.articles)
        self.retriever = Retriever(self.articles)
        self.top_k = top_k

    # ---- step 1: retrieval
    def retrieve(self, clauses: list[Clause]) -> tuple[dict[str, list[str]], list[Article]]:
        """Top-k articles for every clause. The context is the union of them, cut to MAX_CONTEXT_ARTICLES:
        first the best article of every clause (so no clause is left without its main article),
        then the rest by score."""
        per_clause: dict[str, list[str]] = {}
        best: dict[str, float] = {}
        for c in clauses:
            hits = self.retriever.search(c.text, k=self.top_k)
            per_clause[c.id] = [a.article for a, _ in hits]
            for a, score in hits:
                best[a.article] = max(score, best.get(a.article, 0.0))
        firsts = list(dict.fromkeys(ids[0] for ids in per_clause.values() if ids))
        rest = [n for n in sorted(best, key=best.get, reverse=True) if n not in firsts]
        # The best article of EVERY clause is always kept, even if that is more than MAX_CONTEXT_ARTICLES
        # (the corpus has only 37 articles, so the prompt stays small). Only the "rest" is cut.
        chosen = firsts + rest[:max(0, MAX_CONTEXT_ARTICLES - len(firsts))]
        return per_clause, [self.index[n] for n in chosen]

    # ---- step 2: prompt
    def build_prompt(self, clauses: list[Clause], context: list[Article] | None, lang: str) -> tuple[str, str]:
        system = SYSTEM_PROMPT.format(
            citation_rule=CITE_RAG if context is not None else CITE_BASELINE,
            language=LANGUAGES[lang],
            categories=", ".join(CATEGORIES),
        )
        parts = []
        if context is not None:
            parts.append("LEGAL CONTEXT (Civil Code of the Republic of Kazakhstan):")
            parts += [f"[Art. {a.article}] {a.title}\n{a.text}" for a in context]
            parts.append("")
        parts.append("CONTRACT CLAUSES:")
        parts += [f"[{c.id}] {c.text}" for c in clauses]
        return system, "\n\n".join(parts)

    # ---- step 3: parse and check the answer
    def parse(self, answer: str, clauses: list[Clause], context_ids: set[str]) -> tuple[list[Finding], list[str]]:
        warnings: list[str] = []
        data = extract_json(answer)
        if data is None or not isinstance(data.get("risky_clauses"), list):
            return [], [f"could not parse the model answer as JSON: {answer[:200]!r}"]

        by_id = {c.id: c for c in clauses}
        findings: list[Finding] = []
        for item in data["risky_clauses"]:
            if not isinstance(item, dict):
                warnings.append(f"skipped a non-object item: {item!r}")
                continue
            cid = str(item.get("id", "")).strip().strip("[]")
            if cid not in by_id:
                warnings.append(f"unknown clause id {cid!r} in the model answer")
                continue
            risk = str(item.get("risk", "")).lower().strip()
            if risk not in RISK_LEVELS:
                warnings.append(f"clause {cid}: unknown risk {risk!r}, treated as medium")
                risk = "medium"
            if risk == "none":  # the model reported a clause that it itself thinks is fine
                continue
            category = str(item.get("category", "other")).strip()
            if category not in CATEGORIES:
                category = "other"
            citations = []
            for raw in item.get("citations") or []:
                num = normalize_article(raw)
                if num is None or num in {c.article for c in citations}:
                    continue
                citations.append(Citation(num, in_corpus=num in self.index, in_context=num in context_ids))
            findings.append(Finding(
                clause_id=cid,
                clause_text=by_id[cid].text,
                risk=risk,
                category=category,
                explanation=str(item.get("explanation", "")).strip(),
                suggestion=str(item.get("suggestion", "")).strip(),
                citations=citations,
            ))
        return findings, warnings

    # ---- the whole pipeline
    def analyze(self, contract: str, mode: str = "rag", lang: str = "en") -> Report:
        if mode not in ("rag", "baseline"):
            raise ValueError("mode must be 'rag' or 'baseline'")
        if lang not in LANGUAGES:
            raise ValueError(f"lang must be one of {list(LANGUAGES)}")
        clauses = split_clauses(contract)
        report = Report(mode=mode, model=self.llm.name, lang=lang, clauses=clauses, findings=[],
                        disclaimer=DISCLAIMER[lang])
        if not clauses:
            report.warnings.append("the contract text is empty")
            return report

        context = None
        if mode == "rag":
            report.retrieved, context = self.retrieve(clauses)
        system, user = self.build_prompt(clauses, context, lang)
        answer = self.llm.complete(system, user)
        context_ids = {a.article for a in context} if context else set()
        report.findings, report.warnings = self.parse(answer, clauses, context_ids)
        return report
