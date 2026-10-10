"""org-test: run cargo test on a factory assembly and parse the report (deterministic)."""
import json
import os
import re
import subprocess
import sys

RESULT_RE = re.compile(
    r"^test result:\s+(ok|FAILED)\.\s+(\d+)\s+passed;\s+(\d+)\s+failed;\s+"
    r"(\d+)\s+ignored;\s+(\d+)\s+measured;\s+(\d+)\s+filtered out",
    re.MULTILINE)
RUNNING_RE = re.compile(r"^running (\d+) tests?$", re.MULTILINE)
TEST_LINE_RE = re.compile(r"^test (\S+) \.\.\. (ok|FAILED|ignored)", re.MULTILINE)


def parse_output(output):
    """Parse cargo test output into a structured report."""
    binaries = []
    for m in RESULT_RE.finditer(output):
        status, passed, failed, ignored = m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4))
        binaries.append({"status": status, "passed": passed, "failed": failed,
                         "ignored": ignored})
    failed_tests = [m.group(1) for m in TEST_LINE_RE.finditer(output)
                    if m.group(2) == "FAILED"]
    total_passed = sum(b["passed"] for b in binaries)
    total_failed = sum(b["failed"] for b in binaries)
    return {
        "binaries": len(binaries),
        "passed": total_passed,
        "failed": total_failed,
        "failed_tests": failed_tests,
        "verdict": "PASS" if binaries and total_failed == 0 else
                   ("NO-RESULTS" if not binaries else "FAIL"),
    }


def run_cargo_test(workdir, timeout=300):
    """Run cargo test in workdir. Returns (returncode, output)."""
    try:
        p = subprocess.run(["cargo", "test", "--quiet"],
                           cwd=workdir, capture_output=True, text=True,
                           timeout=timeout)
        return p.returncode, p.stdout + p.stderr
    except FileNotFoundError:
        return 127, "cargo not found"
    except subprocess.TimeoutExpired:
        return 124, "cargo test timed out after %ds" % timeout


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print("usage: python3 -m org_test <assembly-dir> [--parse-only FILE]")
        return 2
    if argv[1] == "--parse-only" and len(argv) > 2:
        with open(argv[2], encoding="utf-8", errors="replace") as f:
            report = parse_output(f.read())
        print(json.dumps(report, indent=1))
        return 0 if report["verdict"] == "PASS" else 1
    workdir = argv[1]
    if not os.path.isdir(workdir):
        print("org-test: not a directory: %s" % workdir, file=sys.stderr)
        return 2
    rc, output = run_cargo_test(workdir)
    report = parse_output(output)
    report["cargo_rc"] = rc
    print(json.dumps(report, indent=1))
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
