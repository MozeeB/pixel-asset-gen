"""Enchanted and rarity variants of the base weapons."""

from engine.drawing import (
    draw_outline_thick,
    get_pixel,
    new_sprite,
    put_pixel,
)
from engine.palette import WEAPONS
from engine.sprite import SpriteSheet, StaticSprite
from sprites.weapons.common import _add_enchantment_particles, _add_rarity_glow
from sprites.weapons.melee import _draw_axe, _draw_sword

wp = WEAPONS


# ENCHANTED VARIANTS (animated)

def generate_fire_sword() -> SpriteSheet:
    """Fire-enchanted sword with flickering particles."""
    frames = []
    for f in range(8):
        img = new_sprite()
        _draw_sword(img)
        _add_enchantment_particles(img, "fire", f, seed=100)
        img = draw_outline_thick(img)
        frames.append(img)
    return SpriteSheet("weapon_fire_sword", frames, frame_duration_ms=100, loop=True)


def generate_ice_sword() -> SpriteSheet:
    """Ice-enchanted sword with frost crystals."""
    frames = []
    for f in range(8):
        img = new_sprite()
        _draw_sword(img)
        _add_enchantment_particles(img, "ice", f, seed=200)
        # Ice tint on blade
        for y in range(2, 10):
            for x in range(6, 10):
                r, g, b, a = get_pixel(img, x, y)
                if a > 0:
                    # Tint toward blue
                    nr = max(0, r - 40)
                    nb = min(255, b + 40)
                    put_pixel(img, x, y, (nr, g, nb, a))
        img = draw_outline_thick(img)
        frames.append(img)
    return SpriteSheet("weapon_ice_sword", frames, frame_duration_ms=120, loop=True)


def generate_lightning_axe() -> SpriteSheet:
    """Lightning-enchanted axe with sparks."""
    frames = []
    for f in range(8):
        img = new_sprite()
        _draw_axe(img)
        _add_enchantment_particles(img, "lightning", f, seed=300)
        # Flash every 3 frames
        if f % 3 == 0:
            for y in range(2, 7):
                for x in range(9, 12):
                    r, g, b, a = get_pixel(img, x, y)
                    if a > 0:
                        put_pixel(img, x, y, (min(255, r + 60), min(255, g + 60), min(255, b + 30), a))
        img = draw_outline_thick(img)
        frames.append(img)
    return SpriteSheet("weapon_lightning_axe", frames, frame_duration_ms=80, loop=True)


def generate_poison_dagger() -> SpriteSheet:
    """Poison-enchanted dagger with dripping effect."""
    frames = []
    for f in range(8):
        img = new_sprite()
        # Dagger base
        for y in range(10, 14):
            put_pixel(img, 7, y, wp.base("dark_wood"))
        for x in range(6, 10):
            put_pixel(img, x, 9, wp.base("gold_metal"))
        for y in range(4, 9):
            put_pixel(img, 7, y, wp.highlight("steel"))
            put_pixel(img, 8, y, wp.base("steel"))
        put_pixel(img, 7, 4, wp.highlight("steel"))

        # Green tint on blade
        for y in range(4, 9):
            for x in range(6, 10):
                r, g, b, a = get_pixel(img, x, y)
                if a > 0:
                    ng = min(255, g + 30)
                    put_pixel(img, x, y, (r, ng, b, a))

        _add_enchantment_particles(img, "poison", f, seed=400)

        # Drip animation
        drip_y = 9 + (f % 4)
        if drip_y < 16:
            put_pixel(img, 7, drip_y, wp.base("poison") + (180,))

        img = draw_outline_thick(img)
        frames.append(img)
    return SpriteSheet("weapon_poison_dagger", frames, frame_duration_ms=120, loop=True)


# RARITY VARIANTS

def generate_legendary_sword() -> StaticSprite:
    """Legendary tier sword with golden glow."""
    img = new_sprite()
    # Gold blade instead of steel
    for y in range(2, 10):
        put_pixel(img, 7, y, wp.highlight("gold_metal"))
        put_pixel(img, 8, y, wp.base("gold_metal"))
        if y > 5:
            put_pixel(img, 6, y, wp.base("gold_metal"))
            put_pixel(img, 9, y, wp.shadow("gold_metal"))
    put_pixel(img, 7, 1, wp.highlight("gold_metal"))
    # Guard (crystal)
    for x in range(5, 11):
        put_pixel(img, x, 10, wp.base("crystal"))
    # Handle
    for y in range(11, 15):
        put_pixel(img, 7, y, wp.base("leather"))
        put_pixel(img, 8, y, wp.shadow("leather"))
    put_pixel(img, 7, 15, wp.base("crystal"))
    img = draw_outline_thick(img)
    _add_rarity_glow(img, "legendary")
    return StaticSprite("weapon_legendary_sword", img, "weapons")


def generate_epic_staff() -> StaticSprite:
    """Epic tier staff with purple glow."""
    img = new_sprite()
    for y in range(4, 15):
        put_pixel(img, 7, y, wp.base("dark_wood"))
        put_pixel(img, 8, y, wp.shadow("dark_wood"))
    # Purple crystal
    put_pixel(img, 7, 1, wp.highlight("magic_purple"))
    put_pixel(img, 8, 1, wp.base("magic_purple"))
    put_pixel(img, 6, 2, wp.base("magic_purple"))
    put_pixel(img, 7, 2, wp.highlight("magic_purple"))
    put_pixel(img, 8, 2, wp.base("magic_purple"))
    put_pixel(img, 9, 2, wp.shadow("magic_purple"))
    put_pixel(img, 7, 3, wp.base("magic_purple"))
    put_pixel(img, 8, 3, wp.shadow("magic_purple"))
    put_pixel(img, 7, 2, (230, 200, 255))
    img = draw_outline_thick(img)
    _add_rarity_glow(img, "epic")
    return StaticSprite("weapon_epic_staff", img, "weapons")
