"""Tests for compose-plan (deterministic)."""
import json
import os
import subprocess
import sys
import tempfile

import compose_plan

HERE = os.path.dirname(os.path.abspath(__file__))

UNITS = [
    {"id": "fetch", "inputs": [], "outputs": ["Text"]},
    {"id": "count", "inputs": ["Text"], "outputs": ["Count"]},
    {"id": "report", "inputs": ["Count"], "outputs": ["Report"]},
]
WIRES = [
    {"from_unit": "fetch", "from_out": "Text", "to_unit": "count", "to_in": "Text"},
    {"from_unit": "count", "from_out": "Count", "to_unit": "report", "to_in": "Count"},
]


def test_valid_chain():
    ok, findings = compose_plan.validate(UNITS, WIRES)
    assert ok, findings
    assert sum(1 for f in findings if f["status"] == "PASS") == 2


def test_type_mismatch():
    units = UNITS + [{"id": "mix", "inputs": ["Text", "Count"], "outputs": []}]
    bad = [{"from_unit": "fetch", "from_out": "Text", "to_unit": "mix", "to_in": "Count"}]
    ok, findings = compose_plan.validate(units, bad)
    assert not ok
    assert any("mismatch" in f["message"] for f in findings if f["status"] == "FAIL")


def test_undeclared_output():
    bad = [{"from_unit": "fetch", "from_out": "Nope", "to_unit": "count", "to_in": "Text"}]
    ok, _ = compose_plan.validate(UNITS, bad)
    assert not ok


def test_duplicate_driver():
    dup = WIRES + [{"from_unit": "fetch", "from_out": "Text", "to_unit": "count", "to_in": "Text"}]
    ok, findings = compose_plan.validate(UNITS, dup)
    assert not ok
    assert any("duplicate" in f["message"] for f in findings if f["status"] == "FAIL")


def test_cycle_detected():
    cyc = WIRES + [{"from_unit": "report", "from_out": "Report", "to_unit": "fetch", "to_in": "Text"}]
    units2 = [dict(u, inputs=list(u["inputs"])) for u in UNITS]
    units2[0] = {"id": "fetch", "inputs": ["Report"], "outputs": ["Text"]}
    ok, findings = compose_plan.validate(units2, cyc)
    assert not ok
    assert any("cycle" in f["message"] for f in findings if f["status"] == "FAIL")


def test_unwired_warns_not_fails():
    ok, findings = compose_plan.validate(UNITS, WIRES[:1])
    assert ok  # report.Count unwired -> WARN only
    assert any(f["status"] == "WARN" and "unwired" in f["message"] for f in findings)


def test_cli_valid_plan():
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
        json.dump({"units": UNITS, "wires": WIRES}, fh)
        p = fh.name
    try:
        r = subprocess.run([sys.executable, "-m", "compose_plan", p],
                           capture_output=True, cwd=HERE)
        assert r.returncode == 0, r.stdout.decode()
        assert "WIRING-VALID" in r.stdout.decode()
    finally:
        os.unlink(p)


def test_cli_usage():
    r = subprocess.run([sys.executable, "-m", "compose_plan"], capture_output=True, cwd=HERE)
    assert r.returncode == 2
