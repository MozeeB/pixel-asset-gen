"""Shared building parts: walls, roofs, doors, windows, chimney smoke."""

import math

from engine.drawing import (
    draw_rect,
    put_pixel,
)
from engine.noise import noise_map
from engine.palette import BUILDINGS as B

# HELPER: common building parts

def _draw_stone_wall(img, x, y, w, h, seed=100):
    """Draw a stone wall block with noise-based texture."""
    nmap = noise_map(16, 16, seed=seed, octaves=2, base_scale=0.4)
    for py in range(y, y + h):
        for px in range(x, x + w):
            if 0 <= px < 16 and 0 <= py < 16:
                v = nmap[py][px]
                if v < 0.35:
                    put_pixel(img, px, py, B.shadow("stone_wall"))
                elif v < 0.65:
                    put_pixel(img, px, py, B.base("stone_wall"))
                else:
                    put_pixel(img, px, py, B.highlight("stone_wall"))


def _draw_brick_wall(img, x, y, w, h):
    """Draw a brick pattern wall."""
    for py in range(y, y + h):
        for px in range(x, x + w):
            row = (py - y)
            col = (px - x)
            # Brick pattern: offset every other row
            is_mortar = (row % 3 == 0) or ((col + (3 if row % 6 < 3 else 0)) % 6 == 0)
            if is_mortar:
                put_pixel(img, px, py, B.shadow("brick"))
            elif (col + row) % 5 == 0:
                put_pixel(img, px, py, B.highlight("brick"))
            else:
                put_pixel(img, px, py, B.base("brick"))


def _draw_wood_wall(img, x, y, w, h):
    """Draw vertical wood plank wall."""
    for py in range(y, y + h):
        for px in range(x, x + w):
            col = (px - x) % 4
            if col == 0:
                put_pixel(img, px, py, B.shadow("wood_wall"))
            elif col == 3:
                put_pixel(img, px, py, B.shadow("wood_wall"))
            elif (px + py) % 7 == 0:
                put_pixel(img, px, py, B.highlight("wood_wall"))
            else:
                put_pixel(img, px, py, B.base("wood_wall"))


def _draw_roof_peaked(img, x, y, w, color_key="roof_red"):
    """Draw a triangular peaked roof."""
    peak_x = x + w // 2
    rows = w // 2 + 1
    for ry in range(rows):
        left = peak_x - ry
        right = peak_x + ry
        for px in range(left, right + 1):
            if 0 <= px < 16 and 0 <= (y + ry) < 16:
                if px == left or px == right:
                    put_pixel(img, px, y + ry, B.shadow(color_key))
                elif ry % 2 == 0:
                    put_pixel(img, px, y + ry, B.highlight(color_key))
                else:
                    put_pixel(img, px, y + ry, B.base(color_key))
    return rows


def _draw_roof_flat(img, x, y, w, h, color_key="roof_slate"):
    """Draw a flat/sloped roof."""
    for py in range(y, y + h):
        for px in range(x, x + w):
            row = py - y
            if row == 0:
                put_pixel(img, px, py, B.shadow(color_key))
            elif (px + row) % 3 == 0:
                put_pixel(img, px, py, B.shadow(color_key))
            else:
                put_pixel(img, px, py, B.base(color_key))


def _draw_door(img, x, y, w=3, h=4):
    """Draw a small door."""
    draw_rect(img, x, y, w, h, B.base("door_wood"), filled=True)
    put_pixel(img, x, y, B.shadow("door_dark"))
    put_pixel(img, x + w - 1, y, B.shadow("door_dark"))
    # Handle
    put_pixel(img, x + w - 1, y + h // 2, B.highlight("gold_trim"))


def _draw_window(img, x, y, glowing=False, frame=2):
    """Draw a window with optional glow."""
    color = B.base("window_glow") if glowing else B.base("window_glass")
    for py in range(y, y + frame):
        for px in range(x, x + frame):
            put_pixel(img, px, py, color)
    # Frame
    put_pixel(img, x - 1, y, B.base("window_frame")) if x > 0 else None
    put_pixel(img, x + frame, y, B.base("window_frame")) if x + frame < 16 else None


def _draw_chimney(img, x, y, h=3):
    """Draw a chimney stack."""
    for py in range(y, y + h):
        put_pixel(img, x, py, B.base("chimney"))
        put_pixel(img, x + 1, py, B.highlight("chimney"))
    put_pixel(img, x, y, B.shadow("chimney"))
    put_pixel(img, x + 1, y, B.shadow("chimney"))


def _draw_smoke_puff(img, x, y, frame, seed=200):
    """Draw animated smoke rising from chimney."""
    t = frame * 0.5
    # 3 smoke particles rising and drifting
    particles = [
        (x, y - 1 - int(t * 1.2), 0.3),
        (x + int(math.sin(t * 2) * 0.8), y - 2 - int(t * 0.8), 0.5),
        (x - 1 + int(math.cos(t * 1.5)), y - 3 - int(t * 0.6), 0.7),
    ]
    for px, py, age in particles:
        alpha = max(0, int(200 * (1 - age * (frame / 8))))
        if alpha > 50 and 0 <= px < 16 and 0 <= py < 16:
            put_pixel(img, px, py, (*B.base("chimney_smoke"), alpha))
