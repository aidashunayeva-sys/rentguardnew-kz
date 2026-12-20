"""Command line:  python -m rentguard examples/sample_lease.txt [--mode rag|baseline] [--lang en|ru|kk] [--json]

A minimal text report so the pipeline works end to end. The Streamlit page (app.py) is a separate task.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .analyzer import LANGUAGES, Analyzer
from .llm import ChatAPI, LLMError


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="rentguard", description="Find risky clauses in a lease contract.")
    p.add_argument("file", help="contract as a .txt file, or - to read from stdin")
    p.add_argument("--mode", choices=["rag", "baseline"], default="rag")
    p.add_argument("--lang", choices=list(LANGUAGES), default="en")
    p.add_argument("--json", action="store_true", help="print the full report as JSON")
    args = p.parse_args(argv)

    text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
    try:
        llm = ChatAPI()
        # Free models can take 1-3 minutes ("thinking" models longer); say so, otherwise it looks frozen.
        print(f"Asking {llm.name} ({args.mode} mode). This can take 1-3 minutes, please wait...",
              file=sys.stderr, flush=True)
        report = Analyzer(llm).analyze(text, mode=args.mode, lang=args.lang)
    except LLMError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("Stopped by the user (Ctrl+C).", file=sys.stderr)
        return 130

    if args.json:
        print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
        return 0

    print(f"Model: {report.model} | mode: {report.mode} | clauses: {len(report.clauses)} | "
          f"risky: {len(report.findings)}\n")
    for f in sorted(report.findings, key=lambda f: f.risk != "high"):
        cites = ", ".join(
            f"Art. {c.article}" + ("" if c.in_corpus else " (NOT FOUND in the Civil Code corpus)")
            for c in f.citations) or "no citation"
        print(f"[{f.risk.upper()}] clause {f.clause_id} ({f.category})")
        print(f"  Text:    {f.clause_text}")
        print(f"  Why:     {f.explanation}")
        print(f"  Law:     {cites}")
        if f.suggestion:
            print(f"  Ask for: {f.suggestion}")
        print()
    for w in report.warnings:
        print(f"warning: {w}", file=sys.stderr)
    print(report.disclaimer)
    return 0


if __name__ == "__main__":
    sys.exit(main())
