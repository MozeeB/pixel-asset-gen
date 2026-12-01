"""Windmill, barn, well, fountain, bridge, ruins."""

import math

from engine.drawing import (
    draw_outline_thick,
    draw_rect,
    new_sprite,
    put_pixel,
)
from engine.noise import noise_map
from engine.palette import BUILDINGS as B
from engine.palette import OBJECTS as OB
from engine.sprite import SpriteSheet, StaticSprite
from sprites.buildings.parts import _draw_wood_wall

# WINDMILL

def generate_windmill_spin(seed: int = 1700) -> SpriteSheet:
    """Windmill with rotating blades."""
    frames = []
    for f in range(8):
        img = new_sprite()
        # Body (tapered)
        for py in range(6, 15):
            half = 2 + (py - 6) // 3
            cx = 8
            for px in range(cx - half, cx + half + 1):
                if (px + py) % 5 == 0:
                    put_pixel(img, px, py, B.highlight("plaster"))
                else:
                    put_pixel(img, px, py, B.base("plaster"))
        # Roof cap
        for ry in range(3):
            for px in range(7 - ry, 10 + ry):
                put_pixel(img, px, 5 - ry, B.base("roof_slate"))
        # Door
        put_pixel(img, 8, 14, B.base("door_wood"))
        put_pixel(img, 8, 13, B.base("door_wood"))
        # Window
        put_pixel(img, 8, 9, B.base("window_glass"))
        # Spinning blades (4 blades, rotating)
        angle = f * math.pi / 4  # 45 degrees per frame
        blade_length = 5
        hub_x, hub_y = 8, 5
        put_pixel(img, hub_x, hub_y, B.base("iron_bar"))
        for blade in range(4):
            blade_angle = angle + blade * math.pi / 2
            for dist in range(1, blade_length + 1):
                bx = hub_x + int(math.cos(blade_angle) * dist)
                by = hub_y + int(math.sin(blade_angle) * dist)
                if 0 <= bx < 16 and 0 <= by < 16:
                    put_pixel(img, bx, by, B.base("wood_dark"))
                    # Cross-bar on blade tips
                    if dist == blade_length:
                        perp_angle = blade_angle + math.pi / 2
                        for pd in range(-1, 2):
                            ppx = bx + int(math.cos(perp_angle) * pd)
                            ppy = by + int(math.sin(perp_angle) * pd)
                            if 0 <= ppx < 16 and 0 <= ppy < 16:
                                put_pixel(img, ppx, ppy, B.base("wood_wall"))
        frames.append(draw_outline_thick(img))
    return SpriteSheet("windmill_spin", frames, frame_duration_ms=150, loop=True)


# BARN

def generate_barn(seed: int = 1800) -> StaticSprite:
    """Red barn with hay loft."""
    img = new_sprite()
    # Gambrel roof
    for ry in range(3):
        half = 1 + ry * 2
        cx = 8
        for px in range(cx - half, cx + half + 1):
            put_pixel(img, px, 2 + ry, B.base("roof_red"))
    # Walls
    _draw_wood_wall(img, 2, 5, 12, 10)
    # Recolor to red barn
    for py in range(5, 15):
        for px in range(2, 14):
            if img.getpixel((px, py))[3] > 0:
                v = (px + py) % 4
                if v == 0:
                    put_pixel(img, px, py, B.shadow("brick"))
                elif v == 3:
                    put_pixel(img, px, py, B.highlight("brick"))
                else:
                    put_pixel(img, px, py, B.base("brick"))
    # Barn doors (large)
    draw_rect(img, 6, 9, 5, 6, B.base("door_wood"), filled=True)
    put_pixel(img, 7, 12, B.base("gold_trim"))
    put_pixel(img, 9, 12, B.base("gold_trim"))
    # Hay loft opening
    put_pixel(img, 7, 5, B.base("sign_wood"))
    put_pixel(img, 8, 5, B.highlight("sign_wood"))
    put_pixel(img, 9, 5, B.base("sign_wood"))
    return StaticSprite("barn", draw_outline_thick(img), category="buildings")


# WELL

def generate_well_idle(seed: int = 1900) -> SpriteSheet:
    """Stone well with shimmering water animation."""
    frames = []
    for f in range(8):
        img = new_sprite()
        # Stone base (circular top-down view)
        for py in range(7, 14):
            for px in range(4, 12):
                dx = px - 8
                dy = py - 10
                if dx * dx + dy * dy <= 16:
                    put_pixel(img, px, py, B.base("stone_wall"))
        # Inner water
        for py in range(8, 13):
            for px in range(5, 11):
                dx = px - 8
                dy = py - 10
                if dx * dx + dy * dy <= 9:
                    shimmer = math.sin(f * math.pi / 4 + px * 0.5) * 0.3
                    if shimmer > 0.1:
                        put_pixel(img, px, py, OB.highlight("water_mid"))
                    else:
                        put_pixel(img, px, py, OB.base("water_deep"))
        # Roof posts
        put_pixel(img, 4, 4, B.base("wood_dark"))
        put_pixel(img, 4, 5, B.base("wood_dark"))
        put_pixel(img, 4, 6, B.base("wood_dark"))
        put_pixel(img, 11, 4, B.base("wood_dark"))
        put_pixel(img, 11, 5, B.base("wood_dark"))
        put_pixel(img, 11, 6, B.base("wood_dark"))
        # Roof beam
        for px in range(4, 12):
            put_pixel(img, px, 3, B.base("wood_wall"))
        # Small peaked roof
        for px in range(5, 11):
            put_pixel(img, px, 2, B.base("roof_thatch"))
        for px in range(6, 10):
            put_pixel(img, px, 1, B.base("roof_thatch"))
        # Bucket rope
        rope_swing = int(math.sin(f * math.pi / 4) * 0.8)
        put_pixel(img, 8 + rope_swing, 4, B.base("sign_wood"))
        put_pixel(img, 8 + rope_swing, 5, B.base("sign_wood"))
        frames.append(draw_outline_thick(img))
    return SpriteSheet("well_idle", frames, frame_duration_ms=200, loop=True)


# FOUNTAIN

def generate_fountain_splash(seed: int = 2000) -> SpriteSheet:
    """Fountain with animated water splash."""
    frames = []
    for f in range(8):
        img = new_sprite()
        # Base pool
        for py in range(10, 15):
            for px in range(2, 14):
                dx = px - 8
                dy = py - 12
                if dx * dx * 0.5 + dy * dy <= 6:
                    shimmer = math.sin(f * math.pi / 4 + px) * 0.3
                    if shimmer > 0.1:
                        put_pixel(img, px, py, OB.highlight("water_mid"))
                    else:
                        put_pixel(img, px, py, OB.base("water_mid"))
        # Pool rim
        for px in range(3, 13):
            put_pixel(img, px, 10, B.base("stone_wall"))
            put_pixel(img, px, 14, B.base("stone_wall"))
        for py in range(10, 15):
            put_pixel(img, 2, py, B.base("stone_wall"))
            put_pixel(img, 13, py, B.base("stone_wall"))
        # Center pedestal
        put_pixel(img, 7, 8, B.base("stone_wall"))
        put_pixel(img, 8, 8, B.base("stone_wall"))
        put_pixel(img, 7, 9, B.base("stone_wall"))
        put_pixel(img, 8, 9, B.base("stone_wall"))
        # Water spout animation
        spout_height = 3 + int(math.sin(f * math.pi / 4) * 1.5)
        for sy in range(max(0, 8 - spout_height), 8):
            alpha = int(180 - (8 - sy) * 20)
            if alpha > 0:
                put_pixel(img, 7, sy, (*OB.base("water_foam")[:3], alpha))
                put_pixel(img, 8, sy, (*OB.base("water_foam")[:3], alpha))
        # Splash particles
        num_drops = 4
        for d in range(num_drops):
            angle = (f * math.pi / 4) + d * math.pi / 2
            drop_t = (f % 4) / 4.0
            dx = int(math.cos(angle) * (2 + drop_t * 3))
            dy = int(-2 + drop_t * 5)
            dpx = 8 + dx
            dpy = 6 + dy
            if 0 <= dpx < 16 and 0 <= dpy < 16 and drop_t < 0.8:
                put_pixel(img, dpx, dpy, OB.base("water_foam"))
        frames.append(draw_outline_thick(img))
    return SpriteSheet("fountain_splash", frames, frame_duration_ms=120, loop=True)


# BRIDGE

def generate_bridge(seed: int = 2100) -> StaticSprite:
    """Wooden bridge segment."""
    img = new_sprite()
    # Planks (horizontal)
    for py in range(5, 11):
        for px in range(0, 16):
            if py % 3 == 0:
                put_pixel(img, px, py, B.shadow("wood_wall"))
            elif (px + py) % 5 == 0:
                put_pixel(img, px, py, B.highlight("wood_wall"))
            else:
                put_pixel(img, px, py, B.base("wood_wall"))
    # Railings
    for px in range(0, 16, 4):
        for py in range(2, 5):
            put_pixel(img, px, py, B.base("wood_dark"))
        for py in range(11, 14):
            put_pixel(img, px, py, B.base("wood_dark"))
    # Railing bars
    for px in range(0, 16):
        put_pixel(img, px, 4, B.base("wood_wall"))
        put_pixel(img, px, 11, B.base("wood_wall"))
    return StaticSprite("bridge", draw_outline_thick(img), category="buildings")


# RUINS

def generate_ruins(seed: int = 2200) -> StaticSprite:
    """Crumbling ancient ruins."""
    img = new_sprite()
    nmap = noise_map(16, 16, seed=seed, octaves=3, base_scale=0.3)
    # Broken walls at different heights
    wall_heights = [8, 5, 10, 6, 12, 7, 9, 4, 11, 6, 8, 5, 10, 7]
    for px in range(1, 15):
        idx = px - 1
        if idx < len(wall_heights):
            max_h = wall_heights[idx]
            for py in range(15 - max_h, 15):
                v = nmap[py][px]
                # Skip some pixels for broken look
                if v > 0.8 and py < 15 - max_h + 3:
                    continue
                if v < 0.35:
                    put_pixel(img, px, py, B.shadow("stone_dark"))
                elif v < 0.65:
                    put_pixel(img, px, py, B.base("stone_dark"))
                else:
                    put_pixel(img, px, py, B.highlight("stone_dark"))
    # Moss/vine growth
    for px in range(2, 14):
        for py in range(10, 15):
            if nmap[py][px] > 0.7:
                put_pixel(img, px, py, OB.base("rock_moss"))
    return StaticSprite("ruins", draw_outline_thick(img), category="buildings")
