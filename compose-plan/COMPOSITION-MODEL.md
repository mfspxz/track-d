# Composition Model

This document describes how factory composition works in the organelle composer, as implemented in `~/workspace/organelle/composer/src/lib.rs`. It explains the lifecycle of a composition — how a scope is created, how organelles are registered and wired, how the wired graph is executed, and what the resulting receipt proves. It also covers the fractal property that lets a composition stand in for any other organelle, and the points at which composition can fail.

## Creating the composition scope

Composition begins with the composer constructor, which takes a name and a layer. The name identifies the composition for diagnostics, receipts, and nesting; the layer places it within the wider factory topology and determines the boundaries it may reach across. Calling the constructor does not run anything and does not resolve any organelles — it establishes an empty, named scope into which participants are added and against which wiring is later validated. Everything downstream of this call is scoped to this one composition, which keeps the plan for any given scope addressable as a single unit.

## Registering organelles

Once the scope exists, organelles are registered with the add operation. Registration takes a boxed organelle — a value that satisfies the organelle contract — and installs it into the composition under its identity. Because the organelle arrives boxed, the composer holds it behind a uniform interface and does not need to know its concrete type. Boxed organelles are the unit of composition: each one is an independently executable participant with its own membrane, its own internal logic, and its own typed inputs and outputs. Registration is additive and order-independent in the sense that the graph is not formed here; it only establishes the set of participants available to be wired.

## Wiring by type

The wire operation connects one registered organelle's output to another's input. Connections are made by TypeRef rather than by name or positional index, meaning that a wire is accepted only when the source's output type matches the target's input type as declared in the type reference. This is the central design commitment of the composer: the graph's edges are typed, so the shape of the plan is checked against the shape of the data that will flow through it. Wiring is a separate step from registration so that a composition can be assembled incrementally and its edges can be established against a partially built graph. No data moves during wiring; the result is a declared plan, not an execution.

## Executing the wired graph

Execution is driven by the run operation. When run is called, the composer traverses the wired graph and executes each participating organelle through the standard organelle lifecycle: membrane-in, then the organelle's own execute step, then membrane-out. The membrane is the boundary that mediates between the graph and the organelle's interior — it admits the typed input, hands control to the organelle's logic, and releases the typed output back to the graph, where it becomes available to whatever downstream input it was wired to. Because edges are typed, the outputs produced during membrane-out are the same shapes the receiving membranes expect during membrane-in. The traversal walks the graph in dependency order so that each organelle runs only once its inputs have been produced, and it completes when every reachable participant has run. Run returns a CompositionReceipt describing what happened.

## What the receipt proves

The CompositionReceipt is the evidence artifact for an execution. It records the units that ran, so the set of participants actually exercised by the traversal is explicit rather than assumed. It carries a plan hash, which commits to the structure that was executed — the participants, the typed edges, and the identity of the composition — so that a receipt can be compared against another run or against a pinned expectation. And it records the results of the tests associated with the run, establishing whether the behavior observed matches the behavior required. Together these fields answer three questions: what ran, against which plan, and with what outcome. A receipt is therefore a verifiable claim about a specific execution, not merely a log line; it ties a concrete result back to a deterministic plan identity.

## The fractal property

A composition is itself an organelle. The Composed type implements the Organelle contract, which means a completed composition exposes the same interface — its own typed inputs, outputs, and membrane — as any single organelle. Consequently, a composition can be passed to add on a larger composer exactly as a leaf organelle would be, and it can be wired by TypeRef into that larger graph. The larger composition then sees only the assembled boundary of the inner one: its inputs are the inner graph's unbound inputs, its outputs are the inner graph's unbound outputs, and its internals are opaque. This is the fractal property. It means composition is recursive without special cases: a factory is built from organelles, a larger factory is built from factories, and the same wiring, execution, and receipt machinery applies at every scale. Nesting depth becomes a structural choice rather than a separate mechanism.

## Where composition can fail

Composition can fail, and the failure modes are worth distinguishing because they surface at different stages and carry different meanings.

An unwired input is a structural failure. If an organelle in the graph declares an input that no edge satisfies, the plan is incomplete: during traversal there is nothing to produce the value that input expects. This is a defect in the shape of the composition, and it is detectable from the plan itself before execution rather than from the behavior of any single participant. It means the graph as drawn cannot supply every membrane.

A type mismatch at wire time is a failure of the declaration itself. When the source's output type and the target's input type do not agree per their TypeRefs, the wire is rejected and no edge is created. This is a deliberate fail-fast: the composer refuses to record an edge that would deliver the wrong shape of data at run time. The failure occurs while the plan is being assembled, which is the cheapest possible moment to catch it, and it prevents a malformed graph from ever reaching execution.

A membrane rejection is a runtime failure. Even on a correctly wired graph, an organelle's membrane may refuse the input it is handed during membrane-in, or it may refuse to release an output during membrane-out, because its internal preconditions are not met by the data it received. This failure belongs to the organelle's own semantics rather than to the graph's structure: the plan was well-formed and the types matched, but the participant declined to proceed. Membrane rejection is the point at which a well-composed factory can still fail on its inputs, and it is exactly the boundary at which the receipt's recorded results become meaningful — the run has reached a participant that could not complete.

These three modes correspond to the three layers of the model: the graph's completeness, the graph's typing, and the participants' behavior. The design places each check as early as it can be made — completeness and typing against the plan, behavior against execution — so that structural errors are caught before anything runs, and only genuine runtime conditions remain for execution to discover.