# Reference: Chat intake run report contents

Load this reference from `/beats-slack` or `/beats-teams` when writing the run
report (Slack: `3. Meetings/reports/slack-runs/{RUN_ID}.md`; Teams:
`3. Meetings/reports/teams-runs/{RUN_ID}.md`).

The report must include:
- Scope processed.
- Effective read window and whether it came from the 5-business-day default, the chat manifest, or the command-run manifest.
- Read-only operations used.
- Chat transcript files written.
- Atlassian references found, artifacts written, unchanged artifacts skipped, and unresolved references.
- Candidate tasks and gate outcomes.
- Workstream outcomes, completed outcomes, open items, and recommended next 3 updates.
- Display provenance for touched tasks/workstreams plus internal refs kept out of user-facing labels.
- Issues encountered: connector unavailable or missing read-only operation, read-state uncertainty, scope too broad/missing, Atlassian connector unavailable or unauthorized, Atlassian source URL unresolved, duplicate/previously processed content skipped, reference cap exceeded, or task routing conflicts requiring manual review.
- Routed Updates listing exact local files changed or `No durable update required`.
- Items needing manual response by the user on the source platform.
- Safety note confirming no messages were sent on the source platform, unread state was not intentionally changed, and Jira/Confluence were not mutated.

Slack reports also include: the chunk plan used, chunk count, any capped chunk retries, and any subrange that required user narrowing.
