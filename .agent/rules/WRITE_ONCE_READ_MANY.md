---
title: "Write Once, Read Many — Capture Ownership Rule"
type: "rules"
source: "beats-pm-kit"
---

# Write Once, Read Many

> **Rule**: The agent with source access writes once; every other agent reads.

## The rule

1. **One writer per source.** Whichever runtime or surface actually has access to a
   source (a meeting transcript service, a chat connector, an inbox) runs the
   capture workflow once and writes the durable note into the canonical vault
   folders. No other agent re-pulls that source.
2. **Capture lands in `3. Meetings/`.** Meeting and transcript notes are written to
   `3. Meetings/` (transcripts under `3. Meetings/transcripts/`, chat intake under
   `3. Meetings/chat-transcripts/`) by `/transcript` and the intake workflows.
3. **Every capture note carries frontmatter and [[wikilinks]].** Frontmatter states
   at minimum `title`, `source`, and the capture date; the body links its people
   (`4. People/`) and workstream (`5. Trackers/workstreams/`) with [[wikilinks]]
   so the Obsidian graph and every reader can traverse from the note.
4. **Readers query, they do not re-capture.** Other runtimes answer from the vault
   with bounded queries — `system/scripts/vault_query.py` and
   `system/scripts/context_router.py` first, raw notes only on a miss. A missing
   note is reported as a coverage gap, never filled by silently re-running someone
   else's source pull.
5. **Corrections edit the canonical note.** If a capture is wrong, the owning
   workflow fixes the one note in place; forks and duplicate summaries are deleted,
   not left to diverge.

## Why

Duplicate pulls waste tokens, hit connector rate limits, and produce divergent
summaries of the same meeting. The vault is the shared memory: one write, verified
once, inherited by every runtime and desktop surface for free.
