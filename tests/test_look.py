"""Spec criteria 21 to 29: the vivid look."""
import colorsys
import hashlib
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

from engine import look
from engine.sprite import DirectionalSprite, SpriteSheet
from sprites.registry import CATEGORIES

ROOT = Path(__file__).resolve().parent.parent
OUTLINE = (50, 35, 25, 255)


def lightness(rgb):
    return colorsys.rgb_to_hls(*(c / 255 for c in rgb[:3]))[1]


def saturation(rgb):
    return colorsys.rgb_to_hls(*(c / 255 for c in rgb[:3]))[2]


def frame(category, name):
    asset = next(a for a in CATEGORIES[category].generate() if a.name == name)
    if isinstance(asset, DirectionalSprite):
        return asset.all_sheets()[0].frames[0]
    return asset.frames[0] if isinstance(asset, SpriteSheet) else asset.image


def pixels(img):
    w, h = img.size
    px = img.load()
    return {(x, y): px[x, y] for y in range(h) for x in range(w)}


def boxed(fill=(180, 120, 60, 255), size=16, box=(3, 3, 13, 13)):
    """A square with a one pixel dark outline, like the generated sprites."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    x0, y0, x1, y1 = box
    for y in range(y0, y1):
        for x in range(x0, x1):
            edge = x in (x0, x1 - 1) or y in (y0, y1 - 1)
            img.putpixel((x, y), OUTLINE if edge else fill)
    return img


def run(*args):
    return subprocess.run([sys.executable, "generate_assets.py", *args],
                          cwd=ROOT, capture_output=True, text=True)


def hashes(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*.png"))}


# criterion 23: rim light
def test_rim_light_lifts_first_interior_pixels_next_to_upper_left_outline():
    before = boxed()
    after = look.rim_light(before)
    p0, p1 = pixels(before), pixels(after)
    rim = [(x, y) for (x, y) in p0 if p0[x, y] != p1[x, y]]
    assert rim, "no pixel changed"
    for xy in rim:
        assert p1[xy][3] == p0[xy][3]
        assert lightness(p1[xy]) >= lightness(p0[xy]) + 0.10 - 1e-6
        x, y = xy
        assert 4 <= x <= 11 and 4 <= y <= 11  # interior only, the outline stays
    assert (4, 4) in rim and (11, 11) not in rim


@pytest.mark.parametrize("category,name", [("enemies", "slime"), ("buildings", "house_idle"),
                                          ("objects", "tree_sway"), ("items", "sword")])
def test_rim_light_changes_real_sprites_only_by_lifting(category, name):
    before = frame(category, name)
    p0, p1 = pixels(before), pixels(look.rim_light(before))
    changed = [xy for xy in p0 if p0[xy] != p1[xy]]
    assert changed
    assert all(lightness(p1[xy]) > lightness(p0[xy]) and p1[xy][3] == p0[xy][3] for xy in changed)


# bottom-right edge shading (depth: light from the top left, shade on the opposite edges)
def test_edge_shade_darkens_first_interior_pixels_above_and_left_of_a_lower_right_outline():
    before = boxed()
    p0, p1 = pixels(before), pixels(look.edge_shade(before))
    changed = [xy for xy in p0 if p0[xy] != p1[xy]]
    assert (11, 11) in changed and (4, 4) not in changed
    for (x, y) in changed:
        assert 4 <= x <= 11 and 4 <= y <= 11
        assert p1[x, y][3] == p0[x, y][3]
        assert lightness(p1[x, y]) <= lightness(p0[x, y]) - 0.10 + 1e-6


@pytest.mark.parametrize("category,name", [("enemies", "slime"), ("buildings", "house_idle"),
                                          ("items", "sword")])
def test_edge_shade_only_darkens_real_sprites(category, name):
    before = frame(category, name)
    p0, p1 = pixels(before), pixels(look.edge_shade(before))
    changed = [xy for xy in p0 if p0[xy] != p1[xy]]
    assert changed
    assert all(lightness(p1[xy]) < lightness(p0[xy]) and p1[xy][3] == p0[xy][3] for xy in changed)


def test_vivid_look_steps_include_edge_shade_but_not_for_ui_or_effects():
    from pipeline.look import look_steps
    assert look.edge_shade in look_steps("slime", "enemies")
    assert look.edge_shade not in look_steps("heart_full", "ui")
    assert look.edge_shade not in look_steps("fire", "effects")


# criterion 24: contact shadow
def test_contact_shadow_only_fills_transparent_pixels_in_the_bottom_rows():
    before = boxed(box=(3, 2, 13, 11))
    p0, p1 = pixels(before), pixels(look.contact_shadow(before))
    changed = [xy for xy in p0 if p0[xy] != p1[xy]]
    assert changed
    for (x, y) in changed:
        assert p0[x, y][3] == 0
        assert 60 <= p1[x, y][3] <= 120
        assert y in (11, 12)  # the two rows under the lowest opaque row


def test_contact_shadow_leaves_full_height_sprites_alone():
    full = boxed(box=(3, 3, 13, 16))
    assert pixels(look.contact_shadow(full)) == pixels(full)


# criterion 25: glow and lava
def test_glow_adds_translucent_halo_only_in_transparent_pixels():
    before = boxed()
    p0, p1 = pixels(before), pixels(look.glow(before))
    changed = [xy for xy in p0 if p0[xy] != p1[xy]]
    assert changed
    assert all(p0[xy][3] == 0 and 0 < p1[xy][3] <= 90 for xy in changed)


def test_lava_core_has_a_bright_pixel():
    lava = look.lava_core(frame("terrain", "lava"))
    assert max(lightness(p) for p in pixels(lava).values()) >= 0.75


# criterion 26: cobble and path border
@pytest.mark.parametrize("name", ["stone", "dirt"])
def test_cobble_adds_tones_and_darker_mortar(name):
    base = frame("terrain", name)
    out = look.cobble(base)
    tones = {p for p in pixels(out).values()}
    assert len(tones) >= 4
    drop = max(lightness(pixels(base)[xy]) - lightness(p) for xy, p in pixels(out).items())
    assert drop >= 0.10


def test_edge_darkening_makes_the_border_ring_darker_than_the_interior():
    tile = Image.new("RGBA", (16, 16), (170, 130, 80, 255))
    out = look.darken_edges(tile)
    px = pixels(out)
    ring = [px[x, y] for (x, y) in px if x in (0, 15) or y in (0, 15)]
    inner = [px[x, y] for (x, y) in px if 1 <= x <= 14 and 1 <= y <= 14]
    assert min(lightness(p) for p in inner) - max(lightness(p) for p in ring) >= 0.10


# criterion 22: grade
def test_grade_raises_saturation_keeps_alpha_and_never_returns_black():
    img = Image.new("RGBA", (4, 1), (0, 0, 0, 0))
    for x, c in enumerate([(150, 120, 100, 255), (120, 110, 100, 255), (50, 35, 25, 255)]):
        img.putpixel((x, 0), c)
    out = look.grade(img)
    assert out.getpixel((3, 0))[3] == 0
    for x in range(3):
        assert saturation(out.getpixel((x, 0))) > saturation(img.getpixel((x, 0)))
        assert out.getpixel((x, 0))[:3] != (0, 0, 0)


# criterion 21, 22, 27, 29: end to end
@pytest.fixture(scope="module")
def builds(tmp_path_factory):
    out = {}
    for name in ("classic", "vivid", "vivid2"):
        d = tmp_path_factory.mktemp(name)
        look_arg = "classic" if name == "classic" else "vivid"
        r = run("--look", look_arg, "--scales", "1", "--output", str(d))
        assert r.returncode == 0, r.stderr
        out[name] = d
    return out


def test_classic_look_is_the_default(builds, tmp_path):
    run("--scales", "1", "--output", str(tmp_path))
    assert hashes(tmp_path) == hashes(builds["classic"])


def test_vivid_is_deterministic(builds):
    assert hashes(builds["vivid"]) == hashes(builds["vivid2"])


def test_vivid_differs_from_classic_in_most_files(builds):
    a, b = hashes(builds["classic"]), hashes(builds["vivid"])
    assert a.keys() == b.keys()
    assert sum(a[k] != b[k] for k in a) > 0.8 * len(a)


def _mean_saturation(root):
    total = count = 0
    for png in root.rglob("*.png"):
        img = Image.open(png).convert("RGBA")
        for r, g, b, _ in _opaque(img):
            total += saturation((r, g, b))
            count += 1
    return total / count


def _opaque(img):
    px = img.load()
    return [px[x, y] for y in range(img.height) for x in range(img.width) if px[x, y][3] > 0]


def test_vivid_mean_saturation_is_at_least_25_percent_higher(builds):
    assert _mean_saturation(builds["vivid"]) >= 1.25 * _mean_saturation(builds["classic"])


def test_vivid_has_no_pure_black(builds):
    for png in builds["vivid"].rglob("*.png"):
        assert (0, 0, 0) not in {p[:3] for p in _opaque(Image.open(png).convert("RGBA"))}, png


def test_vivid_keeps_asset_count_and_size(builds):
    classic, vivid = hashes(builds["classic"]), hashes(builds["vivid"])
    assert vivid.keys() == classic.keys()
    with Image.open(builds["vivid"] / "characters" / "enemies" / "slime.png") as sample:
        assert sample.height == 16


def test_look_combines_with_hue_shift_and_filters(tmp_path):
    r = run("--look", "vivid", "--hue-shift", "120", "--only", "enemies", "--types", "slime",
            "--no-atlas", "--godot", "--preview", "--output", str(tmp_path))
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "preview" / "contact_sheet.png").exists()


def test_invalid_look_is_rejected():
    assert run("--look", "neon").returncode != 0


def test_look_module_only_imports_engine():
    text = (ROOT / "engine" / "look.py").read_text()
    assert "sprites" not in text and "pipeline" not in text
