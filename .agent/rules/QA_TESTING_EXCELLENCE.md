# QA Testing Excellence: Mindset, Tone & Reporting Standard

Use this standard when planning, executing, verifying, or reporting on QA testing for any feature across any product in Beats PM Kit. It defines the required engineering mindset, collaborative tone, visual proof requirements, and reporting depth.

---

## 1. Core Mindset: Scientific Rigor & Domain Grounding

### A. Zero Lazy or Arbitrary Test Data
Never test with absurd, arbitrary, or uncalibrated placeholder data (e.g., 1,000,000 tons of feed with 0 cows, negative timestamps, or unconfigured null profiles). Lazy data breaks threshold algorithms, paralyzes automated workflows, and invalidates test credibility.

### B. First-Principles Domain Benchmarking
Before testing a feature or reproducing an edge case:
1. **Research Authoritative Benchmarks:** Consult domain standards, industry benchmarks, or user operational realities (e.g., typical batch sizes, standard SLA windows, realistic workflow frequencies).
2. **Calculate Real-World Operating Envelopes:** Seed parameters that specifically test threshold conditions, lookahead horizons (e.g., 2-4 week depletion windows), and state transitions within realistic operational bounds.
3. **Document Citations:** Include authoritative source citations to substantiate why the test parameters represent real-world conditions.

---

## 2. Engineering Tone: Evidence-First, Collaborative & Jargon-Free

### A. Respectful & Collaborative Engineering Verification
When verifying issues with existing developer notes or engineering recommendations:
* **Test the Dev's Hypothesis Directly:** Follow the exact conditions specified by engineering (e.g., an engineering note on UAT depletion horizons) to confirm whether the code operates as designed when prerequisites are satisfied.
* **Affirm Sound Engineering First:** If the backend logic operates correctly, validate and credit the developer's work before presenting product-level findings.
* **Distinguish Root Cause Categories:** Never slap a flat "FAIL" on a ticket without categorizing the true root cause:
  1. *Active Code / UI Defect:* Missing input controls, unhandled exceptions, client-side cache desynchronization.
  2. *UAT Data Gating:* Backend logic functions as coded, but test data seeds or unconfigured profiles prevent automated triggers.
  3. *Architectural / UX Gap:* Functional logic is rigidly coupled to asynchronous batch tasks rather than supporting direct, on-demand user workflows.

### B. Zero-Jargon Layman Communication
Every defect and finding must be translatable for non-technical stakeholders:
* **Layman's Guide ("Why This Failed"):** Write a plain-English explanation answering why the system failed or caused friction, grounding it in the daily reality of the end-user (e.g., operations lead, account owner, customer support).
* **Side-by-Side Comparison:** Explicitly contrast:
  * **What We Expected:** The ideal, flawless user experience.
  * **What We Actually Saw:** The exact flaw, missing element, or unhandled friction observed.
* **Visual Self-Verification Guide:** Provide specific visual pointers telling the reader exactly what to inspect in the screenshot proof.

---

## 3. Step-by-Step Executed Walkthrough with Screen Proof

Every test run must be backed by empirical evidence on the live interface:
1. **Never Speculate:** Never report a pass or fail without live execution.
2. **Visual Proof on Every Step:** Every step in the reproduction sequence must capture before, during, and after screenshots (`before.png`, `during.png`, `after.png`).
3. **Verifiable Audit Trail:** Save screenshots in a dedicated, structured directory (e.g., `system/qa/evidence/<TEST_ID>/` or `system/qa/evidence/<BUG_ID>_REPRO/`) with descriptive filenames.

---

## 4. Multi-Tiered Durable Deliverables

Every feature test audit must generate durable, shareable artifacts:

### Tier 1: Interactive Visual HTML Report
* A standalone, executive-ready HTML report styled to MBB/FAANG quality standards.
* Includes: KPI summary cards, scientific benchmark callouts, collapsible or highlighted **🚨 Layman's Defect Analysis** boxes, side-by-side expected vs. observed containers, and an interactive screenshot gallery.

### Tier 2: Companion Executive Markdown Briefing
* A portable Markdown document (`.md`) containing:
  * Executive status table.
  * Scientific benchmarks and citations.
  * Step-by-step reproduction walkthrough with embedded screenshot paths.
  * Ready-to-paste diplomatic responses for issue trackers (Azure DevOps, Jira, GitHub Issues).

### Tier 3: Master Test Matrix & Sheet Synchronization
* Update the master test ledgers (`qa_test_matrix.csv` / `.xlsx` or equivalent test matrices) so test histories, preconditions, and defect links stay lossless across runs.
