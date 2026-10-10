# DOGFOOD TRACK D — CONNECT-FACTORY (10 cycles)
Parent order: dogfood loop, 40 cycles total, 10 per integration track. DeepSeek prose-only.
Defects in pipeline/ are FILED, not fixed: ~/workspace/dogfood/_product-defects.md

| Cycle | App | Wall | Calls | Tokens (reason/visible) | Cost | Goals | Defects (source) | Tests | Rework | Verdict | Bottleneck |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | wo-linter | 67s (live 24.7s) | 2 | 3629 / ~1567 | $0 | 2/2 prose | 1 (own test: objective-on-header-line) | 6/6 | 1 | PROVEN | WO grammar edge: header-line content — caught by tests |
| 2 | provcheck | 123s (live ~50s) | 3 (1 empty-visible, retried) | 6473 / ~3056 | $0 | 2/2 prose | 1 (own: raw-bytes vs canonical-JSON hash — found on real demo-job) | 7/7 | 2 | PROVEN | DeepSeek empty-visible-content on long prose (CoT ate budget once); adapter fail-closed + 1 retry recovered |
| 3 | org-registry | 57s (live ~40s) | 2 | ~5951 / ~2533 (shared usage log interleaves other tracks) | $0 | 2/2 prose | 0 | 7/7 | 0 | PROVEN | none — cleanest cycle yet |
| 4 | trait-inspect | 85s (live ~46s) | 2 | unknown / ~4919 visible (log interleaved; visible from artifacts) | $0 | 2/2 prose | 1 (own test: variant regex missed spaced `{` — TypeMismatch) | 6/6 | 1 | PROVEN | inspector regex edge on Rust formatting variants — caught by test asserting real enum |
| 5 | wo-bridge | 51s (live ~29s) | 2 | unknown / ~2479 visible (log interleaved) | $0 | 2/2 prose | 0 | 6/6 | 0 | PROVEN | none — bridge input_hash cross-verified against driver receipt (eb3cf234) |
| 6 | compose-plan | 65s (live ~35s) | 2 | unknown / ~3699 visible (log interleaved) | $0 | 2/2 prose | 1 (own test: check-order masked true mismatch case) | 8/8 | 1 | PROVEN | test design: undeclared-input fires before mismatch — test needed a genuinely declared mismatch |
| 7 | org-test | 75s (live ~50s) | 2 | unknown / ~5868 visible (log interleaved) | $0 | 2/2 prose | 0 | 7/7 | 0 | PROVEN | none — guide lists 9 red flags; composer --self-test green live |
| 8 | interop-check | 158s (live ~39s) | 2 | unknown / ~3129 visible (log interleaved) | $0 | 2/2 prose | 2 (own: missing paren; schema DSL lacked union/array-of-object — both found by own tests) | 10/10 | 2 | PROVEN | schema DSL design gap — union + nested-array forms needed for real receipt schema |
| 9 | build-ledger | ~240s (live 60s) | 2 (1 empty-visible dead-letter) | 336p/668r/~3390v ok-call; 1 call empty | $0 | 1/2 DeepSeek (schema written by operator, noted) | 1 filed (empty-visible dead-letter + blocked T1; fail-closed as designed) | 8/8 | 0 | PROVEN | DeepSeek empty-visible-content rate on prose — 1 of 2 calls yielded zero bytes |
| 10 | factory-bench | ~300s (live 29.7s) | 2 | 351p/4937r/932v (2nd call's log entry MISSING — filed) | $0 | 2/2 prose | 1 filed MEDIUM: live-usage.jsonl dropped a completed call (accounting understates) | 12/12 | 0 | PROVEN | live-usage logging gap under concurrency — per-cycle token attribution unreliable |