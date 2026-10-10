"""Tests for interop-check (deterministic)."""
import json
import os
import subprocess
import sys
import tempfile

import interop_check

HERE = os.path.dirname(os.path.abspath(__file__))
RECEIPT = os.path.expanduser("~/workspace/organelle/factory/demo-job/receipts/units/u1.receipt.json")


def run_doc(raw_bytes):
    with tempfile.NamedTemporaryFile("wb", suffix=".json", delete=False) as fh:
        fh.write(raw_bytes)
        p = fh.name
    try:
        r = subprocess.run([sys.executable, "-m", "interop_check", p],
                           capture_output=True, cwd=HERE)
        return r.returncode, r.stdout.decode()
    finally:
        os.unlink(p)


def test_clean_document():
    rc, out = run_doc(b'{"a": 1, "b": [1, 2], "c": null}')
    assert rc == 0, out
    assert "INTEROP-CLEAN" in out


def test_bom_rejected():
    rc, out = run_doc(b'\xef\xbb\xbf{"a": 1}')
    assert rc == 1
    assert "BOM" in out


def test_duplicate_key():
    rc, out = run_doc(b'{"a": 1, "a": 2}')
    assert rc == 1
    assert "duplicate key" in out


def test_trailing_data():
    rc, out = run_doc(b'{"a": 1} garbage')
    assert rc == 1
    assert "Extra data" in out or "invalid JSON" in out


def test_bigint_warns_not_fails():
    rc, out = run_doc(b'{"a": 9007199254740993}')
    assert rc == 0  # WARN only
    assert "2^53" in out


def test_invalid_json():
    rc, out = run_doc(b'{"a": }')
    assert rc == 1


def test_real_receipt_schema():
    r = subprocess.run([sys.executable, "-m", "interop_check", RECEIPT, "--schema", "receipt"],
                       capture_output=True, cwd=HERE)
    out = r.stdout.decode()
    assert r.returncode == 0, out
    assert "INTEROP-CLEAN" in out


def test_schema_type_mismatch():
    findings = interop_check.check_schema({"unit_id": 5}, {"unit_id": "str"})
    assert any(f[0] == "FAIL" for f in findings)


def test_schema_missing_field():
    findings = interop_check.check_schema({}, {"unit_id": "str"})
    assert any("missing" in f[2] for f in findings if f[0] == "FAIL")


def test_cli_usage():
    r = subprocess.run([sys.executable, "-m", "interop_check"], capture_output=True, cwd=HERE)
    assert r.returncode == 2
