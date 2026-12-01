"""Spec criteria 1, 2, 12, 14: no slop, lint clean, size limits."""
import ast
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def project_files(*suffixes):
    """Files git knows about (tracked or new, never ignored), so local venvs and caches are out."""
    try:
        listed = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT,
                                capture_output=True, text=True, check=True).stdout.splitlines()
    except (FileNotFoundError, subprocess.CalledProcessError):
        pytest.skip("not a git checkout")
    return [ROOT / name for name in listed if name.endswith(suffixes) and (ROOT / name).exists()]


def test_no_em_or_en_dashes():
    bad = [str(p.relative_to(ROOT)) for p in project_files(".py", ".md", ".gd")
           if re.search("[\u2014\u2013]", p.read_text(encoding="utf-8"))]
    assert bad == []


def test_no_banner_comments():
    banner = re.compile(r"^\s*#\s*[=\-]{4,}\s*$", re.M)
    bad = [str(p.relative_to(ROOT)) for p in project_files(".py", ".gd")
           if banner.search(p.read_text(encoding="utf-8"))]
    assert bad == []


def test_no_kingdom_rush_in_docs():
    bad = [str(p.relative_to(ROOT)) for p in project_files(".md")
           if "kingdom rush" in p.read_text(encoding="utf-8").lower()]
    assert bad == []


def test_pyflakes_clean():
    result = subprocess.run(
        [sys.executable, "-m", "pyflakes", "generate_assets.py", "engine", "sprites", "pipeline"],
        cwd=ROOT, capture_output=True, text=True)
    assert result.stdout + result.stderr == ""


def test_files_under_800_lines():
    bad = {str(p.relative_to(ROOT)): len(p.read_text(encoding="utf-8").splitlines())
           for p in project_files(".py") if len(p.read_text(encoding="utf-8").splitlines()) > 800}
    assert bad == {}


def test_functions_under_50_lines():
    too_long = []
    for p in project_files(".py"):
        if "tests" in p.parts:
            continue
        for node in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                length = node.end_lineno - node.lineno + 1
                if length > 50:
                    too_long.append(f"{p.relative_to(ROOT)}:{node.name}={length}")
    assert too_long == []
