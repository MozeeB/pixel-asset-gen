"""Ranged weapons: bow, crossbow, shuriken."""

import math

from engine.drawing import (
    draw_line,
    draw_outline_thick,
    new_sprite,
    put_pixel,
)
from engine.palette import WEAPONS
from engine.sprite import SpriteSheet, StaticSprite

wp = WEAPONS


# BOW

def _draw_bow_frame(img, string_pull: float = 0.0, show_arrow: bool = False):
    """Draw bow with configurable string pull (0=idle, 1=full draw)."""
    # Bow body (bezier-like curve)
    bow_points = [
        (5, 2), (4, 3), (3, 4), (3, 5), (3, 6), (3, 7),
        (3, 8), (3, 9), (3, 10), (4, 11), (5, 12),
    ]
    for bx, by in bow_points:
        put_pixel(img, bx, by, wp.base("wood"))
        put_pixel(img, bx - 1, by, wp.shadow("dark_wood"))

    # String
    string_offset = int(string_pull * 4)
    top = (5, 2)
    bot = (5, 12)
    mid_x = 5 + string_offset
    mid_y = 7

    # Upper string
    draw_line(img, top[0], top[1], mid_x, mid_y, wp.base("string"))
    # Lower string
    draw_line(img, mid_x, mid_y, bot[0], bot[1], wp.base("string"))

    # Arrow
    if show_arrow:
        arrow_x = mid_x + 1
        # Shaft
        for dx in range(5):
            if arrow_x + dx < 16:
                put_pixel(img, arrow_x + dx, 7, wp.base("arrow_shaft"))
        # Head
        if arrow_x + 5 < 16:
            put_pixel(img, arrow_x + 5, 7, wp.highlight("steel"))
            put_pixel(img, arrow_x + 5, 6, wp.base("steel"))
            put_pixel(img, arrow_x + 5, 8, wp.base("steel"))
        # Fletching
        put_pixel(img, arrow_x, 6, wp.base("fletching"))
        put_pixel(img, arrow_x, 8, wp.base("fletching"))


def generate_bow() -> StaticSprite:
    img = new_sprite()
    _draw_bow_frame(img, 0.0, True)
    img = draw_outline_thick(img)
    return StaticSprite("weapon_bow", img, "weapons")


def generate_bow_shoot() -> SpriteSheet:
    """Bow draw and release animation."""
    frames = []
    configs = [
        (0.0, True),   # idle with arrow
        (0.3, True),   # pulling
        (0.7, True),   # near full draw
        (1.0, True),   # full draw
        (0.0, False),  # released (string snaps back, arrow gone)
        (0.0, False),  # recovery
    ]
    for f, (pull, arrow) in enumerate(configs):
        img = new_sprite()
        _draw_bow_frame(img, pull, arrow)
        # Arrow flying away on release frame
        if f == 4:
            for dx in range(8, 15):
                put_pixel(img, dx, 7, wp.base("arrow_shaft"))
            put_pixel(img, 15, 7, wp.highlight("steel"))
            put_pixel(img, 15, 6, wp.base("steel"))
            put_pixel(img, 15, 8, wp.base("steel"))
        img = draw_outline_thick(img)
        frames.append(img)
    return SpriteSheet("weapon_bow_shoot", frames,
                       frame_durations_ms=[120, 100, 80, 120, 50, 100], loop=False)


# CROSSBOW

def generate_crossbow() -> StaticSprite:
    img = new_sprite()
    # Stock (horizontal)
    for x in range(3, 13):
        put_pixel(img, x, 8, wp.base("wood"))
        put_pixel(img, x, 9, wp.shadow("dark_wood"))
    # Prod (bow arms)
    for dy in range(-3, 4):
        bx = 3 - abs(dy) // 2
        put_pixel(img, bx, 8 + dy, wp.base("iron"))
    # String
    draw_line(img, 2, 5, 4, 8, wp.base("string"))
    draw_line(img, 4, 8, 2, 11, wp.base("string"))
    # Bolt
    for x in range(5, 12):
        put_pixel(img, x, 7, wp.base("arrow_shaft"))
    put_pixel(img, 12, 7, wp.highlight("steel"))
    # Trigger
    put_pixel(img, 9, 10, wp.base("iron"))
    put_pixel(img, 9, 11, wp.base("iron"))
    img = draw_outline_thick(img)
    return StaticSprite("weapon_crossbow", img, "weapons")


# SHURIKEN

def generate_shuriken_spin() -> SpriteSheet:
    """Spinning shuriken animation."""
    frames = []
    for f in range(8):
        img = new_sprite()
        angle = f * math.pi / 4
        cx, cy = 7.5, 7.5

        # 4-pointed star
        for point in range(4):
            a = angle + point * math.pi / 2
            # Outer point
            for r in range(1, 5):
                px = cx + math.cos(a) * r
                py = cy + math.sin(a) * r
                rpx, rpy = round(px), round(py)
                if 0 <= rpx < 16 and 0 <= rpy < 16:
                    c = wp.highlight("steel") if r < 3 else wp.base("iron")
                    put_pixel(img, rpx, rpy, c)

        # Center
        put_pixel(img, 7, 7, wp.shadow("dark_metal"))
        put_pixel(img, 8, 7, wp.shadow("dark_metal"))
        put_pixel(img, 7, 8, wp.shadow("dark_metal"))
        put_pixel(img, 8, 8, wp.shadow("dark_metal"))

        img = draw_outline_thick(img)
        frames.append(img)
    return SpriteSheet("weapon_shuriken_spin", frames, frame_duration_ms=60, loop=True)
