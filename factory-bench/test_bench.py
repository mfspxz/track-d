"""Tests for bench.py (factory-bench deterministic benchmark)."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from bench import (DRIVER_CWD, ROW_KEYS, VALID_NS, benchmark,
                   make_work_order, parse_ns, parse_plan_units, run_dry_plan)

BENCH = Path(__file__).with_name("bench.py")

SAMPLE_DRY = """run_id: run-probe
mode: dry-run (no dispatch, no provider calls, no quota)

plan summary:
  goals: 5
  tier 3 units: 5
  tier 2 bundles: 0
  tier 1 kit: 1

scheduled order (structural T3 -> T2 -> T1, then task_id):
  [T3] task-aaa provider=nvidia model=nvidia-nim deps: none

dry-run complete: nothing dispatched, nothing reserved.
"""


def test_wo_shape_dev_rules_present():
    wo = make_work_order(2)
    assert "Development rules:" in wo


def test_wo_shape_goal_and_done_lines():
    for n in (1, 5, 10):
        wo = make_work_order(n)
        assert wo.count("[prose]:") == n
        assert wo.count("Done-When:") == n


def test_parse_plan_units_sample():
    assert parse_plan_units(SAMPLE_DRY) == 5


def test_parse_plan_units_fallback_task_ids():
    out = "no summary here\n  [T3] task-x1 deps: none\n  [T3] task-x2 deps: none\n"
    assert parse_plan_units(out) == 2


def test_run_dry_plan_sanity():
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as tmp:
        tmp.write(make_work_order(2))
        path = tmp.name
    try:
        units, wall = run_dry_plan(path)
    finally:
        Path(path).unlink(missing_ok=True)
    assert isinstance(wall, float) and wall >= 0
    assert units == 2  # 2 prose goals -> 2 tier-3 units


def test_benchmark_rows_json_valid():
    rows = benchmark([1, 2])
    assert [r["n_goals"] for r in rows] == [1, 2]
    for row in rows:
        assert tuple(sorted(row.keys())) == tuple(sorted(ROW_KEYS))
        assert isinstance(row["wall_secs"], (int, float))
        assert isinstance(row["planned_units"], int)
    assert json.loads(json.dumps(rows)) == rows


def test_cli_run_exit_zero():
    proc = subprocess.run(
        [sys.executable, str(BENCH), "run", "--ns", "1"],
        capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stderr
    rows = json.loads(proc.stdout)
    assert rows[0]["n_goals"] == 1


def test_cli_bad_ns_exit_two():
    proc = subprocess.run(
        [sys.executable, str(BENCH), "run", "--ns", "3"],
        capture_output=True, text=True, timeout=60)
    assert proc.returncode == 2


def test_cli_nonint_ns_exit_two():
    proc = subprocess.run(
        [sys.executable, str(BENCH), "run", "--ns", "abc"],
        capture_output=True, text=True, timeout=60)
    assert proc.returncode == 2


def test_parse_ns_rejects_out_of_set():
    with pytest.raises(ValueError):
        parse_ns("7")


def test_run_dry_plan_missing_file_raises():
    with pytest.raises(RuntimeError):
        run_dry_plan("/tmp/does-not-exist-xyz.txt")


def test_driver_cwd_exists():
    assert DRIVER_CWD.is_dir()
