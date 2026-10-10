# LINT-RULES.md

wo-lint is the static checker that validates work order specifications before they enter the factory. Its rules are intentionally narrow, deterministic, and structural, so that malformed work orders are rejected early rather than causing ambiguous execution later. Each rule below explains what the checker catches and why the invariant matters for ingestion.

## Sequential goal numbering starting at 1

This rule requires every numbered goal to appear in a contiguous sequence that begins at 1, with no skipped values, restarts, or out-of-order numbering. It catches work orders that jump from 1 to 3, start at 0, or otherwise present goals in an order that cannot be reliably indexed. Sequential numbering matters before factory ingest because downstream routing, traceability, and progress reporting depend on stable ordinal positions. When the sequence is broken, tooling cannot safely infer which goal is first, which goal follows another, or whether a goal is missing, and the resulting ambiguity can cause work to be assigned or verified against the wrong intent.

## Bracketed type tags on every goal line

This rule requires each goal line to carry exactly one bracketed type tag drawn from [inspect], [implement], [test], or [prose]. It catches goals that omit a tag, misspell a tag, or use an unsupported tag, which would otherwise leave the nature of the work implicit. The tag matters before factory ingest because it tells the factory what kind of action or evidence the goal expects: inspection, implementation, testing, or prose work. Without a valid tag, the system cannot deterministically classify the goal, route it to the correct worker or validation path, or verify that the appropriate kind of completion evidence has been supplied.

## Done-When line for every goal

This rule requires every goal to include a Done-When line that states the condition under which the goal is considered complete. It catches goals that define work but never define completion, leaving the factory to guess at acceptance criteria. The Done-When line matters before factory ingest because completion must be checkable rather than interpretive. Without it, a worker may finish activity without satisfying the intended outcome, reviewers may disagree about whether the goal is done, and automated or semi-automated ingest cannot produce a reliable completion signal.

## Non-empty objective section

This rule requires the objective section to be present and to contain meaningful content rather than only whitespace or a placeholder. It catches work orders that omit the objective entirely or supply an empty heading, which would leave the overall purpose of the unit undefined. A non-empty objective matters before factory ingest because the objective is the shared statement of what the work order is trying to achieve. If it is missing or empty, every downstream goal lacks a unifying rationale, and the factory cannot determine whether the proposed work is aligned with the requested outcome.

## Development rules section present

This rule requires the development rules section to exist, even when its contents are minimal. It catches work orders that omit the section altogether, which would strip away the explicit operating constraints that should govern the work. The development rules section matters before factory ingest because it carries the boundaries, constraints, and policies that workers must respect while executing goals. Without it, the factory has no declared place to look for limits such as preservation of existing work, reuse of the existing stack, deterministic behavior, and resource ceilings, making compliance harder to enforce.

## No duplicate goal numbers

This rule forbids two or more goals from sharing the same number. It catches copy-paste errors, numbering collisions, and accidental repeats that would make goal references ambiguous. Unique goal numbers matter before factory ingest because goals are addressed by number in plans, reviews, test evidence, and completion reports. If two goals share a number, a reference to that number no longer identifies a single unit of work, which breaks traceability and can cause evidence for one goal to be mistaken for evidence for another.

## Non-empty goal text

This rule requires each goal to contain actual descriptive text after its number and tag. It catches empty goals, placeholder goals, and goals that contain only whitespace or formatting artifacts. Non-empty goal text matters before factory ingest because a goal number and type tag alone do not describe any work to perform or inspect. Without substantive text, the factory cannot determine what must be done, cannot verify that a Done-When condition matches the goal, and cannot assign the goal to a worker with any confidence that the intended outcome has been communicated.