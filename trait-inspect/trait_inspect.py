"""trait-inspect: parse the Organelle trait source into a capability inventory (deterministic)."""
import json
import os
import re
import sys

DEFAULT_SRC = os.path.expanduser("~/workspace/organelle/core/src/lib.rs")

TRAIT_RE = re.compile(r"pub trait (\w+)(?::\s*([^{]+))?\s*\{")
FN_RE = re.compile(r"^\s*fn\s+(\w+)\s*\(")
ENUM_RE = re.compile(r"^pub enum (\w+)")
STRUCT_RE = re.compile(r"^pub struct (\w+)")
VARIANT_RE = re.compile(r"^\s*(\w+)\s*(?:\(|\{|,|$)")


def inspect_src(path=DEFAULT_SRC):
    with open(path, encoding="utf-8") as f:
        src = f.read()
    lines = src.splitlines()
    inv = {"source": path, "traits": {}, "enums": {}, "structs": {}}
    cur_trait = None
    cur_enum = None
    depth = 0
    for line in lines:
        m = TRAIT_RE.match(line)
        if m:
            cur_trait = m.group(1)
            inv["traits"][cur_trait] = {"bounds": (m.group(2) or "").strip(),
                                       "methods": [], "defaulted": []}
            depth = 1
            continue
        m = ENUM_RE.match(line)
        if m:
            cur_enum = m.group(1)
            inv["enums"][cur_enum] = []
            depth = 1
            continue
        m = STRUCT_RE.match(line)
        if m:
            inv["structs"][m.group(1)] = True
            cur_enum = None
            continue
        if cur_trait and depth:
            fm = FN_RE.match(line)
            if fm:
                name = fm.group(1)
                defaulted = "{" in line or "=>" in "".join(lines[max(0, lines.index(line)-1):lines.index(line)+1])
                inv["traits"][cur_trait]["methods"].append(name)
                if defaulted:
                    inv["traits"][cur_trait]["defaulted"].append(name)
            depth += line.count("{") - line.count("}")
            if depth <= 0:
                cur_trait = None
        elif cur_enum and depth:
            vm = VARIANT_RE.match(line)
            if vm and vm.group(1) not in ("pub", "fn", "let", "if", "match", "return"):
                inv["enums"][cur_enum].append(vm.group(1))
            depth += line.count("{") - line.count("}")
            if depth <= 0:
                cur_enum = None
    return inv


def main(argv):
    if len(argv) > 1 and argv[1] in ("-h", "--help"):
        print("usage: python3 -m trait_inspect [path/to/lib.rs]")
        return 0
    path = argv[1] if len(argv) > 1 else DEFAULT_SRC
    if not os.path.isfile(path):
        print("trait-inspect: not found: %s" % path, file=sys.stderr)
        return 2
    inv = inspect_src(path)
    print(json.dumps(inv, indent=1))
    t = inv["traits"].get("Organelle", {})
    print("trait Organelle: %d methods (%d defaulted)" %
          (len(t.get("methods", [])), len(t.get("defaulted", []))),
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
