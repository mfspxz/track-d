"""CLI for the factory build ledger.

    python -m buildlog record --job JOB --input-hash H --plan-hash H \
        --passed N --failed N [--stage S] [--provider P] [--elapsed T]
    python -m buildlog list
    python -m buildlog show JOB_ID
    python -m buildlog query [--provider P] [--stage S]
    python -m buildlog totals

Ledger file: build-ledger.jsonl in the current directory, or --ledger PATH.
"""

import argparse
import json
import sys

import buildlog


def cmd_record(args):
    entry = buildlog.make_entry(
        job_id=args.job,
        input_hash=args.input_hash,
        plan_hash=args.plan_hash,
        passed=args.passed,
        failed=args.failed,
        provider=args.provider,
        elapsed_secs=args.elapsed,
        stage=args.stage,
    )
    try:
        buildlog.append_entry(entry, path=args.ledger)
    except ValueError as exc:
        print("error: " + str(exc), file=sys.stderr)
        return 2
    print(json.dumps({"recorded": entry["job_id"], "stage": entry["stage"]}))
    return 0


def cmd_list(args):
    entries, malformed = buildlog.read_entries(args.ledger)
    for e in entries:
        print(json.dumps(e))
    if malformed:
        print("skipped malformed lines: " + ",".join(map(str, malformed)),
              file=sys.stderr)
    return 0


def cmd_show(args):
    rows = buildlog.show_job(args.job_id, path=args.ledger)
    if not rows:
        print("error: no entries for job " + args.job_id, file=sys.stderr)
        return 1
    for e in rows:
        print(json.dumps(e))
    return 0


def cmd_query(args):
    rows, malformed = buildlog.query(args.ledger, provider=args.provider,
                                     stage=args.stage)
    for e in rows:
        print(json.dumps(e))
    if malformed:
        print("skipped malformed lines: " + ",".join(map(str, malformed)),
              file=sys.stderr)
    return 0


def cmd_totals(args):
    print(json.dumps(buildlog.totals(args.ledger)))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="buildlog")
    parser.add_argument("--ledger", default="build-ledger.jsonl",
                        help="ledger file path")
    sub = parser.add_subparsers(dest="cmd", required=True)

    rec = sub.add_parser("record")
    rec.add_argument("--job", required=True)
    rec.add_argument("--input-hash", required=True)
    rec.add_argument("--plan-hash", required=True)
    rec.add_argument("--passed", type=int, required=True)
    rec.add_argument("--failed", type=int, required=True)
    rec.add_argument("--stage", default="dispatch",
                     choices=buildlog.VALID_STAGES)
    rec.add_argument("--provider", default="deepseek")
    rec.add_argument("--elapsed", type=float, default=0.0)
    rec.set_defaults(fn=cmd_record)

    sub.add_parser("list").set_defaults(fn=cmd_list)

    shw = sub.add_parser("show")
    shw.add_argument("job_id")
    shw.set_defaults(fn=cmd_show)

    qry = sub.add_parser("query")
    qry.add_argument("--provider")
    qry.add_argument("--stage", choices=buildlog.VALID_STAGES)
    qry.set_defaults(fn=cmd_query)

    sub.add_parser("totals").set_defaults(fn=cmd_totals)

    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
