# Wiring Guide

This guide explains how to wire organelles by type. A unit's declared inputs and outputs are its contract. The membrane enforces that contract. Wiring is not about making values available somehow; it is about matching declared TypeRefs exactly and ordering units so every required input is produced before it is consumed.

## Reading a unit's declared interface

Each declared input and output is a TypeRef. A TypeRef has two parts: a layer and a name. For example, Global/UserID and Domain/UserID share a name but not a layer; they are different types. Read every port as the pair of layer and name. If a unit declares an input of Global/Config, it expects a Global Config value. If it declares an output of Domain/Token, it produces a Domain Token value. Do not infer ports from function signatures, comments, or runtime behavior. The declaration is authoritative. Also note whether the input is required or optional and whether it accepts one driver or many. If that metadata is absent, treat inputs as required and single-driver by default.

## Matching rules

A wire from an output to an input is valid only when both TypeRefs have the same layer and the same name. Same name with different layers is a mismatch. Same layer with different names is a mismatch. There is no implicit rename, no implicit layer promotion, no implicit widening, and no implicit coercion. If a producer outputs Global/UserID and a consumer expects Domain/UserID, the membrane rejects the wire. The fix is either to change the producer's declared output, change the consumer's declared input, or insert an explicit adapter unit that declares the producer's TypeRef as an input and the consumer's TypeRef as an output. The adapter must be wired into the graph like any other unit; it is not a special exception. Direction also matters: wires go from an output to an input. Fan-out from one output to many inputs is usually allowed if each input accepts that TypeRef. Fan-in to one input from many outputs is not allowed unless the input is explicitly declared as multi-driver. Otherwise the second driver is a duplicate driver error.

## Ordering

Units are ordered topologically. A unit runs after every unit that produces one of its inputs. Declaration order, file order, and registration order do not determine execution order. If two units have no dependency between them, either order is valid, but the runtime should use a stable deterministic tie-breaker so repeated runs produce the same order. A dependency cycle is invalid unless it is broken by an explicit state, buffer, or feedback unit whose interface makes the cycle acyclic. Do not rely on runtime scheduling to hide a missing dependency.

## Pre-run validation

Before a wired graph runs, validate it. For every unit, inspect each declared input. If a required input has no incoming wire, report an unwired input. The report should name the unit, the input's layer and name, and whether the input was required or optional. If an optional input has no wire, that is not an error unless the unit's contract says otherwise. For every input, collect all incoming wires. If more than one wire enters an input that is not declared multi-driver, report a duplicate driver. The report should name the input's unit and TypeRef, plus every driver unit and output TypeRef involved. Also check that every wire connects an output to an input with identical layer and name. Do not wait for runtime to discover these problems; they are graph-shape errors and should be caught before run.

## Layer discipline

Layers are boundaries, not labels. A TypeRef's layer defines what a unit is allowed to see and what it is allowed to expose. A Domain organelle may declare Domain inputs and outputs. It may also declare specific Global inputs if it genuinely needs them. It must not silently consume Global types that it did not declare. If a Domain organelle reads a Global configuration value without declaring a Global input for it, the membrane should reject the graph or the unit's activation. The correct fix is to add the Global input to the unit's declaration and wire it explicitly. Similarly, a Domain output cannot be used where a Global input is expected unless an explicit adapter or promotion unit is wired between them. Do not assume that a Global value is ambient and always available; availability still requires a declared input and a wire. Do not assume that a Domain value is automatically safe to expose as Global; exposure requires an explicit output and an explicit wire to a Global-accepting consumer.

## Debugging a membrane rejection

A membrane rejection is an interface error at a specific boundary. Start by finding which unit rejected the wire. Rejection messages should identify the unit, the port direction, the expected TypeRef, and the offered TypeRef. If the message says an input rejected an output, focus on the consumer unit. If it says an output was rejected, focus on the producer or the target consumer. Then compare the TypeRefs.

First, compare layers. If the layers differ, the wire crosses a layer boundary without an adapter. Decide whether the producer should output the consumer's layer, whether the consumer should accept the producer's layer, or whether an explicit adapter unit is required. Do not force the wire.

Second, compare names. If the names differ, check for typos, version mismatches, or a source that produces a different concept. There is no implicit rename. Fix the declaration or insert an adapter.

Third, check declaration. Does the consumer actually declare the input it is trying to receive? Does the producer actually declare the output it is trying to send? If the consumer is a Domain organelle consuming a Global type, confirm that the Global type is declared as an input. If it is not, that is a layer discipline violation, not just a wiring mistake.

Fourth, check graph shape. Is the input already driven by another output? If so, remove the extra wire or use a declared multi-driver input. Is the input unwired? If so, add a wire from a producer with the same layer and name, and ensure that producer runs earlier. Is there a cycle? If so, break it with an explicit feedback or state unit.

Finally, re-read the rejection report against the graph. A useful rejection report answers four questions: which unit rejected, which port rejected, which layer and name were expected, and which layer and name were offered. If any of those are unclear, fix the diagnostics before guessing at the graph.

## Pre-run checklist

For each unit, list every declared input and output as layer plus name. For each required input, confirm exactly one driver unless the input is declared multi-driver. For each wire, confirm the output and input have identical layer and name. For each unit, confirm every input is produced by a unit that runs earlier, and confirm there are no cycles. For each Domain organelle, confirm it does not consume any Global type that is absent from its declared inputs. For each membrane rejection, resolve the layer or name mismatch by changing a declaration or adding an explicit adapter; do not bypass the membrane. When all of these checks pass, the graph is wired according to type and ready to run.