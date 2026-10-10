# TRAIT-CAPABILITIES.md

## Scope and status

This report describes the capabilities exposed by the Organelle trait defined in the core library of the organelle workspace. It is a capability report, not a design proposal: it records what the trait currently requires, what it provides by default, and where the boundary between trait and implementor falls. The trait is treated here as the work order it effectively is, since every organelle in the system is an implementor of it, and the shape of the trait is what determines what any composer may assume.

## The required methods

Six methods are required of every implementor. Together they describe an organelle completely enough for a composer to place it, classify it, wire it, and run it.

Name is the identity method. It returns the stable label by which the organelle is known to the composer, to logs, and to error reports. Because composition nests, the name is what makes a nested organelle addressable rather than anonymous; a Composed that refuses to name its children cannot report which child failed.

Layer is the placement method. It reports which stratum of the system the organelle belongs to, using the Layer type described below. Placement is what lets the composer decide whether an organelle may be invoked from a given context, and it is the basis on which domain-level organelles are kept distinct from global and client-level ones.

Mutation class is the classification method. It returns a MutationClass value that states what kind of change the organelle is capable of producing, and therefore how it must be sequenced relative to other organelles. This is the method that makes deterministic ordering possible: two organelles with the same mutation class are interchangeable in ordering terms, and those with differing classes are not, because purity and side effect are not the same thing.

Inputs and outputs are the interface methods. Inputs declares the shape of what the organelle expects to receive, and outputs declares the shape of what it promises to yield, both expressed through TypeRef. These are declarations rather than validations; they exist so that a composer can check adjacency without invoking anything, and so that a mismatch is discoverable before execution rather than during it.

Execute is the behavior method. It is the point at which the organelle is actually run against a particular TypedValue input and produces either a TypedValue output or an OrganelleError. Execute is the only required method with observable effect, and the trait deliberately makes no promise about how it achieves that effect.

## The defaulted membrane methods

The trait supplies three methods with default implementations, and these defaults constitute the membrane. Membrane returns the organelle's membrane description, the declarative boundary that governs how values cross into and out of an organelle. Validate outputs checks a produced TypedValue against the organelle's declared outputs and either accepts it or yields an error. Run is the orchestrator: it invokes the membrane on entry, calls execute, and invokes the membrane again on the produced value before returning.

The pipeline that run defines is therefore membrane-in, execute, membrane-out. Inbound crossing is validated against expectation, the body runs, and outbound crossing is validated against promise. This ordering matters for what the trait guarantees. A value that reaches execute has already passed the inbound membrane, and a value that leaves run has already passed the outbound membrane, so an implementor that writes only execute still gets a checked boundary for free. Implementors that need a stricter or more specialized boundary override the membrane methods; implementors that are content with the default boundary inherit it and write only execute.

## Supporting types

Layer distinguishes Global, Domain, and Client. Global is the widest stratum, shared across the whole system; Domain is the middle stratum, scoped to a coherent area of concern; Client is the narrowest, scoped to a particular caller or surface. The distinction is placement, not permission, but it is what makes placement decisions checkable.

MutationClass carries the compose operation, which is the rule by which two mutation classes combine into the class of their composition. Composition of a pure operation with a pure operation yields a pure operation; introducing a mutating component yields a mutating composition. This is what allows a composed organelle to report a truthful mutation class without re-deriving it from its body.

Valence has two cases, Positive and Negative, and expresses the directional character of an organelle's effect: whether it contributes or withdraws, produces or consumes. It is a coarse property, but it is the property that lets the composer reason about balance across a composition.

TypeRef is the reference form of a type. It is what inputs and outputs carry, so that interface declarations remain inspectable without instantiating values. TypedValue is the value form: a type reference paired with an actual value. The distinction between the two is what allows the composer to reason about an organelle before running it and to check what it produced after running it.

OrganelleError is the failure vocabulary. Its variants are the trait's account of what can go wrong: errors arising from crossing a membrane, errors arising from a mismatch between declared and produced shape, errors arising from the body itself, and errors arising from composition when a nested organelle fails. The trait does not specify the full variant set here, but the important property is that failure is typed and reportable rather than a bare panic or an untyped exception.

## Composed as the fractal

Composed is the type that closes the recursion. It is a composition of organelles that is itself an organelle: it implements the same trait, exposes the same required methods, inherits the same defaulted membrane pipeline, and can therefore be nested inside another composition without special handling. Its name is its own, its layer is a placement decision, its mutation class is derived through MutationClass compose over its children, its inputs and outputs are its declared boundary, and its execute is the orchestration of its children. Nothing in the trait treats a Composed differently from a leaf, which is precisely the fractal property: composition is uniform, and depth is not a special case. A composition of compositions is still just an organelle.

## What the trait guarantees, and what it leaves open

To the composer, the trait guarantees a uniform surface. Every organelle can be named, placed, classified, typed at both ends, and run; every organelle has a membrane pipeline whose default implementation validates inbound and outbound values; every organelle reports its own failure in a typed form; and every organelle, including a composition, can be treated identically to a leaf. Ordering can be reasoned about from mutation class, adjacency can be reasoned about from input and output type references, and nesting can be reasoned about without special cases.

To the implementor, the trait leaves the substance. It does not say how execute achieves its effect, whether the effect is pure or side-effecting beyond what mutation class declares, how an organelle is scheduled, where its state lives, or how it is persisted. It does not force a custom membrane: the defaults are usable as-is, and overriding them is an option rather than an obligation. It does not derive input and output declarations automatically. And it does not police the truthfulness of the declarations an implementor makes: an organelle that under-reports its mutation class or misdeclares its outputs is not prevented by the trait, only checked at the membrane for the output case. The contract is therefore strong on shape and weak on sincerity, which is the intended division: the trait makes composition tractable, and the implementor remains responsible for the accuracy of what the trait is told.