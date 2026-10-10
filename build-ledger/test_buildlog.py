"""Tests for the factory build ledger (buildlog.py + CLI)."""

import json
import os
import subprocess
import sys

import pytest

import buildlog

APP_DIR = os.path.dirname(os.path.abspath(__file__))


def tmp_ledger(tmp_path):
    return str(tmp_path / "ledger.jsonl")


def sample_entry():
    return buildlog.make_entry(
        job_id="job-test-0001",
        input_hash="aa11bb22",
        plan_hash="cc33dd44",
        passed=1,
        failed=0,
        provider="deepseek",
        elapsed_secs=19.4,
        units=[{"unit_id": "unit-001", "provider": "deepseek"}],
        stage="dispatch",
    )


def test_append_query_round_trip(tmp_path):
    path = tmp_ledger(tmp_path)
    buildlog.append_entry(sample_entry(), path=path)
    rows, malformed = buildlog.query(path)
    assert len(rows) == 1
    assert rows[0]["job_id"] == "job-test-0001"
    assert rows[0]["passed"] == 1
    assert malformed == []


def test_malformed_line_handling(tmp_path):
    path = tmp_ledger(tmp_path)
    buildlog.append_entry(sample_entry(), path=path)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write("this is not json\n")
        fh.write('{"partial": true}\n')
    rows, malformed = buildlog.read_entries(path)
    assert len(rows) == 2
    assert len(malformed) == 1


def test_missing_file_returns_empty(tmp_path):
    rows, malformed = buildlog.read_entries(tmp_ledger(tmp_path))
    assert rows == [] and malformed == []


def test_show_job_filter(tmp_path):
    path = tmp_ledger(tmp_path)
    buildlog.append_entry(sample_entry(), path=path)
    other = sample_entry()
    other["job_id"] = "job-test-0002"
    buildlog.append_entry(other, path=path)
    assert len(buildlog.show_job("job-test-0001", path=path)) == 1
    assert buildlog.show_job("job-nope", path=path) == []


def test_invalid_entry_rejected(tmp_path):
    entry = sample_entry()
    entry["passed"] = 5  # 5 != len(units) == 1
    with pytest.raises(ValueError):
        buildlog.append_entry(entry, path=tmp_ledger(tmp_path))


def test_cli_record_and_list(tmp_path):
    path = tmp_ledger(tmp_path)
    env = dict(os.environ, PYTHONPATH=APP_DIR)
    r = subprocess.run(
        [sys.executable, os.path.join(APP_DIR, "__main__.py"),
         "--ledger", path, "record",
         "--job", "job-cli-0001", "--input-hash", "ih1",
         "--plan-hash", "ph1", "--passed", "0", "--failed", "0"],
        capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stderr
    r = subprocess.run(
        [sys.executable, os.path.join(APP_DIR, "__main__.py"),
         "--ledger", path, "list"],
        capture_output=True, text=True, env=env)
    assert r.returncode == 0
    assert "job-cli-0001" in r.stdout


def test_cli_show_missing_job_exit_code(tmp_path):
    env = dict(os.environ, PYTHONPATH=APP_DIR)
    r = subprocess.run(
        [sys.executable, os.path.join(APP_DIR, "__main__.py"),
         "--ledger", tmp_ledger(tmp_path), "show", "job-ghost"],
        capture_output=True, text=True, env=env)
    assert r.returncode == 1


def test_cli_record_invalid_exit_code(tmp_path):
    env = dict(os.environ, PYTHONPATH=APP_DIR)
    # units empty but passed=1 -> passed+failed != len(units)
    r = subprocess.run(
        [sys.executable, os.path.join(APP_DIR, "__main__.py"),
         "--ledger", tmp_ledger(tmp_path), "record",
         "--job", "job-cli-0002", "--input-hash", "ih1",
         "--plan-hash", "ph1", "--passed", "1", "--failed", "0"],
        capture_output=True, text=True, env=env)
    assert r.returncode == 2
