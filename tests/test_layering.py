"""Spec criterion 16: engine < sprites < pipeline, no upward imports."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORBIDDEN = {"engine": {"sprites", "pipeline"}, "sprites": {"pipeline"}}


def imported_roots(path):
    roots = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            roots.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            roots.add(node.module.split(".")[0])
    return roots


def test_layers_do_not_import_upward():
    violations = []
    for layer, banned in FORBIDDEN.items():
        for path in (ROOT / layer).rglob("*.py"):
            hit = imported_roots(path) & banned
            if hit:
                violations.append(f"{path.relative_to(ROOT)} imports {sorted(hit)}")
    assert violations == []


def test_entry_point_is_thin_and_has_no_path_hack():
    text = (ROOT / "generate_assets.py").read_text()
    assert len(text.splitlines()) <= 15
    assert "sys.path.insert" not in text
