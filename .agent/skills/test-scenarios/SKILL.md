---
name: test-scenarios
description: Create comprehensive test scenarios from user stories with test objectives, starting conditions, user roles, step-by-step actions, and expected outcomes. Use when writing QA test cases, creating test plans, defining acceptance tests, or preparing for feature validation.
---

> **Runtime Compatibility**: Use the active runtime and its positively detected capabilities; inherit its model unless an evaluated local promotion exists.

# Test Scenarios & QA Testing Excellence

Create comprehensive, scientifically grounded test scenarios from user stories or bug tickets with test objectives, starting conditions, realistic domain data, step-by-step actions, and verifiable visual outcomes.

> **Standard Compliance**: All test planning, live execution, and reporting must adhere to `.agent/rules/QA_TESTING_EXCELLENCE.md`.

**Use when:** Writing QA test cases, creating test plans, validating bug reports, conducting regression audits, or validating feature implementations across any product.

**Arguments:**
- `$PRODUCT`: The product or system name
- `$USER_STORY` / `$BUG_TICKET`: The user story or bug ticket to test (title, repro steps, dev notes)
- `$CONTEXT`: Additional testing context, constraints, or developer hypotheses

## Core Testing Protocol

1. **First-Principles Domain Benchmarking**: Never test with lazy or arbitrary data. Research authoritative domain benchmarks (industry standards, university extensions, real-world user metrics) to establish realistic operating envelopes and threshold conditions (e.g. 2-4 week depletion horizons).
2. **Review User Story or Dev Notes**: If testing against a developer recommendation or bug ticket, directly test the engineer's hypothesis under their exact specified prerequisites.
3. **Define Test Objectives**: What specific user behavior or automated threshold to validate.
4. **Establish Calibrated Starting Conditions**: Realistic system state, herd/user data, silo/storage capacities, and permissions.
5. **Execute Step-by-Step with Screen Proof**: For every step, execute real actions on the live interface and capture `before.png`, `during.png`, and `after.png` screenshots.
6. **Analyze Defects in Plain English (Layman's Guide)**: If a test fails, write a zero-jargon explanation of why it failed, accompanied by an explicit **What We Expected** vs. **What We Actually Saw** comparison.
7. **Categorize Root Cause**:
   - *Active Code / UI Defect*: Missing fields, broken forms, unhandled client exceptions.
   - *UAT Data Gating*: Algorithm works, but test data seeds or unconfigured profiles prevent automated triggers.
   - *Architectural / UX Gap*: System logic is coupled to asynchronous batch jobs instead of supporting direct on-demand user actions.
8. **Deliver Multi-Tiered Reporting**: Produce a standalone interactive visual HTML report (`qa_execution_report.html`) + companion executive markdown briefing with ready-to-paste issue tracker responses.

## Scenario & Defect Analysis Template

**Test Scenario:** [Clear scenario name]

**Test Objective:** [What this test validates]

**Starting Conditions:**
- [System state required]
- [Data or configuration needed]
- [User setup or permissions]

**User Role:** [Who performs the test]

**Test Steps:**
1. [First action and its expected result]
2. [Second action and observable outcome]
3. [Third action and system behavior]
4. [Completion action and final state]

**Expected Outcomes:**
- [Observable result 1]
- [Observable result 2]

**Defect Analysis (Mandatory if Test Fails):**
- **Layman's Guide ("Why This Failed"):** [Plain-English explanation of why this was deemed a fail, grounding it in the daily operational reality of the user]
- **Side-by-Side Comparison:**
  - **What We Expected:** [Explicit description of expected flawless behavior]
  - **What We Actually Saw:** [Exact bug, missing input, unhandled state, or data blocker observed on screen]
- **Root Cause Classification:** [Active Code / UI Defect | UAT Data Gating | Architectural / UX Gap]
- **Screenshot Evidence & Guide:** [Path to screenshot (e.g. `system/qa/evidence/TC-01/during.png`) with instructions on what to inspect]
- **Engineering Action / Dev Note:** [Respectful, code-grounded recommendation or response to developer note]
## Example Test Scenario

**Test Scenario:** View Recently Viewed Products on Product Page

**Test Objective:** Verify that the 'Recently viewed' section displays correctly and excludes the current product.

**Starting Conditions:**
- User is logged in or has browser history enabled
- User has viewed at least 2 products in the current session
- User is now on a product page different from previously viewed items

**User Role:** Online Shopper

**Test Steps:**
1. Navigate to any product page → Section should appear at bottom with previously viewed items
2. Scroll to bottom of page → "Recently viewed" section is visible with product cards
3. Verify product thumbnails → Images, titles, and prices are displayed correctly
4. Check current product → Current product is NOT in the recently viewed list
5. Click on a product card → User navigates to the corresponding product page

**Expected Outcomes:**
- Recently viewed section appears only after viewing at least 1 prior product
- Section displays 4-8 product cards with complete information
- Current product is excluded from the list
- Each card shows "Viewed X minutes/hours ago" timestamp
- Clicking cards navigates to correct product pages
- Performance: Section loads within 2 seconds

## Output Deliverables

1. **Interactive Visual HTML Report**: Standalone MBB/FAANG-grade HTML report featuring KPI metrics, layman defect containers, side-by-side comparisons, and clickable screenshot galleries.
2. **Companion Executive Markdown Briefing**: Portable markdown summary (`.md`) with structured status tables, authoritative citations, reproduction steps, and ready-to-paste issue tracker responses.
3. **Synchronized Test Ledger**: Master CSV / Excel test sheet updated with exact repro steps, prerequisites, and defect ticket links.
4. **Verifiable Screenshot Archive**: Dedicated directory containing before, during, and after screenshots for all executed steps.
## Engineering Test Generation (Unit/Integration)

When generating code-level tests (Unit or Integration), follow this workflow:
1. Identify the function/component to test
2. List the behaviors that need testing
3. Write tests for happy path scenarios
4. Add tests for edge cases and boundaries
5. Include error handling tests
6. Mock external dependencies appropriately
7. Verify tests are deterministic and isolated

### Quality Bar for Code Tests
- Test behavior, not implementation
- Use descriptive test names that explain what and why
- Follow Arrange-Act-Assert pattern
- Keep tests independent and isolated
- Don't test external libraries
- Mock at the boundary, not everywhere
- Aim for fast, reliable tests

## Resource Strategy
- Add `scripts/` only when the task is fragile, repetitive, or benefits from deterministic execution.
- Add `references/` only when details are too large or too variant-specific to keep in `SKILL.md`.
- Add `assets/` only for files that will be consumed in the final output.
- Keep extra docs out of the skill folder; prefer `SKILL.md` plus only the resources that materially help.
