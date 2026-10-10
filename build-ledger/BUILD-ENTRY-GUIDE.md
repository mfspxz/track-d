# BUILD-ENTRY-GUIDE.md

A build entry is the atomic record of one stage of one unit of work. The ledger
is only as useful as the entries in it: an audit asks a narrow question ("what
did job A actually consume?", "which provider fails most often?") and the entry
must answer it without guesswork. This guide describes what to record at each
stage, how to fill the three key fields so they stay trustworthy, and how to
query the ledger when auditing.

Write one entry per stage per job. Do not batch stages into one entry, and do
not emit an entry you cannot fully populate — a partial entry is worse than a
missing one, because it silently weakens every aggregate that includes it.

---

## What a good build entry contains

A good entry is complete, self-consistent, and reproducible from its own
fields. Concretely:

- **Complete** — every field that applies to the stage is present and
  non-empty. Empty strings and `null` are not substitutes for information.
- **Self-consistent** — `job_id`, `input_hash`, and `plan_hash` agree with the
  entries that came before it in the same job. The composition entry must
  reference the same `input_hash` the dispatch entry recorded.
- **Reproducible** — given the entry alone, a reader can re-derive the hashes
  from the referenced inputs and get the same values.
- **Honest** — the recorded result is the observed result. A stage that failed
  is recorded as failed, with its diagnostic, even if a retry later succeeded.
  Retries are new entries with the same `job_id` and an incremented attempt.

Keep field names stable across stages. A field that means "the command that
produced this" must be spelled the same way in every stage, or aggregation
breaks silently.

---

## Stage 1 — Dispatch

Dispatch is the moment the job is handed to a provider. Record what was
*resolved and sent*, not what was *requested*.

Record:

- `job_id` — assigned here, first and only time. Everything downstream reuses
  it verbatim.
- `stage` — the literal string `dispatch`.
- `provider` — the identifier of the provider the job was sent to, spelled the
  same way it appears in every other entry for that provider.
- `input_hash` — hash of the resolved input set, computed at dispatch (see
  below).
- `plan_hash` — hash of the plan text that governs this job.
- `attempt` — integer, starting at `1`.
- `dispatched_at` — timestamp, UTC, ISO 8601.

Notes:

- Resolve everything before hashing: environment substitution, defaults,
  includes, and profile overlays all happen first. Hash the bytes that were
  actually sent.
- Do not record a dispatch entry until the job has actually left. A dispatch
  entry that was never sent corrupts every "dispatched but never composed"
  audit.
- If the provider rejects the job at the door, that is still a dispatch entry —
  record it with `result: "error"` and the provider's diagnostic.

Minimal shape:

```sh
printf '%s\n' "$(jq -cn \
  --arg job_id "$JOB_ID" \
  --arg stage dispatch \
  --arg provider "$PROVIDER" \
  --arg input_hash "$INPUT_HASH" \
  --arg plan_hash "$PLAN_HASH" \
  --argjson attempt "$ATTEMPT" \
  --arg dispatched_at "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
  '{job_id:$job_id, stage:$stage, provider:$provider,
    input_hash:$input_hash, plan_hash:$plan_hash,
    attempt:$attempt, dispatched_at:$dispatched_at}')" \
  >> "$LEDGER"
```

---

## Stage 2 — Composition

Composition is where the plan is turned into a concrete artifact. This is the
stage that most often goes under-recorded, and it is the stage audits ask about
most.

Record:

- `job_id` — copied verbatim from the dispatch entry. Do not regenerate it.
- `stage` — the literal string `composition`.
- `provider` — copied from dispatch. The thing that composed is the thing that
  was dispatched to.
- `input_hash` — copied verbatim from dispatch. If it differs, either the
  inputs changed mid-flight (a real problem, and the entry should say so) or
  one of the two hashes was computed wrong (also a real problem).
- `plan_hash` — copied verbatim from dispatch, unless the composition used an
  amended plan; if so, record the amended hash *and* note the divergence.
- `output_hash` — hash of the composed artifact. This is new at this stage and
  is what downstream tests bind to.
- `attempt` — copied from dispatch.
- `composed_at` — timestamp, UTC, ISO 8601.

Notes:

- The `output_hash` is the contract between composition and test. The test
  entry should reference the same value; a test run against an artifact whose
  hash the test entry does not mention is not attributable to anything.
- If composition produced multiple artifacts, hash the manifest — one hash
  covering the sorted list of artifact paths and their individual hashes — and
  record it as `output_hash`. Do not record a bare list.

---

## Stage 3 — Test

Test is the verdict stage, and the only stage whose `result` should be used for
pass/fail aggregation.

Record:

- `job_id` — copied verbatim.
- `stage` — the literal string `test`.
- `provider` — copied verbatim. Aggregation by provider depends on this being
  spelled identically across stages and jobs.
- `input_hash` — copied verbatim from dispatch.
- `plan_hash` — copied verbatim from dispatch.
- `output_hash` — the artifact-under-test, copied from composition. If it does
  not match composition, the test does not validate that composition.
- `result` — one of `pass`, `fail`, `error`. Use a closed vocabulary; do not
  write `ok`, `success`, `PASS`, or free text.
- `attempt` — copied verbatim.
- `tested_at` — timestamp, UTC, ISO 8601.
- `diagnostic` — on `fail` and `error`, a short reason. On `pass`, omit the
  field rather than writing an empty string.

Notes:

- `error` means the test could not be run (provider unavailable, artifact
  missing). It is not a failure of the artifact. Keep the two distinct — audits
  that count `fail` and `error` together will misreport provider quality.
- One entry per test invocation. A job tested three times has three test
  entries sharing a `job_id` and differing by `attempt` and result. Never
  overwrite an earlier test entry with a later one.

---

## Filling the key fields reliably

The three identity fields are the backbone of every audit. They must be
deterministic, and they must be computed, never typed.

### `job_id`

- Generate once, at dispatch, and store it somewhere the downstream stages can
  read it back verbatim (an environment variable, a run file) rather than
  re-deriving it.
- Make it unique per dispatch. If it is derived, derive it from stable
  ingredients — a monotonic counter plus the unit reference, for example — and
  not from wall-clock time or hostname, both of which change between runs of
  the same logical job.
- Never reuse a `job_id` for a different job. If a job is retried, the retry
  keeps the same `job_id` and increments `attempt`.

```sh
# assign once
JOB_ID="$(printf '%s' "$UNIT_REF:$ATTEMPT" | sha256sum | cut -c1-16)"
export JOB_ID
```

Because it is exported, composition and test read the same value without
recomputing it.

### `input_hash`

- Hash the **resolved** input set: after defaults are applied, includes are
  expanded, and the working directory is fixed. Hashing the requested inputs
  tells you what the caller wanted; hashing the resolved inputs tells you what
  the job actually consumed. Only the latter is auditable.
- Canonicalize before hashing: sort file paths lexicographically, normalize
  line endings to `\n`, strip trailing whitespace, and exclude anything
  host-specific (absolute paths, timestamps, file mtimes). Two runs of the same
  logical job on different hosts must produce the same `input_hash`.
- Prefix the value with the algorithm so the entry is self-describing:
  `sha256:…`. If the canonicalization scheme ever changes, record the scheme
  version alongside the hash rather than silently producing incomparable
  values.
- Compute it once, at dispatch, and copy it forward. Recomputing downstream
  invites divergence.

```sh
# stable manifest of resolved inputs, then hash it
find "$INPUT_ROOT" -type f -print0 \
  | sort -z \
  | xargs -0 sha256sum \
  | sed "s#$INPUT_ROOT/##" \
  | sha256sum \
  | awk '{print "sha256:" $1}'
```

### `plan_hash`

- Hash the canonical plan text, not the file that happens to contain it. Strip
  comments if comments are not semantically meaningful; normalize whitespace
  the same way you do for inputs.
- The `plan_hash` answers "which plan produced this artifact?" — so it must
  change whenever the plan changes, and must not change when anything else
  changes. Verify both directions periodically: edit the plan, confirm the hash
  moves; re-run without editing, confirm it does not.
- Where composition is permitted to amend the plan, record the amended hash and
  add a `plan_amended: true` marker. An audit can then find jobs whose plans
  diverged from what was dispatched.

```sh
PLAN_HASH="sha256:$(sed -e 's/#.*$//' -e 's/[[:space:]]\+$//' "$PLAN_FILE" \
  | sed '/^$/d' | sha256sum | awk '{print $1}')"
export PLAN_HASH
```

---

## Querying the ledger for audits

The ledger is append-only and line-oriented. Every query below is read-only;
none of them modify the ledger.

### Filter by `job_id`

To see the full life of one job — its dispatch, composition, and test entries
in order:

```sh
jq -c --arg id "$JOB_ID" 'select(.job_id == $id)' "$LEDGER"
```

To see only that job's test verdict, and to see whether the job was dispatched
but never tested:

```sh
jq -r --arg id "$JOB_ID" \
  'select(.job_id == $id and .stage == "test") | .result' "$LEDGER"
```

If the dispatch query returns a line but the test query returns nothing, the
job stalled between dispatch and test. Count those explicitly:

```sh
dispatched=$(jq -r 'select(.stage=="dispatch") | .job_id' "$LEDGER" | sort -u)
tested=$(jq -r 'select(.stage=="test") | .job_id' "$LEDGER" | sort -u)
comm -23 <(printf '%s\n' "$dispatched") <(printf '%s\n' "$tested")
```

### Grep by `input_hash`

When an input is suspect, you want every job that consumed it:

```sh
grep -F '"input_hash":"sha256:'"$INPUT_HASH"'"' "$LEDGER" \
  | jq -c '{job_id, stage, provider, result}'
```

To check consistency — that a job's stages all agree on the input it consumed:

```sh
jq -s -r --arg id "$JOB_ID" \
  'map(select(.job_id == $id)) | map(.input_hash) | unique | length' "$LEDGER"
```

A result of `1` means the job's entries agree. Anything greater than `1` means
the input changed mid-job, which is a defect worth investigating before
trusting any verdict from that job.

### Aggregate pass/fail by provider

Count verdicts per provider, keeping `fail` and `error` separate:

```sh
jq -r 'select(.stage == "test") | [.provider, .result] | @tsv' "$LEDGER" \
  | sort \
  | uniq -c \
  | sort -k2,2 -k3,3
```

A compact pass rate per provider, with errors excluded from the denominator so
that provider outages do not look like provider failures:

```sh
jq -r 'select(.stage == "test") | [.provider, .result] | @tsv' "$LEDGER" \
  | awk -F'\t' '
      { total[$1]++; if ($2=="pass") p[$1]++; if ($2=="fail") f[$1]++; if ($2=="error") e[$1]++ }
      END { for (k in total)
              printf "%s\tpass=%d\tfail=%d\terror=%d\trate=%.3f\n",
                     k, p[k], f[k], e[k],
                     (p[k]+f[k]) ? p[k]/(p[k]+f[k]) : 0 }' \
  | sort
```

To restrict an aggregate to a window, pre-filter the stream rather than
teaching the aggregate about time:

```sh
jq -r --arg since "$SINCE" \
  'select(.stage=="test" and .tested_at >= $since) | [.provider, .result] | @tsv' "$LEDGER"
```

To find which plans produce the most failures, aggregate by `plan_hash`
instead:

```sh
jq -r 'select(.stage=="test" and .result=="fail") | .plan_hash' "$LEDGER" \
  | sort | uniq -c | sort -rn
```

### Verify an entry was not silently edited

Because the ledger is append-only, a duplicate `(job_id, stage, attempt)` tuple
means something was appended twice — either a legitimate second invocation that
should have bumped `attempt`, or a rewrite:

```sh
jq -r '[.job_id, .stage, .attempt] | @tsv' "$LEDGER" \
  | sort | uniq -d
```

Any output from this command is worth explaining before the ledger is used as
evidence.

---

## Checklist before you consider an entry good

- `job_id`, `input_hash`, and `plan_hash` are present and non-empty.
- `stage` is exactly one of `dispatch`, `composition`, `test`.
- `provider` is spelled identically to every other entry for that provider.
- Hashes that should agree with an earlier stage do agree.
- `result` is drawn from the closed vocabulary and is the observed result.
- Timestamps are UTC, ISO 8601, and recorded at the moment the stage finished.
- Nothing host-specific leaked into a hash.
- A retry appears as a new entry with an incremented `attempt`, not as an edit
  to the previous one.

If any line above fails, fix the entry before it enters the ledger. The ledger's
value comes from being trustworthy in aggregate, and aggregates inherit the
worst entry they contain.