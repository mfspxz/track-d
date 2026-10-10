# Bridge Limits

This document states the hard limits of the bridge. It is written to prevent the bridge from being mistaken for something larger than it is. The bridge is a transport adapter. It is not a factory, not a compiler, not a validator, and not a semantic translator.

## The factory shape is fixed and Rust

The factory assembly is hardcoded Rust. It emits Rust organelles. It does not emit Python CLIs, and it does not emit arbitrary artifacts. This is the factory's shape, and the bridge cannot change it. The bridge cannot make the factory build things outside its Rust-organelle shape. If a caller asks for an artifact that is not a Rust organelle, the bridge cannot cause the factory to produce that artifact. The factory will still do what it is built to do, which is assemble Rust organelles.

## The bridge does not validate factory suitability

The bridge does not validate that a work order is factory-suitable. It is not a gatekeeper for semantic fit. A Python CLI work order will be accepted and will produce a Rust organelle that does not satisfy it. The bridge may transport that work order successfully because transport success is not the same as semantic success. Acceptance means the bridge has taken the request and passed it along according to its transport rules. It does not mean the factory can fulfill the request as written, and it does not mean the resulting artifact will match the caller's intent.

This distinction matters. Callers must not read a successful submission as proof that their work order describes something the factory can actually build. If suitability checking is required, it must happen before the bridge, in a layer that understands the factory's Rust-organelle domain and compares that domain against the work order. The bridge will not perform that comparison.

## The bridge never invents factory capabilities

The bridge never invents factory capabilities. It does not add assembler logic, does not infer missing build steps, does not synthesize new organelle types, and does not expand the set of artifacts the factory can produce. Whatever the factory can do is the limit of what the bridge can expose. If the factory cannot build something, the bridge cannot make it buildable. If the factory has no capability for a requested behavior, the bridge cannot create that capability by translating, wrapping, or reinterpreting the request.

The bridge can move a request. It cannot manufacture an answer. The capability boundary belongs to the factory, and the bridge inherits that boundary exactly.

## Build execution is asynchronous

Build execution is asynchronous. A submission returns 202 Accepted. That response is a receipt, not a completed build. The caller must poll for results. The bridge does not turn the factory into a synchronous system. A 202 means the request has been accepted for processing; it does not mean the build has finished, succeeded, or produced a usable artifact. Clients should expect to poll for status and retrieve results when the factory reports them.

Because execution is asynchronous, callers must handle pending, running, succeeded, and failed states. They must also handle the possibility that the factory takes time, reports an error later, or produces an artifact that does not satisfy the original work order. The bridge transports those states. It does not remove them.

## The bridge is a transport adapter, not a semantic translator

The bridge is a transport adapter, not a semantic translator. It moves representations between systems. It can carry a work order to the factory, return the factory's acceptance receipt, expose build status, and make artifact references available. It does not translate meaning. It does not convert a Python CLI requirement into a Rust organelle requirement. It does not know whether a Rust organelle satisfies a Python CLI work order. It does not reconcile different vocabularies, artifact models, or intent.

Transport-level mapping is not semantic translation. A field may be renamed, a route may be selected, and a payload may be relayed, but the bridge does not understand the domain deeply enough to guarantee that the meaning survives. That is by design. The bridge should not be used as the place where semantic correctness is enforced. If semantic correctness matters, it must be established by the systems that author and evaluate the work order, not by the bridge.

## What the bridge is actually good for

The bridge is good for moving already-suitable Rust-organelle work orders to the factory and returning the factory's asynchronous results. It is good for providing a stable transport boundary so callers do not need to know the factory's internal submission details. It is good for accepting work orders, returning 202 receipts, exposing pollable status, and making artifact references retrievable. It is good for deterministic transport behavior, consistent routing, and clear separation between the caller and the factory.

The bridge is not good for validating factory suitability, translating between artifact domains, inventing capabilities, making asynchronous builds synchronous, or guaranteeing that a produced artifact satisfies the original request. Those are outside its limits. Used within them, the bridge is a reliable transport adapter for the factory's Rust-organelle world. Used outside them, it will faithfully transport requests that the factory cannot satisfy.