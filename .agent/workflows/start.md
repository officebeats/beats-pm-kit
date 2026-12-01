---
description: First-time guided setup and agent-native bootstrap. Run on first session or manually with /start.
---

> **Compatibility Directive**: Works across Antigravity, Codex, Gemini CLI, Claude Code, and KiloCode.

# /start — Bootstrap And Welcome

**Trigger**: `/start`, first session setup, or a user providing only the Beats PM Kit GitHub URL.

---

## Step 0: Agent-Native Bootstrap (Super-Fast)

If the user provides only the GitHub repo URL, clone/open the repo first, then run:

```bash
python3 system/scripts/bootstrap.py --agent --non-interactive --fast --repo-url <url>
```

If the repo is already open, run:

```bash
python3 system/scripts/bootstrap.py --agent --non-interactive --fast
```

Bootstrap verifies the repo, runs upgrade-compatibility, creates ignored local workspace folders, writes `.beats/initialized`, seeds local templates, syncs runtime adapters, installs git hooks when possible, and suggests direct-vault Obsidian setup.

Do not write to Slack, Teams, Outlook, Jira, Confluence, Trello, or Obsidian during bootstrap.

---

## Step 1: Runtime & Profile Check

Run:

```bash
python3 system/scripts/detect_runtime.py --human
python3 system/scripts/ftue.py status --json
```

---

## Step 2: Terminal Matrix Banner & Welcome

Load `.agent/workflows/references/start-ftue-details.md` and display its welcome banner and welcome message.

---

## Step 3: Adaptive Conversational FTUE Setup (One Question at a Time)

If the profile is already configured (`is_configured: true`), show the current settings and ask if the user would like to update anything or jump straight into `/paste` or `/day`.

If the profile is pending setup (`is_configured: false`), conduct a streamlined, conversational FTUE asking **exactly one question at a time**, adapting each follow-up question based on the user's prior response.

---

Load `.agent/workflows/references/start-ftue-details.md` for Question 1 (the operational-model fork) and the adaptive follow-up sequence for the chosen branch, then apply the responses with the `ftue.py configure` command given there.

---

## Step 4: Obsidian Vault Integration (Optional)

Run:

```bash
python3 system/scripts/obsidian_bridge.py guide --json
```

Inform the user that Obsidian is optional:
- `kit_folder` is the folder to choose in Obsidian's **Open folder as vault** picker.
- `task_folder` is the canonical `5. Trackers/tasks/` note folder.
- `task_master` is its generated navigation view.

Offer `/obsidian setup` to configure the existing kit folder directly as the vault.

---

## Step 5: System Ready & First Commands

Load `.agent/workflows/references/start-ftue-details.md` and display its completion banner.

Show first useful commands:

```text
Ready to roll. Start here:

  /paste       Process messy PM input into routed tasks, questions, or docs
  /day         See current priorities and triage questions
  /track       Manage local task state
  /obsidian    Set up or open the optional visual task workspace
  /transcript  Prepare and validate meeting transcripts
  /create      Draft PRDs, specs, and one-pagers
  /plan        Build roadmaps, OKRs, and strategic plans
  /help        Full command reference
```

Route any remaining user input through `system/scripts/pm_decision_router.py`.
