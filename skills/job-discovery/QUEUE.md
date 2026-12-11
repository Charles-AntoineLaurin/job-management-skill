# Queue and posting copies

## Queue

`out/queue.md` is a Markdown table kept by `queue_tool.py upsert`, one row per target. Columns: `key` (the application folder name), `title`, `employer`, `link`, `score`, `status`, `version`, `notes`.

| Status | Meaning |
|---|---|
| `discovered` | Found and scored, nothing prepared yet |
| `discarded` | Recorded with its reason (score discard, or a blocker named in the notes) |
| `ready-for-review` | A CV is ready for the person to check |
| `questions-pending` | Tailoring needs an answer from the person; the questions are in `match.md` |
| `submitted` | Written only by the person, after they sent the application |
| `closed` | The posting is gone; nothing is deleted |

`score` is `1`, `2`, `3` or `discard`. `notes` holds the reason and any blocker.

## posting.md

```
# <title> at <employer>
- link: <URL, or the connector's posting id when it gives no URL>
- source: indeed-connector | pasted
- discovered: 2026-12-11
- location: ...

<full text of the posting>
```

## Log

`out/discovery-log.md` receives one dated line per failure (connector unavailable, expired connection), written with `discovery_tool.py log`.
