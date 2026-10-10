"""wo-lint: static checker for numbered-goal work orders (deterministic)."""
import re
import sys

GOAL_RE = re.compile(r"^Goal\s+(\d+)\s*\[([^\]]*)\]\s*:\s*(.*)$")
DONEWHEN_RE = re.compile(r"^Done-When\s*:\s*(.+)$", re.IGNORECASE)
RULES = [
    ("WO-GOAL-SEQUENCE", "goals numbered sequentially from 1"),
    ("WO-TYPE-TAG", "every goal carries a bracketed type tag"),
    ("WO-DONE-WHEN", "every goal has a Done-When line"),
    ("WO-OBJECTIVE", "objective section is non-empty"),
    ("WO-DEV-RULES", "development rules section is present"),
    ("WO-NO-DUP", "no duplicate goal numbers"),
    ("WO-NONEMPTY", "goal text is non-empty"),
]


def lint(text):
    """Return a list of finding dicts: {rule, line, message, fix}."""
    findings = []
    lines = text.splitlines()
    goals = {}  # num -> {"tag":..., "text":..., "line":...}
    order = []
    donewhen = set()
    in_objective = False
    objective_text = ""
    in_rules = False
    rules_text = ""
    cur_goal = None

    for i, raw in enumerate(lines, 1):
        line = raw.strip()
        low = line.lower()
        if low.startswith("objective"):
            in_objective, in_rules = True, False
            objective_text += line.split(":", 1)[1] + " " if ":" in line else ""
            continue
        if low.startswith("development rules"):
            in_objective, in_rules = False, True
            rules_text += line.split(":", 1)[1] + " " if ":" in line else ""
            continue
        if low.startswith("goal "):
            in_objective, in_rules = False, False
        if in_objective:
            objective_text += line + " "
        if in_rules:
            rules_text += line + " "

        m = GOAL_RE.match(line)
        if m:
            num = int(m.group(1))
            tag = m.group(2).strip()
            gtext = m.group(3).strip()
            if num in goals:
                findings.append({
                    "rule": "WO-NO-DUP", "line": i,
                    "message": "duplicate goal number %d" % num,
                    "fix": "renumber so each goal has a unique number",
                })
            goals[num] = {"tag": tag, "text": gtext, "line": i}
            order.append(num)
            cur_goal = num
            if not tag:
                findings.append({
                    "rule": "WO-TYPE-TAG", "line": i,
                    "message": "goal %d has an empty type tag" % num,
                    "fix": "add a bracketed type tag, e.g. [implement]",
                })
            if not gtext:
                findings.append({
                    "rule": "WO-NONEMPTY", "line": i,
                    "message": "goal %d text is empty" % num,
                    "fix": "write the goal description or remove the goal",
                })
            continue
        dm = DONEWHEN_RE.match(line)
        if dm and cur_goal is not None:
            if not dm.group(1).strip():
                findings.append({
                    "rule": "WO-DONE-WHEN", "line": i,
                    "message": "goal %d Done-When is empty" % cur_goal,
                    "fix": "state the completion criterion",
                })
            else:
                donewhen.add(cur_goal)
            continue

    for num in order:
        if num not in donewhen:
            findings.append({
                "rule": "WO-DONE-WHEN", "line": goals[num]["line"],
                "message": "goal %d has no Done-When line" % num,
                "fix": "add a Done-When: line under the goal",
            })

    expected = list(range(1, len(order) + 1))
    if order != expected:
        findings.append({
            "rule": "WO-GOAL-SEQUENCE", "line": goals[order[-1]]["line"] if order else 0,
            "message": "goal numbers %s are not sequential from 1" % (order,),
            "fix": "renumber goals sequentially starting at 1",
        })

    if not objective_text.strip():
        findings.append({
            "rule": "WO-OBJECTIVE", "line": 1,
            "message": "objective section is empty or missing",
            "fix": "write a non-empty Objective section",
        })
    if not rules_text.strip():
        findings.append({
            "rule": "WO-DEV-RULES", "line": 1,
            "message": "development rules section is empty or missing",
            "fix": "add a Development rules section",
        })
    return findings


def main(argv):
    if len(argv) != 2:
        print("usage: python3 -m wolint <workorder>", file=sys.stderr)
        return 2
    try:
        with open(argv[1], encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        print("wo-lint: cannot read %s: %s" % (argv[1], e), file=sys.stderr)
        return 2
    findings = lint(text)
    for f in findings:
        print("%s:%d [%s] %s -- fix: %s" % (argv[1], f["line"], f["rule"], f["message"], f["fix"]))
    print("%d finding(s)" % len(findings))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
