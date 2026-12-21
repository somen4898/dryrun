# Runs are plain files; no vector database or SQL database

Each Run is a folder of JSON and JSONL files: one result row per scenario rep, and one transcript per rep. Errors are marked as errors, never as fails. Re-running skips reps that already finished and retries the errored ones. v1 used Qdrant, to find past failures that looked similar, and Postgres, to resume interrupted runs. Neither paid for its setup cost at this scale.

## Considered Options

- **Qdrant:** its only user-facing feature was "similar past failures", which we dropped. A text search over saved failure reasons covers it if it's ever needed.
- **Postgres:** resume works just as well by skipping reps that already have a result row on disk.
