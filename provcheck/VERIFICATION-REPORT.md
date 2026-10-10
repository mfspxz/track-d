# Verification Report: Factory Demo-Job

**Report ID:** provcheck-factory-demo-job  
**Subject:** Provenance verification of factory demo-job composition and unit receipts  
**Units reviewed:** u1, u2  
**Expected input hash:** 51029b2c...  
**Plan hash:** 1820c83f...  
**Overall verdict:** PROVENANCE-INTACT

## Scope and Evidence

This report records the results of a provenance verification run against the factory demo-job. The review covered the composition receipt, the unit receipts for u1 and u2, and the two Rust source artifacts referenced by those receipts. Both unit receipts report test_pass as true.

## Verification Results

1. **Input-hash consistency — PASS.** The input hash in the composition receipt matches the input hashes recorded in both the u1 and u2 unit receipts. All reviewed values are 51029b2c... and match the expected input hash for the job.

2. **Artifact digest verification — PASS.** The digests recomputed for the two .rs artifacts match the artifact digests recorded in the corresponding receipts. No mismatch was found for either artifact.

3. **Unit-hash binding in the composition receipt — PASS.** The composition receipt contains unit-hash entries for u1 and u2, and each entry matches the unit hash recorded in the corresponding unit receipt. This correctly binds both units into the composition record.

## Overall Verdict

PROVENANCE-INTACT. The provenance chain is intact for the supplied factory demo-job. The input hash is consistent across the composition receipt and both unit receipts, the two .rs artifact digests verify, and the composition receipt correctly binds the u1 and u2 unit hashes. No provenance-breaking mismatch was found.

## Limitation

This verification relies on receipts that are self-attested by the factory. No external signature or independent attestation authority was provided. The report therefore confirms the internal consistency and digest integrity of the supplied records and artifacts, not the trustworthiness of the factory's own claims.

## Sign-off

Reviewed and accepted as a valid provenance verification report.

Verification Reviewer  
Date: 2026-05-09