"""Dungeon entrance, lighthouse, tent, watchtower, crystal cave, market stall."""

import math

from engine.drawing import (
    draw_outline_thick,
    draw_rect,
    new_sprite,
    put_pixel,
)
from engine.noise import noise_map
from engine.palette import BUILDINGS as B
from engine.palette import EFFECTS as EF
from engine.sprite import SpriteSheet, StaticSprite
from sprites.buildings.parts import _draw_stone_wall

# DUNGEON ENTRANCE

def generate_dungeon_entrance_idle(seed: int = 2300) -> SpriteSheet:
    """Dungeon entrance with flickering torch animation."""
    frames = []
    for f in range(8):
        img = new_sprite()
        # Stone archway
        _draw_stone_wall(img, 2, 2, 5, 13, seed=seed)
        _draw_stone_wall(img, 9, 2, 5, 13, seed=seed + 50)
        # Arch top
        for px in range(4, 12):
            put_pixel(img, px, 3, B.base("stone_dark"))
            put_pixel(img, px, 2, B.base("stone_dark"))
        # Keystone
        put_pixel(img, 7, 1, B.highlight("stone_wall"))
        put_pixel(img, 8, 1, B.highlight("stone_wall"))
        # Dark interior
        for py in range(4, 15):
            for px in range(7, 9):
                put_pixel(img, px, py, (15, 10, 20, 255))
        for py in range(5, 15):
            for px in range(5, 11):
                if 7 <= px <= 8:
                    continue
                if px >= 6 and px <= 9:
                    put_pixel(img, px, py, (20, 15, 25, 255))
        # Torches on pillars
        fire_colors = [EF.base("fire_hot"), EF.base("fire_mid"), EF.base("fire_cool")]
        for tx in [3, 12]:
            # Torch bracket
            put_pixel(img, tx, 5, B.base("iron_bar"))
            # Flame
            flame_offset = int(math.sin(f * math.pi / 3 + tx) * 0.7)
            fc = fire_colors[(f + tx) % 3]
            put_pixel(img, tx, 4 + flame_offset, fc)
            if 0 <= 3 + flame_offset < 16:
                put_pixel(img, tx, 3 + flame_offset, fire_colors[0])
        # Iron gate bars
        for px in range(6, 10):
            if px % 2 == 0:
                for py in range(5, 10):
                    put_pixel(img, px, py, B.base("iron_bar"))
        frames.append(draw_outline_thick(img))
    return SpriteSheet("dungeon_entrance_idle", frames, frame_duration_ms=130, loop=True)


# LIGHTHOUSE

def generate_lighthouse_idle(seed: int = 2400) -> SpriteSheet:
    """Lighthouse with rotating beacon light."""
    frames = []
    for f in range(8):
        img = new_sprite()
        # Tower body (narrow, tapered)
        for py in range(4, 15):
            half = 1 + (py - 4) // 4
            cx = 8
            for px in range(cx - half, cx + half + 1):
                stripe = py % 4 < 2
                if stripe:
                    put_pixel(img, px, py, B.base("plaster"))
                else:
                    put_pixel(img, px, py, B.base("brick"))
        # Lantern room
        draw_rect(img, 6, 2, 4, 2, B.base("window_glass"), filled=True)
        # Beacon glow (rotating)
        beacon_angle = f * math.pi / 4
        beam_dx = int(math.cos(beacon_angle) * 4)
        beam_dy = int(math.sin(beacon_angle) * 2)
        for dist in range(1, 5):
            bx = 8 + int(beam_dx * dist / 4)
            by = 3 + int(beam_dy * dist / 4)
            if 0 <= bx < 16 and 0 <= by < 16:
                alpha = max(0, 255 - dist * 50)
                put_pixel(img, bx, by, (*B.base("lantern")[:3], alpha))
        # Roof
        put_pixel(img, 7, 1, B.base("roof_red"))
        put_pixel(img, 8, 1, B.base("roof_red"))
        put_pixel(img, 7, 0, B.base("roof_red"))
        put_pixel(img, 8, 0, B.base("roof_red"))
        # Base
        draw_rect(img, 5, 14, 6, 2, B.base("stone_wall"), filled=True)
        frames.append(draw_outline_thick(img))
    return SpriteSheet("lighthouse_idle", frames, frame_duration_ms=150, loop=True)


# TENT

def generate_tent(seed: int = 2500) -> StaticSprite:
    """Camping/merchant tent."""
    img = new_sprite()
    # Tent body (triangular)
    for ry in range(10):
        cx = 8
        half = ry
        y = 3 + ry
        for px in range(cx - half, cx + half + 1):
            dist_from_center = abs(px - cx)
            if dist_from_center < half * 0.5:
                put_pixel(img, px, y, B.highlight("flag"))
            elif dist_from_center < half * 0.8:
                put_pixel(img, px, y, B.base("flag"))
            else:
                put_pixel(img, px, y, B.shadow("flag"))
    # Tent pole top
    put_pixel(img, 8, 2, B.base("wood_dark"))
    put_pixel(img, 8, 1, B.base("wood_dark"))
    # Flag/pennant
    put_pixel(img, 9, 1, B.base("banner"))
    put_pixel(img, 10, 1, B.base("banner"))
    put_pixel(img, 9, 2, B.shadow("banner"))
    # Opening
    for py in range(10, 14):
        put_pixel(img, 7, py, B.shadow("flag"))
        put_pixel(img, 9, py, B.shadow("flag"))
    return StaticSprite("tent", draw_outline_thick(img), category="buildings")


# WATCHTOWER

def generate_watchtower_idle(seed: int = 2600) -> SpriteSheet:
    """Watchtower with animated torch."""
    frames = []
    for f in range(8):
        img = new_sprite()
        # Wooden structure (open frame)
        # Four posts
        for py in range(3, 15):
            put_pixel(img, 3, py, B.base("wood_dark"))
            put_pixel(img, 12, py, B.base("wood_dark"))
        # Cross braces
        for i in range(10):
            t = i / 10.0
            bx = int(3 + t * 9)
            by = int(7 + t * 7)
            put_pixel(img, bx, by, B.base("wood_wall"))
        # Platform
        for px in range(2, 14):
            put_pixel(img, px, 5, B.base("wood_wall"))
            put_pixel(img, px, 6, B.shadow("wood_wall"))
        # Railing
        for px in range(2, 14):
            put_pixel(img, px, 3, B.base("wood_wall"))
        # Roof
        for px in range(1, 15):
            put_pixel(img, px, 1, B.base("roof_thatch"))
            put_pixel(img, px, 2, B.shadow("roof_thatch"))
        # Torch
        fire_colors = [EF.base("fire_hot"), EF.base("fire_mid"), EF.base("fire_cool")]
        fc = fire_colors[f % 3]
        put_pixel(img, 7, 3, B.base("wood_dark"))  # bracket
        put_pixel(img, 7, 2, fc)
        frames.append(draw_outline_thick(img))
    return SpriteSheet("watchtower_idle", frames, frame_duration_ms=140, loop=True)


# CRYSTAL CAVE ENTRANCE

def generate_crystal_cave_idle(seed: int = 2700) -> SpriteSheet:
    """Crystal cave entrance with pulsing crystal glow."""
    frames = []
    for f in range(8):
        img = new_sprite()
        # Rock formation around cave
        nmap = noise_map(16, 16, seed=seed, octaves=2, base_scale=0.3)
        for py in range(3, 15):
            for px in range(1, 15):
                # Cave opening in center
                dx = px - 8
                dy = py - 10
                if dx * dx * 0.7 + dy * dy * 0.4 < 8:
                    put_pixel(img, px, py, (15, 10, 25, 255))  # dark interior
                    continue
                v = nmap[py][px]
                if v > 0.3:
                    if v < 0.55:
                        put_pixel(img, px, py, B.shadow("dark_stone"))
                    else:
                        put_pixel(img, px, py, B.base("dark_stone"))
        # Crystals with pulsing glow
        crystal_positions = [(4, 5), (11, 6), (3, 10), (12, 9), (7, 3)]
        for i, (cx, cy) in enumerate(crystal_positions):
            glow_phase = math.sin(f * math.pi / 4 + i * 1.2)
            alpha = int(150 + 100 * glow_phase)
            put_pixel(img, cx, cy, (*B.base("crystal_glow")[:3], min(255, alpha)))
            put_pixel(img, cx, cy - 1, (*B.base("crystal_wall")[:3], min(255, alpha - 30)))
            if cy + 1 < 16:
                put_pixel(img, cx, cy + 1, (*B.base("crystal_wall")[:3], min(255, alpha - 60)))
        frames.append(draw_outline_thick(img))
    return SpriteSheet("crystal_cave_idle", frames, frame_duration_ms=160, loop=True)


# MARKET STALL

def generate_market_stall(seed: int = 2800) -> StaticSprite:
    """Open-air market stall with awning."""
    img = new_sprite()
    # Awning (striped)
    for py in range(2, 5):
        for px in range(1, 15):
            stripe = (px // 2) % 2 == 0
            if stripe:
                put_pixel(img, px, py, B.base("flag"))
            else:
                put_pixel(img, px, py, B.base("plaster"))
    # Support poles
    put_pixel(img, 1, 5, B.base("wood_dark"))
    put_pixel(img, 1, 6, B.base("wood_dark"))
    put_pixel(img, 14, 5, B.base("wood_dark"))
    put_pixel(img, 14, 6, B.base("wood_dark"))
    # Counter
    for px in range(2, 14):
        put_pixel(img, px, 10, B.base("wood_wall"))
        put_pixel(img, px, 11, B.shadow("wood_wall"))
    # Shelves with items
    for px in range(3, 13):
        put_pixel(img, px, 7, B.base("wood_wall"))
    # Goods on display (colored blocks for items)
    item_colors = [(220, 40, 40), (40, 160, 40), (40, 80, 220), (220, 180, 40)]
    for i, color in enumerate(item_colors):
        put_pixel(img, 4 + i * 2, 9, color)
        put_pixel(img, 5 + i * 2, 9, color)
    # Ground cloth
    for px in range(2, 14):
        put_pixel(img, px, 14, B.base("banner"))
    return StaticSprite("market_stall", draw_outline_thick(img), category="buildings")
