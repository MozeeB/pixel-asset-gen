"""Shared helpers for weapon sprites: rotation, enchantment particles, rarity glow."""

import math

from engine.drawing import (
    get_pixel,
    put_pixel,
)
from engine.palette import WEAPONS

wp = WEAPONS


# HELPERS

def _rotate_point(x: float, y: float, cx: float, cy: float, angle: float) -> tuple[int, int]:
    """Rotate point (x,y) around center (cx,cy) by angle in radians."""
    dx = x - cx
    dy = y - cy
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)
    nx = cx + dx * cos_a - dy * sin_a
    ny = cy + dx * sin_a + dy * cos_a
    return round(nx), round(ny)


def _draw_rotated_pixels(img, pixels: list[tuple[int, int, tuple]], cx: float, cy: float, angle: float):
    """Draw a list of (x, y, color) pixels rotated around center."""
    for px, py, color in pixels:
        rx, ry = _rotate_point(px, py, cx, cy, angle)
        if 0 <= rx < img.width and 0 <= ry < img.height:
            put_pixel(img, rx, ry, color)


def _smoothstep(t: float) -> float:
    """Smoothstep easing for natural swing motion."""
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def _add_enchantment_particles(img, enchant: str, frame: int, seed: int = 0):
    """Add enchantment particle overlay to a weapon frame."""
    if not enchant:
        return

    colors = {
        "fire": (wp.base("fire"), wp.highlight("fire_bright")),
        "ice": (wp.base("ice"), wp.highlight("ice_bright")),
        "lightning": (wp.base("lightning"), wp.highlight("lightning_bright")),
        "poison": (wp.base("poison"), wp.highlight("poison")),
        "shadow": (wp.base("shadow"), wp.highlight("shadow")),
    }
    if enchant not in colors:
        return

    c1, c2 = colors[enchant]
    # Scatter particles near non-transparent pixels
    rng_base = seed + frame * 17
    for i in range(4):
        rng = (rng_base + i * 31) % 256
        px = (rng * 7 + i * 13) % img.width
        py = (rng * 11 + i * 19 + frame * 3) % img.height
        # Only place near existing pixels
        check_x = max(0, min(img.width - 1, px))
        check_y = max(0, min(img.height - 1, py))
        nearby = False
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                nx, ny = check_x + dx, check_y + dy
                if 0 <= nx < img.width and 0 <= ny < img.height:
                    _, _, _, a = get_pixel(img, nx, ny)
                    if a > 0:
                        nearby = True
                        break
            if nearby:
                break
        if nearby:
            color = c1 if i % 2 == 0 else c2
            # Float upward for fire, downward for ice
            y_off = -frame % 3 if enchant == "fire" else (frame % 3 if enchant == "ice" else 0)
            fy = py + y_off
            if 0 <= px < img.width and 0 <= fy < img.height:
                put_pixel(img, px, int(fy), color + (180,))


def _add_rarity_glow(img, rarity: str):
    """Add a 1px glow outline around the weapon for rarity tier."""
    if rarity == "common" or not rarity:
        return

    glow_colors = {
        "uncommon": wp.base("uncommon"),
        "rare": wp.base("rare"),
        "epic": wp.base("epic"),
        "legendary": wp.base("legendary"),
    }
    color = glow_colors.get(rarity)
    if not color:
        return

    glow_color = color + (100,)
    # Find all edge pixels (transparent pixel adjacent to opaque pixel)
    w, h = img.width, img.height
    glow_pixels = []
    for y in range(h):
        for x in range(w):
            _, _, _, a = get_pixel(img, x, y)
            if a == 0:
                # Check if adjacent to opaque pixel
                for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h:
                        _, _, _, na = get_pixel(img, nx, ny)
                        if na > 0:
                            glow_pixels.append((x, y))
                            break
    for gx, gy in glow_pixels:
        put_pixel(img, gx, gy, glow_color)
