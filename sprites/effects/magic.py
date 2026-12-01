"""Magic effects: heal aura, charge up, shockwave, portal, level up."""

import math

from engine.drawing import new_sprite, put_pixel
from engine.palette import EFFECTS
from engine.sprite import SpriteSheet


def generate_heal_aura() -> SpriteSheet:
    """Healing aura ring rising upward, 8 frames, looping."""
    ef = EFFECTS
    frames = []
    for f in range(8):
        img = new_sprite()
        cx, cy = 7, 7

        # Pulsing ring
        ring_r = 4 + (f % 3)
        for angle_step in range(24):
            angle = (angle_step / 24) * 2 * math.pi
            rx = cx + int(math.cos(angle) * ring_r)
            ry = cy + int(math.sin(angle) * ring_r)
            # Alternate colors around ring
            c = ef.highlight("heal_light") if angle_step % 3 == 0 else ef.base("heal_green")
            alpha = 200 + int(30 * math.sin(f * 0.8 + angle_step))
            alpha = max(min(alpha, 255), 100)
            put_pixel(img, rx, ry, (*c, alpha))

        # Rising sparkle particles (+ shaped)
        for p in range(3):
            py = cy + 5 - ((f + p * 3) % 8)
            px = cx + [-3, 0, 3][p]
            if 0 <= py < 16:
                put_pixel(img, px, py, (*ef.highlight("heal_light"), 200))
                put_pixel(img, px, py - 1, (*ef.highlight("spark"), 150))

        # Center glow
        for dx in range(-1, 2):
            for dy in range(-1, 2):
                if abs(dx) + abs(dy) <= 1:
                    glow_alpha = 120 + int(60 * math.sin(f * 0.5))
                    put_pixel(img, cx + dx, cy + dy,
                              (*ef.highlight("heal_light"), glow_alpha))

        frames.append(img)
    return SpriteSheet("heal_aura", frames, frame_duration_ms=100)


def _charge_up_frame(f, ef):
    """Draw one frame of charge_up."""
    img = new_sprite()
    cx, cy = 7, 7

    if f < 6:
        # Converging phase: particles move inward
        num_particles = 8
        max_dist = 7 - f
        for i in range(num_particles):
            angle = (i / num_particles) * 2 * math.pi + f * 0.3
            dist = max_dist
            px = cx + int(math.cos(angle) * dist)
            py = cy + int(math.sin(angle) * dist)
            alpha = 150 + f * 15
            c = ef.highlight("charge_yellow") if i % 2 == 0 else ef.base("charge_orange")
            put_pixel(img, px, py, (*c, min(alpha, 255)))
            # Trail
            if dist > 1:
                tx = cx + int(math.cos(angle) * (dist + 1))
                ty = cy + int(math.sin(angle) * (dist + 1))
                put_pixel(img, tx, ty, (*ef.base("charge_orange"), alpha // 3))

        # Growing center glow
        glow_r = f // 2
        for dx in range(-glow_r, glow_r + 1):
            for dy in range(-glow_r, glow_r + 1):
                if abs(dx) + abs(dy) <= glow_r:
                    put_pixel(img, cx + dx, cy + dy,
                              (*ef.highlight("charge_yellow"), 100 + f * 20))
    else:
        # Burst phase (frames 6-7)
        burst_r = (f - 5) * 4
        for i in range(12):
            angle = (i / 12) * 2 * math.pi
            bx = cx + int(math.cos(angle) * burst_r)
            by = cy + int(math.sin(angle) * burst_r)
            alpha = 255 if f == 6 else 120
            c = ef.highlight("spark") if i % 3 == 0 else ef.highlight("charge_yellow")
            put_pixel(img, bx, by, (*c, alpha))

        # Center flash
        if f == 6:
            for dx in range(-2, 3):
                for dy in range(-2, 3):
                    if abs(dx) + abs(dy) <= 2:
                        put_pixel(img, cx + dx, cy + dy,
                                  (*ef.highlight("spark"), 255))
    return img


def generate_charge_up() -> SpriteSheet:
    """Power charge-up, 8 frames, particles converge to center then burst."""
    ef = EFFECTS
    frames = [_charge_up_frame(f, ef) for f in range(8)]
    return SpriteSheet("charge_up", frames, frame_duration_ms=80, loop=False)


def generate_shockwave() -> SpriteSheet:
    """Ground slam shockwave, 6 frames, expanding ring."""
    ef = EFFECTS
    frames = []
    for f in range(6):
        img = new_sprite()
        cx, cy = 7, 9  # Slightly below center (ground-based)
        ring_r = f * 2 + 2
        alpha = max(255 - f * 45, 30)

        # Expanding ring (elliptical, wider than tall for ground perspective)
        steps = max(ring_r * 4, 12)
        for s in range(steps):
            angle = (s / steps) * 2 * math.pi
            rx = cx + int(math.cos(angle) * ring_r)
            ry = cy + int(math.sin(angle) * (ring_r * 0.5))  # Squashed vertically
            c = ef.highlight("shock_white") if s % 3 == 0 else ef.base("shock_cyan")
            put_pixel(img, rx, ry, (*c, alpha))

        # Inner distortion lines
        if f < 4:
            inner_r = max(ring_r - 2, 1)
            for s in range(0, steps, 3):
                angle = (s / steps) * 2 * math.pi
                ix = cx + int(math.cos(angle) * inner_r)
                iy = cy + int(math.sin(angle) * (inner_r * 0.5))
                put_pixel(img, ix, iy, (*ef.base("shock_cyan"), alpha // 2))

        # Ground debris at base
        if f < 3:
            for gx in range(-ring_r, ring_r + 1, 2):
                if abs(gx) <= ring_r and abs(gx) > ring_r - 3:
                    put_pixel(img, cx + gx, cy + 1, (*ef.base("dust_tan"), alpha))

        frames.append(img)
    return SpriteSheet("shockwave", frames, frame_duration_ms=50, loop=False)


def generate_portal() -> SpriteSheet:
    """Teleport portal swirl, 8 frames, rotating spiral."""
    ef = EFFECTS
    frames = []
    for f in range(8):
        img = new_sprite()
        cx, cy = 7, 7

        # Outer ring
        outer_r = 6
        steps = 24
        for s in range(steps):
            angle = (s / steps) * 2 * math.pi + f * 0.4
            px = cx + int(math.cos(angle) * outer_r)
            py = cy + int(math.sin(angle) * outer_r)
            c = ef.highlight("portal_pink") if s % 4 < 2 else ef.base("portal_purple")
            put_pixel(img, px, py, (*c, 220))

        # Spiral arms (2 arms, rotating)
        for arm in range(2):
            arm_offset = arm * math.pi
            for t in range(8):
                angle = arm_offset + f * 0.5 + t * 0.4
                dist = 1 + t * 0.7
                sx = cx + int(math.cos(angle) * dist)
                sy = cy + int(math.sin(angle) * dist)
                alpha = 255 - t * 25
                c = ef.highlight("portal_pink") if t < 4 else ef.base("portal_purple")
                put_pixel(img, sx, sy, (*c, max(alpha, 80)))

        # Center void (dark)
        for dx in range(-1, 2):
            for dy in range(-1, 2):
                if abs(dx) + abs(dy) <= 1:
                    put_pixel(img, cx + dx, cy + dy, (20, 10, 40, 230))

        # Floating particles
        for p in range(4):
            pa = (p / 4) * 2 * math.pi + f * 0.7
            pr = 4 + int(2 * math.sin(f * 0.3 + p))
            ppx = cx + int(math.cos(pa) * pr)
            ppy = cy + int(math.sin(pa) * pr)
            put_pixel(img, ppx, ppy, (*ef.highlight("spark"), 180))

        frames.append(img)
    return SpriteSheet("portal", frames, frame_duration_ms=90)


def generate_level_up() -> SpriteSheet:
    """Level up celebration burst, 8 frames, rising sparkles + expanding ring."""
    ef = EFFECTS
    frames = []
    for f in range(8):
        img = new_sprite()
        cx, cy = 7, 7

        if f < 3:
            # Build-up: glowing center
            glow_r = f + 1
            for dx in range(-glow_r, glow_r + 1):
                for dy in range(-glow_r, glow_r + 1):
                    if abs(dx) + abs(dy) <= glow_r:
                        alpha = 150 + f * 30
                        put_pixel(img, cx + dx, cy + dy,
                                  (*ef.highlight("levelup_gold"), min(alpha, 255)))
        else:
            # Burst + rising sparkles
            burst_frame = f - 3
            ring_r = burst_frame * 2 + 3
            alpha = max(255 - burst_frame * 40, 40)

            # Expanding star burst
            for i in range(8):
                angle = (i / 8) * 2 * math.pi + burst_frame * 0.2
                for d in range(1, ring_r + 1):
                    bx = cx + int(math.cos(angle) * d)
                    by = cy + int(math.sin(angle) * d)
                    c = ef.highlight("levelup_gold") if d < ring_r // 2 else ef.base("levelup_gold")
                    pa = max(alpha - d * 15, 20)
                    put_pixel(img, bx, by, (*c, pa))

            # Rising sparkle particles
            for p in range(5):
                sp_x = cx + [-4, -2, 0, 2, 4][p]
                sp_y = cy - burst_frame * 2 - p
                if 0 <= sp_y < 16:
                    put_pixel(img, sp_x, sp_y, (*ef.highlight("levelup_white"), alpha))
                    if sp_y + 1 < 16:
                        put_pixel(img, sp_x, sp_y + 1, (*ef.highlight("spark"), alpha // 2))

        frames.append(img)
    return SpriteSheet("level_up", frames, frame_duration_ms=70, loop=False)
