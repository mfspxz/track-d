"""Tests for wo-bridge (deterministic)."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile

import wo_bridge

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE = """Objective: Build a thing.

Development rules:
- Production code only.

Goal 1 [inspect]: Record the contract.
Done-When: contract exists.

Goal 2 [implement]: Build it.
Done-When: it builds.
"""


def test_parse_work_order():
    wo = wo_bridge.parse_work_order(SAMPLE)
    assert wo["objective"] == "Build a thing."
    assert "Production code" in wo["dev_rules"]
    assert len(wo["goals"]) == 2
    assert wo["goals"][0] == {"n": 1, "type": "inspect", "text": "Record the contract."}


def test_build_request_mapping():
    p = wo_bridge.build_request(SAMPLE)
    assert p["input_hash"] == hashlib.sha256(SAMPLE.encode()).hexdigest()
    assert len(p["mapping"]["units"]) == 2
    assert p["mapping"]["units"][0]["unit_id"] == "u1"
    assert p["mapping"]["units"][1]["prompt"] == "Build it."
    assert p["target"] == "factory"


def test_post_unreachable_fails_closed():
    ok, resp = wo_bridge.post_build(wo_bridge.build_request(SAMPLE),
                                    url="http://localhost:1/none", timeout=2)
    assert not ok
    assert "error" in resp


def test_cli_stdout():
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as fh:
        fh.write(SAMPLE)
        path = fh.name
    try:
        r = subprocess.run([sys.executable, "-m", "wo_bridge", path],
                           capture_output=True, cwd=HERE)
        assert r.returncode == 0, r.stderr.decode()
        p = json.loads(r.stdout.decode())
        assert p["mapping"]["units"][0]["goal_type"] == "inspect"
    finally:
        os.unlink(path)


def test_cli_out_file():
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "wo.txt")
        out = os.path.join(tmp, "req.json")
        with open(src, "w") as f:
            f.write(SAMPLE)
        r = subprocess.run([sys.executable, "-m", "wo_bridge", src, "--out", out],
                           capture_output=True, cwd=HERE)
        assert r.returncode == 0, r.stderr.decode()
        p = json.load(open(out))
        assert p["input_hash"]


def test_cli_usage_and_missing():
    r = subprocess.run([sys.executable, "-m", "wo_bridge"], capture_output=True, cwd=HERE)
    assert r.returncode == 2
    r = subprocess.run([sys.executable, "-m", "wo_bridge", "/nope.txt"],
                       capture_output=True, cwd=HERE)
    assert r.returncode == 2
