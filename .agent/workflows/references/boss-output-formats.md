# Reference: `/boss` output formats

Load this reference from `/boss` when producing the Step 6 deliverables (cheat
sheet and Teams DM draft). Analysis steps in the workflow do not need it.

## A. Cheat Sheet (Internal Reference)

Save to `3. Meetings/summaries/YYYY-MM-DD_Boss_Prep.md`:

Structure:
- **PART 0: Outcomes** — Succinct action-item style outcomes grouped by workstream and date/gate
- **PART 0B: Completed Outcomes** — Completed work and checked-off items with completion date/source
- **PART 1: Workstream Status** — Latest outcome, completed items, open items, and recommended next 3
- **PART 2: Blockers & FYIs** — What's stuck, what the boss needs to know
- **PART 3: Questions** — 3-4 targeted questions with context and "Listen for" hints
- **PART 4: Talking Points** — Optional strategic topics if conversation opens up

## B. Teams DM Draft (External Send)

Generate a copy-paste-ready Teams DM that:
- Uses **no emojis** (looks AI-generated)
- Is succinct — bullets only, no prose
- Covers: Outcomes, Completed outcomes, Readiness checks, Blockers/FYIs, and Questions for today
- Tone: Professional but personable, shows initiative without overdoing it
- Uses workstream titles of 9 words or fewer and does not expose internal task/card/source IDs
- Uses provenance evidence like `[task/workstream title]; started from [initial source] on [date]; latest progress from [latest source] on [date]`

Present the DM to the user for review before they send it.

Emit the cheat sheet's preview link: `python3 system/scripts/preview_link.py <file> --open --json`.

## Example DM Output

```
Hi [Boss Name] — ahead of our sync, quick recap:

Outcomes
- [Date/Gate]: [succinct expected result]
- [Date/Gate]: [succinct expected result]

Completed outcomes
- [Completed result]
  - Completed: [date/source]

Readiness checks
- [Owner] will [action]
- [Owner] please [action]
- [Owner] will [action]

Workstreams
- [Workstream title]
  - Latest outcome: [current state]
  - Open items: [owner/action/date]

Questions for Today
1. [Direct, specific question]
2. [Direct, specific question]
3. [Direct, specific question]

Looking forward to it!
```
