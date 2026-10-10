"""Tests for wo-lint (deterministic)."""
import subprocess
import sys
import tempfile
import os

import wolint

CLEAN = """Objective: Build a widget.

Development rules:
- Production code only.

Goal 1 [inspect]: Record the contract.
Done-When: contract file exists.

Goal 2 [implement]: Build the widget.
Done-When: widget builds.
"""

BROKEN = """Objective:

Development rules:
- Production code only.

Goal 1 [inspect]: Record the contract.
Done-When: contract file exists.

Goal 2 []: Build the widget.

Goal 4 [implement]: Ship it.
Done-When: shipped.
"""


def test_clean_passes():
    assert wolint.lint(CLEAN) == []


def test_broken_finds_four():
    findings = wolint.lint(BROKEN)
    rules = {f["rule"] for f in findings}
    assert "WO-GOAL-SEQUENCE" in rules  # 1,2,4
    assert "WO-DONE-WHEN" in rules  # goal 2 has no Done-When
    assert "WO-OBJECTIVE" in rules  # empty objective
    assert "WO-TYPE-TAG" in rules  # goal 2 has empty tag
    assert len(findings) == 4


def test_empty_tag_flagged():
    f = wolint.lint("Objective: x.\n\nDevelopment rules:\n- y.\n\nGoal 1 []: Do it.\nDone-When: done.\n")
    assert any(x["rule"] == "WO-TYPE-TAG" for x in f)


def test_duplicate_number():
    f = wolint.lint("Objective: x.\n\nDevelopment rules:\n- y.\n\nGoal 1 [implement]: A.\nDone-When: a.\n\nGoal 1 [implement]: B.\nDone-When: b.\n")
    assert any(x["rule"] == "WO-NO-DUP" for x in f)


def test_missing_dev_rules():
    f = wolint.lint("Objective: x.\n\nGoal 1 [implement]: A.\nDone-When: a.\n")
    assert any(x["rule"] == "WO-DEV-RULES" for x in f)


def test_cli_exit_codes():
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as fh:
        fh.write(CLEAN)
        clean = fh.name
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as fh:
        fh.write(BROKEN)
        broken = fh.name
    try:
        r1 = subprocess.run([sys.executable, "-m", "wolint", clean], capture_output=True, cwd=os.path.dirname(os.path.abspath(__file__)))
        r2 = subprocess.run([sys.executable, "-m", "wolint", broken], capture_output=True, cwd=os.path.dirname(os.path.abspath(__file__)))
        r3 = subprocess.run([sys.executable, "-m", "wolint"], capture_output=True, cwd=os.path.dirname(os.path.abspath(__file__)))
        assert r1.returncode == 0, r1.stderr.decode()
        assert r2.returncode == 1
        assert r3.returncode == 2
    finally:
        os.unlink(clean)
        os.unlink(broken)
