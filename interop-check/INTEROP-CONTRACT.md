# INTEROP-CONTRACT.md

This document defines the JSON contract between the Rust factory and the Python tooling. It is normative for both producers and consumers. The contract describes how Rust data types map to JSON through serde_json, how Python's json module handles the same values, and which rules both sides must follow to keep interchange deterministic and lossless.

## Rust serialization mapping

serde_json emits field names exactly as declared in Rust. A field declared in snake_case remains snake_case in JSON. Neither side may assume automatic case conversion. Field names are case-sensitive and must match the agreed schema exactly.

A Rust String becomes a JSON string. Because Rust strings are UTF-8, every JSON string produced from Rust is valid Unicode and valid UTF-8 when encoded. A u64 or i64 becomes a JSON number. A bool remains a JSON boolean. An Option of T becomes either the serialized value of T or JSON null when the field is present and None. A Vec of T becomes a JSON array. A HashMap becomes a JSON object, with keys represented as strings and values serialized according to their type.

## Python handling

Python's json module round-trips the JSON forms above without loss for ordinary values. JSON strings become Python strings, JSON numbers become Python ints or floats according to syntax and parser behavior, booleans become Python bools, null becomes None, arrays become lists, and objects become dicts. Python ints have arbitrary precision, so large integers do not lose precision merely by passing through Python's json module. However, integers beyond 2^53 can lose precision in other consumers that parse JSON numbers as IEEE-754 doubles. Therefore, if a value may exceed 2^53 and must cross such consumers, the contract must either restrict the range or represent the integer as a string with an agreed schema.

Two exceptions require explicit handling. Non-UTF-8 byte strings cannot be represented as Rust String values. serde_json rejects invalid UTF-8 in strings. Python may carry bytes-like data through surrogateescape, but such strings are not valid Unicode and must not be sent as JSON strings to the Rust side. Byte payloads must be encoded explicitly, for example as base64 or as arrays of integers, according to a separate agreed rule. Second, Python's json module can emit NaN, Infinity, and -Infinity by default, but those are not standard JSON and serde_json rejects them by default. Both sides must avoid them.

## Canonical rules

All JSON exchanged between the Rust factory and Python tooling must be UTF-8. No other encoding is permitted. Strings must be valid Unicode; surrogateescape and other lone-surrogate representations must not appear in interchange.

NaN and Infinity must not appear in JSON. Rust rejects them by default through serde_json, and Python producers must prevent them at the source or disable non-standard numeric output.

Datetimes must be represented as ISO-8601 strings, not as numeric epochs or platform-specific numbers. Both sides must agree on timezone and precision rules; UTC with a trailing Z or an explicit offset is preferred.

Missing and null are distinct JSON states. An absent object member means the key was not provided. A member whose value is null means the key was provided with a null value. Rust's Option type maps to null when serialized as a present value, but a missing field is not automatically equivalent to null unless the schema says so. Python consumers must distinguish a missing dict key from a key mapped to None. Producers must deliberately choose whether a field may be omitted, whether it may be null, and what each state means. If the distinction is not meaningful for a field, the schema must still state that the two states are interchangeable for that field.

Integer fields must stay within the ranges declared by the Rust types. Python integers outside the i64 or u64 range cannot be deserialized into those Rust types and must be rejected or handled by an explicit wider representation. If a field can exceed 2^53 and any consumer may use floating-point JSON parsing, the field must be carried as a string or otherwise constrained by the schema.

The contract is exact and case-sensitive. Field names, enum representations, and object shapes must be agreed before interchange. Both sides must validate against the same schema and must not rely on implicit coercion, locale-dependent formatting, or default values that are not written in the contract.