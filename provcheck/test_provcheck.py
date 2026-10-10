"""Tests for provcheck (deterministic, fixture-based)."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile

import provcheck

HERE = os.path.dirname(os.path.abspath(__file__))


def make_job(tmp, tamper=None):
    """Build a minimal fake factory job dir. tamper: 'artifact' | 'input' | 'binding' | None."""
    receipts = os.path.join(tmp, "receipts", "units")
    os.makedirs(receipts)
    art_path = os.path.join(tmp, "u1.rs")
    with open(art_path, "w") as f:
        f.write("// organelle u1\n")
    art_sha = provcheck.sha256_file(art_path)
    unit = {
        "unit_id": "u1", "provider": "deepseek", "valence": "positive",
        "input_hash": "ab" * 32,
        "artifacts": [{"path": art_path, "sha256": art_sha}],
        "test_pass": True, "elapsed_secs": 1,
    }
    if tamper == "artifact":
        with open(art_path, "a") as f:
            f.write("// tampered\n")
    if tamper == "input":
        unit["input_hash"] = "cd" * 32
    rpath = os.path.join(receipts, "u1.receipt.json")
    with open(rpath, "w") as f:
        json.dump(unit, f)
    comp = {
        "units": ["u1"], "test_pass": True, "plan_hash": "ef" * 32,
        "input_hash": "ab" * 32,
        "unit_hashes": [{"unit_id": "u1",
                         "receipt_hash": "00" * 32 if tamper == "binding"
                         else provcheck.sha256_file(rpath)}],
    }
    with open(os.path.join(tmp, "receipts", "composition.json"), "w") as f:
        json.dump(comp, f)
    return tmp


def test_clean_job_passes():
    with tempfile.TemporaryDirectory() as tmp:
        ok, findings = provcheck.verify_job(make_job(tmp))
        assert ok, findings
        assert any(f["check"] == "artifact-digest" and f["status"] == "PASS" for f in findings)


def test_tampered_artifact_fails():
    with tempfile.TemporaryDirectory() as tmp:
        ok, findings = provcheck.verify_job(make_job(tmp, tamper="artifact"))
        assert not ok
        assert any(f["check"] == "artifact-digest" and f["status"] == "FAIL" for f in findings)


def test_input_mismatch_fails():
    with tempfile.TemporaryDirectory() as tmp:
        ok, findings = provcheck.verify_job(make_job(tmp, tamper="input"))
        assert not ok
        assert any(f["check"] == "input-anchor" and f["status"] == "FAIL" for f in findings)


def test_binding_mismatch_fails():
    with tempfile.TemporaryDirectory() as tmp:
        ok, findings = provcheck.verify_job(make_job(tmp, tamper="binding"))
        assert not ok
        assert any(f["check"] == "unit-binding" and f["status"] == "FAIL" for f in findings)


def test_missing_receipts_dir():
    with tempfile.TemporaryDirectory() as tmp:
        ok, findings = provcheck.verify_job(tmp)
        assert not ok


def test_cli_on_real_demo_job():
    demo = os.path.expanduser("~/workspace/organelle/factory/demo-job")
    r = subprocess.run([sys.executable, "-m", "provcheck", demo],
                       capture_output=True, cwd=HERE)
    out = r.stdout.decode()
    assert "verdict:" in out, out


def test_cli_usage():
    r = subprocess.run([sys.executable, "-m", "provcheck"], capture_output=True, cwd=HERE)
    assert r.returncode == 2
