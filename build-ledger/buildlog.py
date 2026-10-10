"""buildlog.py — append-only JSONL factory build ledger.

Each entry is one JSON object per line; entries are never edited or deleted.
See LEDGER-SCHEMA.md for the field contract and BUILD-ENTRY-GUIDE.md for
what to record at each stage.
"""

import json
import os
from datetime import datetime, timezone

REQUIRED_FIELDS = (
    "ts", "job_id", "stage", "input_hash", "plan_hash",
    "units", "passed", "failed", "provider", "elapsed_secs",
)

VALID_STAGES = ("dispatch", "composition", "test")

DEFAULT_PATH = os.path.expanduser("~/.build-ledger/ledger.jsonl")


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def make_entry(job_id, input_hash, plan_hash, passed, failed,
               provider="deepseek", elapsed_secs=0.0, units=None,
               stage="dispatch", ts=None):
    return {
        "ts": ts or utc_now(),
        "job_id": job_id,
        "stage": stage,
        "input_hash": input_hash,
        "plan_hash": plan_hash,
        "units": units if units is not None else [],
        "passed": passed,
        "failed": failed,
        "provider": provider,
        "elapsed_secs": elapsed_secs,
    }


def validate_entry(entry):
    """Return a list of violation strings; empty means valid."""
    problems = []
    for field in REQUIRED_FIELDS:
        if field not in entry:
            problems.append("missing field: " + field)
    if not problems:
        if entry["stage"] not in VALID_STAGES:
            problems.append("bad stage: " + str(entry["stage"]))
        if not isinstance(entry["units"], list):
            problems.append("units must be a list")
        if entry["passed"] + entry["failed"] != len(entry["units"]):
            problems.append("passed+failed != len(units)")
        if entry["passed"] < 0 or entry["failed"] < 0:
            problems.append("counts must be >= 0")
        if entry["elapsed_secs"] < 0:
            problems.append("elapsed_secs must be >= 0")
    return problems


def append_entry(entry, path=DEFAULT_PATH):
    problems = validate_entry(entry)
    if problems:
        raise ValueError("invalid entry: " + "; ".join(problems))
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry) + "\n")
    return entry


def read_entries(path=DEFAULT_PATH):
    """Return (entries, malformed_lines). Malformed lines are skipped."""
    entries, malformed = [], []
    if not os.path.exists(path):
        return entries, malformed
    with open(path, "r", encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                malformed.append(lineno)
    return entries, malformed


def show_job(job_id, path=DEFAULT_PATH):
    entries, _ = read_entries(path)
    return [e for e in entries if e.get("job_id") == job_id]


def query(path=DEFAULT_PATH, provider=None, stage=None):
    entries, malformed = read_entries(path)
    out = entries
    if provider:
        out = [e for e in out if e.get("provider") == provider]
    if stage:
        out = [e for e in out if e.get("stage") == stage]
    return out, malformed


def totals(path=DEFAULT_PATH):
    entries, malformed = read_entries(path)
    return {
        "entries": len(entries),
        "malformed_lines": len(malformed),
        "passed": sum(e.get("passed", 0) for e in entries),
        "failed": sum(e.get("failed", 0) for e in entries),
    }
