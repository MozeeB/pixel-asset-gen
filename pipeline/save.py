"""Writing sprites to disk: PNG at every scale, GIF, JSON, Godot resources."""
import json
import os

from PIL import Image

from engine.metadata import export_metadata
from engine.scaling import scale_nearest
from engine.sprite import DirectionalSprite, SpriteSheet, StaticSprite
from pipeline.godot import write_sprite_frames
from pipeline.options import BuildOptions


def scaled_path(rel_path: str, scale: int) -> str:
    base, ext = os.path.splitext(rel_path)
    return f"{base}_{scale}x{ext}" if scale > 1 else rel_path


def save_png(img: Image.Image, rel_path: str, opts: BuildOptions) -> list[str]:
    """Save the image at every requested scale. Returns the relative paths written."""
    saved = []
    for scale in opts.scales:
        path = scaled_path(rel_path, scale)
        scaled = scale_nearest(img, scale) if scale > 1 else img
        scaled.save(os.path.join(opts.output_dir, path))
        saved.append(path)
    return saved


GIF_TRANSPARENT_INDEX = 255


def _gif_frame(frame: Image.Image, scale: int) -> Image.Image:
    """Palette frame with colors in 0-254 and index 255 reserved for transparent pixels."""
    scaled = (frame if scale <= 1 else scale_nearest(frame, scale)).convert("RGBA")
    paletted = scaled.convert("RGB").convert("P", palette=Image.ADAPTIVE, colors=255)
    see_through = scaled.getchannel("A").point(lambda a: 255 if a < 128 else 0)
    paletted.paste(GIF_TRANSPARENT_INDEX, mask=see_through)
    return paletted


def save_gif(sheet: SpriteSheet, rel_path: str, opts: BuildOptions) -> list[str]:
    """Export a SpriteSheet as an animated GIF at opts.gif_scale."""
    if not sheet.frames:
        return []
    rel_gif = os.path.splitext(scaled_path(rel_path, opts.gif_scale))[0] + ".gif"
    durations = list(sheet.frame_durations_ms or [sheet.frame_duration_ms] * sheet.frame_count)
    frames = [_gif_frame(f, opts.gif_scale) for f in sheet.frames]
    extra = {"loop": 0} if sheet.loop else {}  # no loop extension means play once
    frames[0].save(os.path.join(opts.output_dir, rel_gif), save_all=True,
                   append_images=frames[1:], duration=durations,
                   transparency=GIF_TRANSPARENT_INDEX, disposal=2, **extra)
    return [rel_gif]


def save_sheet(sheet: SpriteSheet, rel_path: str,
               opts: BuildOptions) -> tuple[list[str], Image.Image]:
    """Save a SpriteSheet (PNG, JSON, GIF, .tres as enabled). Returns (paths, strip image)."""
    strip = sheet.to_spritesheet()
    saved = save_png(strip, rel_path, opts)
    if opts.write_metadata:
        export_metadata(sheet, os.path.join(opts.output_dir, rel_path))
    if opts.export_gif:
        saved.extend(save_gif(sheet, rel_path, opts))
    if opts.godot:
        if 1 not in opts.scales:
            strip.save(os.path.join(opts.output_dir, rel_path))
            saved.append(rel_path)
        saved.append(write_sprite_frames(sheet, rel_path, opts.output_dir))
    return saved, strip


def save_directional(sprite: DirectionalSprite, base_dir: str,
                     opts: BuildOptions) -> tuple[list[str], list[tuple[str, Image.Image]]]:
    """Save every direction of a DirectionalSprite plus its combined JSON."""
    saved, strips = [], []
    for sheet in sprite.all_sheets():
        paths, strip = save_sheet(sheet, f"{base_dir}/{sheet.name}.png", opts)
        saved.extend(paths)
        strips.append((sheet.name, strip))
    if opts.write_metadata:
        meta_path = os.path.join(opts.output_dir, base_dir, f"{sprite.name}.json")
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(sprite.to_metadata(), f, indent=2)
    return saved, strips


def save_static(sprite: StaticSprite, rel_path: str, opts: BuildOptions,
                metadata: bool = True) -> list[str]:
    """Save a static sprite as PNG at every scale, plus JSON when enabled."""
    saved = save_png(sprite.image, rel_path, opts)
    if metadata and opts.write_metadata:
        export_metadata(sprite, os.path.join(opts.output_dir, rel_path))
    return saved
