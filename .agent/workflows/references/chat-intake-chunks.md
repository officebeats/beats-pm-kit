# Reference: Slack page-cap-safe chunk planning

Load this reference from `/beats-slack` only when the Slack scope could return
many matches: a search/query/window scope, `to:me` or mention/DM intake, channel
history over multiple days, or any explicit window longer than 5 calendar days.
Narrow single-thread or single-channel scopes skip it.

Before the first Slack read, build a chunk plan:

```bash
python3 system/scripts/chat_intake_state.py chunks --platform slack --scope "<SCOPE>" --start "<EFFECTIVE_START_AT>" --end "<EFFECTIVE_END_AT>"
```

Default Slack chunks are 24 hours and must be executed oldest-to-newest. Do not issue one full-window Slack query first for broad scopes; run the chunked searches from the helper and merge/deduplicate results afterward.

For each chunk, prefer exact runtime/API timestamp filters using `start_epoch` and `end_epoch` when available. If the runtime exposes only Slack search syntax, add the chunk's `slack_query_date_hint` to the original query. Chunks marked `requires_exact_time_filter` need timestamp-capable tooling; if the runtime cannot filter that tightly, stop that subrange and ask the user for a narrower channel/thread/person scope. Record the chunk plan in the transcript and run report.

If a chunk still hits a connector `page_limit_exceeded` or equivalent cap, split only that chunk with a smaller chunk size before continuing:

```bash
python3 system/scripts/chat_intake_state.py chunks --platform slack --scope "<SCOPE>" --start "<CHUNK_START_AT>" --end "<CHUNK_END_AT>" --chunk-hours 12
```

Repeat with narrower chunks as needed. If a 6-hour chunk still caps, stop that subrange, record the partial-read issue, and ask the user for a narrower channel/thread/person scope instead of silently treating the run as complete.
