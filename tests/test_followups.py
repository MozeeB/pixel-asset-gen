"""Follow-ups left open by the last review round. Each test names the finding."""
import dataclasses
import os
import shutil
import subprocess
import sys
from functools import reduce
from math import gcd
from pathlib import Path

import pytest
from PIL import Image, ImageSequence

from engine.sprite import DirectionalSprite, SpriteSheet
from pipeline import cli, ownership
from pipeline.cli import main
from pipeline.godot import sprite_frames_tres
from pipeline.options import BuildOptions, Filters
from pipeline.save import save_gif
from sprites.registry import CATEGORIES

ROOT = Path(__file__).resolve().parent.parent
NOT_ROOT = pytest.mark.skipif(hasattr(os, "geteuid") and os.geteuid() == 0,
                              reason="root ignores permission bits")


def out(capsys):
    return capsys.readouterr().out


# GIF (reviewer follow-up that measured wrong): decoded in time, every frame matches its source
def _sheets(names):
    for cat in CATEGORIES.values():
        for asset in cat.generate():
            if asset.name in names:
                yield from (asset.all_sheets() if isinstance(asset, DirectionalSprite)
                            else [asset])


def _decoded_timeline(path, unit):
    """Pillow merges identical neighbours, so expand each decoded frame by its duration."""
    frames = []
    with Image.open(path) as gif:
        for frame in ImageSequence.Iterator(gif):
            frames += [frame.convert("RGBA").copy()] * max(1, round(frame.info["duration"] / unit))
    return frames


@pytest.mark.parametrize("name", ["house_idle", "rock_idle", "screen_flash", "bat", "fire",
                                  "ghost_death", "frost_burst", "player_attack"])
def test_gif_frames_match_their_sources_over_time(tmp_path, name):
    opts = BuildOptions(str(tmp_path), Filters(frozenset()), scales=(1,), gif_scale=1)
    for sheet in _sheets({name}):
        durations = sheet.frame_durations_ms or [sheet.frame_duration_ms] * sheet.frame_count
        unit = reduce(gcd, durations)
        save_gif(sheet, f"{sheet.name}.png", opts)
        timeline = _decoded_timeline(tmp_path / f"{sheet.name}.gif", unit)
        clock = 0
        for source, duration in zip(sheet.frames, durations):
            shown = timeline[min(clock // unit, len(timeline) - 1)].load()
            wanted = source.load()
            wrong = [(x, y) for y in range(source.height) for x in range(source.width)
                     if (wanted[x, y][3] >= 128) != (shown[x, y][3] >= 128)]
            assert wrong == [], f"{sheet.name} at {clock} ms: {len(wrong)} pixels differ"
            clock += duration


# Medium: --clean only touches what this build produces, and fails before deleting anything
def _build(target, *extra):
    assert main(["--no-atlas", *extra, "--output", str(target)]) == 0


def test_clean_with_only_keeps_the_other_categories(tmp_path):
    target = tmp_path / "o"
    _build(target, "--only", "ui,weapons")
    assert main(["--only", "ui", "--no-atlas", "--clean", "--output", str(target)]) == 0
    assert (target / "ui" / "heart_full.png").exists()
    assert list((target / "weapons").glob("*.png"))  # weapons were not rebuilt, so not cleaned


def test_clean_without_only_cleans_every_category_and_prunes_empty_parents(tmp_path):
    target = tmp_path / "o"
    _build(target, "--only", "player,ui")
    (target / "notes.txt").write_text("mine")
    ownership.clean_output(str(target))
    assert not (target / "characters").exists() and not (target / "ui").exists()
    assert (target / "notes.txt").exists() and (target / ".pixel-asset-gen").exists()


@NOT_ROOT
def test_clean_checks_everything_is_deletable_before_deleting_anything(tmp_path, capsys):
    target = tmp_path / "o"
    _build(target, "--only", "ui,terrain,weapons")
    locked = target / "weapons"  # sorts LAST, so without the preflight ui and terrain go first
    locked.chmod(0o555)
    try:
        code = main(["--only", "ui,terrain,weapons", "--no-atlas", "--clean", "--output",
                     str(target)])
    finally:
        locked.chmod(0o755)
    assert code == 1 and "could not clean" in out(capsys)
    assert (target / "ui" / "heart_full.png").exists()
    assert list((target / "terrain").glob("*.png"))


@NOT_ROOT
def test_the_preflight_also_sees_folders_it_cannot_list(tmp_path, capsys):
    target = tmp_path / "o"
    _build(target, "--only", "ui,terrain,weapons")
    hidden = target / "weapons" / "locked"
    (hidden / "inner").mkdir(parents=True)
    (hidden / "inner" / "f").write_text("x")
    hidden.chmod(0o000)
    try:
        code = main(["--only", "ui,terrain,weapons", "--no-atlas", "--clean", "--output",
                     str(target)])
    finally:
        hidden.chmod(0o755)
    assert code == 1 and "could not clean" in out(capsys)
    assert (target / "ui" / "heart_full.png").exists()  # nothing was half deleted
    assert list((target / "terrain").glob("*.png"))


# High: --clean never goes through a symlinked folder inside the output folder
def test_clean_refuses_to_follow_a_symlinked_parent_folder(tmp_path, capsys):
    target = tmp_path / "o"
    _build(target, "--only", "player,ui")
    shared = tmp_path / "shared_art"
    (shared / "player").mkdir(parents=True)
    (shared / "player" / "keep.txt").write_text("not ours")
    shutil.rmtree(target / "characters")
    (target / "characters").symlink_to(shared, target_is_directory=True)
    code = main(["--only", "player,ui", "--no-atlas", "--clean", "--output", str(target)])
    assert code == 1 and "symlink" in out(capsys)
    assert (shared / "player" / "keep.txt").read_text() == "not ours"
    assert (target / "ui" / "heart_full.png").exists()  # and nothing else was touched first


def test_prune_never_touches_a_symlinked_folder(tmp_path):
    root = tmp_path / "root"
    (root / "real").mkdir(parents=True)
    link = root / "link"
    link.symlink_to(root / "real", target_is_directory=True)
    ownership._prune_empty_parents(link, root)
    assert link.is_symlink() and (root / "real").is_dir()


def test_the_original_error_type_is_kept_with_the_added_context(tmp_path, monkeypatch):
    target = tmp_path / "o"
    _build(target, "--only", "ui")

    def locked(path):
        raise PermissionError(13, "Permission denied", str(path))
    monkeypatch.setattr(ownership.shutil, "rmtree", locked)
    with pytest.raises(PermissionError) as exc:
        ownership.clean_output(str(target))
    assert exc.value.errno == 13 and "already removed" in str(exc.value)


# Medium: atlas and preview are cleaned only by a full build, which rebuilds them from everything
def test_a_partial_clean_never_touches_atlas_or_preview(tmp_path):
    target = tmp_path / "o"
    assert main(["--only", "ui", "--preview", "--output", str(target)]) == 0
    assert (target / "atlas" / "atlas.png").exists() and (target / "preview").is_dir()
    atlas_before = (target / "atlas" / "atlas.json").read_text()
    # player sprites are too big for the atlas, so a partial build makes none: it must survive
    assert main(["--only", "player", "--clean", "--preview", "--output", str(target)]) == 0
    assert (target / "atlas" / "atlas.json").read_text() == atlas_before
    assert (target / "preview" / "contact_sheet.png").exists()


def test_a_full_clean_rebuilds_atlas_and_preview_from_everything(tmp_path):
    target = tmp_path / "o"
    assert main(["--scales", "1", "--preview", "--output", str(target)]) == 0
    (target / "atlas" / "stale.txt").write_text("old")
    (target / "preview" / "stale.txt").write_text("old")
    assert main(["--scales", "1", "--preview", "--clean", "--output", str(target)]) == 0
    assert not (target / "atlas" / "stale.txt").exists()
    assert not (target / "preview" / "stale.txt").exists()
    assert (target / "atlas" / "atlas.png").exists()
    assert (target / "preview" / "contact_sheet.png").exists()


def test_a_full_clean_with_no_atlas_leaves_the_old_atlas_alone(tmp_path):
    target = tmp_path / "o"
    assert main(["--scales", "1", "--output", str(target)]) == 0
    assert main(["--scales", "1", "--no-atlas", "--clean", "--output", str(target)]) == 0
    assert (target / "atlas" / "atlas.png").exists()


@pytest.mark.parametrize("flag", [["--types", "button"], ["--exclude", "button"],
                                  ["--grep", "btn"]])
def test_clean_cannot_be_combined_with_asset_filters(tmp_path, capsys, flag):
    target = tmp_path / "o"
    _build(target, "--only", "ui")
    with pytest.raises(SystemExit) as exc:
        main(["--only", "ui", *flag, "--clean", "--output", str(target)])
    assert exc.value.code == 2 and "--clean cannot be combined" in capsys.readouterr().err
    assert (target / "ui" / "heart_full.png").exists()


def test_cleanable_paths_follow_the_flags():
    assert "atlas" in ownership.cleanable_paths(atlas=True)
    assert "atlas" not in ownership.cleanable_paths(atlas=False)
    assert "preview" in ownership.cleanable_paths(preview=True)
    assert "preview" not in ownership.cleanable_paths(preview=False)
    everything = ownership.cleanable_paths()
    assert "atlas" in everything and "preview" in everything  # the default is everything


def test_every_category_folder_sits_under_its_out_dir():
    for cat in CATEGORIES.values():
        assert all(f == cat.out_dir or f.startswith(cat.out_dir + "/") for f in cat.all_dirs())


def test_an_error_names_the_folder_that_was_only_partly_removed(tmp_path, monkeypatch):
    target = tmp_path / "o"
    _build(target, "--only", "ui,weapons")
    real = ownership.shutil.rmtree

    def partial(path):
        if Path(path).name == "weapons":
            (Path(path) / "weapon_axe.png").unlink()  # some of it goes, then it fails
            raise PermissionError(13, "Permission denied", str(path))
        real(path)
    monkeypatch.setattr(ownership.shutil, "rmtree", partial)
    with pytest.raises(PermissionError) as exc:
        ownership.clean_output(str(target))
    message = str(exc.value)
    assert "partly removed: weapons" in message
    assert "already removed:" in message and "ui" in message.split("partly removed")[0]


# Medium: one category-selection rule shared by the build and --clean
def test_one_helper_selects_the_categories(tmp_path):
    from pipeline.options import selected_categories
    opts = BuildOptions(str(tmp_path), Filters(frozenset({"weapons", "ui"})))
    assert [c.key for c in selected_categories(opts)] == [k for k in CATEGORIES
                                                          if k in {"weapons", "ui"}]
    for module in ("cli", "build"):
        text = (ROOT / "pipeline" / f"{module}.py").read_text()
        assert "for k, c in CATEGORIES.items()" not in text


# Low: a single Python gate, asset filters documented as not narrowing the delete
def test_python_version_is_gated_in_exactly_one_place():
    assert "require_python" not in (ROOT / "generate_assets.py").read_text()
    assert "require_python()" in (ROOT / "pipeline" / "__init__.py").read_text()


def test_docs_say_clean_cannot_be_combined_with_asset_filters():
    for doc in ("README.md", "GUIDE.md"):
        text = " ".join((ROOT / doc).read_text().split())
        assert "--types" in text and "cannot be combined" in text, doc
    assert "cannot be combined" in " ".join(cli.build_parser().format_help().split()).lower()


def test_docs_say_atlas_and_preview_are_cleaned_only_by_a_full_build():
    for doc in ("README.md", "GUIDE.md"):
        text = " ".join((ROOT / doc).read_text().split())
        assert "full build" in text, doc


def test_a_failure_during_the_delete_says_what_was_already_removed(tmp_path, monkeypatch):
    target = tmp_path / "o"
    _build(target, "--only", "ui,weapons")
    real = ownership.shutil.rmtree

    def flaky(path):
        if Path(path).name == "weapons":
            raise PermissionError("locked")
        real(path)
    monkeypatch.setattr(ownership.shutil, "rmtree", flaky)
    with pytest.raises(OSError) as exc:
        ownership.clean_output(str(target))
    assert "already removed" in str(exc.value) and "ui" in str(exc.value)


# Medium: one ownership rule, in one module
def test_the_ownership_rule_lives_in_one_place():
    assert hasattr(ownership, "is_ours") and hasattr(ownership, "clean_refusal")
    assert cli.clean_refusal is ownership.clean_refusal
    for module in ("cli", "build"):
        text = (ROOT / "pipeline" / f"{module}.py").read_text()
        assert "IGNORED_ENTRIES" not in text.replace("from pipeline.ownership", "")
        assert "def _looks_like_our_output" not in text and "def _is_fresh" not in text


def test_a_marker_must_be_a_regular_file(tmp_path):
    folder = tmp_path / "f"
    (folder / ".pixel-asset-gen").mkdir(parents=True)  # a directory is not a marker
    (folder / "items").mkdir()
    assert ownership.clean_refusal(str(folder))
    folder2 = tmp_path / "g"
    folder2.mkdir()
    (folder2 / "items").mkdir()
    (folder2 / "real_marker").write_text("")
    (folder2 / ".pixel-asset-gen").symlink_to(folder2 / "real_marker")  # nor is a symlink
    assert ownership.clean_refusal(str(folder2))


def test_the_clean_help_describes_what_it_really_does():
    helptext = " ".join(cli.build_parser().format_help().split())
    assert "Delete the output folder first" not in helptext
    assert "categories being built" in helptext


def test_guide_says_the_marker_is_kept():
    guide = (ROOT / "GUIDE.md").read_text()
    assert "and its `.pixel-asset-gen` marker" not in guide
    assert "the marker stays" in guide.lower()


# Low: argument checking
@pytest.mark.parametrize("args", [["--types", ","], ["--types", ""], ["--exclude", ", ,"],
                                  ["--only", ""]])
def test_empty_name_lists_are_errors_not_silent_no_filters(args, capsys):
    with pytest.raises(SystemExit) as exc:
        main([*args, "--dry-run"])
    assert exc.value.code == 2 and args[0] in capsys.readouterr().err


@pytest.mark.parametrize("value", ["nan", "inf", "-inf", "abc"])
def test_hue_shift_must_be_a_finite_number(value, capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--hue-shift", value, "--dry-run"])
    assert exc.value.code == 2 and "--hue-shift" in capsys.readouterr().err


def test_normal_names_and_hue_shifts_still_work(tmp_path):
    assert main(["--only", "ui,", "--types", "heart_full", "--hue-shift", "-30", "--no-atlas",
                 "--output", str(tmp_path)]) == 0


# Low: output that does not mislead
def test_no_unmatched_name_warning_after_a_failed_generator(tmp_path, capsys, monkeypatch):
    def boom():
        raise ValueError("kaboom")
    monkeypatch.setitem(CATEGORIES, "ui", dataclasses.replace(CATEGORIES["ui"], generate=boom))
    main(["--only", "ui", "--types", "button", "--no-atlas", "--output", str(tmp_path)])
    text = out(capsys)
    assert "[ERROR] ui" in text and "no asset named" not in text


def test_an_empty_selection_writes_no_contact_sheet(tmp_path, capsys):
    main(["--only", "ui", "--types", "nope", "--preview", "--no-atlas", "--output", str(tmp_path)])
    assert not (tmp_path / "preview" / "contact_sheet.png").exists()
    assert "no assets" in out(capsys).lower()


def test_tres_escapes_quotes_backslashes_and_control_characters_in_the_resource_path():
    sheet = SpriteSheet("s", [Image.new("RGBA", (16, 16), (1, 2, 3, 255))])
    text = sprite_frames_tres(sheet, 'res://my "assets"/s.png')
    assert 'path="res://my \\"assets\\"/s.png"' in text
    assert 'path="res://a\\\\b.png"' in sprite_frames_tres(sheet, "res://a\\b.png")
    for raw, escaped in (("\r", "\\r"), ("\t", "\\t")):
        assert escaped in sprite_frames_tres(sheet, f"res://a{raw}b") and raw not in \
            sprite_frames_tres(sheet, f"res://a{raw}b").split('path="')[1].split('"')[0]
    injected = sprite_frames_tres(sheet, 'res://a\n[ext_resource path="x"]')
    assert "\n[ext_resource path=" not in injected and "\\n[ext_resource" in injected


# Low: the 3.9 message appears however the package is started
def test_the_package_itself_gates_the_python_version():
    init = (ROOT / "pipeline" / "__init__.py").read_text()
    assert "require_python()" in init


from tests.test_review_round2 import _old_python  # noqa: E402  (shared helper)


def test_python_dash_m_pipeline_cli_prints_the_message_on_old_pythons():
    exe = _old_python()
    if exe is None or (sys.platform == "darwin" and exe == "/usr/bin/python3" and subprocess.run(
            ["xcode-select", "-p"], capture_output=True).returncode != 0):
        pytest.skip("no usable Python older than 3.10")
    run = subprocess.run([exe, "-m", "pipeline.cli", "--help"], cwd=ROOT, capture_output=True,
                         text=True)
    assert run.returncode == 1 and "3.10" in run.stderr and "Traceback" not in run.stderr


# Low: tests cover the home-ancestor rule and a Pillow note exists
def test_clean_refuses_a_folder_that_contains_home_even_when_cwd_is_elsewhere(tmp_path,
                                                                              monkeypatch):
    home = tmp_path / "a" / "b" / "home"
    home.mkdir(parents=True)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.setattr(Path, "home", staticmethod(lambda: home))
    monkeypatch.chdir(elsewhere)
    assert "contains" in ownership.clean_refusal(str(tmp_path / "a"))


def test_guide_explains_what_to_do_when_baselines_fail_after_a_pillow_upgrade():
    assert "Pillow" in (ROOT / "GUIDE.md").read_text()

    assert ownership.OUTPUT_MARKER == ".pixel-asset-gen"


# Low: the error line has no stray repr and keeps the useful text
@pytest.mark.parametrize("error", [PermissionError(13, "Permission denied", Path("/x/ui")),
                                   PermissionError(13, None, Path("/x/ui")),
                                   FileNotFoundError(2, "No such file", "/x/ui"),
                                   OSError("plain message")])
def test_error_context_is_readable_without_path_reprs(error):
    wrapped = ownership._with_context(error, ["atlas", "items"], "ui")
    text = str(wrapped)
    assert "PosixPath" not in text and "None" not in text
    assert "already removed: atlas, items" in text and "partly removed: ui" in text
    assert type(wrapped) is type(error) or type(error) is OSError
    if error.errno is not None:
        assert wrapped.errno == error.errno


def test_a_missing_strerror_is_filled_in_from_the_errno():
    wrapped = ownership._with_context(PermissionError(13, None), [], "ui")
    assert "Permission denied" in str(wrapped)


# Low: an empty --grep cannot slip past the --clean filter check
def test_clean_with_an_empty_grep_is_still_refused(tmp_path, capsys):
    target = tmp_path / "o"
    _build(target, "--only", "ui")
    with pytest.raises(SystemExit) as exc:
        main(["--only", "ui", "--grep", "", "--clean", "--output", str(target)])
    assert exc.value.code == 2 and "--clean cannot be combined" in capsys.readouterr().err
    assert (target / "ui" / "heart_full.png").exists()


# Low: the preview half of the full-build rule is pinned (a stale file must survive)
def test_a_partial_clean_keeps_every_file_in_atlas_and_preview(tmp_path):
    target = tmp_path / "o"
    assert main(["--only", "ui", "--preview", "--output", str(target)]) == 0
    (target / "preview" / "stale.txt").write_text("old")
    (target / "atlas" / "stale.txt").write_text("old")
    assert main(["--only", "player", "--clean", "--preview", "--output", str(target)]) == 0
    assert (target / "preview" / "stale.txt").exists()
    assert (target / "atlas" / "stale.txt").exists()


# Low: one place decides which extras a build makes
def test_one_place_decides_whether_a_build_makes_the_atlas_preview_and_is_full(tmp_path):
    from pipeline import options
    everything = frozenset(CATEGORIES)
    full = BuildOptions(str(tmp_path), Filters(everything), preview=True)
    part = BuildOptions(str(tmp_path), Filters(frozenset({"ui"})), preview=True)
    dry = BuildOptions(str(tmp_path), Filters(everything), preview=True, dry_run=True)
    no_atlas = BuildOptions(str(tmp_path), Filters(everything), write_atlas=False)
    assert options.is_full_build(full) and not options.is_full_build(part)
    assert options.makes_atlas(full) and not options.makes_atlas(no_atlas)
    assert options.makes_preview(full) and not options.makes_preview(no_atlas)
    assert not options.makes_atlas(dry) and not options.makes_preview(dry)
    for module in ("cli", "build"):
        text = (ROOT / "pipeline" / f"{module}.py").read_text()
        assert "opts.write_atlas and" not in text and "opts.preview and" not in text


# Low: argparse messages are not chained to the ValueError that caused them
@pytest.mark.parametrize("fn,bad", [(cli.scales_arg, "a"), (cli.positive_int, "x"),
                                    (cli.finite_float, "abc")])
def test_type_function_errors_are_not_chained(fn, bad):
    import argparse
    with pytest.raises(argparse.ArgumentTypeError) as exc:
        fn(bad)
    assert exc.value.__suppress_context__ is True
