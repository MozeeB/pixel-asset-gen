"""Magic weapons: staff, wand, orb."""

import math

from engine.drawing import (
    draw_circle,
    draw_outline_thick,
    new_sprite,
    put_pixel,
)
from engine.palette import WEAPONS
from engine.sprite import SpriteSheet, StaticSprite

wp = WEAPONS


# STAFF (magic)

def generate_staff() -> StaticSprite:
    img = new_sprite()
    # Shaft
    for y in range(4, 15):
        put_pixel(img, 7, y, wp.base("dark_wood"))
        put_pixel(img, 8, y, wp.shadow("dark_wood"))
    # Grip wrapping
    for y in range(10, 14, 2):
        put_pixel(img, 7, y, wp.base("leather"))
    # Crystal head
    put_pixel(img, 7, 1, wp.highlight("crystal"))
    put_pixel(img, 8, 1, wp.base("crystal"))
    put_pixel(img, 6, 2, wp.base("crystal"))
    put_pixel(img, 7, 2, wp.highlight("crystal"))
    put_pixel(img, 8, 2, wp.base("crystal"))
    put_pixel(img, 9, 2, wp.shadow("crystal"))
    put_pixel(img, 7, 3, wp.base("crystal"))
    put_pixel(img, 8, 3, wp.shadow("crystal"))
    # Glow dot
    put_pixel(img, 7, 2, (230, 240, 255))
    img = draw_outline_thick(img)
    return StaticSprite("weapon_staff", img, "weapons")


def generate_staff_charge() -> SpriteSheet:
    """Staff magical charge-up animation."""
    frames = []
    for f in range(8):
        img = new_sprite()
        # Shaft
        for y in range(4, 15):
            put_pixel(img, 7, y, wp.base("dark_wood"))
            put_pixel(img, 8, y, wp.shadow("dark_wood"))
        # Crystal
        for dx, dy, c in [(0, -1, "crystal"), (1, -1, "crystal"),
                           (-1, 0, "crystal"), (0, 0, "crystal"),
                           (1, 0, "crystal"), (2, 0, "crystal"),
                           (0, 1, "crystal"), (1, 1, "crystal")]:
            put_pixel(img, 7 + dx, 2 + dy, wp.base(c))

        # Growing glow
        glow_r = 1 + f // 2
        glow_alpha = min(200, 80 + f * 20)
        glow_color = wp.highlight("magic_blue") + (glow_alpha,)
        for dy in range(-glow_r, glow_r + 1):
            for dx in range(-glow_r, glow_r + 1):
                if dx * dx + dy * dy <= glow_r * glow_r:
                    gx, gy = 7 + dx, 2 + dy
                    if 0 <= gx < 16 and 0 <= gy < 16:
                        put_pixel(img, gx, gy, glow_color)

        # Sparkle particles
        for i in range(f // 2 + 1):
            a = f * 0.8 + i * 2.1
            r = glow_r + 1
            sx = 7 + round(math.cos(a) * r)
            sy = 2 + round(math.sin(a) * r)
            if 0 <= sx < 16 and 0 <= sy < 16:
                put_pixel(img, sx, sy, wp.highlight("magic_white"))

        img = draw_outline_thick(img)
        frames.append(img)
    return SpriteSheet("weapon_staff_charge", frames, frame_duration_ms=100, loop=False)


# WAND

def generate_wand() -> StaticSprite:
    img = new_sprite()
    # Shaft (thin)
    for y in range(5, 14):
        put_pixel(img, 7, y, wp.base("dark_wood"))
    put_pixel(img, 7, 13, wp.base("leather"))
    # Tip crystal
    put_pixel(img, 7, 3, wp.highlight("magic_purple"))
    put_pixel(img, 7, 4, wp.base("magic_purple"))
    put_pixel(img, 6, 4, wp.base("magic_purple"))
    put_pixel(img, 8, 4, wp.shadow("magic_purple"))
    # Glow
    put_pixel(img, 7, 3, (220, 200, 255))
    img = draw_outline_thick(img)
    return StaticSprite("weapon_wand", img, "weapons")


# ORB

def generate_orb_pulse() -> SpriteSheet:
    """Magic orb with pulsing glow animation."""
    frames = []
    for f in range(8):
        img = new_sprite()
        # Stand/holder
        put_pixel(img, 6, 12, wp.base("gold_metal"))
        put_pixel(img, 7, 11, wp.base("gold_metal"))
        put_pixel(img, 8, 11, wp.shadow("gold_metal"))
        put_pixel(img, 9, 12, wp.shadow("gold_metal"))
        put_pixel(img, 7, 12, wp.base("gold_metal"))
        put_pixel(img, 8, 12, wp.base("gold_metal"))

        # Orb body
        draw_circle(img, 7, 7, 4, wp.base("magic_blue"), filled=True)
        # Inner gradient
        draw_circle(img, 7, 7, 3, wp.highlight("magic_blue"), filled=True)
        draw_circle(img, 7, 7, 2, wp.base("crystal"), filled=True)

        # Pulsing highlight (moves with sine)
        hx = 6 + round(math.sin(f * math.pi / 4) * 0.8)
        hy = 5 + round(math.cos(f * math.pi / 4) * 0.8)
        put_pixel(img, hx, hy, wp.highlight("magic_white"))
        put_pixel(img, hx + 1, hy, (255, 255, 255))

        # Outer glow pulse
        glow_alpha = 60 + round(math.sin(f * math.pi / 4) * 40)
        glow_color = wp.base("magic_blue") + (glow_alpha,)
        for dy in range(-5, 6):
            for dx in range(-5, 6):
                d = dx * dx + dy * dy
                if 16 < d <= 25:
                    gx, gy = 7 + dx, 7 + dy
                    if 0 <= gx < 16 and 0 <= gy < 16:
                        put_pixel(img, gx, gy, glow_color)

        img = draw_outline_thick(img)
        frames.append(img)
    return SpriteSheet("weapon_orb_pulse", frames, frame_duration_ms=120, loop=True)
