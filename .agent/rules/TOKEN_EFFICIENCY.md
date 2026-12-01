---
title: "Token Efficiency & High-Fidelity Processing Standards"
type: "rules"
source: "beats-pm-kit"
---

# ⚡ Token Efficiency & High-Fidelity Processing Standards

> **Objective**: Maximize reasoning depth, fidelity, and processing quality while reducing token consumption by 70%–85% through architectural constraints.

---

## 1. The Bounded 2-Tier Retrieval Protocol
Never dump whole raw transcripts, oversized task ledgers, or entire repositories into the prompt context. Desktop ChatGPT/Codex web and Orca desktop have the tightest budgets — default to the lite registry and index queries there, full registry only on explicit need.

```text
[ User Query / Request ]
           │
           ▼
┌────────────────────────────────────────────────────────┐
│ Tier 0: Route first (0 tokens)                        │
│ • `harness_registry.py resolve <target>` or lite JSON │
│ • `model_policy.py resolve <command> --json`          │
│ • Full `command-registry.json` (38KB) only on demand  │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ Tier 1: Compact Index Query (0-50 Tokens)             │
│ • `context_router.py query "<topic>" --limit 5`      │
│ • `vault_query.py tasks --text "<term>" --limit 5`   │
│ • Packet/manifest JSON, never raw transcripts         │
│ • Returns: File path, line numbers, snippet summary   │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ Tier 2: Surgical Line Selection (50-200 Tokens)       │
│ • Use line selectors: read("path/file.md:140-175")     │
│ • Loads ONLY the exact 20-35 lines of evidence needed │
│ • Cap: 5 sources, 1 reference hop, then stop          │
└────────────────────────────────────────────────────────┘
```

- **Rule**: If a source document exceeds 150 lines, agents **MUST NOT** load the entire file. Query the index or search for line ranges first.
- **Rule**: Prefer `.agent/command-registry.lite.json` (2.9KB) over `command-registry.json` (38KB) for routing — 13x cheaper, same profile/skill answer.
- **Rule**: Prefer `context_router.py query --limit 5` over `vault_query` full scans; prefer `vault_query --limit 5` over reading `5. Trackers/tasks/` directly.

---

## 2. Deterministic Prompt Prefix Caching (90% Cost & Latency Discount)
All supported LLM providers (Anthropic, Google, OpenAI) support **Prompt Prefix Caching**.
- **Invariant**: The system prefix (`product_identity`, `safety_boundaries`, `routing_contract`, and core rules) must remain strictly identical across turns.
- **Dynamic Content**: Append dates, user inputs, and tool outputs strictly *after* the stable prefix.
- **Benefit**: Turns a 6,000-token prompt into a 90% cached turn, executing in sub-second latency at 1/10th the cost.

---

## 3. Precomputed Python Heavy Lifting (Zero LLM Tokens)
Never force the LLM to perform mechanical file scanning, date arithmetic, sorting, or table formatting.

- **Morning Briefings (`/day`)**: Run `system/scripts/day_skeleton.py` to compute active tasks, overdue items, and boss asks locally on CPU. Delivers a clean 250-token skeleton with 0 LLM sorting tokens.
- **Task Master Views (`/track`)**: `system/scripts/task_store.py` compiles `TASK_MASTER.md` dynamically from individual task notes.
- **Workstream Rollups (`/week`)**: `system/scripts/workstream_snapshot.py` pre-aggregates active workstream health.

---

## 4. Runtime Budgets (Orca Desktop / Desktop ChatGPT/Codex)
Budgets from `.agent/command-registry.json` harness `context_budgets`: bootstrap 1500 + lite registry ~729 (measured: 2,939 bytes; the full registry is 38,435 bytes / ~9.6K tokens and loads only on explicit need) + skill entrypoint 2500 + initial command 6000 ≈ 10.7K tokens before evidence.

- **Orca desktop / Codex web**: resolve via lite registry (2.9KB), run `context_router.py query --limit 5` first, read at most 5 sources with `file:line-range` selectors, stop at 1 reference hop. Never `read` a transcript, `TASK_MASTER.md` table, or `command-registry.json` whole.
- **CLI runtimes (Claude/Codex CLI, Antigravity)**: same discipline; full registry and `--limit 20` scans only when the compact pass misses.
- **Cache discipline**: keep identity/safety/routing prefix byte-identical across turns; append dates, inputs, and tool outputs after it; preserve deterministic tool order (`prepare → synthesize → route → validate → recent`) so prefix caching holds.
- **Precompute over reasoning**: `day_skeleton.py` (morning), `task_store.py rebuild` (views), `workstream_snapshot.py` (rollups), `transcript_pipeline.py prepare/validate` (packets) — all run on CPU before any synthesis tokens burn.

---

## 5. Just-In-Time (JIT) Skill Injection
- Never inject the entire 69-skill catalog into the system prompt.
- The `system/scripts/pm_decision_router.py` classifies user intent in Python ($\approx 2\text{ms}$, 0 tokens) and injects **only the single resolved powerhouse skill**:
  - `product-discovery` for user interviews, OSTs, and assumption mapping.
  - `story-engine` for user stories, epics, WWA, and Gherkin scenarios.
  - `product-strategy` for 7 Powers moats, market sizing, and SaaS economics.
  - `roadmapping` for OKRs, RICE scoring, and horizon roadmaps.
  - `deck-builder` for MBB executive presentations.

---

## 6. Lossless Evidence Compression Standard
Token efficiency must **never** compromise fidelity, evidence, or precision:
- **Preserve Verbatim**: Verbatim customer quotes, financial metrics ($ ARR, % margin), dates, and stakeholder names must never be truncated, abstracted, or summarized away.
- **Eliminate Boilerplate**: Strip repetitive conversational greetings, redundant headings, and empty filler prose.
- **Structured Data Over Long Essays**: Use tables, YAML frontmatter, Mermaid flowcharts, and bulleted checklists instead of verbose narrative paragraphs.
