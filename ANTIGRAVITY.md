# ANTIGRAVITY.md - Beats Agentic PM Harness Adapter

This file is the primary entrypoint for Google Antigravity.

The canonical agent contract, workflows, skills, and rules live in `.agent/`.
Load `.agent/rules/TOKEN_EFFICIENCY.md`, `.agent/rules/GEMINI.md`, and `.agent/rules/ACTION_FIRST_OUTPUT.md` first,
then resolve workflows from `.agent/workflows/`.
Load `.agent/rules/OBSIDIAN_AND_NAMING_STANDARDS.md` only for `/obsidian` runs or naming-convention tasks; it is not a startup load.
Generated local adapter directories are intentionally ignored by Git.

If the user provides only the GitHub repo URL, clone/open the repo and run:

```bash
python3 system/scripts/bootstrap.py --agent --non-interactive --repo-url <url>
```

Then route the first real PM input through the PM decision router or the matching workflow.
