# Implementation Guide: Adding a New Organelle

This guide describes how to implement the Organelle trait for a new organelle. The running example is a word-counter, but the steps apply to any organelle in the runtime. The goal is to add a unit that composes cleanly with the existing TypeRef, TypedValue, membrane, run, Valence, and Composed machinery without breaking determinism or resource limits.

## 1. Choose identity: name, layer, and mutation_class

Start by choosing a stable name. The name is the registry identity and appears in diagnostics, so make it descriptive, unique, and unlikely to change. Use lowercase snake case for consistency. For a word-counter, word_counter is a reasonable name.

Choose the layer according to the organelle’s architectural role. A word-counter is usually a transform because it converts one representation into another. Other layers may include input, filter, aggregate, output, or utility depending on the runtime’s existing taxonomy. The layer affects dependency direction and scheduling assumptions, so pick the narrowest accurate layer.

Choose mutation_class according to the organelle’s effect profile. A pure organelle has no side effects and returns the same outputs for the same inputs. A read-only organelle may read external state but does not mutate it. A mutating organelle changes owned state. An effectful organelle writes to IO or shared state. The declared class must match actual behavior. A pure word-counter that only reads its input and returns a count should be declared pure. If it caches counts in shared memory, it is no longer pure and must be declared accordingly.

## 2. Declare inputs and outputs as TypeRef

Every input and output must be represented as a TypeRef. Inputs are usually ordered. Outputs are also ordered unless the runtime uses named ports. A TypeRef describes the type identity and any schema constraints. Use the narrowest type that accepts the intended data, because Composed wires by type and the membrane checks type conformance.

For the word-counter, declare one input: a Text TypeRef. Declare outputs based on what execute will actually return. If the organelle returns only a count, declare one Count TypeRef. If it also returns the token list, declare a second Words TypeRef, typically an array of Text. Never declare fewer outputs than execute can produce, and never return a value whose type is not declared.

Keep input and output order stable. If the runtime wires positionally, order is part of the contract. If the runtime supports named ports, use clear names and still keep declarations explicit. Optional inputs must be declared as optional; do not leave them out and expect the membrane to infer them.

## 3. Implement execute

The execute method receives resolved inputs as TypedValue values and returns TypedValue outputs or an error. It must not return Valence. Valence is decided later by run. execute is responsible for the organelle’s actual work, not for the membrane’s gatekeeping.

Validate inputs defensively even if run or the membrane should have already checked them. If the input count is wrong, return an arity error. If a value has the wrong type, return TypeMismatch. For the word-counter, confirm there is exactly one input, confirm it is a Text value, extract the string, split it into tokens, count the tokens, and return the count as a Count TypedValue.

Return only declared outputs and return them in declared order. If the organelle returns multiple outputs, each TypedValue must match its corresponding TypeRef. If an output is optional, return absence according to the runtime convention rather than returning a null or a value of a different type. Do not mutate shared state unless mutation_class permits it and proper synchronization is in place. For pure organelles, keep execute deterministic and free of side effects.

## 4. Override membrane only for domain validation

The default membrane checks arity and type conformance. It runs before execute and rejects inputs that do not match the declared contract. Override the membrane only when validation goes beyond type checks.

Domain validation includes rules such as non-empty text, maximum length, numeric range, cross-input consistency, referential integrity, permission checks, and state preconditions. These are rules that cannot be expressed by TypeRef alone. For a word-counter, override the membrane if empty or whitespace-only text is invalid for the domain. If empty text should simply produce a count of zero, do not override the membrane; let execute handle it.

When overriding the membrane, run the default arity and type checks first, then add the domain checks. Return a membrane rejection with a precise reason. Do not perform business logic or cause side effects in the membrane. The membrane is a gate, not a worker. Avoid duplicating expensive computation between membrane and execute; if both need the same derived value, factor it into a shared helper, but keep the acceptance decision separate from output production.

## 5. How Valence is decided by run

Valence is assigned by run, not by execute and not by the membrane. execute returns values or errors. The membrane returns accept or reject. run composes those results into the final Valence according to the runtime’s policy.

If the membrane rejects, execute is skipped and Valence reflects the rejection, typically zero, negative, or a rejected classification. If execute returns an error, Valence reflects failure. If execute succeeds, run validates that the returned TypedValues match the declared outputs. Only after that validation does run assign positive success Valence. If output validation fails, run converts the failure to TypeMismatch and assigns non-success Valence.

Do not try to encode Valence inside an output field. Do not return a special Valence TypedValue. Use errors for failure and let run classify the outcome. For the word-counter, a successful Text to Count execution yields success Valence. A membrane rejection for empty text yields rejection Valence and no count. An internal overflow or malformed input yields failure Valence.

## 6. How Composed wires organelles by type

Composed builds edges by matching output TypeRefs to input TypeRefs. It does not primarily wire by organelle name or by output name unless explicit port mapping is provided. Compatibility is determined by type identity and schema. Exact match is the safest assumption. If the runtime supports subtyping or coercion, use it deliberately and document it; do not assume implicit coercion between unrelated types.

Arity must match. If an input expects one Text, Composed must supply exactly one Text from upstream. If multiple upstream outputs share the same TypeRef, an explicit mapping is required to avoid ambiguity. Unmatched required inputs make the composition invalid. Unmatched optional inputs may be omitted if the runtime supports optional ports. Unmatched outputs may be dropped only if the composition policy allows it.

For the word-counter, an upstream text-source declares output Text. Composed connects that Text to the word-counter’s Text input. The word-counter’s Count output can connect to a downstream aggregator input Count. If the word-counter secretly returns Words but never declares Words, Composed cannot wire it and reports TypeMismatch.

## 7. Common pitfalls and how to avoid them

TypeMismatch from undeclared outputs occurs when execute returns a TypedValue whose type is not in the output declaration. Always add every returned type to the declaration. If a richer value is needed, wrap it in a declared type or add a new TypeRef. Never rely on Composed or run to infer an undeclared output.

Forgetting Send and Sync is a common failure. The Organelle trait typically requires Send and Sync so run can execute across threads. Ensure every field, dependency, and captured value is Send and Sync. Avoid Rc, RefCell, raw pointers, and non-thread-safe interior mutability. Use Arc and Mutex or the runtime’s approved synchronization primitives when shared state is required and mutation_class permits it.

Membrane rejecting on arity happens when the composition supplies the wrong number of inputs or when an override forgets to preserve the default arity check. If you override the membrane, keep the arity and type checks intact before adding domain rules. If you do not override, ensure the composition supplies exactly the declared number of inputs. Optional inputs must be declared as optional, not left missing.

Declaring the wrong mutation_class breaks scheduling and determinism. A pure organelle that writes shared state can be run concurrently and corrupt state. A mutating organelle declared pure may be duplicated or reordered incorrectly. Match the class to actual effects and update it if behavior changes.

Hiding validation in execute obscures the contract. If a failure is a predictable domain precondition, put it in the membrane so run can skip execute and classify Valence correctly. Use execute errors for unexpected runtime failures, not for routine domain rejection.

Returning outputs in the wrong order can miswire downstream organelles. Return declared order. If the runtime supports named ports, use them and still return values consistently. Ignoring empty or edge inputs can cause panics or invalid counts. Decide whether empty input is valid. If invalid, reject in the membrane. If valid, handle it in execute and return a well-typed result.

Assuming coercion between types is dangerous. Do not rely on automatic conversion from Text to Count or Count to Text. Declare and return the exact TypeRef expected downstream. Over-validating in the membrane can also cause problems. The membrane should be fast and side-effect free. Move heavy computation to execute and avoid duplicate validation that can become inconsistent if state changes between membrane and execute.

## 8. Word-counter checklist

Use name word_counter, layer transform, and mutation_class pure. Declare one input: Text. Declare one output: Count, or Count plus Words if the token list is required and declared. Implement execute to validate input shape, tokenize on whitespace, count tokens, and return Count in the declared position. Do not override the membrane if empty text is valid and yields zero. Override the membrane if empty or whitespace-only text is invalid, rejecting with a clear domain reason while preserving default arity and type checks.

Let run assign Valence. A valid Count yields success Valence. A membrane rejection yields rejection Valence. An error or output mismatch yields failure Valence. Wire upstream Text to word_counter Text and word_counter Count to downstream Count input. Do not emit undeclared types. Ensure all fields are Send and Sync. If the organelle caches counts, use thread-safe structures and adjust mutation_class accordingly.

## 9. Final review before registering

Confirm that name, layer, and mutation_class are accurate and documented. Confirm that every input and output has a TypeRef. Confirm that execute returns only declared outputs in declared order. Confirm that any membrane override performs default checks plus domain validation only. Confirm that Valence is left to run. Confirm that Composed wiring is type-compatible and arity-correct. Confirm that the organelle is Send and Sync and matches its mutation_class. Confirm that edge cases, empty inputs, and error paths are tested. Confirm that deterministic behavior is preserved for pure classes. Once these checks pass, the organelle is ready to register and pin.