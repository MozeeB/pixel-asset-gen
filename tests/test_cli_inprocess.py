"""The command line, called in-process so coverage sees it and failures show real tracebacks."""
import json

import pytest

from engine.sprite import DirectionalSprite, SpriteSheet, StaticSprite
from pipeline import listing as inspect_cmd
from pipeline.cli import main
from sprites.registry import CATEGORIES


def out(capsys):
    return capsys.readouterr().out


def test_build_reports_files_and_summary(tmp_path, capsys):
    assert main(["--only", "ui", "--output", str(tmp_path)]) == 0
    text = out(capsys)
    assert "DONE!" in text and ">> UI" in text and "Texture Atlas" in text
    assert (tmp_path / "ui" / "heart_full.png").exists()
    assert (tmp_path / "atlas" / "atlas.json").exists()


def test_dry_run_lists_assets_and_writes_nothing(tmp_path, capsys):
    target = tmp_path / "out"
    assert main(["--only", "ui", "--dry-run", "--output", str(target)]) == 0
    text = out(capsys)
    assert "[DRY] heart_full" in text and "DRY RUN: Would generate" in text
    assert not target.exists()


def test_validate_only_passes_for_mobile_profile(tmp_path, capsys):
    assert main(["--profile", "mobile", "--validate-only", "--output", str(tmp_path / "o")]) == 0
    assert "VALIDATION:" in out(capsys)


def test_mobile_profile_uses_its_scales(tmp_path):
    main(["--only", "ui", "--types", "heart_full", "--profile", "mobile", "--no-atlas",
          "--output", str(tmp_path)])
    names = {p.name for p in (tmp_path / "ui").glob("heart_full*.png")}
    assert names == {"heart_full_2x.png", "heart_full_3x.png", "heart_full_4x.png"}


def test_gif_godot_and_preview_for_directional_sprites(tmp_path):
    main(["--only", "player", "--types", "player_idle", "--gif", "--gif-scale", "2", "--godot",
          "--preview", "--no-atlas", "--output", str(tmp_path)])
    folder = tmp_path / "characters" / "player"
    assert (folder / "player_idle_down.tres").exists()
    assert (folder / "player_idle_down_2x.gif").exists()
    assert json.loads((folder / "player_idle.json").read_text())["name"] == "player_idle"
    assert (tmp_path / "preview" / "contact_sheet.png").exists()


def test_static_items_land_in_their_sub_folders(tmp_path):
    main(["--only", "items", "--no-atlas", "--output", str(tmp_path)])
    assert (tmp_path / "items" / "potions" / "health_potion.png").exists()
    assert (tmp_path / "items" / "gems" / "ruby.png").exists()


def test_terrain_writes_autotiles_without_json_and_a_tileset_file(tmp_path, capsys):
    main(["--only", "terrain", "--no-atlas", "--output", str(tmp_path)])
    assert "auto-tile variants" in out(capsys)
    assert list((tmp_path / "terrain" / "autotile").glob("*.png"))
    assert not list((tmp_path / "terrain" / "autotile").glob("*.json"))
    assert (tmp_path / "terrain" / "tileset.json").exists()


def test_vivid_look_and_hue_shift_run_together(tmp_path, capsys):
    assert main(["--only", "enemies", "--types", "slime", "--look", "vivid", "--hue-shift", "90",
                 "--no-atlas", "--output", str(tmp_path)]) == 0
    assert "Look: vivid" in out(capsys)


def test_verbose_prints_scaled_variants(tmp_path, capsys):
    main(["--only", "ui", "--types", "heart_full", "--no-atlas", "-v", "--output", str(tmp_path)])
    assert "heart_full_4x.png" in out(capsys)


def test_unknown_category_and_missing_info_exit_one(capsys):
    assert main(["--only", "nope"]) == 1
    assert main(["--info", "nope"]) == 1


def test_count_list_and_info(capsys):
    assert main(["--count"]) == 0 and "TOTAL" in out(capsys)
    assert main(["--list", "--grep", "fire"]) == 0 and "fire" in out(capsys)
    for name in ("player_idle", "slime", "grass"):
        assert main(["--info", name]) == 0
    assert "Type:" in out(capsys)


def test_describe_covers_each_sprite_type():
    seen = set()
    for cat in CATEGORIES.values():
        for asset in cat.generate():
            kind = type(asset)
            if kind not in seen:
                seen.add(kind)
                assert asset.name in inspect_cmd.describe(asset)
    assert seen == {SpriteSheet, StaticSprite, DirectionalSprite}


@pytest.mark.parametrize("argv", [["--only", "ui", "--exclude", "heart_full", "--no-atlas"],
                                  ["--only", "ui", "--grep", "bar", "--no-atlas"]])
def test_filters_limit_the_output(tmp_path, argv):
    main([*argv, "--output", str(tmp_path)])
    names = {p.name for p in (tmp_path / "ui").glob("*.png") if "_2x" not in p.name
             and "_4x" not in p.name}
    assert names and ("heart_full.png" not in names if "--exclude" in argv
                      else all("bar" in n for n in names))
