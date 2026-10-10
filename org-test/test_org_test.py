"""Tests for org-test (deterministic; parser unit tests + one live cargo run)."""
import json
import os
import subprocess
import sys
import tempfile

import org_test

HERE = os.path.dirname(os.path.abspath(__file__))

SAMPLE = """
running 2 tests
test u1::tests::counts_words ... ok
test u2::tests::renders_report ... ok

test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s

running 1 tests
test x::bad ... FAILED

test result: FAILED. 0 passed; 1 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.02s
"""

SAMPLE_EMPTY = "   Compiling foo v0.1.0\n    Finished test profile\n"


def test_parse_mixed():
    r = org_test.parse_output(SAMPLE)
    assert r["binaries"] == 2
    assert r["passed"] == 2
    assert r["failed"] == 1
    assert r["failed_tests"] == ["x::bad"]
    assert r["verdict"] == "FAIL"


def test_parse_all_pass():
    r = org_test.parse_output(SAMPLE.split("running 1 tests")[0])
    assert r["verdict"] == "PASS"
    assert r["passed"] == 2


def test_parse_no_results():
    r = org_test.parse_output(SAMPLE_EMPTY)
    assert r["verdict"] == "NO-RESULTS"
    assert r["binaries"] == 0


def test_cli_parse_only():
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as fh:
        fh.write(SAMPLE)
        p = fh.name
    try:
        r = subprocess.run([sys.executable, "-m", "org_test", "--parse-only", p],
                           capture_output=True, cwd=HERE)
        assert r.returncode == 1  # FAIL verdict
        rep = json.loads(r.stdout.decode())
        assert rep["failed"] == 1
    finally:
        os.unlink(p)


def test_cli_missing_dir():
    r = subprocess.run([sys.executable, "-m", "org_test", "/nope"],
                       capture_output=True, cwd=HERE)
    assert r.returncode == 2


def test_cli_usage():
    r = subprocess.run([sys.executable, "-m", "org_test"], capture_output=True, cwd=HERE)
    assert r.returncode == 2


def test_live_composer_selftest():
    # The composer binary's --self-test exercises the real toolchain path.
    binary = os.path.expanduser("~/workspace/organelle/composer/target/release/organelle-composer")
    r = subprocess.run([binary, "--self-test"], capture_output=True, timeout=120)
    assert r.returncode == 0, r.stderr.decode()[:500]
