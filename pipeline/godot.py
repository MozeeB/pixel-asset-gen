"""Godot 4 export: one SpriteFrames .tres per animated sprite sheet."""
import os

from engine.sprite import SpriteSheet


def _number(value: float) -> str:
    """Format like Godot does: at least one decimal."""
    return repr(round(value, 3))


def _durations(sheet: SpriteSheet) -> list[float]:
    base = sheet.frame_duration_ms or 1
    if sheet.frame_durations_ms:
        return [ms / base for ms in sheet.frame_durations_ms]
    return [1.0] * sheet.frame_count


def _quote(text: str) -> str:
    """Escape a string for use between double quotes in a .tres file."""
    escaped = text.replace("\\", "\\\\").replace('"', '\\"')
    return escaped.replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t")


def sprite_frames_tres(sheet: SpriteSheet, res_path: str) -> str:
    """Return the text of a Godot SpriteFrames resource for a horizontal strip sheet."""
    w, h = sheet.frame_width, sheet.frame_height
    lines = [
        f'[gd_resource type="SpriteFrames" load_steps={sheet.frame_count + 2} format=3]',
        "",
        f'[ext_resource type="Texture2D" path="{_quote(res_path)}" id="1_sheet"]',
        "",
    ]
    for i in range(sheet.frame_count):
        lines += [f'[sub_resource type="AtlasTexture" id="AtlasTexture_{i}"]',
                  'atlas = ExtResource("1_sheet")',
                  f"region = Rect2({i * w}, 0, {w}, {h})", ""]
    frames = ", ".join(
        '{\n"duration": %s,\n"texture": SubResource("AtlasTexture_%d")\n}' % (_number(d), i)
        for i, d in enumerate(_durations(sheet)))
    speed = 1000.0 / (sheet.frame_duration_ms or 1)
    lines += ["[resource]",
              "animations = [{",
              f'"frames": [{frames}],',
              f'"loop": {"true" if sheet.loop else "false"},',
              f'"name": &"{sheet.name}",',
              f'"speed": {_number(speed)}',
              "}]", ""]
    return "\n".join(lines)


def write_sprite_frames(sheet: SpriteSheet, rel_png: str, output_dir: str) -> str:
    """Write <name>.tres next to the 1x PNG. Paths are res://<output folder name>/..."""
    res_path = f"res://{os.path.basename(os.path.abspath(output_dir))}/{rel_png}"
    rel_tres = os.path.splitext(rel_png)[0] + ".tres"
    with open(os.path.join(output_dir, rel_tres), "w", encoding="utf-8") as f:
        f.write(sprite_frames_tres(sheet, res_path))
    return rel_tres
