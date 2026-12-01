"""Spec criterion 8: SpriteFrames .tres export."""
from PIL import Image

from engine.sprite import SpriteSheet
from pipeline.godot import sprite_frames_tres


def sheet(**kw):
    frames = [Image.new("RGBA", (16, 16), (200, 50, 50, 255)) for _ in range(3)]
    return SpriteSheet("slime_idle", frames, **kw)


def test_tres_header_and_resource():
    text = sprite_frames_tres(sheet(frame_duration_ms=125), "res://assets/slime_idle.png")
    assert text.startswith("[gd_resource type=\"SpriteFrames\"")
    assert "path=\"res://assets/slime_idle.png\"" in text
    assert text.count("[sub_resource type=\"AtlasTexture\"") == 3
    assert "[resource]" in text


def test_regions_step_by_frame_width():
    text = sprite_frames_tres(sheet(), "res://x.png")
    for x in (0, 16, 32):
        assert f"region = Rect2({x}, 0, 16, 16)" in text


def test_speed_loop_and_name():
    text = sprite_frames_tres(sheet(frame_duration_ms=125, loop=False), "res://x.png")
    assert '"speed": 8.0' in text
    assert '"loop": false' in text
    assert '&"slime_idle"' in text


def test_variable_durations_become_relative_weights():
    text = sprite_frames_tres(sheet(frame_duration_ms=100, frame_durations_ms=[100, 200, 100]),
                              "res://x.png")
    assert '"duration": 2.0' in text
