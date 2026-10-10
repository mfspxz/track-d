"""wo-bridge: pipeline work order -> factory build request (deterministic)."""
import hashlib
import json
import os
import re
import sys
import urllib.request

GOAL_RE = re.compile(r"^Goal\s+(\d+)\s*\[([^\]]*)\]\s*:\s*(.*)$")
FACTORY_BUILD_URL = "http://localhost:8090/build"


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def parse_work_order(text):
    """Extract objective, dev rules, goals from a pipeline work order."""
    lines = text.splitlines()
    objective, rules, goals = "", "", []
    section = None
    buf = []
    for raw in lines:
        line = raw.strip()
        low = line.lower()
        if low.startswith("objective"):
            section = "objective"
            buf = [line.split(":", 1)[1] if ":" in line else ""]
            continue
        if low.startswith("development rules"):
            if section == "objective":
                objective = " ".join(buf).strip()
            section = "rules"
            buf = [line.split(":", 1)[1] if ":" in line else ""]
            continue
        m = GOAL_RE.match(line)
        if m:
            if section == "rules":
                rules = " ".join(buf).strip()
            section = "goals"
            goals.append({"n": int(m.group(1)), "type": m.group(2).strip(),
                          "text": m.group(3).strip()})
            continue
        if section in ("objective", "rules"):
            buf.append(line)
    return {"objective": objective, "dev_rules": rules, "goals": goals}


def build_request(wo_text):
    """Map a pipeline work order to a factory build request payload."""
    wo = parse_work_order(wo_text)
    return {
        "work_order": wo_text,
        "input_hash": sha256_text(wo_text),
        "mapping": {
            "objective": wo["objective"],
            "constraints": wo["dev_rules"],
            "units": [{"unit_id": "u%d" % g["n"], "goal_type": g["type"],
                       "prompt": g["text"]} for g in wo["goals"]],
        },
        "target": "factory",
        "note": "factory emits Rust organelles only; see BRIDGE-LIMITS.md",
    }


def post_build(payload, url=FACTORY_BUILD_URL, timeout=10):
    """POST the work order to a running factory UI. Returns (ok, response dict)."""
    data = json.dumps({"work_order": payload["work_order"]}).encode()
    req = urllib.request.Request(url, data=data,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return True, json.loads(resp.read().decode())
    except Exception as e:
        return False, {"error": "%s: %s" % (type(e).__name__, e)}


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print("usage: python3 -m wo_bridge <workorder> [--post] [--out FILE]")
        return 2
    try:
        with open(argv[1], encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        print("wo-bridge: cannot read %s: %s" % (argv[1], e), file=sys.stderr)
        return 2
    payload = build_request(text)
    out = None
    do_post = False
    i = 2
    while i < len(argv):
        if argv[i] == "--post":
            do_post = True
        elif argv[i] == "--out" and i + 1 < len(argv):
            out = argv[i + 1]
            i += 1
        else:
            print("wo-bridge: bad flag %s" % argv[i], file=sys.stderr)
            return 2
        i += 1
    if do_post:
        ok, resp = post_build(payload)
        print(json.dumps({"posted": ok, "response": resp}, indent=1))
        return 0 if ok else 1
    doc = json.dumps(payload, indent=1)
    if out:
        with open(out, "w", encoding="utf-8") as f:
            f.write(doc)
        print("wrote %s (%d units)" % (out, len(payload["mapping"]["units"])))
    else:
        print(doc)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
