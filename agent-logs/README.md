# Agent logs

Put 3 to 5 real session exports here (transcripts, not summaries). Do not edit them, except to remove
an API key if one appears (write "[key removed]").

Files (sessions 2-4 still to add):
1. `01-initial-build.md` - the Claude session that built the first version (corpus from adilet.zan.kz,
   code, tests, retrieval evaluation). Export it from the chat.
2. `02-aida-<topic>.md` - Aida's own session with an agent on her part (for example: ask the agent to explain
   `retriever.py` line by line, then add a test for a new clause type and run pytest).
3. `03-aruzhan-<topic>.md` - Aruzhan's own session (for example: run `python -m eval.run_eval full`, ask the
   agent to explain the metrics, then add a per-category table to the results).
4. Optional: a session with the free tool (OpenCode or Copilot) for a routine edit.
