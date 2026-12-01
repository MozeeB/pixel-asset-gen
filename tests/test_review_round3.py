"""Fixes from round three of the parallel review. Each test names the finding."""
from pathlib import Path

import pytest
from PIL import Image

from engine import look
from engine.palette import recolor
from engine.sprite import SpriteSheet, StaticSprite
from pipeline import cli
from pipeline import listing as listing_mod
from pipeline.cli import main
from pipeline.options import BuildOptions, Filters
from pipeline.save import save_gif
from sprites.registry import CATEGORIES

ROOT = Path(__file__).resolve().parent.parent


def out(capsys):
    return capsys.readouterr().out


# High: the marker must never be planted into a folder that already holds someone else's files
def test_build_into_a_non_empty_folder_writes_no_marker_so_clean_stays_refused(tmp_path, capsys):
    victim = tmp_path / "mygame"
    victim.mkdir()
    (victim / "thesis.txt").write_text("precious")
    assert main(["--only", "ui", "--no-atlas", "--output", str(victim)]) == 0
    assert not (victim / ".pixel-asset-gen").exists()
    capsys.readouterr()
    assert main(["--only", "ui", "--no-atlas", "--clean", "--output", str(victim)]) == 1
    assert "Refusing" in out(capsys)
    assert (victim / "thesis.txt").read_text() == "precious"


def test_build_into_an_empty_or_new_folder_writes_the_marker(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    main(["--only", "ui", "--no-atlas", "--output", str(empty)])
    main(["--only", "ui", "--no-atlas", "--output", str(tmp_path / "new")])
    for folder in (empty, tmp_path / "new"):
        assert (folder / ".pixel-asset-gen").exists()


def test_a_marked_folder_stays_marked_across_builds(tmp_path):
    target = tmp_path / "o"
    main(["--only", "ui", "--no-atlas", "--output", str(target)])
    (target / "extra.txt").write_text("generated stuff")
    main(["--only", "ui", "--no-atlas", "--output", str(target)])
    assert (target / ".pixel-asset-gen").exists()
    assert cli.clean_refusal(str(target)) is None


def test_another_tools_atlas_json_next_to_project_files_does_not_unlock_clean(tmp_path):
    project = tmp_path / "game"
    (project / "atlas").mkdir(parents=True)
    (project / "atlas" / "atlas.json").write_text("{}")
    (project / "project.godot").write_text("config")
    assert "not a pixel-asset-gen output folder" in cli.clean_refusal(str(project))


def test_clean_with_dry_run_leaves_a_real_previous_build_alone(tmp_path):
    target = tmp_path / "o"
    main(["--only", "ui", "--no-atlas", "--output", str(target)])
    assert cli.clean_refusal(str(target)) is None  # it WOULD be cleanable
    main(["--only", "ui", "--dry-run", "--clean", "--output", str(target)])
    main(["--only", "ui", "--validate-only", "--clean", "--output", str(target)])
    assert (target / "ui" / "heart_full.png").exists()


# Low: odd output paths give a message, not a traceback
def test_output_that_is_a_file_is_refused_with_a_message(tmp_path, capsys):
    a_file = tmp_path / "notes.txt"
    a_file.write_text("x")
    assert main(["--only", "ui", "--output", str(a_file)]) == 1
    assert "not a folder" in out(capsys)
    assert main(["--only", "ui", "--clean", "--output", str(a_file)]) == 1


def test_clean_refuses_a_symlink(tmp_path, capsys):
    real = tmp_path / "real"
    main(["--only", "ui", "--no-atlas", "--output", str(real)])
    link = tmp_path / "link"
    link.symlink_to(real, target_is_directory=True)
    capsys.readouterr()
    assert main(["--only", "ui", "--no-atlas", "--clean", "--output", str(link)]) == 1
    assert "symlink" in out(capsys)
    assert (real / "ui" / "heart_full.png").exists()


# Medium: the exported hitbox ignores the translucent shadow and glow the vivid look adds
def test_vivid_hitboxes_match_classic_for_shadowed_and_glowing_assets(tmp_path):
    classic, vivid = tmp_path / "c", tmp_path / "v"
    for target, style in ((classic, "classic"), (vivid, "vivid")):
        main(["--only", "objects,effects", "--types", "rock_idle,fire", "--no-atlas",
              "--scales", "1", "--look", style, "--output", str(target)])
    import json
    for rel in ("objects/rock_idle.json", "effects/fire.json"):
        a = json.loads((classic / rel).read_text())["hitbox"]
        b = json.loads((vivid / rel).read_text())["hitbox"]
        assert a == b, rel


def test_hitbox_ignores_translucent_pixels():
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for x in range(4, 8):
        for y in range(4, 8):
            img.putpixel((x, y), (200, 50, 50, 255))
    img.putpixel((9, 9), (0, 0, 0, 90))  # a shadow pixel
    assert SpriteSheet("s", [img]).hitbox() == {"x": 4, "y": 4, "w": 4, "h": 4}
    assert StaticSprite("s", img).hitbox() == {"x": 4, "y": 4, "w": 4, "h": 4}


# Low: non-looping GIFs play once
def _gif_opts(tmp_path):
    return BuildOptions(str(tmp_path), Filters(frozenset()), scales=(1,), gif_scale=1)


@pytest.mark.parametrize("loops,expected", [(True, 0), (False, None)])
def test_gif_loop_flag(tmp_path, loops, expected):
    frame = Image.new("RGBA", (8, 8), (200, 50, 50, 255))
    save_gif(SpriteSheet("t", [frame, frame], loop=loops), "t.png", _gif_opts(tmp_path))
    with Image.open(tmp_path / "t.gif") as gif:
        assert gif.info.get("loop") == expected


# Low: the report only names files that were written
def test_atlas_line_names_only_the_files_written(tmp_path, capsys):
    main(["--only", "ui", "--scales", "2,3", "--output", str(tmp_path)])
    text = out(capsys)
    assert "atlas_2x.png" in text and "[OK] atlas.png" not in text
    assert not (tmp_path / "atlas" / "atlas.png").exists()


# Low: listing keeps going when one generator fails
def test_count_and_list_survive_a_failing_generator(capsys, monkeypatch):
    import dataclasses

    def boom():
        raise ValueError("kaboom")
    monkeypatch.setitem(CATEGORIES, "weapons", dataclasses.replace(CATEGORIES["weapons"],
                                                                   generate=boom))
    assert main(["--count"]) == 1  # the other categories still print, but CI sees the failure
    text = out(capsys)
    assert "error" in text.lower() and "kaboom" in text and "TOTAL" in text
    assert main(["--list"]) == 1
    assert "kaboom" in out(capsys)
    assert listing_mod  # module stays imported for the monkeypatch above


# Tests that can fail: lava, recolor identity
def test_lava_core_actually_changes_the_tile_and_keeps_a_bright_core():
    raw = next(a for a in CATEGORIES["terrain"].generate() if a.name == "lava").frames[0]
    out_img = look.lava_core(raw)
    assert out_img.tobytes() != raw.tobytes()
    px = out_img.load()
    lights = sorted(sum(px[x, y][:3]) for y in range(out_img.height) for x in range(out_img.width)
                    if px[x, y][3] > 0)
    assert lights[-1] > lights[len(lights) // 2] + 150  # a clear bright core over the body


def test_recolor_by_zero_is_close_to_identity():
    color = (180, 90, 60)
    assert all(abs(a - b) <= 1 for a, b in zip(recolor(color, 0), color))


# Docs and tooling
def test_one_script_regenerates_every_baseline():
    script = (ROOT / "tests" / "regen_baselines.py").read_text()
    for name in ("baseline_hashes.json", "baseline_vivid_hashes.json", "baseline_json_hashes.json",
                 "baseline_vivid_json_hashes.json"):
        assert name in script
    guide = (ROOT / "GUIDE.md").read_text()
    assert "regen_baselines.py" in guide
    for module in ("look.py", "listing.py", "options.py"):
        assert module in guide
