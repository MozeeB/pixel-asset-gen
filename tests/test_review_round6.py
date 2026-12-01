"""Fixes from round six of the parallel review. Each test names the finding."""
import dataclasses
import os
from pathlib import Path

import pytest

import engine.noise as noise
from pipeline import cli, ownership
from pipeline.cli import main
from sprites.registry import CATEGORIES

ROOT = Path(__file__).resolve().parent.parent
NOT_ROOT = pytest.mark.skipif(hasattr(os, "geteuid") and os.geteuid() == 0,
                              reason="root ignores permission bits")


def out(capsys):
    return capsys.readouterr().out


# High: --clean never removes the marker, in any deletion order
def _real_layout(root):
    for cat in CATEGORIES.values():
        for folder in cat.all_dirs():
            (root / folder).mkdir(parents=True, exist_ok=True)
            (root / folder / "x.png").write_text("x")
    for name in ("atlas", "preview"):
        (root / name).mkdir(exist_ok=True)
    (root / ownership.OUTPUT_MARKER).write_text("m")


def test_clean_output_never_removes_the_marker_and_works_in_sorted_order(tmp_path, monkeypatch):
    _real_layout(tmp_path)
    removed = []
    real = ownership.shutil.rmtree
    monkeypatch.setattr(ownership.shutil, "rmtree", lambda p: (removed.append(str(p)), real(p)))
    ownership.clean_output(str(tmp_path))
    assert removed == sorted(removed) and removed
    assert (tmp_path / ownership.OUTPUT_MARKER).exists()


@pytest.mark.parametrize("failing", ["atlas", "characters", "ui", "weapons"])
def test_a_failing_delete_keeps_the_marker_whatever_the_order(tmp_path, monkeypatch, failing):
    _real_layout(tmp_path)
    real = ownership.shutil.rmtree

    def flaky(path):
        if failing in Path(path).parts:
            raise PermissionError("locked")
        real(path)
    monkeypatch.setattr(ownership.shutil, "rmtree", flaky)
    with pytest.raises(OSError):
        ownership.clean_output(str(tmp_path))
    assert (tmp_path / ownership.OUTPUT_MARKER).exists()


def test_a_cleaned_folder_stays_marked_so_the_next_clean_works(tmp_path):
    target = tmp_path / "o"
    main(["--only", "ui", "--no-atlas", "--output", str(target)])
    (target / "notes.txt").write_text("mine")
    assert main(["--only", "ui", "--no-atlas", "--clean", "--output", str(target)]) == 0
    assert (target / ".pixel-asset-gen").exists()
    assert main(["--only", "ui", "--no-atlas", "--clean", "--output", str(target)]) == 0
    assert (target / "notes.txt").read_text() == "mine"


@NOT_ROOT
def test_an_unreadable_folder_is_refused_with_a_message_not_a_traceback(tmp_path):
    locked = tmp_path / "locked"
    locked.mkdir()
    (locked / "x").write_text("x")
    locked.chmod(0o000)
    try:
        message = cli.clean_refusal(str(locked))
    finally:
        locked.chmod(0o755)
    assert message and "read" in message


# Medium: the closing banner never contradicts the errors that were printed
@pytest.mark.parametrize("flag,must_not_say", [("--dry-run", "Would generate 0"),
                                               ("--validate-only", "VALIDATION: PASS")])
def test_banner_admits_errors_in_dry_run_and_validate_only(tmp_path, capsys, monkeypatch, flag,
                                                          must_not_say):
    def boom():
        raise ValueError("kaboom")
    monkeypatch.setitem(CATEGORIES, "ui", dataclasses.replace(CATEGORIES["ui"], generate=boom))
    assert main(["--only", "ui", flag, "--output", str(tmp_path)]) == 1
    text = out(capsys)
    assert "FINISHED WITH 1 ERROR" in text and must_not_say not in text


# Low: small output and parsing problems
def test_only_accepts_a_trailing_comma(tmp_path, capsys):
    assert main(["--only", "ui,", "--no-atlas", "--output", str(tmp_path)]) == 0
    assert "Unknown categories" not in out(capsys)


def test_summary_counts_are_labelled_for_what_they_count(tmp_path, capsys):
    main(["--only", "ui", "--output", str(tmp_path)])
    text = out(capsys)
    assert "Sprites built:" in text and "Unique sprites:" not in text


def test_there_is_one_way_to_set_the_seed_offset():
    assert not hasattr(noise, "set_seed_offset")
    assert hasattr(noise, "seed_offset")


def test_spec_counts_the_json_changes_accurately():
    spec = (ROOT / "docs" / "specs" / "simplify-and-improve-generation.md").read_text()
    assert "49 JSON files" in spec and "mirrored" in spec
