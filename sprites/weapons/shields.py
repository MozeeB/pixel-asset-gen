"""Shields: round, kite, tower."""

import math

from engine.drawing import (
    draw_circle,
    draw_outline_thick,
    draw_rect,
    new_sprite,
    put_pixel,
)
from engine.palette import WEAPONS
from engine.sprite import StaticSprite

wp = WEAPONS


# SHIELDS

def generate_round_shield() -> StaticSprite:
    img = new_sprite()
    # Shield body
    draw_circle(img, 7, 7, 5, wp.base("iron"), filled=True)
    draw_circle(img, 7, 7, 5, wp.shadow("iron"), filled=False)
    # Highlight
    draw_circle(img, 7, 7, 4, wp.highlight("steel"), filled=False)
    # Boss (center)
    draw_circle(img, 7, 7, 1, wp.base("gold_metal"), filled=True)
    put_pixel(img, 7, 7, wp.highlight("gold_metal"))
    # Rim detail
    for a_i in range(0, 360, 45):
        a = math.radians(a_i)
        rx = 7 + round(math.cos(a) * 5)
        ry = 7 + round(math.sin(a) * 5)
        if 0 <= rx < 16 and 0 <= ry < 16:
            put_pixel(img, rx, ry, wp.base("gold_metal"))
    img = draw_outline_thick(img)
    return StaticSprite("weapon_round_shield", img, "weapons")


def generate_kite_shield() -> StaticSprite:
    img = new_sprite()
    # Top rounded part
    for dy in range(-4, 1):
        half_w = round(math.sqrt(max(0, 16 - dy * dy)))
        for dx in range(-half_w, half_w + 1):
            px, py = 7 + dx, 5 + dy
            if 0 <= px < 16 and 0 <= py < 16:
                c = wp.highlight("iron") if dx < 0 else wp.base("iron")
                put_pixel(img, px, py, c)
    # Bottom triangle
    for dy in range(0, 7):
        half_w = max(0, 4 - dy)
        for dx in range(-half_w, half_w + 1):
            px, py = 7 + dx, 5 + dy
            if 0 <= px < 16 and 0 <= py < 16:
                c = wp.base("iron") if dx <= 0 else wp.shadow("iron")
                put_pixel(img, px, py, c)
    # Center stripe
    for y in range(2, 12):
        put_pixel(img, 7, y, wp.base("gold_metal"))
    # Cross
    for x in range(5, 10):
        put_pixel(img, x, 5, wp.base("gold_metal"))
    img = draw_outline_thick(img)
    return StaticSprite("weapon_kite_shield", img, "weapons")


def generate_tower_shield() -> StaticSprite:
    img = new_sprite()
    # Main body (tall rectangle with rounded top)
    draw_rect(img, 3, 4, 10, 10, wp.base("iron"), filled=True)
    # Rounded top
    for dx in range(-4, 5):
        py = 3 if abs(dx) < 4 else 4
        put_pixel(img, 7 + dx, py, wp.base("iron"))
    # Shading
    for y in range(3, 14):
        put_pixel(img, 3, y, wp.shadow("iron"))
        put_pixel(img, 12, y, wp.shadow("iron"))
        put_pixel(img, 4, y, wp.highlight("steel"))
    # Reinforcing bands
    for x in range(3, 13):
        put_pixel(img, x, 6, wp.shadow("iron"))
        put_pixel(img, x, 10, wp.shadow("iron"))
    # Boss
    put_pixel(img, 7, 8, wp.base("gold_metal"))
    put_pixel(img, 8, 8, wp.highlight("gold_metal"))
    img = draw_outline_thick(img)
    return StaticSprite("weapon_tower_shield", img, "weapons")
