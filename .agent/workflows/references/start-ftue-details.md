# Reference: `/start` banners and FTUE question sequence

Load this reference from `/start` when displaying the terminal banners or when
the profile is not yet configured and the conversational FTUE runs. A configured
profile updating settings skips the question sequence.

## Welcome banner (Step 2)

```text
 ▞▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▚
▌   ██████╗ ███████╗ █████╗ ████████╗███████╗   ██████╗ ███╗   ███╗  ▐
▌   ██╔══██╗██╔════╝██╔══██╗╚══██╔══╝██╔════╝   ██╔══██╗████╗ ████║  ▐
▌   ██████╔╝█████╗  ███████║   ██║   ███████╗   ██████╔╝██╔████╔██║  ▐
▌   ██╔══██╗██╔══╝  ██╔══██╗   ██║   ╚════██║   ██╔═══╝ ██║╚██╔╝██║  ▐
▌   ██████╔╝███████╗██║  ██║   ██║   ███████║██╗██║     ██║ ╚═╝ ██║  ▐
▌   ╚═════╝ ╚══════╝╚═╝  ╚═╝   ╚═╝   ╚══════╝╚═╝╚═╝     ╚═╝     ╚═╝  ▐
▌       [ ◈ B E A T S   P M   K I T  ::  F T U E   O N L I N E ◈ ]   ▐
 ▚▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▞
```

Welcome message:

```text
Welcome to Beats PM Kit — the agentic, local-first PM operating system.
Environment verified. Runtime active.
```

## Question 1: Operational Model (The Fork)

Present the initial glyph card and ask:

```text
┌──[ INITIAL SETUP :: OPERATIONAL MODEL ]───────────────────────────┐
│ 1. In-House PM : Working at a single organization managing one or │
│                  multiple products / feature areas.               │
│ 2. Consulting  : Working for a consulting firm / agency assisting │
│                  multiple client companies on product projects.   │
└───────────────────────────────────────────────────────────────────┘
```

> "Do you work in-house at a **single organization** (managing one or more products), or at a **consulting firm** (defining and managing product projects across various client companies)?"

## Adaptive Follow-Up Sequence

### Branch A: In-House Setup
1. **Turn 2 (Identity & Team)**: Ask for the user's **Name & PM Role** (and company/team name).
2. **Turn 3 (Product Scope)**: Ask whether they manage a **single primary product** or a **portfolio of products**, and what those product names/keywords are.
3. **Turn 4 (Leadership)**: Ask for their **Direct Manager's name** (for automatic `#boss` priority routing).
4. **Turn 5 (Telemetry, Optional)**: Ask if daily evidence will come from specific Slack/Teams/Outlook windows or pasted notes.

Apply responses:
```bash
python3 system/scripts/ftue.py configure \
  --owner "<name>" \
  --role "<role>" \
  --org-type in-house \
  --manager "<manager>" \
  --products "<products>"
```

### Branch B: Consulting Setup (Multi-Client & Multi-Project)
1. **Turn 2 (Identity & Firm)**: Ask for their **Name, Role, and Consulting Firm / Agency name** (e.g. `Alex Rivera, Principal Consultant at Slalom`).
2. **Turn 3 (Clients & Projects)**: Ask which **client companies** they are serving and the **product projects/engagements** under each client (e.g. `FinCorp: Mobile Banking, Cloud Migration; HealthNet: Provider Portal`).
3. **Turn 4 (Leadership Alignment)**: Ask for their **Internal Consulting Partner / Practice Lead** and any **Key Client Executive Sponsors** (both route to `#boss` priority).
4. **Turn 5 (Telemetry, Optional)**: Ask how evidence is captured per client (client-specific channels vs pasted transcripts).

Apply responses:
```bash
python3 system/scripts/ftue.py configure \
  --owner "<name>" \
  --role "<role>" \
  --org-type consulting \
  --firm "<firm>" \
  --manager "<internal_partner>" \
  --clients "<client_projects_mapping>" \
  --client-sponsors "<sponsors_mapping>"
```

This automatically provisions:
- `8. Clients/<Client_Name>/CLIENT_OVERVIEW.md` dossiers.
- `5. Trackers/workstreams/<client>-<project>.md` for cross-client task routing.
- Unified cross-client portfolio in `SETTINGS.md`.
- Client sponsors in `4. People/PEOPLE.md`.

All profile details remain strictly local in gitignored files (`SETTINGS.md`, `4. People/`, `8. Clients/`).

## Completion banner (Step 5)

```text
 ▞▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▚
▌   ███████╗██╗   ██╗███████╗████████╗███████╗███╗   ███╗   ██████╗  ▐
▌   ██╔════╝╚██╗ ██╔╝██╔════╝╚══██╔══╝██╔════╝████╗ ████║  ██╔═══██╗ ▐
▌   ███████╗ ╚████╔╝ ███████╗   ██║   █████╗  ██╔████╔██║  ██║   ██║ ▐
▌   ╚════██║  ╚██╔╝  ╚════██║   ██║   ██╔══╝  ██║╚██╔╝██║  ██║   ██║ ▐
▌   ███████║   ██║   ███████║   ██║   ███████║██║ ╚═╝ ██║  ╚██████╔╝ ▐
▌   ╚══════╝   ╚═╝   ╚══════╝   ╚═╝   ╚══════╝╚═╝     ╚═╝   ╚═════╝  ▐
▌      [ ◈ S Y S T E M   L O A D E D   ::   R E A D Y  ◈ ]           ▐
 ▚▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▞
```
