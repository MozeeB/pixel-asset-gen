"""Spec criteria 17 to 20: shading never produces pure black; outline constants renamed."""
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

import engine.palette as palette
from engine.palette import SHADOW_FLOOR, PaletteSet, ShadedColor, rgb_to_hsl

ROOT = Path(__file__).resolve().parent.parent


def all_palettes():
    return [v for v in vars(palette).values() if isinstance(v, PaletteSet)]


def test_outline_constants_are_renamed():
    assert palette.OUTLINE == (50, 35, 25)
    assert palette.OUTLINE_LIGHT == (80, 60, 45)
    assert not hasattr(palette, "KR_OUTLINE")
    assert not hasattr(palette, "KR_OUTLINE_LIGHT")


def test_shadow_floor_is_a_little_lighter_than_the_outline():
    outline_lightness = rgb_to_hsl(*palette.OUTLINE)[2]
    assert SHADOW_FLOOR == pytest.approx(0.20)
    assert SHADOW_FLOOR > outline_lightness


def test_no_palette_tone_is_pure_black():
    for ps in all_palettes():
        for key, tones in ps.colors.items():
            for tone in (tones.highlight, tones.base, tones.shadow):
                assert tone != (0, 0, 0), f"{ps.name}.{key}"


@pytest.mark.parametrize("base", [(95, 65, 35), (50, 35, 25), (30, 30, 30), (200, 150, 90)])
def test_shadow_is_never_lighter_than_base_nor_darker_than_floor(base):
    shadow = ShadedColor.from_base(base).shadow
    base_l, shadow_l = rgb_to_hsl(*base)[2], rgb_to_hsl(*shadow)[2]
    assert shadow_l <= base_l + 0.01
    assert shadow_l >= min(base_l, SHADOW_FLOOR) - 0.01


def test_shading_tiers_uses_the_same_rule():
    assert palette.shading_tiers((95, 65, 35))[2] == ShadedColor.from_base((95, 65, 35)).shadow


def test_no_generated_png_has_pure_black(tmp_path):
    subprocess.run([sys.executable, "generate_assets.py", "--output", str(tmp_path),
                    "--scales", "1"], cwd=ROOT, check=True, capture_output=True)
    offenders = []
    for png in tmp_path.rglob("*.png"):
        img = Image.open(png).convert("RGBA")
        if _has_black(img):
            offenders.append(str(png.relative_to(tmp_path)))
    assert offenders == []


def _has_black(img):
    w, h = img.size
    px = img.load()
    return any(px[x, y][3] > 0 and px[x, y][:3] == (0, 0, 0)
               for y in range(h) for x in range(w))
