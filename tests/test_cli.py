"""Spec criteria 3, 8, 9: startup check and new flags, end to end."""
import subprocess
import sys
from pathlib import Path

from pipeline.pyversion import check_python

ROOT = Path(__file__).resolve().parent.parent


def run(*args):
    return subprocess.run([sys.executable, "generate_assets.py", *args],
                          cwd=ROOT, capture_output=True, text=True)


def test_old_python_gets_clear_message():
    assert "3.10" in check_python((3, 9, 6))
    assert check_python((3, 10, 0)) is None


def test_godot_flag_writes_tres_for_animated_only(tmp_path):
    result = run("--only", "enemies,items", "--godot", "--no-atlas", "--output", str(tmp_path))
    assert result.returncode == 0, result.stderr
    tres = list(tmp_path.rglob("*.tres"))
    assert tres, "no .tres written"
    assert not list((tmp_path / "items").rglob("*.tres"))
    assert 'res://' + tmp_path.name in tres[0].read_text()


def test_preview_flag_writes_contact_sheet(tmp_path):
    result = run("--only", "objects", "--preview", "--no-atlas", "--output", str(tmp_path))
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "preview" / "contact_sheet.png").exists()


def test_dry_run_writes_nothing(tmp_path):
    out = tmp_path / "out"
    result = run("--only", "objects", "--godot", "--preview", "--dry-run", "--output", str(out))
    assert result.returncode == 0, result.stderr
    assert "[DRY]" in result.stdout
    assert not out.exists() or not any(out.rglob("*.*"))


def test_unknown_category_exits_nonzero():
    result = run("--only", "nope")
    assert result.returncode != 0 and "Unknown categories" in result.stdout


def test_seed_changes_noise_based_art_and_zero_keeps_it(tmp_path):
    base, seeded, zero = tmp_path / "a", tmp_path / "b", tmp_path / "c"
    run("--only", "terrain", "--types", "grass", "--no-atlas", "--output", str(base))
    grass_args = ("--only", "terrain", "--types", "grass", "--no-atlas")
    run(*grass_args, "--seed", "7", "--output", str(seeded))
    run(*grass_args, "--seed", "0", "--output", str(zero))

    def grass(d):
        return (d / "terrain" / "grass.png").read_bytes()

    assert grass(base) != grass(seeded)
    assert grass(base) == grass(zero)


def test_no_metadata_writes_no_json(tmp_path):
    result = run("--only", "enemies,terrain", "--no-metadata", "--no-atlas",
                 "--output", str(tmp_path))
    assert result.returncode == 0, result.stderr
    assert list(tmp_path.rglob("*.png"))
    assert list(tmp_path.rglob("*.json")) == []


def test_default_run_still_writes_json(tmp_path):
    run("--only", "enemies", "--types", "slime", "--no-atlas", "--output", str(tmp_path))
    assert (tmp_path / "characters" / "enemies" / "slime.json").exists()
