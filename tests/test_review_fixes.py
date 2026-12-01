"""Fixes from the parallel review of the staged refactor. Each test names the finding."""
import ast
import dataclasses
import json
import sys
from pathlib import Path

import pytest
from PIL import Image

from engine import look
from engine.sprite import DirectionalSprite, SpriteSheet, StaticSprite
from pipeline import build as build_mod
from pipeline import cli
from pipeline.cli import main
from pipeline.look import look_steps
from sprites import registry
from sprites.registry import CATEGORIES
from tests.pixel_hash import hash_tree, pixel_hash

ROOT = Path(__file__).resolve().parent.parent


def out(capsys):
    return capsys.readouterr().out


# High: a failing generator is reported by name, other categories still build, exit code is 1
def test_failing_category_is_named_and_others_still_build(tmp_path, capsys, monkeypatch):
    def boom():
        raise ValueError("kaboom")
    monkeypatch.setitem(CATEGORIES, "weapons", dataclasses.replace(CATEGORIES["weapons"],
                                                                   generate=boom))
    code = main(["--only", "ui,weapons", "--no-atlas", "--output", str(tmp_path)])
    text = out(capsys)
    assert code == 1
    assert "weapons" in text and "kaboom" in text and "ERROR" in text
    assert (tmp_path / "ui" / "heart_full.png").exists()


def test_failing_asset_is_named_and_the_rest_of_its_category_builds(tmp_path, capsys, monkeypatch):
    real = CATEGORIES["ui"].generate

    def with_bad_asset():
        return [StaticSprite("bad_asset", None), *real()]  # image None breaks saving
    monkeypatch.setitem(CATEGORIES, "ui", dataclasses.replace(CATEGORIES["ui"],
                                                              generate=with_bad_asset))
    code = main(["--only", "ui", "--no-atlas", "--output", str(tmp_path)])
    text = out(capsys)
    assert code == 1
    assert "ui/bad_asset" in text
    assert (tmp_path / "ui" / "heart_full.png").exists()


# High: the vivid look wiring is pinned down
@pytest.mark.parametrize("name,category,sub,expected", [
    ("slime", "enemies", "", [look.edge_shade, look.rim_light, look.contact_shadow, look.grade]),
    ("house_idle", "buildings", "", [look.edge_shade, look.rim_light, look.contact_shadow,
                                     look.grade]),
    ("sword", "items", "weapons", [look.edge_shade, look.rim_light, look.grade]),
    ("weapon_axe", "weapons", "weapons", [look.edge_shade, look.rim_light, look.grade]),
    ("lava", "terrain", "terrain", [look.edge_shade, look.rim_light, look.lava_core, look.grade]),
    ("stone", "terrain", "terrain", [look.edge_shade, look.rim_light, look.cobble, look.grade]),
    ("dirt", "terrain", "terrain", [look.edge_shade, look.rim_light, look.cobble, look.grade]),
    ("grass_0101", "terrain", "terrain_autotile", [look.edge_shade, look.rim_light,
                                                    look.darken_edges, look.grade]),
    ("fire", "effects", "", [look.glow, look.grade]),
    ("heart_full", "ui", "", [look.grade]),
])
def test_look_steps_per_asset(name, category, sub, expected):
    assert look_steps(name, category, sub) == expected


def test_grade_always_runs_last():
    for key, cat in CATEGORIES.items():
        assert look_steps("anything", key)[-1] is look.grade, key


# High: the docs must not claim what the code does not do, and discarded results are caught
IMAGE_RETURNING = {"draw_outline", "draw_outline_thick", "apply_shading_auto", "shade_and_outline",
                   "apply_flash", "mirror_horizontal", "composite_layers", "scale_nearest",
                   "apply_shading", "rim_light", "edge_shade", "contact_shadow", "glow", "cobble",
                   "darken_edges", "lava_core", "grade"}


def py_files():
    for folder in ("sprites", "pipeline", "engine"):
        yield from (ROOT / folder).rglob("*.py")


def test_image_returning_functions_never_have_their_result_discarded():
    bad = []
    for path in py_files():
        for node in ast.walk(ast.parse(path.read_text())):
            call = node.value if isinstance(node, ast.Expr) else None
            if not isinstance(call, ast.Call):
                continue
            func = call.func
            name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
            if name in IMAGE_RETURNING:
                bad.append(f"{path.relative_to(ROOT)}:{node.lineno} {name}")
    assert bad == []


def test_image_returning_set_matches_the_annotated_functions():
    annotated = set()
    for path in [ROOT / "engine" / "drawing.py", ROOT / "engine" / "look.py"]:
        for node in ast.walk(ast.parse(path.read_text())):
            if not isinstance(node, ast.FunctionDef) or node.returns is None:
                continue
            if ast.unparse(node.returns) == "Image.Image" and not node.name.startswith("_"):
                annotated.add(node.name)
    public = {n for n in annotated if n not in {"new_sprite", "create_spritesheet"}}
    missing = {n for n in public if n.startswith(("draw_outline", "apply_", "mirror", "composite",
                                                  "shade", "rim", "edge", "contact", "glow",
                                                  "cobble", "darken", "lava", "grade"))} \
        - IMAGE_RETURNING
    assert missing == set()


def test_no_dead_expression_statements():
    bad = []
    for path in py_files():
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Expr) and isinstance(node.value, (ast.BinOp, ast.Compare,
                                                                      ast.Name, ast.Attribute)):
                bad.append(f"{path.relative_to(ROOT)}:{node.lineno}")
    assert bad == []


def test_docs_describe_mutating_primitives_honestly():
    for doc in ("CLAUDE.md", "GUIDE.md"):
        text = (ROOT / doc).read_text()
        assert "they never mutate their input" not in text
        assert "put_pixel" in text
        assert "return a new image" in text.lower().replace("returns", "return")
    assert "never mutate" not in (ROOT / "engine" / "drawing.py").read_text().split('"""')[1]


# Medium: --clean is guarded
def test_clean_is_refused_for_dangerous_targets(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setattr(Path, "home", staticmethod(lambda: home))
    work = tmp_path / "home" / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    for bad in ("/", str(home), str(work), str(tmp_path), str(Path("/").resolve())):
        assert cli.clean_refusal(bad), bad
    assert cli.clean_refusal(str(work / "assets")) is None
    assert cli.clean_refusal(str(tmp_path / "elsewhere" / "assets")) is None


def test_clean_with_dry_run_deletes_nothing(tmp_path):
    keep = tmp_path / "keep"
    keep.mkdir()
    (keep / "important.txt").write_text("x")
    main(["--only", "ui", "--dry-run", "--clean", "--output", str(keep)])
    main(["--only", "ui", "--validate-only", "--clean", "--output", str(keep)])
    assert (keep / "important.txt").exists()


def test_clean_refusal_stops_the_build(tmp_path, capsys, monkeypatch):
    deleted = []
    monkeypatch.setattr(cli, "clean_output", lambda p: deleted.append(p))
    monkeypatch.chdir(tmp_path)
    assert main(["--only", "ui", "--clean", "--output", str(tmp_path)]) == 1
    assert deleted == [] and "Refusing" in out(capsys)


# Medium: --scales validated
@pytest.mark.parametrize("bad", ["a", "2,", "0", "-1", "1,x", ""])
def test_bad_scales_are_rejected_with_a_message(bad, capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--scales", bad, "--dry-run"])
    assert exc.value.code == 2
    assert "--scales" in capsys.readouterr().err


def test_good_scales_are_accepted(tmp_path):
    assert main(["--only", "ui", "--types", "heart_full", "--scales", "4,1,2", "--no-atlas",
                 "--output", str(tmp_path)]) == 0


# Medium: --godot always has the 1x PNG the .tres points at
def test_godot_tres_points_at_a_png_that_exists_even_without_1x_scale(tmp_path):
    main(["--only", "effects", "--types", "fire", "--scales", "2,4", "--godot", "--no-atlas",
          "--output", str(tmp_path)])
    tres = (tmp_path / "effects" / "fire.tres").read_text()
    assert f'path="res://{tmp_path.name}/effects/fire.png"' in tres
    assert (tmp_path / "effects" / "fire.png").exists()


def test_godot_tres_has_the_full_res_path_beside_the_1x_png(tmp_path):
    main(["--only", "enemies", "--types", "slime", "--godot", "--no-atlas", "--output",
          str(tmp_path)])
    tres = tmp_path / "characters" / "enemies" / "slime.tres"
    assert f'res://{tmp_path.name}/characters/enemies/slime.png' in tres.read_text()
    assert (tmp_path / "characters" / "enemies" / "slime.png").exists()


# Medium: left-facing sheets keep their timing
def test_left_sheet_keeps_per_frame_durations():
    attack = next(a for a in CATEGORIES["player"].generate() if a.name == "player_attack")
    assert attack.right.frame_durations_ms
    assert attack.left.frame_durations_ms == attack.right.frame_durations_ms
    assert attack.left.total_duration_ms == attack.right.total_duration_ms
    assert attack.left.loop == attack.right.loop


# Medium: map_frames on the sprite classes, no private field access in the pipeline
def frame(color):
    return Image.new("RGBA", (4, 4), color)


def test_sheet_map_frames_keeps_every_other_field():
    sheet = SpriteSheet("s", [frame((1, 2, 3, 255))] * 2, 90, False, [50, 130])
    mapped = sheet.map_frames(lambda im: frame((9, 9, 9, 255)))
    assert mapped is not sheet
    assert (mapped.name, mapped.frame_duration_ms, mapped.loop, mapped.frame_durations_ms) == \
        ("s", 90, False, [50, 130])
    assert mapped.frames[0].getpixel((0, 0)) == (9, 9, 9, 255)
    assert sheet.frames[0].getpixel((0, 0)) == (1, 2, 3, 255)


def test_directional_map_frames_maps_every_direction_and_an_explicit_left():
    def one(c):
        return SpriteSheet("x", [frame(c)])
    d = DirectionalSprite("d", one((1, 1, 1, 255)), one((2, 2, 2, 255)), one((3, 3, 3, 255)),
                          one((4, 4, 4, 255)))
    mapped = d.map_frames(lambda im: frame((9, 9, 9, 255)))
    assert all(s.frames[0].getpixel((0, 0)) == (9, 9, 9, 255) for s in mapped.all_sheets())
    assert d.down.frames[0].getpixel((0, 0)) == (1, 1, 1, 255)


def test_static_map_frames_keeps_name_and_category():
    s = StaticSprite("n", frame((1, 1, 1, 255)), "gems")
    m = s.map_frames(lambda im: frame((5, 5, 5, 255)))
    assert (m.name, m.category) == ("n", "gems")


def test_pipeline_does_not_touch_private_sprite_fields():
    import re
    for path in (ROOT / "pipeline").glob("*.py"):
        assert not re.search(r"[.]_left\b", path.read_text()), path.name


# Medium: GDScript keeps world effects looping like before
def test_world_sprites_loop_in_the_godot_sample():
    text = (ROOT / "godot-sample" / "scripts" / "world.gd").read_text()
    assert 'set_animation_loop("default", true)' in text


# Low: paths print even when there is no 1x file
def test_progress_lines_show_files_when_1x_is_not_requested(tmp_path, capsys):
    main(["--only", "ui", "--types", "heart_full", "--scales", "2,4", "--no-atlas",
          "--output", str(tmp_path)])
    text = out(capsys)
    assert "[OK] ui/heart_full_2x.png" in text
    assert "heart_full_4x.png" not in text


# Low: the report module no longer shadows the standard library
def test_no_module_named_inspect_in_the_pipeline():
    assert not (ROOT / "pipeline" / "inspect.py").exists()
    assert (ROOT / "pipeline" / "listing.py").exists()


# Low: signatures are annotated in the new code
def test_pipeline_and_look_functions_are_annotated():
    bad = []
    files = [*(ROOT / "pipeline").glob("*.py"), ROOT / "engine" / "look.py",
             ROOT / "engine" / "metadata.py"]
    for path in files:
        for node in ast.walk(ast.parse(path.read_text())):
            if not isinstance(node, ast.FunctionDef):
                continue
            params = node.args.args + node.args.kwonlyargs
            args = [a for a in params if a.arg not in ("self", "cls")]
            if node.returns is None or any(a.annotation is None for a in args):
                bad.append(f"{path.name}:{node.name}")
    assert bad == []


# Test hygiene: the baseline compares pixels, not compression
def test_pixel_hash_ignores_png_compression(tmp_path):
    img = Image.new("RGBA", (16, 16), (10, 20, 30, 255))
    img.putpixel((3, 3), (200, 100, 50, 255))
    img.save(tmp_path / "a.png", compress_level=0)
    img.save(tmp_path / "b.png", compress_level=9)
    assert (tmp_path / "a.png").read_bytes() != (tmp_path / "b.png").read_bytes()
    assert pixel_hash(tmp_path / "a.png") == pixel_hash(tmp_path / "b.png")
    img.putpixel((3, 3), (201, 100, 50, 255))
    img.save(tmp_path / "c.png")
    assert pixel_hash(tmp_path / "c.png") != pixel_hash(tmp_path / "a.png")


def test_baseline_files_are_pixel_hashes_for_both_looks():
    for name in ("baseline_hashes.json", "baseline_vivid_hashes.json"):
        data = json.loads((ROOT / "tests" / name).read_text())
        assert len(data) == 624 and all(len(v) == 64 for v in data.values())


def test_make_baseline_uses_the_shared_pixel_hash():
    assert "pixel_hash" in (ROOT / "tests" / "make_baseline.py").read_text()


def test_build_module_exposes_map_images_through_the_sprite_classes():
    assert build_mod.map_images(StaticSprite("a", frame((1, 1, 1, 255))),
                                lambda im: frame((2, 2, 2, 255))).image.getpixel((0, 0)) == \
        (2, 2, 2, 255)
    assert registry and sys and hash_tree  # imports used above stay referenced
