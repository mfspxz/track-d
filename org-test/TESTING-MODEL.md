# TESTING-MODEL.md

## Purpose

This document describes how testing works in the factory, end to end: where tests come from, who runs them, what is recorded, and what the recorded results do and do not mean. It is written for anyone reading a unit receipt, a composition receipt, or a test_results.json file and trying to decide how much weight to put on a passing build.

## Two layers, two runs

Testing happens at two distinct layers, and each layer produces its own record.

At the first layer, every generated organelle ships with unit tests inside its own worktree. These tests are written by the worker that wrote the organelle, in the same working context, and they are committed alongside the code they exercise. When the worker finishes a unit, it runs those tests and records the outcome as a single boolean, test_pass, in the unit receipt. The receipt carries that boolean next to the identity of the unit, so the result is attributable to a specific organelle produced by a specific worker.

At the second layer, the composer assembles accepted units into an assembly and runs cargo test against the assembly as a whole. This run is not a re-run of the unit layer; it is a different run over a different artifact, with the units combined and linked the way the build actually intends to use them. The composer captures the trailing portion of the test output, test_output_tail, so the receipt carries direct evidence of what the run printed rather than only a derived verdict. A separate file, test_results.json, records the aggregate passed and failed counts from that run. Finally the composition receipt binds test_pass for the whole build, a single boolean summarizing whether the assembly-level run succeeded.

So there are two booleans, not one. The unit receipt answers "did this organelle's own tests pass in its own worktree?" The composition receipt answers "did the assembled build's test suite pass?" They can disagree, and the disagreement is itself informative: a unit that passes alone but fails once assembled points at an integration or interaction problem that the unit layer could not see. A unit that fails alone may never reach the assembly at all, depending on how the pipeline treats a false test_pass.

## What test_pass proves

Very little, stated precisely: it proves that the tests the builder wrote, as they exist in the artifact, ran to completion and contained no failing assertion in the environment where they ran. That is the entire claim. It is a statement about the relationship between two things the same builder produced — a program and a set of tests for that program — and about one execution of those tests at one point in time.

Three qualifications follow directly. The tests exist as written, so a small or trivial suite satisfies the claim as easily as a large one. The tests executed to completion, so the boolean is a statement about a run, not about the code in the abstract; a different environment, a different seed, or a different ordering could produce a different result, and test_pass records only the run that happened. And no assertion in that suite failed, which is a statement about assertions, not about behavior.

## What test_pass does not prove

It does not prove test quality. A suite that asserts nothing, or asserts that a function returns something, or asserts a tautology, passes and contributes the same boolean as a rigorous suite. Nothing in the pipeline measures the strength of the assertions, so test_pass cannot distinguish a suite that would catch a regression from one that would not.

It does not prove coverage. Nothing in the pipeline measures what fraction of the organelle's behavior the tests exercise. Code paths that no test touches cannot fail a test, and their absence from the suite is invisible in the boolean and in the aggregate counts.

It does not prove correctness, and it does not prove that the organelle does the right thing. The builder wrote the tests, and the builder also wrote the code. The tests encode the builder's understanding of what the code should do, which is the same understanding that produced the code. If that understanding is wrong, the code and the tests are wrong together, consistently, and the suite passes. Tests written by the same author as the artifact are claims about the artifact, not evidence against the author's own assumptions. Independence — a different author, an independently derived specification, or an external oracle — is what would turn a passing suite into corroboration, and independence is exactly what a single-worker unit does not provide.

The practical consequence is that test_pass is a filter, not a certificate. It can rule out a narrow class of failure modes: the code does not crash on the paths the tests take, and it does not contradict the builder's own stated expectations on those paths. It cannot confer confidence beyond what the tests actually assert, and it cannot tell you how far beyond that point the confidence should extend.

## Reading cargo output

The cargo test run at the assembly layer executes three kinds of tests, and cargo reports them in separate sections with separate summaries. Reading the output without distinguishing them leads to over- or under-counting.

Unit tests are compiled into the crate itself. They live in the same source files as the code they test, behind a test-only configuration attribute, and they run as part of the crate's own test binary. Cargo reports them under a "Running unittests" section, one entry per target, so a package with a library and a binary produces two such entries. Because they are inside the crate, unit tests can reach private items and internal state.

Integration tests are separate crates. Each file in the package's tests directory becomes its own crate, linked against the library the way any external consumer would link it. Cargo reports each one under a "Running tests/…" section named for the file. Integration tests can reach only the public API, which makes them the better evidence that the organelle is usable from outside itself, and the weaker evidence about its internals.

Doc tests are extracted from documentation comments and compiled and executed as small standalone programs. Cargo reports them under a "Doc-tests" section, and they run only for library targets. A doc test proves that the example in the documentation compiles and produces the stated result, which makes it a check on the accuracy of the documentation as much as on the code. It is also the category most often absent from generated output; a package that reports zero doc tests has not failed, but it has also contributed nothing to the aggregate.

The counts shown in each section summary are per-section. The aggregate passed and failed figures in test_results.json are the sum across all sections for the assembly run. The test_output_tail preserved on the receipt is the end of the combined output, which is where cargo prints the failing test names and the final totals; the tail is evidence of the run, while test_results.json is the machine-readable summary of it. Absence of a category — no integration tests, no doc tests — is absence of evidence, not evidence of absence, and should be read as a gap in the record rather than as a clean result.

## How to read the receipts

When reading either receipt, ask three questions. Which layers ran, and did the boolean come from the unit layer, the assembly layer, or both? What did the boolean actually cover — which kinds of tests contributed to it, and how were they counted? And who wrote the tests that produced it? For both layers described here, the answer to the last question is the same: the builders who wrote the code under test. The receipts are honest records of what was executed and what it printed. They are not independent validation, and they should not be presented or consumed as if they were.