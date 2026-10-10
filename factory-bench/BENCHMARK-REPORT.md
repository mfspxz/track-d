# BENCHMARK-REPORT.md

## Track D: Wall-Time, Output Volume, and Defect Source Across Eight Cycles

### Scope and source

This report analyzes the REAL track-d scoreboard captured at `~/workspace/dogfood/track-d/SCOREBOARD.md`, covering cycles 1 through 8. The eight runs, in order, are wo-linter (67 s), provcheck (123 s), org-registry (57 s), trait-inspect (85 s), wo-bridge (51 s), compose-plan (65 s), org-test (75 s), and interop-check (158 s). Every cycle carries exactly two goals and, with one exception, exactly two provider calls; provcheck is the sole three-call outlier. Test counts across the eight runs are 6, 7, 7, 6, 6, 8, 7, and 10.

### Headline trend

Wall time does not scale linearly with prose output size. If run duration tracked only the amount of text produced, the eight cycles would fall on a smooth curve; they do not. The two longest runs, provcheck at 123 s and interop-check at 158 s, are not the two largest outputs by goal count, because goal count is constant at two per cycle. They are instead the two runs where rework and raw output volume dominated the clock. Provcheck absorbed a retry in which the visible output was empty, and interop-check combined the largest test count in the set (10) with two defects that its own tests surfaced. The remaining six cycles, all between 51 s and 85 s, sit in a tighter band that is far more consistent with a stable per-goal cost than with output length.

### Per-goal live latency

Measured live latency settles at roughly 25 s to 50 s per provider call. With two calls per cycle in seven of eight runs, that per-call band accounts for most of the 51 s to 85 s core range: a fast cycle at the low end of the band lands near 50 s, and a cycle that drifts toward the upper end lands near 85 s. The two outliers are outliers precisely because they exceed what two normal calls should cost. Provcheck's third call plus its empty-visible retry pushes it to 123 s, and interop-check's larger test surface pushes it to 158 s. Latency per call is therefore a stable building block, not the variable that explains the spread.

### Test-count growth

The test counts trace a slow upward drift, from 6 in the early cycles to 10 at interop-check. The sequence 6, 7, 7, 6, 6, 8, 7, 10 is not monotonic — it dips twice before the final rise — but the direction is clear: as schema complexity grew across the track, the number of tests climbed with it. The last cycle carries 67 percent more tests than the first, and the two cycles with the highest counts, compose-plan at 8 and interop-check at 10, are also among the more expensive runs at 65 s and 158 s respectively. Growth in test count is a better predictor of the upper outliers than growth in goals, which never moved at all.

### Defect-source pattern

Every defect in this sample was found either by a cycle's own tests or on a real demo. None was surfaced by the driver itself. That is a consistent and somewhat uncomfortable pattern: the harness that runs the cycles did not catch a single defect on its own, so the safety net in practice was the self-authored test suites plus real usage. Interop-check's two defects were caught by its own tests, which is also why that cycle ran longest — the extra tests were doing real work rather than padding. The pattern suggests that as long as the driver stays silent, defect detection depends entirely on how thorough each cycle's own tests are, which makes the 6-to-10 test-count growth meaningful rather than incidental.

### Limitation

This is a tiny sample: eight cycles, all on one machine, all collected under concurrent load, and all structured as two-goal prose units. No conclusion about scaling to larger work orders can be drawn from it. A cycle with three goals, a code-producing unit, or a heavier test surface might behave nothing like these eight, and the 51 s to 85 s core band is a property of this specific shape of work, not a general constant. The token figures for cycles 3 through 8 are visible-byte estimates rather than measured counts, because the shared live-usage log interleaves entries from other tracks and cannot be partitioned cleanly per cycle. The wall times and test counts are taken directly from the scoreboard and are reliable; the token estimates are directional only and should not be used for cost comparisons without a per-cycle usage capture.