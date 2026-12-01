# Reference: Atlassian context capture for chat intake

Load this reference from `/beats-slack` or `/beats-teams` after the chat
transcript is written, when the transcript may contain Jira or Confluence
references. Skip it when the saved transcript contains none.

Execute `.agent/skills/atlassian-context-archive/SKILL.md`. Scan only the saved transcript:

```bash
python3 system/scripts/atlassian_context_state.py scan --transcript-path "<TRANSCRIPT_PATH>"
```

For each Jira or Confluence reference returned, use only read-only Atlassian connector operations to fetch source context:
- Jira issue keys and Jira URLs -> resolve/fetch the referenced Jira issue.
- Confluence URLs -> fetch the referenced Confluence page.

Never create, edit, transition, comment, assign, add worklogs, update pages, delete, or otherwise mutate Jira or Confluence.

Write fetched artifacts through the helper, with `--platform` set to the intake platform (`slack` or `teams`):

```bash
python3 system/scripts/atlassian_context_state.py record --reference-type jira|confluence --reference-id "<REFERENCE_ID>" --source-url "<FULL_ATLASSIAN_URL>" --run-id <RUN_ID> --platform <PLATFORM> --transcript-path "<TRANSCRIPT_PATH>"
```

Every successful artifact must include `source_url` in frontmatter and a visible `Source: <full Atlassian URL>` link near the top. If the full URL cannot be resolved, skip artifact creation and report the issue.
