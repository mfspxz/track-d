# INTEROP-FAILURES.md

This catalog documents common failure modes when Rust and Python exchange JSON. Each mode names the observable symptom and the contract or validation change that prevents recurrence.

## Integers beyond 2^53 lose precision in JavaScript consumers

Symptom: A Rust service or Python process emits a large integer, such as a 64-bit identifier, and a downstream JavaScript consumer parses it as a number. JavaScript numbers cannot represent every integer above 2^53 exactly, so the received value is silently rounded or changed. The producer and intermediate services may see the correct value while the browser or Node.js consumer sees a different one, causing lookup failures or data corruption.

Fix: Treat integers above 2^53 as string values at any boundary that can reach JavaScript. Define the maximum safe integer range in the interchange contract, validate that range on both sides, and serialize larger values as decimal strings. In Rust, ensure the serializer does not rely on a numeric representation that cannot be round-tripped through JavaScript. In Python, explicitly convert large identifiers to strings before serialization. Add round-trip tests that pass a value above 2^53 through Rust, Python, and a JavaScript-compatible parser and assert exact equality.

## NaN and Infinity from Python are rejected by Rust

Symptom: Python's JSON encoder emits NaN, Infinity, or -Infinity by default. These tokens are not valid JSON, and a Rust consumer using serde_json rejects the document during parsing. The failure may appear only for rare data values, such as an unset measurement or a failed calculation, and can take down an otherwise healthy pipeline.

Fix: Disable non-finite float emission in Python by setting the JSON encoder to reject NaN and Infinity. Decide on a portable representation instead: omit the field, use null, or encode non-finite values as tagged strings with an explicit schema. On the Rust side, validate for non-finite values before serialization and reject documents that contain bare non-standard tokens. Add tests that feed NaN, positive infinity, and negative infinity through the Python producer and assert that the Rust consumer either accepts an agreed representation or fails with a clear validation error.

## Rust enum with data is shaped differently from Python's expectation

Symptom: A Rust enum that carries data serializes by default as an object with a single variant name as the key and the payload as the value, while the Python consumer expects a flat string or a different object shape. The Python side may raise a type error, silently ignore the payload, or misinterpret the variant name as a field. The bug often appears when an enum changes from a unit variant to a data-carrying variant, because the old shape was a plain string.

Fix: Choose one enum representation for the contract and enforce it on both sides. Options include an externally tagged object, an adjacently tagged object with explicit tag and content fields, an internally tagged object, or an untagged shape. Configure Rust's serializer to emit the chosen representation, update the Python parser to match it, and add schema validation. Treat any enum shape change as a breaking change and cover it with golden tests that exercise unit variants, tuple variants, and struct variants.

## Python tuples become JSON arrays and fail Rust fixed-size arrays

Symptom: Python serializes a tuple as a JSON array, since JSON has no tuple type. When Rust expects a fixed-size array, deserialization fails if the array length differs, or the Rust code must handle a dynamically sized sequence where it expected an exact length. The failure is often intermittent because Python tuples of the wrong length may only appear for some inputs.

Fix: Make the length part of the contract. Have Python validate tuple length before serialization and reject documents that do not meet the expected arity. On the Rust side, either deserialize into a vector and validate the length explicitly, or use a custom deserializer that enforces the fixed length and returns a precise error. Add tests for correct length, too few elements, and too many elements. If the length is naturally variable, change the Rust type to a vector and document that the field is a sequence rather than a fixed-size array.

## Trailing data after the JSON document

Symptom: A producer writes one JSON document and then appends additional bytes, another document, or non-whitespace text. A strict Rust parser rejects the input with a trailing-character error. A lenient parser may read only the first document and silently discard the rest, causing data loss. This commonly happens with log streams, socket buffers, or files that contain concatenated JSON objects.

Fix: Define whether the transport carries exactly one JSON document, a stream of newline-delimited documents, or a length-delimited framing. If it is a single document, reject any trailing non-whitespace bytes on both sides. If it is a stream, use a streaming parser and a delimiter contract, and ensure both Rust and Python consume all records without treating the next record as trailing data. Add tests that include trailing whitespace, trailing garbage, and multiple concatenated documents.

## Duplicate object keys are accepted with last-wins behavior

Symptom: A JSON object contains the same key more than once. Many parsers, including common Rust and Python JSON implementations, accept the document and keep the last value. The producer may have intended a merge, or the duplicate may be an artifact of string concatenation. The result is silent data loss, and the two sides may disagree if one parser keeps the first value or rejects duplicates.

Fix: Treat duplicate keys as invalid at the boundary. Use a parser or validation layer that rejects duplicate keys before the document reaches application logic. On the producer side, enforce key uniqueness when building objects and avoid manual string concatenation of JSON fragments. Add tests with duplicate keys in the same object and assert that the contract either rejects the document or documents a deterministic single-value rule. Do not rely on last-wins behavior unless it is explicitly part of the interface.

## BOM at the start of the document

Symptom: A UTF-8 byte order mark appears before the first JSON character. Rust's serde_json parser rejects the BOM as an unexpected character. Python's JSON parser may also fail when given a string that begins with the BOM, depending on how the bytes were decoded. The error can be confusing because the visible JSON looks valid.

Fix: Require UTF-8 without a BOM for JSON payloads, and strip any BOM at the transport or file-read boundary before parsing. Configure producers not to emit a BOM. If a BOM is possible from external sources, detect and remove it during decoding, then validate that the remaining text begins with a valid JSON token. Add tests that exercise BOM-prefixed input and assert either successful normalization or a clear rejection.

## Datetime represented as epoch float versus ISO string

Symptom: Python serializes a datetime as an epoch float, often seconds with fractional milliseconds, while Rust expects an ISO 8601 or RFC 3339 string. The Rust side fails to parse the number as a string, or the Python side loses subsecond precision and timezone information when converting through a floating-point epoch. Ambiguity between seconds, milliseconds, and timezone offsets can shift timestamps by hours or days.

Fix: Agree on a single datetime representation in the contract. Prefer an RFC 3339 or ISO 8601 string with an explicit timezone. In Python, serialize datetimes in that format with timezone awareness. In Rust, deserialize the same format and validate the offset. If epoch values are required for performance, use integer milliseconds or nanoseconds since the Unix epoch and document the unit and timezone unambiguously. Add round-trip tests that cover timezone offsets, subsecond precision, and the epoch boundary.