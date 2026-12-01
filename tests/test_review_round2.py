"""Fixes from round two of the parallel review. Each test names the finding."""
import dataclasses
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

from engine.drawing import mirror_horizontal
from engine.quality import MOBILE, validate_atlas_size, validate_sprite_size
from engine.sprite import DirectionalSprite, SpriteSheet
from pipeline import build as build_mod
from pipeline import cli
from pipeline.cli import main
from pipeline.look import look_fn
from pipeline.preview import IMAGE_BOX, _fit, contact_sheet
from pipeline.save import save_gif
from sprites.registry import CATEGORIES, Category
from tests.pixel_hash import hash_json_tree, pixel_hash

ROOT = Path(__file__).resolve().parent.parent
OUTLINE = (50, 35, 25, 255)


def out(capsys):
    return capsys.readouterr().out


# High: the version gate must not crash on old Pythons
def test_pyversion_postpones_annotations_so_old_pythons_can_import_it():
    first_code = [line for line in (ROOT / "pipeline" / "pyversion.py").read_text().splitlines()
                  if line.startswith(("from", "import"))][0]
    assert first_code == "from __future__ import annotations"


def _old_python():
    for name in ("/usr/bin/python3", "python3.9", "python3.8", "python3.7"):
        exe = shutil.which(name) or (name if Path(name).exists() else None)
        if not exe:
            continue
        if name == "/usr/bin/python3" and sys.platform == "darwin" and subprocess.run(
                ["xcode-select", "-p"], capture_output=True).returncode != 0:
            continue  # without the developer tools this is a stub that opens an installer
        ver = subprocess.run([exe, "-c", "import sys;print(sys.version_info[:2] < (3, 10))"],
                             capture_output=True, text=True).stdout.strip()
        if ver == "True":
            return exe
    return None


def test_old_python_prints_the_message_and_no_traceback():
    exe = _old_python()
    if exe is None:
        pytest.skip("no Python older than 3.10 on this machine")
    run = subprocess.run([exe, "generate_assets.py", "--help"], cwd=ROOT, capture_output=True,
                         text=True)
    assert run.returncode == 1
    assert "3.10" in run.stderr and "Traceback" not in run.stderr


# Medium: vivid lighting on left-facing sheets comes from the left sprite, not a mirror of the
# already lit right sprite
def boxed_sheet(name):
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y in range(3, 13):
        for x in range(3, 13):
            edge = x in (3, 12) or y in (3, 12)
            img.putpixel((x, y), OUTLINE if edge else (180, 120, 60, 255))
    return SpriteSheet(name, [img])


def test_vivid_look_lights_left_facing_frames_from_the_top_left():
    asset = DirectionalSprite("hero", boxed_sheet("hero_down"), boxed_sheet("hero_up"),
                              boxed_sheet("hero_right"))
    styled = build_mod.apply_look(asset, "vivid", "player")
    fn = look_fn("vivid", "hero", "player")
    expected_left = fn(mirror_horizontal(asset.right.frames[0]))
    assert styled.left.frames[0].tobytes() == expected_left.tobytes()
    mirrored_lit_right = mirror_horizontal(styled.right.frames[0])
    assert styled.left.frames[0].tobytes() != mirrored_lit_right.tobytes()


def test_with_explicit_left_keeps_the_mirror_but_makes_it_independent():
    asset = DirectionalSprite("hero", None, None, boxed_sheet("hero_right"))
    explicit = asset.with_explicit_left()
    assert explicit._left is not None
    assert explicit.left.frames[0].tobytes() == asset.left.frames[0].tobytes()


# Low: the contact sheet never lets art spill out of its cell
@pytest.mark.parametrize("size", [(64, 64), (80, 16), (16, 80), (16, 16), (7, 5)])
def test_fit_stays_inside_the_image_box(size):
    fitted = _fit(Image.new("RGBA", size, (200, 80, 80, 255)))
    assert fitted.width <= IMAGE_BOX and fitted.height <= IMAGE_BOX


def test_contact_sheet_with_oversize_art_keeps_labels_clear():
    big = [("wide", Image.new("RGBA", (80, 16), (255, 0, 0, 255)))]
    sheet = contact_sheet(big)
    from pipeline.preview import BACKGROUND, CELL_W
    # no art pixel may sit in the neighbouring cell on the right
    assert all(sheet.getpixel((x, y)) == BACKGROUND for x in range(CELL_W, CELL_W + 10)
               for y in range(0, 48))


# Medium (pre-existing): GIF transparency must not punch holes in opaque frames
def sheet_of(frames):
    return SpriteSheet("t", frames, frame_duration_ms=100)


def test_gif_keeps_opaque_frames_opaque(tmp_path):
    red = Image.new("RGBA", (8, 8), (200, 50, 50, 255))
    red.putpixel((1, 1), (50, 200, 50, 255))
    opts = _opts(tmp_path)
    save_gif(sheet_of([red, red]), "t.png", opts)
    with Image.open(tmp_path / "t.gif") as opened:
        gif = opened.convert("RGBA")
    assert gif.getpixel((4, 4))[3] == 255 and gif.getpixel((4, 4))[:3] == (200, 50, 50)


def test_gif_keeps_transparent_pixels_transparent(tmp_path):
    img = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    for x in range(2, 6):
        for y in range(2, 6):
            img.putpixel((x, y), (200, 50, 50, 255))
    opts = _opts(tmp_path)
    save_gif(sheet_of([img, img]), "t.png", opts)
    with Image.open(tmp_path / "t.gif") as opened:
        gif = opened.convert("RGBA")
    assert gif.getpixel((0, 0))[3] == 0
    assert gif.getpixel((3, 3))[:4] == (200, 50, 50, 255)


def _opts(tmp_path):
    from pipeline.options import BuildOptions, Filters
    return BuildOptions(str(tmp_path), Filters(frozenset()), scales=(1,), gif_scale=1)


# Medium: --clean only deletes folders that look like ours
def test_clean_refuses_a_non_empty_folder_that_is_not_a_build_output(tmp_path, capsys,
                                                                     monkeypatch):
    docs = tmp_path / "Documents"
    docs.mkdir()
    (docs / "thesis.docx").write_text("precious")
    deleted = []
    monkeypatch.setattr(cli, "clean_output", lambda p, c=None, **kw: deleted.append(p))
    monkeypatch.chdir(tmp_path)
    assert main(["--only", "ui", "--clean", "--output", str(docs)]) == 1
    assert deleted == [] and "not a pixel-asset-gen output" in out(capsys)
    assert (docs / "thesis.docx").exists()


def test_clean_accepts_empty_and_marked_folders_but_not_unmarked_older_builds(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    assert cli.clean_refusal(str(empty)) is None
    built = tmp_path / "built"
    main(["--only", "ui", "--no-atlas", "--output", str(built)])
    assert (built / ".pixel-asset-gen").exists()
    assert cli.clean_refusal(str(built)) is None
    older = tmp_path / "older"  # a pre-marker build: allowed only after the user adds the marker
    (older / "atlas").mkdir(parents=True)
    (older / "atlas" / "atlas.json").write_text("{}")
    assert cli.clean_refusal(str(older))
    assert cli.clean_refusal(str(tmp_path / "missing")) is None


def test_clean_removes_stale_files_from_a_previous_build(tmp_path):
    main(["--only", "ui", "--no-atlas", "--output", str(tmp_path / "o")])
    (tmp_path / "o" / "ui" / "stale.png").write_text("x")
    main(["--only", "ui", "--no-atlas", "--clean", "--output", str(tmp_path / "o")])
    assert not (tmp_path / "o" / "ui" / "stale.png").exists()
    assert (tmp_path / "o" / "ui" / "heart_full.png").exists()


# Low: argument checks, dry-run cost, post-build errors
def test_gif_scale_must_be_positive(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--gif-scale", "0", "--dry-run"])
    assert exc.value.code == 2 and "--gif-scale" in capsys.readouterr().err


def test_dry_run_does_no_image_work(tmp_path, monkeypatch):
    def boom(*a, **k):
        raise AssertionError("looked at pixels during a dry run")
    monkeypatch.setattr(build_mod, "apply_look", boom)
    monkeypatch.setattr(build_mod, "apply_hue_shift", boom)
    assert main(["--only", "ui", "--dry-run", "--look", "vivid", "--hue-shift", "30",
                 "--output", str(tmp_path)]) == 0


def test_post_build_failure_is_reported_and_the_atlas_still_builds(tmp_path, capsys, monkeypatch):
    def boom(*a):
        raise RuntimeError("tileset broke")
    monkeypatch.setitem(build_mod.POST_BUILD, "terrain", boom)
    code = main(["--only", "terrain", "--output", str(tmp_path)])
    text = out(capsys)
    assert code == 1 and "terrain" in text and "tileset broke" in text
    assert (tmp_path / "atlas" / "atlas.png").exists()


def test_registry_category_is_pure_data():
    names = {f.name for f in dataclasses.fields(Category)}
    assert "post_build" not in names
    assert "terrain" in build_mod.POST_BUILD


# Medium: quality checks and the hue-then-look order are really tested
def test_quality_warnings_for_small_sprites_and_big_atlases():
    assert validate_sprite_size(8, 8, MOBILE, "sprite")
    assert validate_sprite_size(16, 16, MOBILE, "sprite") == []
    assert validate_atlas_size(4096, 4096, MOBILE)
    assert validate_atlas_size(100, 100, MOBILE)  # not a power of two
    assert validate_atlas_size(512, 512, MOBILE) == []


def test_quality_warnings_are_printed_in_the_report(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(build_mod, "validate_sprite_size", lambda *a, **k: ["too small"])
    main(["--only", "ui", "--types", "heart_full", "--profile", "mobile", "--validate-only",
          "--output", str(tmp_path)])
    text = out(capsys)
    assert "QUALITY WARNINGS (1)" in text and "[!] too small" in text and "WARN" in text


def test_hue_shift_runs_before_the_look(tmp_path):
    main(["--only", "enemies", "--types", "slime", "--hue-shift", "120", "--look", "vivid",
          "--no-atlas", "--scales", "1", "--output", str(tmp_path)])
    asset = next(a for a in CATEGORIES["enemies"].generate() if a.name == "slime")
    shifted_then_look = build_mod.apply_look(build_mod.apply_hue_shift(asset, 120), "vivid",
                                             "enemies")
    look_then_shifted = build_mod.apply_hue_shift(build_mod.apply_look(asset, "vivid",
                                                                       "enemies"), 120)
    expected = shifted_then_look.to_spritesheet().tobytes()
    assert expected != look_then_shifted.to_spritesheet().tobytes()
    saved = Image.open(tmp_path / "characters" / "enemies" / "slime.png").convert("RGBA")
    assert saved.tobytes() == expected


# Medium: metadata, atlas and tileset JSON are pinned by a baseline too
def test_json_output_matches_the_baseline(tmp_path):
    subprocess.run([sys.executable, "generate_assets.py", "--output", str(tmp_path)], cwd=ROOT,
                   check=True, capture_output=True)
    recorded = json.loads((ROOT / "tests" / "baseline_json_hashes.json").read_text())
    assert hash_json_tree(tmp_path) == recorded


# Low: docs match the code
def test_docs_name_the_real_modules():
    claude = (ROOT / "CLAUDE.md").read_text()
    assert "listing" in claude and "inspect," not in claude
    assert "module or package" in claude
    assert "Classic shading" in claude and "0.12" in claude


def test_pixel_hash_of_two_identical_files_is_equal(tmp_path):
    img = Image.new("RGBA", (4, 4), (1, 2, 3, 255))
    img.save(tmp_path / "a.png")
    img.save(tmp_path / "b.png")
    assert pixel_hash(tmp_path / "a.png") == pixel_hash(tmp_path / "b.png")
