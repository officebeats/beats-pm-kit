# CHATGPT.md - Beats Agentic PM Harness ChatGPT Desktop Adapter

This file is the entrypoint for the ChatGPT desktop app working in this folder.
It is a desktop surface over the same canonical contract, not a separate runtime:
model defaults are inherited from the app.

The canonical agent contract, workflows, skills, and rules live in `.agent/`.
Load `.agent/rules/TOKEN_EFFICIENCY.md` and `.agent/rules/ACTION_FIRST_OUTPUT.md` first.
Desktop budgets are the tightest: route through `.agent/command-registry.lite.json`,
resolve one workflow with `python3 system/scripts/harness_registry.py resolve <target>`,
and load at most five directly relevant sources. Never load the full registry or a
whole transcript when an index query (`system/scripts/vault_query.py`) answers it.

Write durable outputs back into the numbered vault folders so CLI runtimes inherit
them unchanged. The agent with source access writes once; every other surface reads.
