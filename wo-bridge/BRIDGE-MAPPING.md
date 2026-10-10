# BRIDGE-MAPPING.md

This document defines how a pipeline work order maps onto a factory build. The mapping is intended to be mechanical and deterministic: the meaning already present in the work order is carried into the factory build with the same boundaries and the same provenance. The bridge does not invent new goals, rewrite rules, or change the tier of work; it translates the existing structure into factory terms.

## Numbered Goals Become Factory Units

Each numbered goal in the pipeline work order becomes one factory unit. The relationship is one unit per goal. The goal text is used as the unit prompt, so the unit carries the exact instruction that the goal expressed. The goal number or goal reference identifies the unit within the build and preserves ordering and traceability. If a work order has several numbered goals, the build receives several units, one for each goal, with no merging and no splitting.

## Objective Becomes Top-Level Intent

The work order objective becomes the top-level intent of the factory build. This intent is not a unit prompt and is not decomposed into the numbered goals. Instead, it frames the entire build and gives the units their shared purpose. The objective answers what the build as a whole is meant to achieve, while the units answer how each numbered goal contributes to that achievement.

## Development Rules Become Build Constraints

The development rules attached to the work order become constraints carried into the factory job. Rules such as preserving existing work, reusing the existing stack, keeping deterministic logic deterministic, and staying within assigned resource limits are not treated as optional guidance. They are part of the job definition and apply across all units and all composition levels. The factory build must respect these constraints when executing units and when composing them into larger structures.

## Work Order Hash Becomes input_hash Provenance Anchor

The SHA-256 hash of the input work order becomes the factory input_hash. This value is the provenance anchor for the build. It ties the factory job to the exact work order that produced it, so the build can be traced back to a specific input without ambiguity. If the work order changes, the SHA-256 changes, and therefore the input_hash changes. The input_hash is not a random job identifier; it is a deterministic fingerprint of the work order.

## Pipeline Tiers Become Composition Levels

The pipeline tiers T3, T2, and T1 correspond to factory composition levels. Units are the smallest composition element, and they compose into larger organelles. The tier of a pipeline item therefore indicates where that work sits in the composition hierarchy. A T3 item maps to the unit layer, while T2 and T1 represent progressively larger compositions built from units. The bridge preserves the tier label as a composition level rather than flattening all work into a single unit. This allows the factory build to assemble units into organelles in the same tiered structure the pipeline expressed.

## POST /build Request Shape

The bridge is entered through POST /build. The request shape is a work order text input: the caller submits the work order text as the work_order field. The service accepts the request for asynchronous processing and responds with 202 Accepted. The response body contains job_id and input_hash. The job_id identifies the factory job, and the input_hash is the SHA-256 provenance anchor for the submitted work order. A 202 Accepted response means the build has been accepted and enqueued; it does not mean the build has completed. The caller can use job_id to track the job and input_hash to verify which work order the job represents.

## End-to-End Bridge

In end-to-end terms, a pipeline work order arrives as work_order text. The bridge computes the work order SHA-256 and uses it as input_hash. The objective becomes the build top-level intent. Each numbered goal becomes one factory unit whose prompt is the goal text. The development rules become constraints carried into the job. The pipeline tier becomes the factory composition level, with T3 at the unit layer and T2 and T1 composing units into larger organelles. The bridge then accepts the build through POST /build, returns 202 Accepted, and provides job_id and input_hash. The result is a factory job that is structurally equivalent to the pipeline work order while preserving determinism, constraints, composition, and provenance.