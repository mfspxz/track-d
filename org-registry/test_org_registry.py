"""Tests for org-registry (deterministic, fixture-based)."""
import json
import os
import subprocess
import sys
import tempfile

import org_registry

HERE = os.path.dirname(os.path.abspath(__file__))


def make_job(tmp, name, units=2, with_composition=True, orphan=False):
    job = os.path.join(tmp, name)
    units_dir = os.path.join(job, "receipts", "units")
    os.makedirs(units_dir)
    state_units = []
    for i in range(1, units + 1):
        uid = "u%d" % i
        art = os.path.join(job, uid + ".rs")
        with open(art, "w") as f:
            f.write("// %s\n" % uid)
        if orphan and i == units:
            os.unlink(art)
        import hashlib
        sha = hashlib.sha256(open(art, "rb").read()).hexdigest() if os.path.isfile(art) else "0" * 64
        rec = {"unit_id": uid, "provider": "deepseek", "valence": "positive",
               "input_hash": "ab" * 32,
               "artifacts": [{"path": art, "sha256": sha}],
               "test_pass": True, "elapsed_secs": 1}
        rp = os.path.join(units_dir, uid + ".receipt.json")
        with open(rp, "w") as f:
            json.dump(rec, f)
        state_units.append({"id": uid, "status": "done",
                            "worktree": os.path.join(job, "worktrees", uid),
                            "receipt_path": rp})
    with open(os.path.join(job, "state.json"), "w") as f:
        json.dump({"units": state_units}, f)
    if with_composition:
        with open(os.path.join(job, "receipts", "composition.json"), "w") as f:
            json.dump({"units": [u["id"] for u in state_units], "test_pass": True,
                       "plan_hash": "cd" * 32, "input_hash": "ab" * 32,
                       "unit_hashes": []}, f)
    return job


def test_scan_composed_job():
    with tempfile.TemporaryDirectory() as tmp:
        make_job(tmp, "job-a")
        e = org_registry.scan_job(os.path.join(tmp, "job-a"))
        assert e["state"] == "composed"
        assert len(e["units"]) == 2
        assert all(u["artifacts_ok"] for u in e["units"])
        assert e["orphans"] == []


def test_scan_built_not_composed():
    with tempfile.TemporaryDirectory() as tmp:
        make_job(tmp, "job-b", with_composition=False)
        e = org_registry.scan_job(os.path.join(tmp, "job-b"))
        assert e["state"] == "built"


def test_orphan_detected():
    with tempfile.TemporaryDirectory() as tmp:
        make_job(tmp, "job-c", orphan=True)
        e = org_registry.scan_job(os.path.join(tmp, "job-c"))
        assert len(e["orphans"]) == 1
        assert not e["units"][-1]["artifacts_ok"]


def test_no_state():
    with tempfile.TemporaryDirectory() as tmp:
        e = org_registry.scan_job(tmp)
        assert e["state"] == "no-state"


def test_cli_list_real_factory():
    r = subprocess.run([sys.executable, "-m", "org_registry", "list"],
                       capture_output=True, cwd=HERE)
    out = r.stdout.decode()
    assert r.returncode == 0, r.stderr.decode()
    assert "demo-job" in out


def test_cli_show_unknown():
    r = subprocess.run([sys.executable, "-m", "org_registry", "show", "nope"],
                       capture_output=True, cwd=HERE)
    assert r.returncode == 2


def test_cli_usage():
    r = subprocess.run([sys.executable, "-m", "org_registry"], capture_output=True, cwd=HERE)
    assert r.returncode == 2
