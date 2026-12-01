"""The vivid look: post-processing for finished sprite frames.

Every function takes an RGBA image and returns a new one. They only recolor pixels or fill
transparent ones, so a sprite never changes shape.
"""
from bisect import bisect_right
from collections.abc import Callable

from PIL import Image

from engine.palette import OUTLINE, hsl_to_rgb, rgb_to_hsl

RGBA = tuple[int, int, int, int]

OUTLINE_MAX_LIGHTNESS = 0.18  # at or below this a pixel counts as outline
MIN_LIGHTNESS = 0.12          # the grade never goes darker than this (no pure black)
SATURATION_GAIN = 1.65
SATURATION_ADD = 0.09
CONTRAST = 0.18
WARM_HUE = 0.07        # orange
WARM_PULL = 0.30       # how far grey-ish tones drift toward WARM_HUE
WARM_BELOW_SATURATION = 0.35
RIM_LIFT = 0.16
EDGE_SHADE = 0.14
MORTAR_DROP = 0.14
EDGE_DROP = 0.12
SHADOW_ALPHAS = (90, 60)
GLOW_ALPHA = 80
LAVA_BANDS = ((0.35, 0.03, 0.30), (0.65, 0.06, 0.50), (0.88, 0.09, 0.64), (1.01, 0.13, 0.80))


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


def _recolor(px: RGBA, change: Callable[[float, float, float], tuple[float, float, float]]) -> RGBA:
    h, s, light = rgb_to_hsl(*px[:3])
    h, s, light = change(h, s, light)
    return (*hsl_to_rgb(h % 1.0, _clamp(s), _clamp(light)), px[3])


def _map_opaque(img: Image.Image, fn: Callable[[int, int, RGBA], RGBA]) -> Image.Image:
    src_img = img.convert("RGBA")
    out = src_img.copy()
    src, dst = src_img.load(), out.load()
    for y in range(out.height):
        for x in range(out.width):
            if src[x, y][3] > 0:
                dst[x, y] = fn(x, y, src[x, y])
    return out


def _light(px: RGBA) -> float:
    return rgb_to_hsl(*px[:3])[2]


def grade(img: Image.Image) -> Image.Image:
    """More saturation and contrast, greys pulled toward orange, never below MIN_LIGHTNESS."""
    def change(h: float, s: float, light: float) -> tuple[float, float, float]:
        light = light + (light - 0.5) * CONTRAST
        if s < WARM_BELOW_SATURATION:
            h += (((WARM_HUE - h + 0.5) % 1.0) - 0.5) * WARM_PULL
        return h, s * SATURATION_GAIN + SATURATION_ADD, max(light, MIN_LIGHTNESS)
    return _map_opaque(img, lambda x, y, px: _recolor(px, change))


def _beside_outline(img: Image.Image, offsets: tuple[tuple[int, int], ...],
                    amount: float) -> Image.Image:
    """Change the lightness of interior pixels that have an outline pixel at any given offset."""
    src = img.convert("RGBA").load()

    def is_outline(x: int, y: int) -> bool:
        return (0 <= x < img.width and 0 <= y < img.height and src[x, y][3] > 0
                and _light(src[x, y]) <= OUTLINE_MAX_LIGHTNESS)

    def shift(x: int, y: int, px: RGBA) -> RGBA:
        if _light(px) <= OUTLINE_MAX_LIGHTNESS:
            return px
        if not any(is_outline(x + dx, y + dy) for dx, dy in offsets):
            return px
        return _recolor(px, lambda h, s, light: (h, s, max(light + amount, MIN_LIGHTNESS)))
    return _map_opaque(img, shift)


def rim_light(img: Image.Image) -> Image.Image:
    """Lift the first interior pixels below and to the right of an upper-left outline."""
    return _beside_outline(img, ((0, -1), (-1, 0)), RIM_LIFT)


def edge_shade(img: Image.Image) -> Image.Image:
    """Darken the first interior pixels above and to the left of a lower-right outline."""
    return _beside_outline(img, ((0, 1), (1, 0)), -EDGE_SHADE)


def contact_shadow(img: Image.Image) -> Image.Image:
    """Soft shadow in the transparent rows right under the sprite, when the canvas has room."""
    out = img.convert("RGBA").copy()
    box = out.getchannel("A").getbbox()
    if not box:
        return out
    last = box[3] - 1
    xs = [x for x in range(out.width) if out.getpixel((x, last))[3] > 0]
    for step, alpha in enumerate(SHADOW_ALPHAS, start=1):
        y = last + step
        if y >= out.height:
            break
        for x in range(min(xs) + (step - 1), max(xs) + 1 - (step - 1)):
            if out.getpixel((x, y))[3] == 0:
                out.putpixel((x, y), (*OUTLINE, alpha))
    return out


def glow(img: Image.Image) -> Image.Image:
    """A 1px translucent halo, in the lightest neighbor color, around opaque pixels."""
    src = img.convert("RGBA")
    out, px = src.copy(), src.load()
    for y in range(src.height):
        for x in range(src.width):
            if px[x, y][3] > 0:
                continue
            near = [px[nx, ny] for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
                    if 0 <= nx < src.width and 0 <= ny < src.height and px[nx, ny][3] > 0]
            if near:
                best = max(near, key=_light)
                lifted = _recolor(best, lambda h, s, light: (h, s, light + 0.15))
                out.putpixel((x, y), (*lifted[:3], GLOW_ALPHA))
    return out


def cobble(img: Image.Image) -> Image.Image:
    """Stagger-laid stones: darker mortar lines and a lit corner on every stone."""
    def stone(x: int, y: int, px: RGBA) -> RGBA:
        offset = (y // 5 % 2) * 2
        if y % 5 == 0 or (x + offset) % 5 == 0:
            return _recolor(px, lambda h, s, light: (h, s, max(light - MORTAR_DROP, MIN_LIGHTNESS)))
        if y % 5 == 1 and (x + offset) % 5 == 1:
            return _recolor(px, lambda h, s, light: (h, s, light + 0.07))
        return px
    return _map_opaque(img, stone)


def darken_edges(img: Image.Image) -> Image.Image:
    """Darker 1px border, so a path tile reads as a path against its surroundings."""
    def edge(x: int, y: int, px: RGBA) -> RGBA:
        if x in (0, img.width - 1) or y in (0, img.height - 1):
            return _recolor(px, lambda h, s, light: (h, s, max(light - EDGE_DROP, MIN_LIGHTNESS)))
        return px
    return _map_opaque(img, edge)


def lava_core(img: Image.Image) -> Image.Image:
    """Re-ramp lava by brightness rank: dark red rim, orange body, bright yellow core."""
    src = img.convert("RGBA")
    lights = sorted(_light(p) for p in _opaque(src))
    if not lights:
        return src.copy()

    def ramp(x: int, y: int, px: RGBA) -> RGBA:
        rank = bisect_right(lights, _light(px)) / len(lights)
        hue, light = next((h, lt) for limit, h, lt in LAVA_BANDS if rank < limit)
        return (*hsl_to_rgb(hue, 0.92, light), px[3])
    return _map_opaque(src, ramp)


def _opaque(img: Image.Image) -> list[RGBA]:
    px = img.load()
    return [px[x, y] for y in range(img.height) for x in range(img.width) if px[x, y][3] > 0]
