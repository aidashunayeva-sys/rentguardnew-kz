"""Web interface:  streamlit run app.py"""
from __future__ import annotations

from pathlib import Path

import streamlit as st

from rentguard.analyzer import Analyzer
from rentguard.llm import ChatAPI, LLMError

SAMPLES = Path(__file__).parent / "eval" / "data" / "contracts"
COLORS = {"high": "#c0392b", "medium": "#d68910"}

st.set_page_config(page_title="RentGuard KZ", page_icon="🏠", layout="wide")
st.title("RentGuard KZ")
st.caption("Paste your lease contract. We flag risky clauses and explain them with the Civil Code of Kazakhstan.")


@st.cache_resource
def get_analyzer() -> Analyzer:
    return Analyzer(ChatAPI())


with st.sidebar:
    st.header("Settings")
    mode = st.radio("Mode", ["rag", "baseline"], format_func=lambda m: {
        "rag": "RAG (with Civil Code)", "baseline": "Baseline (LLM only)"}[m])
    lang = st.selectbox("Explanation language", ["en", "ru", "kk"],
                        format_func=lambda x: {"en": "English", "ru": "Русский", "kk": "Қазақша (beta)"}[x])
    samples = sorted(SAMPLES.glob("*.txt"))
    sample = st.selectbox("Load a sample contract", ["-"] + [s.name for s in samples])

default = (SAMPLES / sample).read_text(encoding="utf-8") if sample != "-" else ""
uploaded = st.file_uploader("...or upload a .txt file", type=["txt"])
if uploaded is not None:
    default = uploaded.read().decode("utf-8", errors="replace")
text = st.text_area("Contract text", value=default, height=320)

if st.button("Check contract", type="primary", disabled=not text.strip()):
    try:
        with st.spinner("Reading the contract and the Civil Code..."):
            report = get_analyzer().analyze(text, mode=mode, lang=lang)
    except LLMError as e:
        st.error(f"The language model is not available: {e}")
        st.stop()

    high = sum(f.risk == "high" for f in report.findings)
    c1, c2, c3 = st.columns(3)
    c1.metric("Clauses checked", len(report.clauses))
    c2.metric("High risk", high)
    c3.metric("Medium risk", len(report.findings) - high)

    if not report.findings:
        st.success("No risky clauses found.")
    for f in report.findings:
        color = COLORS.get(f.risk, "#555")
        st.markdown(
            f"<div style='border-left:6px solid {color};padding:0.4rem 0.9rem;margin:0.6rem 0'>"
            f"<b style='color:{color}'>{f.risk.upper()}</b> &nbsp; Clause {f.clause_id} · {f.category}</div>",
            unsafe_allow_html=True,
        )
        st.markdown(f"> {f.clause_text}")
        st.write(f.explanation)
        for c in f.citations:
            if c.in_corpus:
                art = get_analyzer().index[c.article]
                with st.expander(f"Art. {c.article} — {art.title}"):
                    st.write(art.text)
                    st.caption(f"Source: {art.source}")
            else:
                st.warning(f"Art. {c.article}: not in our corpus — the model may be wrong, check it yourself.")
        if f.suggestion:
            st.info(f"Ask the landlord: {f.suggestion}")
    for w in report.warnings:
        st.warning(w)
    if report.mode == "rag":
        with st.expander("Retrieved articles per clause (for transparency)"):
            for cid, arts in report.retrieved.items():
                st.write(f"Clause {cid}: " + ", ".join(f"Art. {a}" for a in arts))

    st.divider()
    st.caption(report.disclaimer)
