# BENCHMARK-METHOD.md

Method document for `factory-bench`. This file states what the benchmark measures, how each quantity is obtained, which confounds are known and unavoidable, and which conclusions the resulting numbers cannot support. It is a method record, not a results record; measured values live in the run artifacts this method describes.

## 1. Scope

`factory-bench` measures three quantities:

1. **Driver planning wall time as a function of goal count**, from planning-only (`--dry-run`) invocations over synthetic work orders with N goals, for N in {1, 2, 5, 10}.
2. **Per-goal provider latency**, from live runs only.
3. **Test-count growth across cycles**, as a raw count of collected tests at each cycle boundary.

Everything else — cost, correctness, provider quality, throughput ceilings, behaviour at N outside the tested set — is out of scope. The benchmark produces numbers with stated provenance; it does not adjudicate whether any number is "good".

## 2. Measurement substrate

- **Synthetic work orders.** Generated locally, once per benchmark session, from a recorded seed. Each work order contains a fixed number of goals drawn from the generator's deterministic sequence. Goal bodies are synthetic: they exercise planning structure (decomposition, ordering, unit assignment) without requiring real repository state.
- **Persistence.** Generated work orders are written to disk, hashed, and reused unchanged for the remainder of the session. The harness never mutates them. The generator's seed and the work-order hashes are recorded alongside every measurement record.
- **Determinism boundary.** Work-order generation, goal selection, and planned-unit accounting are deterministic. Wall-clock timing is not, and is never treated as deterministic. No measured duration is cached, pinned, or compared for equality; durations are always reported as a distribution over a small number of repetitions.

## 3. Metric 1 — Driver planning wall time vs. goal count

**What is invoked.** A subprocess running `python3 -m pipeline.driver --dry-run` against one generated work order. Dry-run mode performs planning only: it produces the plan and counts planned units, and performs no provider calls, no stage execution, and no network I/O.

**What is timed.** Wall seconds from subprocess launch to subprocess exit, measured by the parent harness around the subprocess call. This interval deliberately includes Python interpreter startup, module import cost, synthetic work-order parsing, planning, and JSON serialization to stdout. The slope of the resulting curve is therefore a mixed quantity: it reflects planning cost *plus* a roughly constant per-invocation startup term.

**What is emitted.** Each invocation writes one JSON record to stdout with exactly the fields `{n_goals, wall_secs, planned_units}`. The harness parses this record; it does not infer any of the three values from logs or from the subprocess exit status.

- `n_goals` is the goal count of the work order used.
- `wall_secs` is the harness-measured subprocess wall time, not a self-reported timer from inside the driver.
- `planned_units` is a determinism witness, not a timing quantity.

**Validity gate.** For a fixed work order and fixed `n_goals`, `planned_units` must be identical across all repetitions. A record whose `planned_units` differs from its siblings is marked invalid, excluded from the aggregation, and counted in the session report. A mismatch means the planner is not deterministic for that input, and the associated `wall_secs` is not comparable to anything.

**Repetitions and ordering.** Each (work order, N) cell is run k times, with k recorded. Runs are interleaved across cells in a harness-chosen order derived from a recorded shuffle seed, rather than blocked cell-by-cell, so that slow drift over the session is smeared across cells instead of being attributed to goal count. Reported statistics are the median and the full observed range per cell. With k this small, no interval estimate is claimed and no significance test is performed.

**Optional baseline subtraction.** A baseline run against an empty or zero-goal work order may be recorded. If it is, any per-goal or slope figure derived by subtracting it must be labelled as baseline-adjusted wherever it appears. Baseline-adjusted numbers are not interchangeable with unadjusted ones.

## 4. Metric 2 — Per-goal provider latency

**Source.** Live runs only. Dry-run invocations never contribute to this metric.

**What is timed.** Wall seconds around each provider call issued by the driver, recorded per call together with the goal the call is attributed to. Attribution to a goal is by the driver's own plan state at call time.

**Why "per-goal" is a sum, not a sample.** A single goal may consume more than one provider call: an initial planning call, plus any retries, repairs, or follow-up calls. Per-goal provider latency is the sum of provider wall time attributed to that goal within a run. It is not the duration of one call, and it is not the mean of several calls.

**Approximation disclosure.** Attribution is approximate. Provider-side responses, retry backoff, and reasoning-token consumption are visible to the harness only through the driver's boundary instrumentation and the interleaved live-usage logs. When live-usage logs interleave across concurrent activity, token and call attribution to a specific goal becomes an estimate. Any per-goal latency figure derived from these runs inherits that approximation and is reported as approximate.

**Retries and backoff.** Retry backoff sleeps, if performed by the driver, are included in the measured interval unless explicitly tagged and excluded. Either choice is acceptable; the session report must state which one was applied, because the two produce different numbers under provider-side errors.

## 5. Metric 3 — Test-count growth across cycles

**What is counted.** The number of collected tests reported by the test runner's collection output, captured at each cycle boundary. A cycle boundary is the state of the repository at the end of a completed cycle, identified by the cycle index recorded in the run log.

**Why it is counted this way.** Collection count is cheap, deterministic, and independent of test runtime. Collection may depend on which cycle artifacts are present on disk, so the count is captured with the repository in its recorded boundary state, not from a working tree mid-edit.

**What the count is.** A count of collected test items. Growth in this count is growth in the number of collected tests. It is a proxy for scope, not for coverage, not for test runtime, and not for regression safety.

## 6. Confounds

Known confounds, none of which the method eliminates:

- **Shared machine load.** The benchmark runs on a shared VM. Other processes compete for CPU, page cache, and disk bandwidth. Load average and the identity of the host are recorded per session but not controlled.
- **Concurrent dogfood tracks.** Other dogfood tracks may run on the same VM during a session. Their presence inflates and destabilizes wall-time measurements. The session report records whether other tracks were believed to be active and over what window.
- **Provider latency variance.** Live provider latency varies with provider-side queueing, route, time of day, and load. This variance is not separable from driver-side effects in the per-goal metric.
- **Reasoning-token budget consumption.** A goal that consumes more reasoning tokens generally takes longer. Token budget is not fixed across goals or runs, so per-goal latency mixes provider speed with token consumption.
- **Interleaved live-usage logs.** Live usage is logged across concurrent activity. Token and call attribution per goal is therefore approximate, as stated in §4.
- **Cold vs. warm state.** First-run interpreter, import, and page-cache state differ from subsequent runs. Interleaving mitigates but does not remove this effect.
- **Environmental drift.** CPU frequency scaling, thermal throttling, container CPU quota, disk I/O bursts, and network path changes over the session.

**Mitigations applied.** Recorded host and session window; recorded shuffle seed and interleave order; reported ranges rather than point estimates; validity gating via `planned_units`; explicit labelling of baseline-adjusted figures; no cross-session comparison. These reduce the risk of misreading a number; they do not make the numbers clean.

## 7. What the numbers do NOT prove

- They **do not prove provider quality.** Latency and token consumption are not accuracy, correctness, or reasoning quality.
- They **do not predict live-call latency from dry-run planning time.** The two metrics come from disjoint run populations. Composing them — for example, estimating total run time as planning time multiplied by goal count plus per-goal latency multiplied by goal count — is invalid and is not performed or reported.
- They **do not isolate factory overhead from machine noise.** Planning wall time on a shared VM contains an unknown share of scheduler, cache, and co-tenant interference. No experiment here separates the two.
- They **do not establish causation** between goal count and any outcome other than the measured wall time of the invocations actually run.
- They **do not generalize beyond N in {1, 2, 5, 10}.** No scaling law, asymptotic claim, or extrapolation to larger N is supported.
- They **do not establish statistical significance.** No significance testing is performed; k is small and the environment is not controlled.
- They **do not compare against any baseline system** unless a baseline was run inside the same session with the same procedure, in which case the comparison is limited to that session.
- Test-count growth **does not prove improved coverage or regression safety.** A higher collected-test count is a larger number of collected tests and nothing more.
- `planned_units` **is not a count of executed work.** It is the planner's own unit count under dry-run, used here only as a determinism witness.

## 8. Reporting

Each session report carries: the generator seed and work-order hashes; the shuffle seed and interleave order; the repetition count k per cell; the raw `{n_goals, wall_secs, planned_units}` records; the per-goal latency records with their attribution caveat attached; the per-cycle collected-test counts; the count of records excluded by the validity gate; the host identity and session window; and a statement of which other tracks were believed active. Derived figures appearing without that context are incomplete by construction.