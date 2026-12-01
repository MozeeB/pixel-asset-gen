"""Houses, shop, castle, church, tower, inn, blacksmith."""

import math

from engine.drawing import (
    draw_circle,
    draw_outline_thick,
    draw_rect,
    new_sprite,
    put_pixel,
)
from engine.palette import BUILDINGS as B
from engine.palette import EFFECTS as EF
from engine.sprite import SpriteSheet, StaticSprite
from sprites.buildings.parts import (
    _draw_brick_wall,
    _draw_chimney,
    _draw_door,
    _draw_roof_flat,
    _draw_roof_peaked,
    _draw_smoke_puff,
    _draw_stone_wall,
    _draw_window,
    _draw_wood_wall,
)

# HOUSE (basic cottage)

def generate_house_idle(seed: int = 1000) -> SpriteSheet:
    """Cozy cottage with chimney smoke animation."""
    frames = []
    for f in range(8):
        img = new_sprite()
        # Roof
        _draw_roof_peaked(img, 1, 1, 14, "roof_red")
        # Walls
        _draw_stone_wall(img, 2, 8, 12, 7, seed=seed)
        # Door
        _draw_door(img, 7, 11, 3, 4)
        # Windows
        glow = f % 4 < 2  # flicker
        _draw_window(img, 3, 10, glowing=glow)
        _draw_window(img, 11, 10, glowing=glow)
        # Chimney
        _draw_chimney(img, 12, 3, 5)
        # Smoke animation
        _draw_smoke_puff(img, 12, 2, f)
        frames.append(draw_outline_thick(img))
    return SpriteSheet("house_idle", frames, frame_duration_ms=200, loop=True)


def generate_house_brick(seed: int = 1010) -> StaticSprite:
    """Brick house variant."""
    img = new_sprite()
    _draw_roof_peaked(img, 1, 1, 14, "roof_blue")
    _draw_brick_wall(img, 2, 8, 12, 7)
    _draw_door(img, 7, 11, 3, 4)
    _draw_window(img, 3, 10, glowing=True)
    _draw_window(img, 11, 10, glowing=True)
    _draw_chimney(img, 2, 3, 5)
    return StaticSprite("house_brick", draw_outline_thick(img), category="buildings")


def generate_house_wood(seed: int = 1020) -> StaticSprite:
    """Wooden cabin."""
    img = new_sprite()
    _draw_roof_peaked(img, 1, 1, 14, "roof_thatch")
    _draw_wood_wall(img, 2, 8, 12, 7)
    _draw_door(img, 7, 11, 3, 4)
    _draw_window(img, 4, 10, glowing=False)
    _draw_window(img, 10, 10, glowing=False)
    return StaticSprite("house_wood", draw_outline_thick(img), category="buildings")


# SHOP

def generate_shop_idle(seed: int = 1100) -> SpriteSheet:
    """Shop with animated lantern swing."""
    frames = []
    for f in range(8):
        img = new_sprite()
        # Flat roof
        _draw_roof_flat(img, 1, 2, 14, 3, "roof_slate")
        # Brick walls
        _draw_brick_wall(img, 1, 5, 14, 10)
        # Large display window
        for wy in range(7, 11):
            for wx in range(3, 8):
                put_pixel(img, wx, wy, B.base("window_glass"))
        # Door
        _draw_door(img, 10, 11, 3, 4)
        # Sign hanging
        swing = math.sin(f * math.pi / 4) * 1.5
        sx = 8 + int(swing * 0.3)
        for sy in range(3, 5):
            put_pixel(img, sx, sy, B.base("sign_wood"))
            put_pixel(img, sx + 1, sy, B.highlight("sign_wood"))
        # Lantern glow
        glow_alpha = int(180 + 60 * math.sin(f * math.pi / 3))
        lx, ly = 1, 5
        put_pixel(img, lx, ly, (*B.base("lantern")[:3], min(255, glow_alpha)))
        frames.append(draw_outline_thick(img))
    return SpriteSheet("shop_idle", frames, frame_duration_ms=150, loop=True)


# CASTLE

def generate_castle_idle(seed: int = 1200) -> SpriteSheet:
    """Castle with animated flag."""
    frames = []
    for f in range(8):
        img = new_sprite()
        # Main tower
        _draw_stone_wall(img, 4, 4, 8, 11, seed=seed)
        # Battlements
        for bx in range(4, 13, 2):
            put_pixel(img, bx, 3, B.base("stone_wall"))
            put_pixel(img, bx, 2, B.highlight("stone_wall"))
        # Gate
        for gy in range(11, 15):
            put_pixel(img, 7, gy, B.base("door_dark"))
            put_pixel(img, 8, gy, B.base("door_dark"))
        # Arch
        put_pixel(img, 7, 10, B.shadow("stone_dark"))
        put_pixel(img, 8, 10, B.shadow("stone_dark"))
        # Side turrets
        for tx in [1, 13]:
            draw_rect(img, tx, 5, 3, 10, B.base("stone_wall"), filled=True)
            put_pixel(img, tx, 4, B.highlight("stone_wall"))
            put_pixel(img, tx + 1, 4, B.highlight("stone_wall"))
            put_pixel(img, tx + 2, 4, B.highlight("stone_wall"))
        # Arrow slits
        put_pixel(img, 2, 8, B.base("door_dark"))
        put_pixel(img, 14, 8, B.base("door_dark"))
        # Windows on main
        _draw_window(img, 6, 6, glowing=(f % 3 == 0))
        _draw_window(img, 9, 6, glowing=(f % 3 == 1))
        # Flag animation
        flag_wave = math.sin(f * math.pi / 4)
        fx = 8
        # Pole
        for fy in range(0, 3):
            put_pixel(img, fx, fy, B.base("iron_bar"))
        # Flag cloth
        flag_y = 0
        for fi in range(3):
            flag_px = fx + 1 + fi
            flag_py = flag_y + int(flag_wave * (fi * 0.3))
            if 0 <= flag_px < 16 and 0 <= flag_py < 16:
                put_pixel(img, flag_px, flag_py, B.base("flag"))
                if flag_py + 1 < 16:
                    put_pixel(img, flag_px, flag_py + 1, B.shadow("flag"))
        frames.append(draw_outline_thick(img))
    return SpriteSheet("castle_idle", frames, frame_duration_ms=150, loop=True)


# CHURCH

def generate_church(seed: int = 1300) -> StaticSprite:
    """Church with steeple and cross."""
    img = new_sprite()
    # Steeple
    for ry in range(4):
        cx = 8
        left = cx - ry
        right = cx + ry
        for px in range(left, right + 1):
            put_pixel(img, px, 3 + ry, B.base("roof_slate"))
    # Cross
    put_pixel(img, 8, 0, B.base("gold_trim"))
    put_pixel(img, 8, 1, B.base("gold_trim"))
    put_pixel(img, 8, 2, B.base("gold_trim"))
    put_pixel(img, 7, 1, B.base("gold_trim"))
    put_pixel(img, 9, 1, B.base("gold_trim"))
    # Body
    _draw_stone_wall(img, 3, 7, 10, 8, seed=seed)
    # Rose window
    draw_circle(img, 8, 9, 2, B.base("window_glass"), filled=True)
    put_pixel(img, 8, 9, B.base("window_glow"))
    # Door
    _draw_door(img, 7, 12, 3, 3)
    return StaticSprite("church", draw_outline_thick(img), category="buildings")


# TOWER (wizard tower)

def generate_tower_idle(seed: int = 1400) -> SpriteSheet:
    """Wizard tower with pulsing crystal glow."""
    frames = []
    for f in range(8):
        img = new_sprite()
        # Conical roof
        for ry in range(5):
            cx = 8
            half = ry
            for px in range(cx - half, cx + half + 1):
                put_pixel(img, px, ry, B.base("roof_blue"))
        # Crystal on top
        glow = int(150 + 100 * math.sin(f * math.pi / 4))
        put_pixel(img, 8, 0, (*B.base("crystal_glow")[:3], min(255, glow)))
        # Tower body (narrow and tall)
        _draw_stone_wall(img, 5, 5, 6, 10, seed=seed)
        # Windows spiral
        window_positions = [(6, 7), (9, 9), (6, 11), (9, 13)]
        for i, (wx, wy) in enumerate(window_positions):
            glow_on = (f + i) % 4 < 2
            _draw_window(img, wx, wy, glowing=glow_on, frame=1)
        # Base
        draw_rect(img, 4, 14, 8, 2, B.base("stone_dark"), filled=True)
        frames.append(draw_outline_thick(img))
    return SpriteSheet("tower_idle", frames, frame_duration_ms=180, loop=True)


# INN / TAVERN

def generate_inn_idle(seed: int = 1500) -> SpriteSheet:
    """Tavern with flickering warm window lights."""
    frames = []
    for f in range(8):
        img = new_sprite()
        # Wide roof
        _draw_roof_flat(img, 0, 1, 16, 3, "roof_thatch")
        # Wood walls
        _draw_wood_wall(img, 0, 4, 16, 11)
        # Large windows with warm glow
        flicker = 0.6 + 0.4 * math.sin(f * math.pi / 3)
        for wy in range(6, 10):
            for wx in range(2, 6):
                alpha = int(200 * flicker)
                put_pixel(img, wx, wy, (*B.base("window_glow")[:3], alpha))
            for wx in range(10, 14):
                alpha = int(200 * flicker * 0.8)
                put_pixel(img, wx, wy, (*B.base("window_glow")[:3], alpha))
        # Door (wide double door)
        draw_rect(img, 7, 10, 3, 5, B.base("door_wood"), filled=True)
        put_pixel(img, 7, 12, B.base("gold_trim"))
        put_pixel(img, 9, 12, B.base("gold_trim"))
        # Sign
        draw_rect(img, 6, 4, 4, 2, B.base("sign_wood"), filled=True)
        # Chimney smoke
        _draw_chimney(img, 14, 0, 2)
        _draw_smoke_puff(img, 14, -1, f)
        frames.append(draw_outline_thick(img))
    return SpriteSheet("inn_idle", frames, frame_duration_ms=150, loop=True)


# BLACKSMITH

def generate_blacksmith_idle(seed: int = 1600) -> SpriteSheet:
    """Blacksmith forge with fire glow animation."""
    frames = []
    for f in range(8):
        img = new_sprite()
        # Roof
        _draw_roof_flat(img, 1, 2, 14, 3, "roof_slate")
        # Stone walls
        _draw_stone_wall(img, 1, 5, 14, 10, seed=seed)
        # Open forge area (left side)
        for fy in range(8, 14):
            for fx in range(2, 6):
                put_pixel(img, fx, fy, B.base("dark_stone"))
        # Forge fire animation
        fire_intensity = 0.5 + 0.5 * math.sin(f * math.pi / 3)
        fire_colors = [
            EF.base("fire_hot"),
            EF.base("fire_mid"),
            EF.base("fire_cool"),
        ]
        for fy in range(10, 13):
            for fx in range(3, 5):
                ci = int((fy - 10) * fire_intensity * 2) % 3
                alpha = int(200 + 55 * math.sin(f * math.pi / 2 + fx))
                put_pixel(img, fx, fy, (*fire_colors[ci], min(255, alpha)))
        # Anvil
        put_pixel(img, 7, 13, B.base("iron_bar"))
        put_pixel(img, 8, 13, B.highlight("iron_bar"))
        put_pixel(img, 7, 12, B.base("iron_bar"))
        # Door
        _draw_door(img, 10, 11, 3, 4)
        # Window
        _draw_window(img, 11, 7, glowing=(f % 2 == 0))
        frames.append(draw_outline_thick(img))
    return SpriteSheet("blacksmith_idle", frames, frame_duration_ms=120, loop=True)
