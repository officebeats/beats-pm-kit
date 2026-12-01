---
description: Capture clipboard content (text, screenshots/images, files) and route task signals to TASK_MASTER by default.
---

> **Runtime Compatibility**: Use the active runtime and its positively detected capabilities; inherit its model unless an evaluated local promotion exists.



# /paste - Clipboard Capture & Triage

**Trigger**: User types `/paste` to capture whatever is on their clipboard, or `/paste --teams` (or `/ingest-teams`) to trigger Microsoft Teams ingest.

> **Value Prop**: One command to capture **both** the active clipboard (Slack, images, files) **and** any items manually dropped into the `0. Incoming/` folder (The Drop Zone).

---

## PM Decision Router Preflight

Load `.agent/skills/pm-decision-router/SKILL.md` before extraction. When text is available from chat, clipboard, OCR, or file preview, classify it with:

```bash
python3 system/scripts/pm_decision_router.py --text "<captured text>"
```

Use the router result to decide whether the capture should become an existing-task update, new task, discovery brief, scope challenge, prioritization pass, document request, decision log, archive-only note, or explicit user question. If the router returns `scope_challenge` or `ask_user`, do not silently create an active task; return the candidate update and blocking question.

---

## Default Intent Contract

Screenshots/images and transcript-like clipboard text are task-master management inputs unless the user explicitly says otherwise.

- Do not ask "what should I do with this?" for a screenshot or transcript that contains visible work signal.
- Extract tasks, status changes, blockers, owners, due dates, source references, and referenced tickets/links first.
- For screenshots/images and user-provided excerpts, transcribe the full visible text verbatim (privacy-redacted; mark `[REDACTED]`/`[ILLEGIBLE]`) into the evidence transcript's `Extracted Text` section per `chat-transcript-archive`, so the evidence is reusable later without the image.
- Route accepted work through `task-manager` Priority Gate into `5. Trackers/TASK_MASTER.md` and `5. Trackers/tasks/`.
- Render user-facing task/workstream labels from readable titles and source provenance. Keep Task Master IDs, Jira IDs, Trello IDs, and source IDs only in local links, metadata, or an `Agent refs` line.
- If the evidence is ambiguous, return concrete candidate tracker updates for user confirmation instead of switching to profile lookup, reply drafting, or generic summarization.

---

## Fast Path: Evidence Already In Chat

When the screenshot/image/text is already attached to the current chat turn, skip clipboard ingest and drop-zone scanning. Treat the attachment as the captured input and proceed directly to extraction and local routing.

Use this fast path when:
- The input is a single screenshot, email/chat snippet, or short transcript excerpt.
- It clearly maps to an existing task or a small number of candidate tasks.
- No fresh Slack, Teams, Outlook, Calendar, Jira, or Confluence read is required.

Fast-path steps:
1. Extract status, owner, due date, dependency, source platform, participants, and exact follow-up date into structured JSON.
2. Search local trackers for a matching existing item before creating anything new.
3. Execute the automated communication intake pipeline in one call:

```bash
python3 system/scripts/communication_intake.py --payload '<STRUCTURED_JSON>'
```

This atomically writes the communication transcript, run reports, canonical task notes, stakeholder profiles, workstream records, updates the manifest, rebuilds Task Master, and applies triage in <1 second with zero extra LLM tokens.
Run the full `/paste` dual-path capture only when the user invokes `/paste`, asks to ingest the clipboard/drop zone, or the attached evidence is ambiguous enough that local capture/scanning is needed.

---

## ⚡ Step 1: Dual-Path Capture (Parallel)

In a **single turn**, perform BOTH of the following:

1. **Clipboard Ingest**: Capture text, images, or files currently on the system clipboard.
2. **Drop Zone Scan**: Scan `0. Incoming/` for new, unprocessed files.

// turbo
```powershell
# Scan for unprocessed items in the Drop Zone
Get-ChildItem -Path "0. Incoming/" -Recurse | Where-Object { $_.PSIsContainer -eq $false -and $_.FullName -notmatch "processed" } | Select-Object Name, FullName, LastWriteTime
```

---

## ⚡ Step 2: Intake & Classification
    - **Option A (Text)**: Append to `0. Incoming/raw/YYYY-MM-DD_clipboard.md`.
    - **Option B (Image/Screenshot)**: Save to `0. Incoming/staging/`, extract visible text/context, then treat as task-master evidence by default.
    - **Option C (File)**: Move to `0. Incoming/staging/`. For a supported non-Markdown file, load `.agent/skills/markitdown/SKILL.md`, run `python3 system/scripts/markdown_intake.py "<staged-file>" --automatic`, preserve the original, and use the sibling `.md` file for extraction and routing.
    - **Option D (Teams Context - if `--teams` flag used)**: Run `python3 system/scripts/beats.py teams --args "--json"` to ingest Teams chat.
    - Use Antigravity clipboard ingest for text/images/files.
    - Proceed directly to task classification via `inbox-processor` plus `task-manager`.

For the full-capture detail (CLI fallback, file organizer, content detection priority, classification routes, entity tagging, output) plus supported content types, the example, and platform notes, load `.agent/workflows/references/paste-capture-details.md`.
