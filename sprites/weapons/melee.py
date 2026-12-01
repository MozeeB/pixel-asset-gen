"""Melee weapons: sword, axe, mace, spear, dagger, hammer, scythe."""

from engine.drawing import (
    draw_circle,
    draw_outline_thick,
    draw_rect,
    new_sprite,
    put_pixel,
)
from engine.palette import WEAPONS
from engine.sprite import SpriteSheet, StaticSprite
from sprites.weapons.common import _draw_rotated_pixels, _rotate_point, _smoothstep

wp = WEAPONS


# SWORD (static + slash animation)

def _draw_sword(img, ox: int = 0, oy: int = 0):
    """Draw a 16x16 sword at offset."""
    # Handle (bottom)
    for y in range(11, 15):
        put_pixel(img, 7 + ox, y + oy, wp.base("wood"))
        put_pixel(img, 8 + ox, y + oy, wp.shadow("wood"))
    # Grip wrap
    put_pixel(img, 7 + ox, 12 + oy, wp.base("leather"))
    put_pixel(img, 8 + ox, 13 + oy, wp.base("leather"))
    # Pommel
    put_pixel(img, 7 + ox, 15 + oy, wp.base("gold_metal"))
    put_pixel(img, 8 + ox, 15 + oy, wp.shadow("gold_metal"))
    # Crossguard
    for x in range(5, 11):
        put_pixel(img, x + ox, 10 + oy, wp.base("gold_metal"))
    put_pixel(img, 5 + ox, 10 + oy, wp.highlight("gold_metal"))
    put_pixel(img, 10 + ox, 10 + oy, wp.shadow("gold_metal"))
    # Blade
    for y in range(2, 10):
        put_pixel(img, 7 + ox, y + oy, wp.highlight("steel"))
        put_pixel(img, 8 + ox, y + oy, wp.base("steel"))
        # Blade widens slightly at base
        if y > 5:
            put_pixel(img, 6 + ox, y + oy, wp.base("steel"))
            put_pixel(img, 9 + ox, y + oy, wp.shadow("steel"))
    # Tip
    put_pixel(img, 7 + ox, 1 + oy, wp.highlight("steel"))
    put_pixel(img, 8 + ox, 2 + oy, wp.highlight("steel"))
    # Fuller (center line detail)
    for y in range(4, 9):
        put_pixel(img, 7 + ox, y + oy, wp.shadow("steel"))


def generate_sword() -> StaticSprite:
    """Static sword sprite."""
    img = new_sprite()
    _draw_sword(img)
    img = draw_outline_thick(img)
    return StaticSprite("weapon_sword", img, "weapons")


def generate_sword_slash() -> SpriteSheet:
    """Sword slash animation: 6 frames with swing arc + trail."""
    frames = []
    # Sword pixels (relative to pivot at 7,10)
    blade_pixels = []
    for y in range(1, 10):
        blade_pixels.append((7, y, wp.highlight("steel")))
        blade_pixels.append((8, y, wp.base("steel")))
        if y > 5:
            blade_pixels.append((6, y, wp.base("steel")))
            blade_pixels.append((9, y, wp.shadow("steel")))
    blade_pixels.append((7, 1, wp.highlight("steel")))
    # Guard
    for x in range(5, 11):
        blade_pixels.append((x, 10, wp.base("gold_metal")))

    pivot_x, pivot_y = 7.5, 12.0
    # Swing angles: anticipation -> swing -> follow-through
    angles = [-0.4, -0.2, 0.6, 1.4, 1.8, 1.6]  # radians

    for f, angle in enumerate(angles):
        img = new_sprite()
        t = f / 5.0
        _smoothstep(t)

        _draw_rotated_pixels(img, blade_pixels, pivot_x, pivot_y, angle)

        # Trail effect on fast frames (2-4)
        if 2 <= f <= 4:
            prev_angle = angles[f - 1]
            mid_angle = (prev_angle + angle) / 2
            trail_color = wp.highlight("steel") + (80,)
            for ty in range(3, 9):
                tx, tty = _rotate_point(7, ty, pivot_x, pivot_y, mid_angle)
                if 0 <= tx < 16 and 0 <= tty < 16:
                    put_pixel(img, tx, tty, trail_color)

        img = draw_outline_thick(img)
        frames.append(img)

    return SpriteSheet("weapon_sword_slash", frames,
                       frame_durations_ms=[100, 60, 40, 50, 80, 100], loop=False)


# AXE

def _draw_axe(img, ox: int = 0, oy: int = 0):
    """Draw a battle axe."""
    # Handle
    for y in range(6, 15):
        put_pixel(img, 7 + ox, y + oy, wp.base("wood"))
        put_pixel(img, 8 + ox, y + oy, wp.shadow("dark_wood"))
    # Grip
    put_pixel(img, 7 + ox, 13 + oy, wp.base("leather"))
    put_pixel(img, 8 + ox, 12 + oy, wp.base("leather"))
    # Axe head (right side blade)
    for y in range(2, 7):
        width = 3 if y in (3, 4, 5) else 2
        for dx in range(width):
            x = 9 + dx + ox
            color = wp.highlight("iron") if dx == 0 else wp.base("iron")
            if dx == width - 1:
                color = wp.shadow("iron")
            put_pixel(img, x, y + oy, color)
    # Blade edge (bright)
    for y in range(3, 6):
        put_pixel(img, 11 + ox, y + oy, wp.highlight("steel"))
    # Top spike
    put_pixel(img, 8 + ox, 1 + oy, wp.base("iron"))
    put_pixel(img, 7 + ox, 2 + oy, wp.base("iron"))


def generate_axe() -> StaticSprite:
    img = new_sprite()
    _draw_axe(img)
    img = draw_outline_thick(img)
    return StaticSprite("weapon_axe", img, "weapons")


def generate_axe_chop() -> SpriteSheet:
    """Axe overhead chop animation."""
    frames = []
    axe_pixels = []
    # Head
    for y in range(2, 7):
        w = 3 if y in (3, 4, 5) else 2
        for dx in range(w):
            c = wp.highlight("iron") if dx == 0 else wp.base("iron")
            axe_pixels.append((9 + dx, y, c))
    # Handle
    for y in range(6, 14):
        axe_pixels.append((7, y, wp.base("wood")))
        axe_pixels.append((8, y, wp.shadow("wood")))

    pivot_x, pivot_y = 7.5, 14.0
    angles = [-1.2, -0.8, -0.2, 0.5, 0.8, 0.6]

    for f, angle in enumerate(angles):
        img = new_sprite()
        _draw_rotated_pixels(img, axe_pixels, pivot_x, pivot_y, angle)
        img = draw_outline_thick(img)
        frames.append(img)

    return SpriteSheet("weapon_axe_chop", frames,
                       frame_durations_ms=[100, 80, 40, 50, 80, 100], loop=False)


# MACE

def generate_mace() -> StaticSprite:
    img = new_sprite()
    # Handle
    for y in range(7, 15):
        put_pixel(img, 7, y, wp.base("wood"))
        put_pixel(img, 8, y, wp.shadow("dark_wood"))
    put_pixel(img, 7, 14, wp.base("leather"))
    # Head (circle)
    draw_circle(img, 7, 4, 3, wp.base("iron"), filled=True)
    # Highlight
    put_pixel(img, 6, 3, wp.highlight("steel"))
    put_pixel(img, 7, 3, wp.highlight("steel"))
    # Flanges (spikes)
    for dx, dy in [(-1, -3), (1, -3), (-3, -1), (3, -1), (-3, 1), (3, 1)]:
        px, py = 7 + dx, 4 + dy
        if 0 <= px < 16 and 0 <= py < 16:
            put_pixel(img, px, py, wp.base("iron"))
    img = draw_outline_thick(img)
    return StaticSprite("weapon_mace", img, "weapons")


def generate_mace_swing() -> SpriteSheet:
    """Mace wide swing animation."""
    frames = []
    angles = [-1.0, -0.5, 0.3, 1.0, 1.5, 1.2]
    for f, angle in enumerate(angles):
        img = new_sprite()
        pivot_x, pivot_y = 7.5, 14.0
        # Handle
        handle = [(7, y, wp.base("wood")) for y in range(7, 14)]
        handle += [(8, y, wp.shadow("wood")) for y in range(7, 14)]
        _draw_rotated_pixels(img, handle, pivot_x, pivot_y, angle)
        # Head
        head = []
        for dy in range(-3, 4):
            for dx in range(-3, 4):
                if dx * dx + dy * dy <= 9:
                    c = wp.highlight("steel") if dx + dy < -1 else wp.base("iron")
                    head.append((7 + dx, 4 + dy, c))
        _draw_rotated_pixels(img, head, pivot_x, pivot_y, angle)
        img = draw_outline_thick(img)
        frames.append(img)
    return SpriteSheet("weapon_mace_swing", frames,
                       frame_durations_ms=[100, 80, 40, 50, 80, 100], loop=False)


# SPEAR

def generate_spear() -> StaticSprite:
    img = new_sprite()
    # Shaft (full height)
    for y in range(3, 15):
        put_pixel(img, 7, y, wp.base("wood"))
        put_pixel(img, 8, y, wp.shadow("dark_wood"))
    # Spearhead (triangle)
    put_pixel(img, 7, 0, wp.highlight("steel"))
    put_pixel(img, 7, 1, wp.highlight("steel"))
    put_pixel(img, 8, 1, wp.base("steel"))
    put_pixel(img, 6, 2, wp.base("iron"))
    put_pixel(img, 7, 2, wp.highlight("steel"))
    put_pixel(img, 8, 2, wp.base("steel"))
    put_pixel(img, 9, 2, wp.shadow("iron"))
    # Binding
    put_pixel(img, 7, 3, wp.base("leather"))
    put_pixel(img, 8, 3, wp.base("leather"))
    img = draw_outline_thick(img)
    return StaticSprite("weapon_spear", img, "weapons")


def generate_spear_thrust() -> SpriteSheet:
    """Spear thrust animation: translate forward and back."""
    frames = []
    offsets_y = [0, -1, -3, -5, -3, 0]
    for f, y_off in enumerate(offsets_y):
        img = new_sprite()
        # Shaft
        for y in range(3, 15):
            py = y + y_off
            if 0 <= py < 16:
                put_pixel(img, 7, py, wp.base("wood"))
                put_pixel(img, 8, py, wp.shadow("dark_wood"))
        # Head
        for dy, pixels in enumerate([(7,), (7, 8), (6, 7, 8, 9)]):
            py = dy + y_off
            if 0 <= py < 16:
                for px in pixels:
                    c = wp.highlight("steel") if px == 7 else wp.base("steel")
                    put_pixel(img, px, py, c)
        # Thrust blur on fast frames
        if f in (2, 3):
            for y in range(0, 4):
                py = y + y_off + 4
                if 0 <= py < 16:
                    put_pixel(img, 7, py, wp.highlight("steel") + (60,))
        img = draw_outline_thick(img)
        frames.append(img)
    return SpriteSheet("weapon_spear_thrust", frames,
                       frame_durations_ms=[80, 60, 40, 50, 80, 100], loop=False)


# DAGGER

def generate_dagger() -> StaticSprite:
    img = new_sprite()
    # Handle
    for y in range(10, 14):
        put_pixel(img, 7, y, wp.base("dark_wood"))
        put_pixel(img, 8, y, wp.shadow("dark_wood"))
    put_pixel(img, 7, 14, wp.base("gold_metal"))  # pommel
    # Guard
    for x in range(6, 10):
        put_pixel(img, x, 9, wp.base("gold_metal"))
    # Blade (short, wide)
    for y in range(5, 9):
        put_pixel(img, 7, y, wp.highlight("steel"))
        put_pixel(img, 8, y, wp.base("steel"))
        if y >= 6:
            put_pixel(img, 6, y, wp.base("steel"))
            put_pixel(img, 9, y, wp.shadow("steel"))
    # Tip
    put_pixel(img, 7, 4, wp.highlight("steel"))
    img = draw_outline_thick(img)
    return StaticSprite("weapon_dagger", img, "weapons")


def generate_dagger_stab() -> SpriteSheet:
    """Quick dagger stab animation."""
    frames = []
    offsets_y = [0, -1, -4, -6, -3, 0]
    for f, y_off in enumerate(offsets_y):
        img = new_sprite()
        # Blade
        for y in range(4, 9):
            py = y + y_off
            if 0 <= py < 16:
                put_pixel(img, 7, py, wp.highlight("steel"))
                put_pixel(img, 8, py, wp.base("steel"))
        # Tip
        ty = 4 + y_off
        if 0 <= ty < 16:
            put_pixel(img, 7, ty, wp.highlight("steel"))
        # Guard
        gy = 9 + y_off
        if 0 <= gy < 16:
            for x in range(6, 10):
                put_pixel(img, x, gy, wp.base("gold_metal"))
        # Handle
        for y in range(10, 14):
            py = y + y_off
            if 0 <= py < 16:
                put_pixel(img, 7, py, wp.base("dark_wood"))
        img = draw_outline_thick(img)
        frames.append(img)
    return SpriteSheet("weapon_dagger_stab", frames,
                       frame_durations_ms=[60, 40, 30, 40, 60, 80], loop=False)


# HAMMER

def generate_hammer() -> StaticSprite:
    img = new_sprite()
    # Handle
    for y in range(7, 15):
        put_pixel(img, 7, y, wp.base("wood"))
        put_pixel(img, 8, y, wp.shadow("dark_wood"))
    put_pixel(img, 7, 14, wp.base("leather"))
    # Head (wide rectangle)
    draw_rect(img, 4, 3, 8, 4, wp.base("iron"), filled=True)
    # Shading
    for x in range(4, 12):
        put_pixel(img, x, 3, wp.highlight("steel"))
    for x in range(4, 12):
        put_pixel(img, x, 6, wp.shadow("iron"))
    # Center detail
    put_pixel(img, 7, 4, wp.shadow("iron"))
    put_pixel(img, 8, 4, wp.shadow("iron"))
    img = draw_outline_thick(img)
    return StaticSprite("weapon_hammer", img, "weapons")


# SCYTHE

def generate_scythe() -> StaticSprite:
    img = new_sprite()
    # Long handle (diagonal)
    for i in range(12):
        x = 4 + i // 2
        y = 15 - i
        if 0 <= x < 16 and 0 <= y < 16:
            put_pixel(img, x, y, wp.base("dark_wood"))
            if x + 1 < 16:
                put_pixel(img, x + 1, y, wp.shadow("dark_wood"))
    # Curved blade (arc from handle top)
    blade_points = [
        (10, 3), (11, 2), (12, 2), (13, 3), (13, 4),
        (12, 5), (11, 5), (10, 4),
    ]
    for bx, by in blade_points:
        put_pixel(img, bx, by, wp.base("steel"))
    # Edge highlight
    for bx, by in [(11, 2), (12, 2), (13, 3)]:
        put_pixel(img, bx, by, wp.highlight("steel"))
    # Inner shadow
    put_pixel(img, 11, 4, wp.shadow("iron"))
    put_pixel(img, 12, 4, wp.shadow("iron"))
    img = draw_outline_thick(img)
    return StaticSprite("weapon_scythe", img, "weapons")
