# Reference: `/paste` full dual-path capture detail

Load this reference from `/paste` only when running the full dual-path capture
(the user invoked `/paste` for the clipboard/drop zone, or attached evidence was
too ambiguous for the fast path). The fast path in the workflow skips it.

## Step 2 detail: intake & classification

5. **CLI Fallback (Secondary)**:
   - Run: `python system/scripts/clipboard_bridge.py`
   - Script auto-detects content type (text, image, or files).

6. **Execute File Organizer (The Concierge)**:
   - Run: `python system/scripts/file_organizer.py`
   - Scans `0. Incoming/` for new files.
   - Do not prompt for intent when the item is a screenshot/image or transcript with task/status signal; assume task-master management.
   - Prompt only when the item has no task signal and the durable destination is unclear.
   - Moves processed files to `0. Incoming/processed/`.

7. **Content Detection Priority**:
   - **Files** (copied from file manager) → Saved to `0. Incoming/staging/`
     - PDF, DOCX, PPTX, XLS/XLSX, MSG, HTML, CSV, JSON, XML, and EPUB files are converted locally to a sibling Markdown intake file before classification.
     - Screenshots/images stay on the existing visual-extraction path; ZIP and audio conversion remain explicit-only.
   - **Image** (screenshot to clipboard) → Saved to `0. Incoming/staging/`, then extracted for `TASK_MASTER.md` updates by default
   - **Text** (copied text) → Saved to `0. Incoming/raw/`; transcript-like text is routed as task-master evidence by default
   - **Teams** (if `--teams` used) → Fetch via Teams API/Bridge and route to `inbox-processor`.

8. **Classification** (via `inbox-processor` and `task-manager` skills):
   - **Bug** (error, crash, broken) → Route to `5. Trackers/bugs/bugs-master.md`
   - **Boss Ask** (VIP speaker, urgent, ASAP) → Route to `5. Trackers/critical/boss-requests.md`
   - **Task** (TODO, action item, deadline) → Route to `5. Trackers/TASK_MASTER.md`
   - **Existing Task Update** (status/progress/blocker on known work) → Update `TASK_MASTER.md` and the matching detail file
   - **Decision** (decided, agreed, go/no-go) → Route to `5. Trackers/DECISION_LOG.md`
   - **FYI** (heads up, no action) → Keep in `0. Incoming/fyi/`
   - **Unclear screenshot/transcript** → Return candidate local tracker updates for confirmation with readable task/workstream labels
   - **Unclear non-task input** → Route to `BRAIN_DUMP.md` (Parking Lot)

9. **Entity Tagging**:
   - Tag with `[Company A]`, `[Company B]`, or ask if unclear.

10. **Output**:
    - Confirmation table of what was captured and where it was routed.
    - Human-readable task/workstream labels plus source provenance; IDs only in internal refs.

## Supported Content Types

| Type      | Windows             | Mac              | Destination            |
| :-------- | :------------------ | :--------------- | :--------------------- |
| **Text**  | ✅ PowerShell       | ✅ `pbpaste`     | `0. Incoming/raw/`     |
| **Image** | ✅ PIL.ImageGrab    | ✅ PIL.ImageGrab | `0. Incoming/staging/` |
| **Files** | ✅ PowerShell + PIL | ✅ AppleScript   | `0. Incoming/staging/` + supported sibling `.md` |

## Example Usage

```
User: /paste
Agent: --- 📋 Clipboard Bridge (/paste) ---
       ✅ Saved text: 2026-01-19_094500_slack.md

       ## Captured & Routed

       | Type | Company | Routed To | Summary |
       | :--- | :--- | :--- | :--- |
       | Task | [Company A] | TASK_MASTER.md | Review Q3 deck by Friday |
```

## Notes

- **Cross-Platform**: Works on Windows and Mac.
- **File Manager Support**: Copy files in Explorer/Finder → `/paste` → They're imported.
- **Screenshot Support**: Win+Shift+S or Cmd+Shift+4 → `/paste` → Image saved and interpreted as task-master evidence by default.
- **Zero-Loss**: Every input is logged somewhere. If uncertain, defaults to `BRAIN_DUMP.md`.
