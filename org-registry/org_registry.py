"""org-registry: list and inspect factory-built organelles (deterministic)."""
import json
import os
import sys

FACTORY = os.path.expanduser("~/workspace/organelle/factory")


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def scan_job(job_dir):
    """Return a registry entry dict for one factory job dir."""
    entry = {"job": os.path.basename(job_dir.rstrip("/")), "path": job_dir,
             "units": [], "state": "unknown", "orphans": []}
    state_p = os.path.join(job_dir, "state.json")
    comp_p = os.path.join(job_dir, "receipts", "composition.json")
    try:
        state = load_json(state_p)
    except (OSError, json.JSONDecodeError):
        entry["state"] = "no-state"
        return entry
    for u in state.get("units", []):
        uid = u.get("id", "?")
        rec = {"id": uid, "status": u.get("status", "?"),
               "provider": None, "valence": None, "test_pass": None,
               "artifacts_ok": None}
        rp = u.get("receipt_path", "")
        try:
            r = load_json(rp)
            rec["provider"] = r.get("provider")
            rec["valence"] = r.get("valence")
            rec["test_pass"] = r.get("test_pass")
            missing = [a.get("path") for a in r.get("artifacts", [])
                       if not os.path.isfile(a.get("path", ""))]
            rec["artifacts_ok"] = not missing
            entry["orphans"].extend(missing)
        except (OSError, json.JSONDecodeError):
            rec["status"] = "receipt-unreadable"
        entry["units"].append(rec)
    if os.path.isfile(comp_p):
        try:
            comp = load_json(comp_p)
            entry["plan_hash"] = comp.get("plan_hash", "")[:12]
            entry["composition_test_pass"] = comp.get("test_pass")
            entry["state"] = "composed"
        except (OSError, json.JSONDecodeError):
            entry["state"] = "composition-unreadable"
    elif entry["units"]:
        entry["state"] = "built"
    return entry


def scan_factory(factory_dir=FACTORY):
    entries = []
    if not os.path.isdir(factory_dir):
        return entries
    for name in sorted(os.listdir(factory_dir)):
        job = os.path.join(factory_dir, name)
        if os.path.isdir(job) and os.path.isfile(os.path.join(job, "state.json")):
            entries.append(scan_job(job))
    return entries


def main(argv):
    if len(argv) < 2 or argv[1] not in ("list", "show"):
        print("usage: python3 -m org_registry list | show <job>", file=sys.stderr)
        return 2
    if argv[1] == "list":
        for e in scan_factory():
            n = len(e["units"])
            tested = sum(1 for u in e["units"] if u.get("test_pass"))
            print("%s: state=%s units=%d tested=%d orphans=%d" %
                  (e["job"], e["state"], n, tested, len(e["orphans"])))
        return 0
    entries = {e["job"]: e for e in scan_factory()}
    e = entries.get(argv[2])
    if e is None:
        print("org-registry: unknown job %s" % argv[2], file=sys.stderr)
        return 2
    print(json.dumps(e, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
