# COWORK.md - Beats Agentic PM Harness Claude Desktop / Cowork Adapter

This file is the entrypoint for Claude desktop and Cowork sessions opened on this
folder. It is a desktop surface over the same canonical contract as `CLAUDE.md`,
not a separate runtime: model defaults are inherited from the app.

The canonical agent contract, workflows, skills, and rules live in `.agent/`.
Load `.agent/rules/TOKEN_EFFICIENCY.md` and `.agent/rules/ACTION_FIRST_OUTPUT.md` for every user-facing response.
Resolve one workflow with `python3 system/scripts/harness_registry.py resolve <target>` and load only its bounded context.
Capture workflows (transcripts, intake) write meeting notes once into `3. Meetings/`
with frontmatter and [[wikilinks]]; every other runtime reads them from the vault
instead of re-pulling the source. See `.agent/rules/WRITE_ONCE_READ_MANY.md`.
