"""Tests for trait-inspect (deterministic)."""
import json
import os
import subprocess
import sys
import tempfile

import trait_inspect

HERE = os.path.dirname(os.path.abspath(__file__))
REAL_SRC = os.path.expanduser("~/workspace/organelle/core/src/lib.rs")


def test_real_trait_methods():
    inv = trait_inspect.inspect_src(REAL_SRC)
    t = inv["traits"]["Organelle"]
    for m in ("name", "layer", "mutation_class", "inputs", "outputs",
              "membrane", "execute", "validate_outputs", "run"):
        assert m in t["methods"], m
    assert set(t["defaulted"]) == {"membrane", "validate_outputs", "run"}
    assert t["bounds"] == "Send + Sync"


def test_real_enums():
    inv = trait_inspect.inspect_src(REAL_SRC)
    assert set(inv["enums"]["Layer"]) == {"Global", "Domain", "Client"}
    assert set(inv["enums"]["Valence"]) == {"Positive", "Negative", "Unknown"}
    assert "TypeMismatch" in inv["enums"]["OrganelleError"]


def test_real_structs():
    inv = trait_inspect.inspect_src(REAL_SRC)
    assert set(inv["structs"]) >= {"TypeRef", "TypedValue", "Composed"}


def test_fixture_trait():
    src = '''pub trait Widget: Send {
    fn name(&self) -> &str;
    fn run(&self) -> i32 {
        42
    }
}
pub enum Color {
    Red,
    Green,
}
pub struct Point {
    pub x: i32,
}
'''
    with tempfile.NamedTemporaryFile("w", suffix=".rs", delete=False) as fh:
        fh.write(src)
        p = fh.name
    try:
        inv = trait_inspect.inspect_src(p)
        assert inv["traits"]["Widget"]["methods"] == ["name", "run"]
        assert inv["traits"]["Widget"]["defaulted"] == ["run"]
        assert inv["enums"]["Color"] == ["Red", "Green"]
        assert "Point" in inv["structs"]
    finally:
        os.unlink(p)


def test_cli_missing_file():
    r = subprocess.run([sys.executable, "-m", "trait_inspect", "/nope.rs"],
                       capture_output=True, cwd=HERE)
    assert r.returncode == 2


def test_cli_json_valid():
    r = subprocess.run([sys.executable, "-m", "trait_inspect", REAL_SRC],
                       capture_output=True, cwd=HERE)
    assert r.returncode == 0, r.stderr.decode()
    inv = json.loads(r.stdout.decode())
    assert inv["traits"]["Organelle"]["methods"]
