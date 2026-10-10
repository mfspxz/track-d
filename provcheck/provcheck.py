"""provcheck: verify factory provenance chains (deterministic)."""
import hashlib
import json
import os
import sys


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_json(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def verify_job(job_dir):
    """Verify a factory job dir. Returns (ok, findings list)."""
    findings = []
    receipts = os.path.join(job_dir, "receipts")
    units_dir = os.path.join(receipts, "units")
    comp_path = os.path.join(receipts, "composition.json")

    def fail(check, msg):
        findings.append({"check": check, "status": "FAIL", "message": msg})

    def ok(check, msg):
        findings.append({"check": check, "status": "PASS", "message": msg})

    if not os.path.isdir(receipts):
        return False, [{"check": "layout", "status": "FAIL",
                        "message": "no receipts/ dir in %s" % job_dir}]
    try:
        comp = load_json(comp_path)
    except (OSError, json.JSONDecodeError) as e:
        return False, [{"check": "composition", "status": "FAIL",
                        "message": "cannot load composition.json: %s" % e}]

    comp_input = comp.get("input_hash", "")
    unit_files = sorted(f for f in os.listdir(units_dir) if f.endswith(".receipt.json"))
    if not unit_files:
        fail("units", "no unit receipts found")
    for uf in unit_files:
        upath = os.path.join(units_dir, uf)
        try:
            u = load_json(upath)
        except (OSError, json.JSONDecodeError) as e:
            fail("unit-load", "%s: %s" % (uf, e))
            continue
        uid = u.get("unit_id", uf)
        # 1. input-hash anchor
        if u.get("input_hash") == comp_input and comp_input:
            ok("input-anchor", "%s input_hash matches composition" % uid)
        else:
            fail("input-anchor", "%s input_hash %r != composition %r"
                 % (uid, u.get("input_hash"), comp_input))
        # 2. artifact digests
        for art in u.get("artifacts", []):
            apath = art.get("path", "")
            want = art.get("sha256", "")
            if not os.path.isfile(apath):
                fail("artifact-exists", "%s: %s not on disk" % (uid, apath))
                continue
            got = sha256_file(apath)
            if got == want:
                ok("artifact-digest", "%s: %s digest matches" % (uid, os.path.basename(apath)))
            else:
                fail("artifact-digest", "%s: %s digest MISMATCH (want %s, got %s)"
                     % (uid, apath, want[:12], got[:12]))
        # 3. unit-hash binding in composition
        uh = [x for x in comp.get("unit_hashes", []) if x.get("unit_id") == uid]
        if not uh:
            fail("unit-binding", "%s not listed in composition unit_hashes" % uid)
            continue
        got_rh = sha256_file(upath)  # factory: sha256 of raw receipt file bytes
        if uh[0].get("receipt_hash") == got_rh:
            ok("unit-binding", "%s receipt hash matches composition" % uid)
        else:
            fail("unit-binding", "%s receipt hash MISMATCH" % uid)
        # 4. test_pass is a claim, reported not proven
        findings.append({"check": "test-claim", "status": "CLAIM",
                         "message": "%s test_pass=%s (self-attested)"
                         % (uid, u.get("test_pass"))})
    bad = [f for f in findings if f["status"] == "FAIL"]
    return (not bad), findings


def main(argv):
    if len(argv) != 2:
        print("usage: python3 -m provcheck <factory-job-dir>", file=sys.stderr)
        return 2
    ok, findings = verify_job(argv[1])
    for f in findings:
        print("[%s] %s: %s" % (f["status"], f["check"], f["message"]))
    print("verdict: %s" % ("PROVENANCE-INTACT" if ok else "PROVENANCE-BROKEN"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
