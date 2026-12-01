"""Fixes from round four of the parallel review. Each test names the finding."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

import engine.noise as noise
from engine import look
from engine.sprite import solid_bbox
from pipeline import build as build_mod
from pipeline import cli, ownership
from pipeline.cli import main
from pipeline.look import look_steps
from pipeline.options import BuildOptions, Filters
from pipeline.pyversion import check_python
from sprites.registry import CATEGORIES, Category
from tests.pixel_hash import hash_tree

ROOT = Path(__file__).resolve().parent.parent
BASELINES = ("baseline_hashes.json", "baseline_vivid_hashes.json", "baseline_json_hashes.json",
             "baseline_vivid_json_hashes.json")


def out(capsys):
    return capsys.readouterr().out


# High: regenerating baselines must never overwrite the committed ones during a test run
def test_regen_script_writes_where_it_is_told_and_matches_the_committed_baselines(tmp_path):
    committed = {n: (ROOT / "tests" / n).read_bytes() for n in BASELINES}
    subprocess.run([sys.executable, "tests/regen_baselines.py", str(tmp_path)], cwd=ROOT,
                   check=True, capture_output=True)
    for name in BASELINES:
        # writing into tmp_path doubles as a regression check against the committed baselines
        assert (tmp_path / name).read_bytes() == committed[name], name
        assert (ROOT / "tests" / name).read_bytes() == committed[name], f"{name} was rewritten"


# Medium: --clean deletes only what the tool writes
def test_clean_keeps_the_users_files_even_in_a_marked_folder(tmp_path):
    target = tmp_path / "o"
    main(["--only", "ui", "--no-atlas", "--output", str(target)])
    (target / "my_notes.txt").write_text("mine")
    (target / "src").mkdir()
    (target / "src" / "game.py").write_text("code")
    assert main(["--only", "ui", "--no-atlas", "--clean", "--output", str(target)]) == 0
    assert (target / "my_notes.txt").read_text() == "mine"
    assert (target / "src" / "game.py").read_text() == "code"


def test_clean_output_removes_the_generated_folders_and_nothing_else(tmp_path):
    for cat in CATEGORIES.values():
        for folder in cat.all_dirs():
            (tmp_path / folder).mkdir(parents=True, exist_ok=True)
            (tmp_path / folder / "x.png").write_text("x")
    for name in ("atlas", "preview"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "x.png").write_text("x")
    (tmp_path / ".pixel-asset-gen").write_text("m")
    (tmp_path / "keep.txt").write_text("k")
    (tmp_path / "docs").mkdir()
    ownership.clean_output(str(tmp_path))
    assert sorted(p.name for p in tmp_path.iterdir()) == [".pixel-asset-gen", "docs", "keep.txt"]


def test_generic_folder_names_never_unlock_clean_without_the_marker(tmp_path, capsys):
    art = tmp_path / "game_art"
    (art / "ui").mkdir(parents=True)
    (art / "items").mkdir()
    (art / "ui" / "my_theme.tres").write_text("mine")
    assert "not a pixel-asset-gen output folder" in cli.clean_refusal(str(art))
    assert main(["--only", "ui", "--no-atlas", "--clean", "--output", str(art)]) == 1
    assert (art / "ui" / "my_theme.tres").read_text() == "mine"


def test_refusal_tells_you_how_to_allow_cleaning_an_older_build(tmp_path):
    old = tmp_path / "old"
    (old / "atlas").mkdir(parents=True)
    message = cli.clean_refusal(str(old))
    assert ".pixel-asset-gen" in message and "create" in message
    (old / ".pixel-asset-gen").write_text("")
    assert cli.clean_refusal(str(old)) is None


def test_ds_store_does_not_count_as_user_content(tmp_path):
    folder = tmp_path / "f"
    folder.mkdir()
    (folder / ".DS_Store").write_text("x")
    assert cli.clean_refusal(str(folder)) is None
    main(["--only", "ui", "--no-atlas", "--output", str(folder)])
    assert (folder / ".pixel-asset-gen").exists()


def test_refusal_message_does_not_mention_an_atlas_check(tmp_path):
    docs = tmp_path / "d"
    docs.mkdir()
    (docs / "a.txt").write_text("x")
    assert "atlas" not in cli.clean_refusal(str(docs))


# Medium: the seed is part of the build options, not a hidden global set by the CLI
def _opts(tmp_path, seed):
    return BuildOptions(str(tmp_path), Filters(frozenset({"terrain"}), frozenset({"grass"})),
                        scales=(1,), write_atlas=False, seed=seed)


def test_run_build_applies_the_seed_from_its_options_and_restores_zero(tmp_path):
    plain, seeded, again = tmp_path / "a", tmp_path / "b", tmp_path / "c"
    for folder, seed in ((plain, 0), (seeded, 7), (again, 7)):
        build_mod.run_build(_opts(folder, seed))
    grass = lambda d: (d / "terrain" / "grass.png").read_bytes()  # noqa: E731
    assert grass(plain) != grass(seeded)
    assert grass(seeded) == grass(again)
    assert noise._seed_offset == 0


def test_header_shows_seed_and_gif_settings(tmp_path, capsys):
    main(["--only", "ui", "--types", "heart_full", "--seed", "7", "--gif", "--dry-run",
          "--output", str(tmp_path)])
    text = out(capsys)
    assert "Seed offset: 7" in text and "GIF export" in text


# Medium: vivid traits are data on the Category
def test_category_carries_the_vivid_traits():
    names = {f.name for f in __import__("dataclasses").fields(Category)}
    assert {"vivid_shadow", "vivid_rim", "vivid_glow"} <= names
    assert CATEGORIES["buildings"].vivid_shadow and not CATEGORIES["weapons"].vivid_shadow
    assert not CATEGORIES["ui"].vivid_rim and not CATEGORIES["effects"].vivid_rim
    assert CATEGORIES["effects"].vivid_glow and not CATEGORIES["items"].vivid_glow


def test_look_steps_follow_the_registry_traits(monkeypatch):
    import dataclasses
    monkeypatch.setitem(CATEGORIES, "items", dataclasses.replace(CATEGORIES["items"],
                                                                 vivid_shadow=True))
    assert look.contact_shadow in look_steps("sword", "items", "weapons")


def test_look_module_has_no_hardcoded_category_sets():
    text = (ROOT / "pipeline" / "look.py").read_text()
    assert "SHADOWED" not in text and "NO_RIM" not in text


# Low: unmatched names are called out
def test_unknown_type_names_are_warned_about(tmp_path, capsys):
    code = main(["--only", "ui", "--types", "heart_full,typo_name", "--exclude", "nope_either",
                 "--no-atlas", "--output", str(tmp_path)])
    text = out(capsys)
    assert code == 0
    assert "no asset named 'typo_name'" in text and "no asset named 'nope_either'" in text
    assert "no asset named 'heart_full'" not in text


# Low: tracebacks are available under -v
def test_verbose_errors_include_a_traceback(tmp_path, capsys, monkeypatch):
    import dataclasses

    def boom():
        raise KeyError("deep")
    monkeypatch.setitem(CATEGORIES, "ui", dataclasses.replace(CATEGORIES["ui"], generate=boom))
    main(["--only", "ui", "--no-atlas", "-v", "--output", str(tmp_path)])
    assert "Traceback" in out(capsys)
    main(["--only", "ui", "--no-atlas", "--output", str(tmp_path / "q")])
    assert "Traceback" not in out(capsys)


# Low: file-system errors during setup, atlas and preview are reported, not thrown
def test_unwritable_output_is_reported_with_exit_code_1(tmp_path, capsys):
    dangling = tmp_path / "dangling"
    dangling.symlink_to(tmp_path / "nowhere", target_is_directory=True)
    code = main(["--only", "ui", "--no-atlas", "--output", str(dangling)])
    assert code == 1 and "ERROR" in out(capsys)


def test_atlas_failure_is_reported(tmp_path, capsys, monkeypatch):
    def boom(*a, **k):
        raise OSError("disk full")
    monkeypatch.setattr(build_mod, "save_atlas", boom)
    code = main(["--only", "ui", "--output", str(tmp_path)])
    assert code == 1 and "disk full" in out(capsys)


# Low: small correctness items
def test_solid_bbox_uses_the_converted_image_for_its_fallback():
    faint = Image.new("LA", (8, 8), (0, 0))
    faint.putpixel((2, 2), (255, 50))
    assert solid_bbox(faint) == (2, 2, 3, 3)


def test_check_python_treats_an_empty_version_as_too_old_not_as_missing():
    assert check_python(()) is not None


def test_godot_loader_warns_when_a_tres_is_missing():
    text = (ROOT / "godot-sample" / "scripts" / "frames_loader.gd").read_text()
    assert "push_warning" in text


def test_style_helpers_read_files_as_utf8():
    text = (ROOT / "tests" / "test_style.py").read_text()
    assert "p.read_text()" not in text.replace('read_text(encoding="utf-8")', "")


def test_clean_output_does_not_follow_symlinks_named_like_owned_entries(tmp_path):
    victim = tmp_path / "victim"
    (victim / "sub").mkdir(parents=True)
    (victim / "keep.txt").write_text("keep")
    out = tmp_path / "out"
    out.mkdir()
    (out / "items").symlink_to(victim, target_is_directory=True)
    (out / "ui").mkdir()
    (out / "ui" / "nested").symlink_to(victim, target_is_directory=True)
    ownership.clean_output(str(out))
    assert (victim / "keep.txt").read_text() == "keep" and (victim / "sub").is_dir()
    assert not (out / "items").exists() and not (out / "ui").exists()


@pytest.mark.skipif(hasattr(os, "geteuid") and os.geteuid() == 0, reason="root ignores chmod")
def test_clean_failure_is_reported_not_thrown_and_leaves_a_marker(tmp_path, capsys):
    target = tmp_path / "o"
    main(["--only", "ui", "--no-atlas", "--output", str(target)])
    locked = target / "ui"
    locked.chmod(0o555)
    try:
        code = main(["--only", "ui", "--no-atlas", "--clean", "--output", str(target)])
    finally:
        locked.chmod(0o755)
    assert code == 1 and "could not clean" in out(capsys)
    assert (target / ".pixel-asset-gen").exists()


def test_marker_is_written_before_the_subfolders(tmp_path, monkeypatch):
    target = tmp_path / "fresh"
    real = build_mod.os.makedirs
    calls = []

    def flaky(path, *a, **k):
        calls.append(path)
        if len(calls) > 2:
            raise OSError("disk full")
        return real(path, *a, **k)
    monkeypatch.setattr(build_mod.os, "makedirs", flaky)
    with pytest.raises(OSError):
        build_mod.create_dirs([CATEGORIES["ui"]], str(target))
    assert (target / ".pixel-asset-gen").exists()


def test_non_oserror_failures_in_the_atlas_step_are_reported(tmp_path, capsys, monkeypatch):
    def boom(*a, **k):
        raise ValueError("bad pixels")
    monkeypatch.setattr(build_mod, "pack_atlas", boom)
    code = main(["--only", "ui", "--output", str(tmp_path)])
    assert code == 1 and "bad pixels" in out(capsys)


def test_summary_says_when_the_build_had_errors(tmp_path, capsys, monkeypatch):
    import dataclasses

    def boom():
        raise ValueError("kaboom")
    monkeypatch.setitem(CATEGORIES, "ui", dataclasses.replace(CATEGORIES["ui"], generate=boom))
    main(["--only", "ui,items", "--no-atlas", "--output", str(tmp_path)])
    text = out(capsys)
    assert "FINISHED WITH 1 ERROR" in text and "DONE!" not in text


def test_seed_context_manager_restores_the_previous_offset():
    with noise.seed_offset(5):
        with noise.seed_offset(7):
            assert noise._seed_offset == 7
            with noise.seed_offset(9):
                assert noise._seed_offset == 9
            assert noise._seed_offset == 7
        assert noise._seed_offset == 5


def test_run_build_restores_whatever_offset_was_set_before(tmp_path):
    with noise.seed_offset(5):
        build_mod.run_build(_opts(tmp_path, 7))
        assert noise._seed_offset == 5


def test_buildings_generate_all_takes_no_private_seed():
    import inspect

    from sprites import buildings
    assert not inspect.signature(buildings.generate_all).parameters


def test_docs_describe_seed_hitbox_and_cleaning():
    guide = (ROOT / "GUIDE.md").read_text()
    claude = (ROOT / "CLAUDE.md").read_text()
    assert "all four baselines" in guide and "regen_baselines.py" in claude
    assert "module or package" in guide and "marker" in guide
    assert "--clean" in guide and "generated folders" in guide
    assert "vivid_shadow" in guide and "vivid_shadow" in claude
    assert "hitbox" in guide and "seed" in claude.lower()
    assert hash_tree and json and pytest  # keep imports used
