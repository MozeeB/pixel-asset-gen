"""Movement and combat effects: dash, hit sparks, dust, slash arc."""

import math

from engine.drawing import new_sprite, put_pixel
from engine.palette import EFFECTS
from engine.sprite import SpriteSheet

# ADVANCED EFFECTS


def generate_dash_afterimage() -> SpriteSheet:
    """Dash afterimage / ghost trail, 6 frames fading out with motion blur."""
    ef = EFFECTS
    frames = []
    for f in range(6):
        img = new_sprite()
        cx, cy = 7, 7
        alpha = max(200 - f * 40, 20)
        # Silhouette shrinks and fades as it trails behind
        body_h = max(8 - f, 3)
        body_w = max(5 - f // 2, 2)
        # Head
        head_r = max(3 - f // 2, 1)
        head_y = cy - body_h // 2
        for dx in range(-head_r, head_r + 1):
            for dy in range(-head_r, head_r + 1):
                if abs(dx) + abs(dy) <= head_r:
                    c = ef.highlight("ghost_cyan") if f < 2 else ef.base("ghost_blue")
                    put_pixel(img, cx + dx + f, head_y + dy, (*c, alpha))
        # Body
        for dy in range(0, body_h):
            for dx in range(-body_w // 2, body_w // 2 + 1):
                c = ef.base("ghost_blue") if dy < body_h // 2 else ef.shadow("ghost_blue")
                put_pixel(img, cx + dx + f, cy - body_h // 4 + dy, (*c, alpha))
        # Motion streak lines
        streak_alpha = max(alpha - 60, 10)
        for sy in range(cy - 2, cy + 3):
            for sx in range(0, max(3 - f, 0)):
                put_pixel(img, sx, sy, (*ef.highlight("ghost_cyan"), streak_alpha))
        frames.append(img)
    return SpriteSheet("dash_afterimage", frames, frame_duration_ms=50, loop=False)


def generate_hit_sparks() -> SpriteSheet:
    """Impact sparks radiating outward, 6 frames."""
    ef = EFFECTS
    frames = []
    for f in range(6):
        img = new_sprite()
        cx, cy = 7, 7
        num_sparks = 8
        spark_dist = f * 2 + 1
        alpha = max(255 - f * 45, 30)

        # Central flash on first 2 frames
        if f < 2:
            flash_r = 3 - f
            for dx in range(-flash_r, flash_r + 1):
                for dy in range(-flash_r, flash_r + 1):
                    if abs(dx) + abs(dy) <= flash_r:
                        put_pixel(img, cx + dx, cy + dy,
                                  (*ef.highlight("flash_white"), 255))

        # Radiating sparks
        for i in range(num_sparks):
            angle = (i / num_sparks) * 2 * math.pi
            sx = cx + int(math.cos(angle) * spark_dist)
            sy = cy + int(math.sin(angle) * spark_dist)
            c = ef.highlight("hit_yellow") if i % 2 == 0 else ef.base("hit_orange")
            put_pixel(img, sx, sy, (*c, alpha))
            # Trail pixel behind spark
            if f > 0:
                tx = cx + int(math.cos(angle) * (spark_dist - 1))
                ty = cy + int(math.sin(angle) * (spark_dist - 1))
                put_pixel(img, tx, ty, (*ef.base("hit_orange"), alpha // 2))

        frames.append(img)
    return SpriteSheet("hit_sparks", frames, frame_duration_ms=40, loop=False)


def generate_dust_puff_landing() -> SpriteSheet:
    """Ground dust puff for landing/running, 6 frames, spreads laterally."""
    ef = EFFECTS
    frames = []
    for f in range(6):
        img = new_sprite()
        cx, cy = 7, 12  # Near ground level
        spread = f * 2 + 2
        height = max(3 - f // 2, 1)
        alpha = max(180 - f * 35, 20)

        # Dust cloud expands horizontally, shrinks vertically
        for dx in range(-spread, spread + 1):
            for dy in range(-height, 1):
                dist = abs(dx) + abs(dy)
                if dist <= spread:
                    fade = max(alpha - dist * 10, 10)
                    c = ef.base("dust_tan") if (dx + dy + f) % 2 == 0 else ef.highlight("dust_light")
                    put_pixel(img, cx + dx, cy + dy, (*c, fade))

        # Individual dust particles floating up
        if f > 1:
            for px_off in [-spread + 1, 0, spread - 1]:
                py_off = -(f - 1) * 2
                put_pixel(img, cx + px_off, cy + py_off,
                          (*ef.highlight("dust_light"), alpha // 2))

        frames.append(img)
    return SpriteSheet("dust_puff_landing", frames, frame_duration_ms=60, loop=False)


def generate_slash_arc() -> SpriteSheet:
    """Sword slash arc VFX, 5 frames, sweeping crescent."""
    ef = EFFECTS
    frames = []
    for f in range(5):
        img = new_sprite()
        cx, cy = 7, 7
        # Arc sweeps from top-right to bottom-left
        start_angle = -0.3 + f * 0.5
        arc_length = 1.2 + f * 0.3
        radius = 5 + f
        alpha = max(255 - f * 50, 40)

        steps = 20
        for s in range(steps):
            t = s / steps
            angle = start_angle + t * arc_length
            ax = cx + int(math.cos(angle) * radius)
            ay = cy + int(math.sin(angle) * radius)
            # Main arc pixel
            c = ef.highlight("slash_white") if t > 0.3 and t < 0.7 else ef.base("slash_light")
            put_pixel(img, ax, ay, (*c, alpha))
            # Inner edge (thicken the arc)
            ix = cx + int(math.cos(angle) * (radius - 1))
            iy = cy + int(math.sin(angle) * (radius - 1))
            put_pixel(img, ix, iy, (*ef.base("slash_light"), alpha // 2))

        # Leading edge sparkle
        tip_angle = start_angle + arc_length
        tx = cx + int(math.cos(tip_angle) * radius)
        ty = cy + int(math.sin(tip_angle) * radius)
        if f < 4:
            put_pixel(img, tx, ty, (*ef.highlight("spark"), 255))
            put_pixel(img, tx + 1, ty, (*ef.highlight("spark"), 180))

        frames.append(img)
    return SpriteSheet("slash_arc", frames, frame_duration_ms=35, loop=False)
