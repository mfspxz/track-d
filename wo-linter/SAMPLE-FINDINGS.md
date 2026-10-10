# SAMPLE-FINDINGS.md

wo-lint report for WO-2024-1187

Summary: 4 findings detected. Two are errors and two are warnings. The work order should not pass lint until the errors are corrected.

Finding 1 — Non-contiguous goal numbering. Rule violated: WO-GOAL-SEQUENCE. Severity: error. The goal list jumps from 2 to 4, so goal 3 is missing. Offending line: "4. Notify operators on failure." Suggested fix: renumber this goal to "3. Notify operators on failure." and renumber any later goals so the sequence remains contiguous.

Finding 2 — Goal missing bracketed type tag. Rule violated: WO-GOAL-TYPE-TAG. Severity: error. Goal 2 has no bracketed type tag. Offending line: "2. Add audit trail." Suggested fix: add a bracketed type tag immediately after the goal number, for example "[feature] Add audit trail."

Finding 3 — Goal missing Done-When line. Rule violated: WO-GOAL-DONEWHEN. Severity: warning. Goal 1 has no Done-When line beneath it. Offending line: "1. Reduce processing latency." Suggested fix: add a Done-When line under goal 1 that states the measurable completion condition.

Finding 4 — Empty objective section. Rule violated: WO-OBJECTIVE-REQUIRED. Severity: error. The objective section is present but contains no content. Offending line: "Objective:" followed by an empty section. Suggested fix: add a concise objective sentence describing the intended outcome of the work order.

End of report.