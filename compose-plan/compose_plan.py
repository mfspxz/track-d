"""compose-plan: statically validate organelle wiring plans (deterministic)."""
import json
import os
import sys


def validate(units, wires):
    """units: [{id, inputs:[typeref], outputs:[typeref]}].
    wires: [{from_unit, from_out, to_unit, to_in}].
    Returns (ok, findings list)."""
    findings = []
    by_id = {u["id"]: u for u in units}
    driven = set()  # (to_unit, to_in) already driven

    def fail(msg):
        findings.append({"status": "FAIL", "message": msg})

    def ok(msg):
        findings.append({"status": "PASS", "message": msg})

    for w in wires:
        su, tu = w.get("from_unit"), w.get("to_unit")
        if su not in by_id:
            fail("wire %s: unknown source unit %s" % (w, su))
            continue
        if tu not in by_id:
            fail("wire %s: unknown target unit %s" % (w, tu))
            continue
        so, ti = w.get("from_out"), w.get("to_in")
        if so not in by_id[su].get("outputs", []):
            fail("%s: output %r not declared by %s" % (su, so, su))
            continue
        if ti not in by_id[tu].get("inputs", []):
            fail("%s: input %r not declared by %s" % (tu, ti, tu))
            continue
        if so != ti:
            fail("%s.%s -> %s.%s: type mismatch" % (su, so, tu, ti))
            continue
        if (tu, ti) in driven:
            fail("%s.%s: duplicate driver" % (tu, ti))
            continue
        driven.add((tu, ti))
        ok("%s.%s -> %s.%s wired" % (su, so, tu, ti))

    for u in units:
        for inp in u.get("inputs", []):
            if (u["id"], inp) not in driven:
                findings.append({"status": "WARN",
                                 "message": "%s.%s unwired" % (u["id"], inp)})

    # cycle detection over unit graph
    edges = {}
    for w in wires:
        if w.get("from_unit") in by_id and w.get("to_unit") in by_id:
            edges.setdefault(w["from_unit"], set()).add(w["to_unit"])
    visiting, done = set(), set()
    def visit(n, path):
        if n in done:
            return False
        if n in visiting:
            fail("cycle detected: %s" % " -> ".join(path + [n]))
            return True
        visiting.add(n)
        cyc = any(visit(m, path + [n]) for m in edges.get(n, ()))
        visiting.discard(n)
        done.add(n)
        return cyc
    for u in units:
        visit(u["id"], [])

    bad = [f for f in findings if f["status"] == "FAIL"]
    return (not bad), findings


def main(argv):
    if len(argv) != 2 or argv[1] in ("-h", "--help"):
        print("usage: python3 -m compose_plan <plan.json>", file=sys.stderr)
        print("plan.json: {units:[{id,inputs[],outputs[]}], wires:[{from_unit,from_out,to_unit,to_in}]}")
        return 2
    try:
        with open(argv[1], encoding="utf-8") as f:
            plan = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        print("compose-plan: cannot load %s: %s" % (argv[1], e), file=sys.stderr)
        return 2
    ok, findings = validate(plan.get("units", []), plan.get("wires", []))
    for f in findings:
        print("[%s] %s" % (f["status"], f["message"]))
    print("verdict: %s" % ("WIRING-VALID" if ok else "WIRING-INVALID"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
