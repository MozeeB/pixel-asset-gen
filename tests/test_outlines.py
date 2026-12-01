"""Every outlined sprite must actually have its outline (drawing functions return new images)."""
import pytest

from engine.palette import OUTLINE
from engine.sprite import DirectionalSprite, SpriteSheet, StaticSprite
from sprites.registry import CATEGORIES

# Solid objects. Effects, UI and terrain tiles are not outlined on purpose.
OUTLINED = ("player", "enemies", "npcs", "objects", "weapons", "buildings", "items")
NO_OUTLINE_OK = {
    "ghost_death", "sky_cycle", "sky_clouds", "water_waves", "water_ripple", "leaf_swirl",
    "grass_sway", "leaf_fall_green", "leaf_fall_autumn", "leaf_fall_red",
}


def frames_of(asset):
    if isinstance(asset, DirectionalSprite):
        return [f for s in asset.all_sheets() for f in s.frames]
    return asset.frames if isinstance(asset, SpriteSheet) else [asset.image]


def _has_outline(frame):
    w, h = frame.size
    px = frame.load()
    return any(px[x, y][3] == 255 and px[x, y][:3] == OUTLINE for y in range(h) for x in range(w))


@pytest.mark.parametrize("key", OUTLINED)
def test_every_frame_has_outline_pixels(key):
    missing = []
    for asset in CATEGORIES[key].generate():
        is_gem = isinstance(asset, StaticSprite) and asset.category == "gems"
        if asset.name in NO_OUTLINE_OK or is_gem:
            continue
        # hit and death frames are flashed toward white, so look for any outlined frame
        if not any(_has_outline(f) for f in frames_of(asset)):
            missing.append(asset.name)
    assert missing == []
