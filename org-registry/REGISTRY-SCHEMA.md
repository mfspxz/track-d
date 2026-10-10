# Organelle Registry Schema

## Overview

The organelle registry is a derived index of factory jobs. It is built by scanning the factory job directories under ~/workspace/organelle/factory, including the example jobs demo-job and demo-job2. Each factory job directory becomes one registry entry. The registry does not author job state; it projects the contents of state.json, per-unit receipt files, and composition.json into a stable, queryable schema. Because the registry is derived from the filesystem, identical job directory contents must produce identical registry entries.

## Registry Entry

Each registry entry corresponds to a single factory job directory. The entry records the job name, which is the basename of the job directory. It also records the job directory path so the source of the entry is traceable.

The entry holds the unit list exactly as declared by the job's state.json. Each unit record contains the unit id, status, worktree, and receipt_path. The id identifies the unit within the job. The status is the unit-level state declared by state.json. The worktree is the directory where the unit's artifacts are produced and where artifact paths are generally resolved. The receipt_path points to the receipt file for that unit.

The entry also holds composition-level fields: plan_hash and unit_hashes. The plan_hash is the hash of the job plan that governs the composition. The unit_hashes field maps each unit id to the hash of that unit's receipt, or to the hash of the unit content as defined by the job, so the composition can be verified against the units that produced it. When composition.json is present, the registry records that presence and associates the composition with the job entry.

## Per-Unit Receipt Fields

For each unit whose receipt_path exists and can be read, the registry projects the receipt fields into the registry entry. These fields are provider, valence, input_hash, artifact digests, test_pass, and elapsed_secs.

Provider identifies the execution provider that produced the unit result. Valence records the signed outcome or quality value assigned to the unit. Input_hash is the hash of the unit input, allowing the receipt to be tied to a specific input state. Artifact digests are the content digests of the artifacts produced by the unit. Test_pass records whether the unit's tests passed. Elapsed_secs records the unit's elapsed wall-clock duration.

The registry treats these receipt fields as provided by the receipt. It does not author them and does not recompute provider, valence, input_hash, test_pass, or elapsed_secs. It does inspect artifact digests and receipt presence when determining orphan and stale conditions.

## Lifecycle States

The registry defines four lifecycle states for a job entry: built, tested, composed, and orphan.

Built means the required unit receipts are present. In normal operation, a job is built when every unit declared in state.json has a readable receipt at its receipt_path. If only some receipts are present, the job is incomplete rather than fully built.

Tested means the relevant receipts have test_pass true. A job may be built but not tested if receipts exist while test_pass is false or absent. A job is tested when the receipts that represent testable units all report test_pass true.

Composed means composition.json is present for the job. Composition presence indicates that the job's units have been combined into a composition. A job may be tested but not composed if composition.json is absent.

Orphan means one or more receipts reference artifact files that do not exist at the expected location. Orphan is an exceptional state because the receipt claims an artifact that cannot be found. For the single lifecycle state exposed by the registry, orphan takes precedence over built, tested, and composed. Otherwise, composed is more advanced than tested, and tested is more advanced than built. An entry that satisfies none of these conditions is incomplete.

## Orphan Detection

The registry detects orphans by validating each unit receipt's artifact digests against the filesystem. For each artifact digest recorded in a receipt, the registry resolves the corresponding artifact path. Paths are resolved relative to the unit worktree, unless the receipt records an absolute path, in which case the recorded path is used. If the resolved artifact file is missing, unreadable, or not a regular file, the unit is marked orphaned. If any unit in a job is orphaned, the job entry is marked orphan.

The registry records the unit id and the missing artifact path or paths that caused the orphan condition, so the failure can be traced to a specific receipt and artifact. Orphan detection is about missing artifact files. A digest mismatch is not an orphan condition; it is a stale condition, because the file exists but no longer matches the receipt.

## Stale Entry Detection

The registry detects stale entries by rescanning the factory job directories and comparing the current source contents with the registry entry. An entry is stale when the registry record no longer matches the source job directory in a way that makes the entry untrustworthy. Detection is deterministic and content-based where possible.

The registry checks that the job directory still exists. If the job directory has been removed, the entry is stale. It checks that state.json still exists and still declares the same units with the same id, status, worktree, and receipt_path values. If state.json is missing or has changed so that the unit list, plan_hash, or unit_hashes no longer match the entry, the entry is stale.

The registry also checks each receipt file. If a receipt_path is missing, the entry is stale or incomplete depending on whether the job was previously built. If a receipt exists but its provider, valence, input_hash, artifact digests, test_pass, or elapsed_secs no longer match the recorded values, the entry is stale. If an artifact file still exists but its content digest no longer matches the digest recorded in the receipt, the entry is stale because the receipt no longer describes the current artifact set.

For composition-level fields, the registry verifies that plan_hash and unit_hashes still match the values derived from the current job files. If composition.json was previously present and is now missing, or if composition.json exists but no longer matches the recorded composition-level hashes, the entry is stale.

Stale entries are retained in the registry with a stale marker and the reason for staleness. A later clean scan can refresh the entry when the source job directory and its files once again agree with the registry record. An entry can be both stale and orphan: for example, when a receipt still points to an artifact path whose file has been deleted, making the unit orphaned, while the job directory itself has also changed in a way that makes the registry entry stale.