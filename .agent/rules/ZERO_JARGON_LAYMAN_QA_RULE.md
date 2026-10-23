# Zero Jargon & Layman Language Rule for QA & Testing

**Applicability:** ALL testing tasks, test plans, QA reports, defect tracking, slide decks, summaries, and verbal responses moving forward in perpetuity.

---

## 1. Absolute Rule: Plain English Only (No Technical Slop or Jargon)
Executives, operators, support leads, and end users must understand every sentence immediately. If a non-technical stakeholder cannot understand it at a glance, rewrite it.

### Banned Jargon & Mandatory Replacements:
* ❌ **"Filtered view state reconciliation" / "Reconciliation"**
  * 👉 **"Items stay stuck on screen after status change"** or **"Screen doesn't refresh automatically"**
* ❌ **"Viewport-sticky horizontal scrollbar"**
  * 👉 **"Can't scroll sideways without scrolling all the way to the bottom"**
* ❌ **"Mutation history" / "Immutable audit log"**
  * 👉 **"Change history"** or **"Who changed what log"**
* ❌ **"Cross-tenant data bleeding" / "Tenant isolation"**
  * 👉 **"Account privacy"** or **"Making sure Account A can't see Account B's data"**
* ❌ **"Role-Based Access Control (RBAC)"**
  * 👉 **"User permissions"** or **"Who is allowed to perform this action"**
* ❌ **"Predictive depletion math / telemetry"**
  * 👉 **"Low-threshold warnings"** or **"Automated threshold alerts"**
* ❌ **"Multi-select batch action engine"**
  * 👉 **"Checkboxes to update multiple rows at once"**
* ❌ **"Payload / Schema / Endpoints"**
  * 👉 **"Form details / Web pages / Inputs"**
---

## 2. Four-Part Layman Defect Standard:
1. **What is broken:** Plain English description of what went wrong.
2. **What should happen:** What the user expected to see.
3. **What actually happens:** What actually showed up on screen.
4. **Why it matters:** The real-world operational impact (wasted time, missed SLA, blocked user workflow, duplicate submission).
