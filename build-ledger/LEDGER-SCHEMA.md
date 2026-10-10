# LEDGER-SCHEMA.md

Schema reference for the factory build ledger.

> Provenance: written deterministically by the dogfood operator in track-d
> cycle 9 after the DeepSeek unit for this goal dead-lettered
> ("empty visible content from model", no retry per the hard-stop rule).

## Entry format

The ledger is a JSONL file: one JSON object per line, UTF-8, newline-terminated.
Entries are **append-only**: never edit a line, never delete a line. A bad entry
is corrected by appending a superseding entry that names the bad entry's
`job_id`; the original line stays in the file forever.

## Entry fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `ts` | string | yes | UTC timestamp, ISO 8601 with `Z` (e.g. `2026-10-10T09:30:40Z`) |
| `job_id` | string | yes | Unique job identifier, e.g. `job-7f3a91c2` |
| `stage` | string | yes | One of `dispatch`, `composition`, `test` |
| `input_hash` | string | yes | SHA-256 of the canonical work-order text the job consumed |
| `plan_hash` | string | yes | SHA-256 of the plan the job executed |
| `units` | array of objects | yes | Work units executed in this stage; each unit has `unit_id` and `provider` |
| `passed` | integer | yes | Units that passed verification, >= 0 |
| `failed` | integer | yes | Units that failed verification, >= 0 |
| `provider` | string | yes | Generation provider for the stage, e.g. `deepseek` |
| `elapsed_secs` | number | yes | Wall-clock seconds for the stage, >= 0 |

Example line:

```json
{"ts": "2026-10-10T09:30:40Z", "job_id": "job-7f3a91c2", "stage": "dispatch", "input_hash": "ab12cd", "plan_hash": "ef34gh", "units": [{"unit_id": "unit-001", "provider": "deepseek"}], "passed": 1, "failed": 0, "provider": "deepseek", "elapsed_secs": 19.4}
```

## Validation rules

1. `ts` must parse as a UTC ISO 8601 timestamp.
2. `job_id` is unique per job; a second entry with the same `job_id` and
   `stage` must name a `supersedes` field pointing at the entry it replaces.
3. `passed + failed` must equal `len(units)` for the entry's stage.
4. All hashes are lowercase hex; lengths are recorded in a
   `hash_note` sidecar file if truncated.
5. A line that is not valid JSON, or that is missing a required field, is a
   **malformed line**: readers must skip it and log it, never silently drop it.

## What must never be recorded

- Secrets: API keys, tokens, passwords, credentials of any kind.
- Raw key material: private keys, key fingerprints beyond their hash name.
- Anything matching the secret-scrub long-identifier pattern
  (long high-entropy strings that are not hashes).

A reader that sees secret-like material in an entry must refuse to forward it
(fail closed) and flag the entry to the operator.
