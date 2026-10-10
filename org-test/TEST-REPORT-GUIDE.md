# Reading Factory Test Reports

## What this guide covers

A factory run leaves behind three kinds of evidence, and each answers a different question. The raw runner output answers *why*. The counts file answers *what*. The composition receipt answers *where and under what inputs*. Reading a report well means knowing which of the three you are looking at, and refusing to let one of them answer a question it cannot.

The most common mistake in this system is treating a green fragment as a green run. A single "test result: ok" line, a receipt tail that ends cleanly, or an exit code of zero can all coexist with a run that executed zero tests. Everything below is written to prevent that specific misreading.

## The three pieces of evidence

The first is the runner's output, the stream produced by the test command. It is complete but transient; it exists in full only while the run is happening, and afterwards only if something captured it.

The second is the counts file, conventionally test_results.json. It holds the machine-readable tally for the unit: how many tests passed, how many failed, how many were ignored, how many were filtered out. It is small, it is structured, and it is the authority on *whether* something failed. It is not the authority on *why*.

The third is the composition receipt. It records how the unit was assembled and run: the worktree or checkout it ran in, the revision, the pinned prompt, the resource envelope, and a bounded excerpt of the runner's output called test_output_tail. The receipt is the authority on *where the failure lives* and is usually the only place in the archive that points at a specific worktree.

When these three disagree, resolve it in this order: the counts file governs the pass/fail verdict, the raw output governs the explanation, and the receipt governs the location and inputs. If counts and tail appear to describe different runs, stop interpreting and re-run; you are looking at a capture mismatch, not a test result.

## Reading cargo test output line by line

### Per-binary announcements

The output is not one stream about one program. It is a sequence of announcements, each followed by a small independent test run. Each announcement looks like "Running unittests src/lib.rs" or "Running tests/integration_name.rs", followed by the path of the compiled test binary in the target directory, usually something with a hash suffix. Between them you also see compile lines, "Compiling", "Finished", and doc-test announcements for each documented crate.

The consequence is that a test binary is the unit of reporting, not the run. Every announcement that was followed by a binary execution produces its own "running N tests" line and its own result line. A full run of a modest workspace routinely produces four to eight result lines. If you see one, you are looking at a fragment.

### The "running N tests" line

This line appears once per test binary, immediately after that binary starts. It states how many tests that binary intends to run. Summing these lines across the output gives the total number of tests the run actually attempted. This is the number you compare against your expectation.

"running 0 tests" is a normal and frequent line. Binaries that contain no tests still print it. A workspace where every binary prints zero is a run that proved nothing, however clean it looks.

### Per-test lines

Each test reports its own outcome as it finishes: the test's path with the trailing marker "ok", "FAILED", or "ignored". Ignored tests often carry a reason after the marker, separated by a comma, which is usually the text of the ignore attribute or the filtering convention that excluded them. Some harnesses append a duration to passing tests. A test that never appears on its own line either never ran or was filtered out before execution.

The per-test lines are the only place where you learn *which* test failed by name. Read them for names, not for the verdict.

### Result lines

Each test binary ends with a single result line of the form "test result: ok. X passed; Y failed; Z ignored", sometimes extended with measured tests and filtered-out counts. "ok" on this line means exactly one thing: that binary had zero failures. It says nothing about ignored tests, nothing about filtered tests, and nothing about the other binaries in the run.

This is the single most misquoted line in the format. One "test result: ok" is one binary's verdict.

### The failure block

When a test fails, the harness prints a block near the end of that binary's output: a "failures:" heading, then each failed test's name with its panic message and, usually, the file and line of the assertion. Then a second "failures:" heading repeats the failed names as a bare list, which is convenient for copy and paste. This is the material you actually debug from.

### Non-test lines

Compile warnings and compile errors appear in the same stream and are easy to mistake for test output. Warnings change nothing about the verdict; they do not fail a run by themselves and they do not set a nonzero exit status. Errors do: an error that prevents a test binary from being compiled means that binary never announced itself, never printed a "running N tests" line, and never printed a result line. A run that ends with a compile error has tested only the binaries that compiled before it, which may be none.

## The summary counts and what each one means

Passed and failed are the two that matter for the verdict, and failed is the one to look at first when the counts file reports it above zero.

Ignored is the count of tests the harness saw but deliberately skipped, normally because of an ignore attribute. It is not a pass. A run whose passed count is zero and whose ignored count equals its total is a run where nothing was checked.

Filtered out is a different mechanism with the same effect: the test was excluded by a name filter or an exclusion pattern before it was ever considered. Ignored tests still exist in the binary; filtered-out tests were excluded by the invocation. Both produce green output and neither produces evidence. When filtered out equals the total, ask who supplied the filter, because a filter that matches nothing is silent about having matched nothing.

Measured tests, where they appear, are benchmark-style runs and are not part of the pass/fail verdict.

## test_output_tail: what it contains and what is truncated

test_output_tail is a bounded excerpt of the runner's captured output, stored inside the composition receipt so the receipt remains self-contained without carrying the entire stream. It is a *tail*: the end of the stream, truncated from the front, by a byte budget rather than by a line or by anything semantic.

Because it is taken from the end, it usually contains the most interpretable material: the last result lines, the failure block with panic messages, and any final "error: could not compile" line. That is why the tail is chosen, and it is a good default. It is still a tail.

What is lost is everything before the truncation point. That includes the "Running ..." announcements for the binaries that ran early, their "running N tests" lines, any compile warnings and most compile diagnostics, and — critically — any *earlier* failure in a run that had more than one. If a run had failures in two binaries, the tail may show only the later one and you will wrongly believe there was a single failure site.

Three habits follow from this. First, never conclude that a whole run passed from a tail that shows one "test result: ok"; it may be showing only the last binary, with several earlier binaries invisible. Second, a tail that ends mid-line is normal truncation and must not be read as a corrupt or failed output. Third, when the tail and the counts disagree about the number of failures, the tail is the incomplete one, because it is the one that was truncated by construction.

The tail is at its most useful as a fast classifier: does it end in a result line, a failure block, or a compile error? Those three shapes route you to three different next steps.

## Telling a unit-test failure from an assembly-integration failure

Unit tests run inside the crate's own test binaries. They are announced with "Running unittests" and a source file inside the crate, and the compiled binary lives under the target directory with a hash. They see the crate through its own visibility rules, including private items. A failure here means the logic inside a component is wrong, or the test asserting it is wrong.

Integration tests are separate crates living under the tests directory. They are announced with "Running tests/" and their own file name, compiled as their own binaries, and they exercise the built artifact through its public interface only. A failure here means the assembled pieces do not behave together the way the artifact's public surface promises. This is the assembly-integration failure.

Documentation tests are a third category, announced under "Doc-tests" for each documented crate. They compile and run the examples embedded in documentation. A failure here is usually a stale example, an example that no longer compiles against the current interface, or an example whose output no longer matches. It is an integration failure against the published surface.

Two practical rules for classification. The evidence is the nearest preceding "Running ..." announcement for the failing test; if the tail does not include it, the tail cannot classify the failure on its own and you must re-run to see the announcement. And a failure to compile or link the integration harness is itself an assembly-integration failure, even though no test assertion ever executed: the assembly step failed before any test could run.

Names are suggestive but not proof. A test living in a unit binary is a unit test no matter what it is called, and a test living under the integration directory is an integration test even if it only calls one function. Classify by the binary that reported it, not by the test's name.

## When test_results.json says failed is greater than zero

Work in this order, and do not skip to debugging.

Read the counts first, so you know the scale. One failure and a dozen failures call for different responses: a single failure is a targeted defect, a dozen is more likely a broken assembly step, a changed interface, or a missing fixture.

Read the receipt's test_output_tail next, for the failure text — the panic message and the failing test's name. If the tail shows a compile error rather than a failure block, the "failed" count is a consequence of the build, and you debug the build.

Then identify the worktree from the receipt. The receipt names the checkout and revision the run executed in, and that is where you work. Debugging in your own checkout is a common and expensive error: your tree may not contain the failing code, or may contain a fix that was never in the run, which makes the failure unreproducible and the report look wrong.

Re-read the receipt for the specific failing step, not the aggregate job receipt. If the run had several steps, the aggregate may summarize counts that the failing step's own receipt contextualizes with the command, the filter, and the environment.

Then reproduce narrowly in that worktree. Re-run only the failing test binary rather than the whole suite, so the output is short enough to read without truncation. Disable fail-fast so all failures in that binary are reported instead of only the first. If the failure is timing-dependent or thread-dependent, re-run single-threaded. If the panic message is uninformative, re-run with the backtrace enabled so the panic location is legible.

Then classify the failure as one of three things, and say which. A regression is a real defect introduced by the change. An environment difference is a missing fixture, a wrong working directory, an absent service, or a path that only exists on the runner. A flake is a claim that requires evidence: a repeat run, ideally several, is that evidence. Do not assert flakiness from one observation.

Finally, fix the cause. Do not resolve a red count by ignoring the test, deleting it, loosening the assertion, or relaxing a threshold unless the unit assignment says so explicitly. Preserving existing work means preserving the tests too.

## Red flags

A run where every binary reports zero tests. The output is green, the counts show zero passed and zero failed, and nothing was verified. Look for a filename filter that matched nothing, tests excluded by a feature configuration, a workspace member that was silently not built, or a test module that is not reachable from the crate root.

A run where passed is zero and ignored equals the total. Every test the harness found was skipped by attributes or by convention. Green in name only.

A run where filtered out equals the total. Same outcome through the invocation rather than through the source. The filter is the suspect.

Compile warnings read as a pass. Warnings do not fail a run, and they do not test anything either. A tail full of warnings with no result line above it is not success; it is a report you have not finished reading.

A solitary "test result: ok" read as the run's verdict. There is one result line per binary. Count them.

A tail ending in a compile or link error with no result line at all. The binaries after that point never ran, and there may be several of them.

Counts that do not add up. If passed plus failed plus ignored is smaller than the sum of the "running N tests" numbers, some output was lost in capture or some binaries were skipped. Treat the totals as unreliable and re-run.

Counts and tail that disagree about how many failures there were. The tail is truncated; the counts are not. Trust the counts for scope.

An exit status that contradicts the counts — zero with failures, or nonzero with none. The exit status may be set by the wrapper around the test command rather than by the test command itself. Fall back to the explicit result lines and the counts file, and treat the contradiction as a reason to fetch raw output.

A pass that arrived suspiciously easily after a change: a test renamed out of a filter's way, an assertion weakened, a timeout lengthened, a sleep added. None of this is visible in any summary. When a previously failing unit goes green right after someone touched it, diff the worktree against its base before believing the green.

## A repeatable reading order

Read the counts file first and write down the four numbers. Confirm that the sum of the per-binary test counts matches; if it does not, get raw output before drawing any conclusion. Determine which binaries actually ran, using the "Running ..." announcements where available and the receipt's target list where not. If failures exist, find the failing test names and their panic text in the tail, and note whether the shape of the tail is a failure block, a result line, or a compile error. Classify each failure as unit, integration, or documentation, using the binary that reported it. Open the worktree named in the receipt, confirm the revision, re-run the narrowest reproducing command with fail-fast disabled, and only then start forming a hypothesis. Before declaring the unit healthy, re-check that a nonzero number of tests actually executed and that nothing was ignored or filtered away. The reading order is deterministic, and running it the same way every time is what makes two people looking at the same report reach the same conclusion.