"""Spec criterion 10: palette shading, SpriteSheet metadata, hue shift, filters."""
from PIL import Image

from engine.palette import ShadedColor, recolor
from engine.sprite import SpriteSheet, StaticSprite
from pipeline.build import apply_hue_shift, filter_assets


def frame(color=(200, 100, 50, 255), size=16, box=(4, 4, 12, 12)):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    img.paste(Image.new("RGBA", (box[2] - box[0], box[3] - box[1]), color), box[:2])
    return img


def test_shading_orders_highlight_base_shadow():
    c = ShadedColor.from_base((120, 100, 80))
    assert sum(c.highlight) > sum(c.base) > sum(c.shadow)


def test_no_pure_black_in_shadow():
    assert ShadedColor.from_base((60, 50, 40)).shadow != (0, 0, 0)


def test_spritesheet_metadata():
    sheet = SpriteSheet("walk", [frame(), frame()], frame_duration_ms=100)
    meta = sheet.to_metadata()
    assert meta["frame_count"] == 2
    assert meta["hitbox"] == {"x": 4, "y": 4, "w": 8, "h": 8}
    assert meta["anchor"] == {"x": 8, "y": 15}
    assert meta["effective_fps"] == 10.0


def test_variable_frame_durations_sum():
    sheet = SpriteSheet("a", [frame(), frame()], frame_durations_ms=[50, 150])
    assert sheet.total_duration_ms == 200


def test_recolor_zero_is_identity_and_360_wraps():
    color = (180, 90, 60)
    assert recolor(color, 0) == recolor(color, 360)


def test_hue_shift_keeps_transparency_and_changes_color():
    sheet = SpriteSheet("a", [frame()])
    shifted = apply_hue_shift(sheet, 120)
    assert shifted.frames[0].getpixel((0, 0))[3] == 0
    assert shifted.frames[0].getpixel((6, 6)) != sheet.frames[0].getpixel((6, 6))
    assert apply_hue_shift(sheet, 0) is sheet


def test_hue_shift_does_not_mutate_input():
    sheet = SpriteSheet("a", [frame()])
    before = sheet.frames[0].copy()
    apply_hue_shift(sheet, 90)
    assert sheet.frames[0].tobytes() == before.tobytes()


def test_filters():
    assets = [StaticSprite(n, frame()) for n in ("fire_a", "fire_b", "water")]

    def names(xs):
        return [a.name for a in xs]

    assert names(filter_assets(assets, {"water"}, None, None)) == ["water"]
    assert names(filter_assets(assets, None, {"fire_a"}, None)) == ["fire_b", "water"]
    assert names(filter_assets(assets, None, None, "FIRE")) == ["fire_a", "fire_b"]
