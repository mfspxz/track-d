#!/usr/bin/env python3
"""factory-bench: measure driver planning wall time vs goal count.

Generates synthetic work orders with N goals (N in {1,2,5,10}), runs
``python3 -m pipeline.driver --dry-run`` on each via subprocess, measures
planning wall time, and emits JSON rows of
{n_goals, wall_secs, planned_units}.

--dry-run makes ZERO provider calls: it plans only, dispatches nothing,
reserves no quota. Never pass --live to the benchmark.

CLI: bench.py run [--ns 1,2,5,10] [--out FILE]
Exit codes: 0 ok, 2 usage error.
"""

import argparse
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

DRIVER_CWD = Path.home() / "workspace" / "compute"
VALID_NS = (1, 2, 5, 10)
ROW_KEYS = ("n_goals", "wall_secs", "planned_units")
DRY_TIMEOUT = 300


def make_work_order(n_goals):
    """Build a synthetic work order text with exactly n_goals prose goals."""
    lines = [
        "Objective: Synthetic benchmark work order with %d prose goals." % n_goals,
        "",
        "Development rules:",
        "- Synthetic work order for --dry-run planning measurement only.",
        "- No provider calls are made; the benchmark never dispatches.",
        "- Write scope: /tmp/factory-bench/ only.",
        "",
    ]
    for i in range(1, n_goals + 1):
        lines += [
            "Goal %d [prose]: Write SYNTH-%02d.md." % (i, i),
            "Synthetic prose goal %d of %d for benchmark planning measurement." % (i, n_goals),
            "Done-When: SYNTH-%02d.md exists." % i,
            "",
        ]
    return "\n".join(lines)


def parse_plan_units(dry_output):
    """Extract the planned tier-3 unit count from --dry-run stdout."""
    in_summary = False
    for line in dry_output.splitlines():
        if line.strip().lower() == "plan summary:":
            in_summary = True
            continue
        if in_summary:
            if not line.strip():
                break  # blank line ends the plan-summary block
            low = line.strip().lower()
            if low.startswith("tier 3 units:"):
                return int(low.split(":", 1)[1].strip().split()[0])
    # fallback: distinct task- ids visible in the scheduled order
    ids = {w for line in dry_output.splitlines()
           for w in line.split() if w.startswith("task-")}
    return len(ids)


def run_dry_plan(work_order_path):
    """Run the driver --dry-run on a work order file.

    Returns (planned_units, wall_secs). Raises RuntimeError if the
    driver itself fails (malformed work order, crash, timeout).
    """
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "pipeline.driver", "--dry-run", str(work_order_path)],
            cwd=DRIVER_CWD,
            capture_output=True,
            text=True,
            timeout=DRY_TIMEOUT,
        )
    except (subprocess.TimeoutExpired, OSError) as exc:
        raise RuntimeError("dry-run failed to launch: %s" % exc)
    wall = time.perf_counter() - t0
    if proc.returncode != 0:
        detail = (proc.stderr.strip() or proc.stdout.strip())[:400]
        raise RuntimeError("dry-run failed: %s" % detail)
    return parse_plan_units(proc.stdout), wall


def benchmark(ns):
    """Benchmark planning wall time for each N in ns. Returns row list."""
    rows = []
    for n in ns:
        with tempfile.NamedTemporaryFile(
                mode="w", suffix=".work-order.txt", delete=False) as tmp:
            tmp.write(make_work_order(n))
            wo_path = tmp.name
        try:
            units, wall = run_dry_plan(wo_path)
        finally:
            Path(wo_path).unlink(missing_ok=True)
        rows.append({"n_goals": n, "wall_secs": round(wall, 3),
                     "planned_units": units})
    return rows


def parse_ns(raw):
    """Parse '1,2,5,10' into a list of ints, all in VALID_NS."""
    try:
        vals = [int(x.strip()) for x in raw.split(",") if x.strip()]
    except ValueError:
        raise ValueError("ns must be comma-separated integers, got %r" % raw)
    if not vals:
        raise ValueError("ns must list at least one goal count")
    for v in vals:
        if v not in VALID_NS:
            raise ValueError("unsupported goal count %d; allowed %s" % (v, VALID_NS))
    return vals


def main(argv=None):
    parser = argparse.ArgumentParser(prog="bench.py",
                                     description="benchmark driver planning time")
    sub = parser.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run", help="run the planning benchmark")
    run.add_argument("--ns", default="1,2,5,10",
                     help="comma-separated goal counts, each in 1,2,5,10")
    run.add_argument("--out", default=None,
                     help="write JSON rows to FILE (default: stdout)")
    args = parser.parse_args(argv)
    try:
        ns = parse_ns(args.ns)
    except ValueError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    rows = benchmark(ns)
    payload = json.dumps(rows, indent=2)
    if args.out:
        Path(args.out).write_text(payload + "\n")
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
