"""interop-check: validate Rust/Python JSON interop contracts (deterministic)."""
import json
import math
import os
import sys

LARGE_INT = 2 ** 53


def check_document(raw):
    """Check raw JSON bytes for interop hazards. Returns findings list."""
    findings = []
    if raw.startswith(b"\xef\xbb\xbf"):
        findings.append(("FAIL", "bom", "document starts with UTF-8 BOM"))
    text = raw.decode("utf-8", errors="replace")
    try:
        doc = json.loads(text)
    except json.JSONDecodeError as e:
        return [("FAIL", "parse", "invalid JSON: %s" % e)]
    # duplicate keys (last-wins is silent)
    seen, dups = set(), set()

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k in seen:
                    dups.add(k)
                seen.add(k)
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    # duplicate detection needs raw pairs; re-parse with object_pairs_hook
    def hook(pairs):
        keys = [k for k, _ in pairs]
        for k in keys:
            if keys.count(k) > 1:
                dups.add(k)
        return dict(pairs)
    try:
        json.loads(text, object_pairs_hook=hook)
    except json.JSONDecodeError:
        pass
    for k in sorted(dups):
        findings.append(("FAIL", "dupkey", "duplicate key %r (last-wins, silent)" % k))
    # large ints and non-finite floats
    def walk_nums(o):
        if isinstance(o, bool):
            return
        if isinstance(o, int) and abs(o) >= LARGE_INT:
            findings.append(("WARN", "bigint", "integer %d beyond 2^53 (JS precision loss)" % o))
        elif isinstance(o, float) and not math.isfinite(o):
            findings.append(("FAIL", "nonfinite", "non-finite float (serde_json rejects)"))
        elif isinstance(o, dict):
            for v in o.values():
                walk_nums(v)
        elif isinstance(o, list):
            for v in o:
                walk_nums(v)
    walk_nums(doc)
    # round-trip stability
    rt = json.loads(json.dumps(doc, sort_keys=True))
    if rt != doc:
        findings.append(("FAIL", "roundtrip", "round-trip unstable"))
    else:
        findings.append(("PASS", "roundtrip", "round-trip stable"))
    if not [f for f in findings if f[0] == "FAIL"]:
        findings.append(("PASS", "document", "no interop hazards"))
    return findings


def check_schema(doc, schema, prefix=""):
    """schema: {field: type-name | {nested} | [elem-type]}. Returns findings."""
    findings = []
    want_types = {"str": str, "int": int, "float": float, "bool": bool,
                  "list": list, "dict": dict, "null": type(None)}
    for field, want in schema.items():
        path = "%s.%s" % (prefix, field) if prefix else field
        if field not in doc:
            findings.append(("FAIL", "schema", "missing required field %r" % path))
            continue
        val = doc[field]
        if isinstance(want, dict):
            if not isinstance(val, dict):
                findings.append(("FAIL", "schema", "%r not an object" % path))
            else:
                findings.extend(check_schema(val, want, path))
        elif isinstance(want, list):
            if isinstance(val, list) and want and isinstance(want[0], dict):
                for i, e in enumerate(val):
                    if not isinstance(e, dict):
                        findings.append(("FAIL", "schema", "%r[%d] not an object" % (path, i)))
                    else:
                        findings.extend(check_schema(e, want[0], "%s[%d]" % (path, i)))
            elif isinstance(val, list) and want and isinstance(want[0], str):
                t = want_types[want[0]]
                for i, e in enumerate(val):
                    if not isinstance(e, t) or (want[0] == "int" and isinstance(e, bool)):
                        findings.append(("FAIL", "schema", "%r[%d] not %s" % (path, i, want[0])))
                    else:
                        findings.append(("PASS", "schema", "%r[%d] ok" % (path, i)))
            elif not isinstance(val, list):
                # union form: value must match one of the named types
                names = [w for w in want if isinstance(w, str)]
                good = any(isinstance(val, want_types[w]) and
                           not (w == "int" and isinstance(val, bool)) for w in names)
                if good:
                    findings.append(("PASS", "schema", "%r ok (union)" % path))
                else:
                    findings.append(("FAIL", "schema", "%r not one of %s (got %s)"
                                     % (path, names, type(val).__name__)))
            else:
                findings.append(("FAIL", "schema", "%r: bad schema form" % path))
        elif isinstance(want, str):
            t = want_types[want]
            if not isinstance(val, t) or (want == "int" and isinstance(val, bool)):
                findings.append(("FAIL", "schema", "%r not %s (got %s)"
                                 % (path, want, type(val).__name__)))
            else:
                findings.append(("PASS", "schema", "%r ok" % path))
    return findings


RECEIPT_SCHEMA = {
    "unit_id": "str", "provider": "str", "valence": "str",
    "input_hash": "str", "artifacts": [{"path": "str", "sha256": "str"}],
    "test_pass": "bool", "elapsed_secs": ["int", "float"],
}


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print("usage: python3 -m interop_check <json-file> [--schema receipt]")
        return 2
    try:
        with open(argv[1], "rb") as f:
            raw = f.read()
    except OSError as e:
        print("interop-check: cannot read %s: %s" % (argv[1], e), file=sys.stderr)
        return 2
    findings = check_document(raw)
    if "--schema" in argv:
        idx = argv.index("--schema")
        which = argv[idx + 1] if idx + 1 < len(argv) else "receipt"
        schema = RECEIPT_SCHEMA if which == "receipt" else {}
        try:
            doc = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            doc = None
        if doc is not None:
            findings.extend(check_schema(doc, schema))
    for status, kind, msg in findings:
        print("[%s] %s: %s" % (status, kind, msg))
    bad = [f for f in findings if f[0] == "FAIL"]
    print("verdict: %s" % ("INTEROP-CLEAN" if not bad else "INTEROP-DIRTY"))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
