"""Overlays and status effects: flash, shield bash, combo, orb, frost, poison, lightning."""

import math

from engine.drawing import new_sprite, put_pixel
from engine.palette import EFFECTS
from engine.sprite import SpriteSheet


def generate_screen_flash() -> SpriteSheet:
    """Full-screen white flash overlay, 4 frames, flash then fade."""
    ef = EFFECTS
    frames = []
    alphas = [220, 160, 80, 30]
    for f in range(4):
        img = new_sprite()
        alpha = alphas[f]
        for x in range(16):
            for y in range(16):
                put_pixel(img, x, y, (*ef.highlight("flash_white"), alpha))
        frames.append(img)
    return SpriteSheet("screen_flash", frames, frame_duration_ms=40, loop=False)


def generate_shield_bash() -> SpriteSheet:
    """Shield bash impact, 6 frames, radial burst with shield outline."""
    ef = EFFECTS
    frames = []
    for f in range(6):
        img = new_sprite()
        cx, cy = 7, 7

        if f < 2:
            # Shield shape at center (impact moment)
            # Shield outline
            for dy in range(-3, 4):
                w = 3 - abs(dy) // 2
                for dx in range(-w, w + 1):
                    if abs(dx) == w or abs(dy) == 3:
                        put_pixel(img, cx + dx, cy + dy, ef.base("shield_gold"))
                    else:
                        alpha = 255 if f == 0 else 180
                        put_pixel(img, cx + dx, cy + dy,
                                  (*ef.highlight("shield_white"), alpha))

        # Radial impact lines
        num_lines = 6
        line_len = f * 2 + 1
        alpha = max(255 - f * 45, 30)
        for i in range(num_lines):
            angle = (i / num_lines) * 2 * math.pi + 0.3
            for d in range(2, min(line_len + 2, 8)):
                lx = cx + int(math.cos(angle) * d)
                ly = cy + int(math.sin(angle) * d)
                c = ef.highlight("shield_gold") if d < 4 else ef.base("shield_gold")
                put_pixel(img, lx, ly, (*c, alpha))

        # Spark tips
        if f < 4:
            for i in range(num_lines):
                angle = (i / num_lines) * 2 * math.pi + 0.3
                d = line_len + 2
                sx = cx + int(math.cos(angle) * d)
                sy = cy + int(math.sin(angle) * d)
                put_pixel(img, sx, sy, (*ef.highlight("spark"), alpha))

        frames.append(img)
    return SpriteSheet("shield_bash", frames, frame_duration_ms=45, loop=False)


def generate_combo_counter() -> list[SpriteSheet]:
    """Combo hit counter sprites 1-5, single-frame each, styled numbers."""
    ef = EFFECTS
    results = []
    # Simple 3x5 pixel font for digits 1-5
    digit_maps = {
        1: [
            (1, 0), (0, 1), (1, 1), (1, 2), (1, 3), (1, 4),
            (0, 4), (1, 4), (2, 4),
        ],
        2: [
            (0, 0), (1, 0), (2, 0), (2, 1), (0, 2), (1, 2), (2, 2),
            (0, 3), (0, 4), (1, 4), (2, 4),
        ],
        3: [
            (0, 0), (1, 0), (2, 0), (2, 1), (0, 2), (1, 2), (2, 2),
            (2, 3), (0, 4), (1, 4), (2, 4),
        ],
        4: [
            (0, 0), (2, 0), (0, 1), (2, 1), (0, 2), (1, 2), (2, 2),
            (2, 3), (2, 4),
        ],
        5: [
            (0, 0), (1, 0), (2, 0), (0, 1), (0, 2), (1, 2), (2, 2),
            (2, 3), (0, 4), (1, 4), (2, 4),
        ],
    }
    for num in range(1, 6):
        img = new_sprite()
        ox, oy = 6, 5  # Center the 3x5 digit
        # Glow behind number
        for dx in range(-1, 5):
            for dy in range(-1, 7):
                put_pixel(img, ox + dx, oy + dy, (*ef.shadow("hit_orange"), 60))
        # Number pixels
        for px, py in digit_maps[num]:
            put_pixel(img, ox + px, oy + py, ef.highlight("hit_yellow"))
            # Outline
            for ddx, ddy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                nx, ny = ox + px + ddx, oy + py + ddy
                if (px + ddx, py + ddy) not in digit_maps[num]:
                    put_pixel(img, nx, ny, ef.shadow("hit_orange"))
        results.append(SpriteSheet(f"combo_{num}", [img], frame_duration_ms=200, loop=False))
    return results


def generate_energy_orb() -> SpriteSheet:
    """Floating energy orb, 8 frames, pulsing glow with orbiting particles."""
    ef = EFFECTS
    frames = []
    for f in range(8):
        img = new_sprite()
        cx, cy = 7, 7

        # Core orb (pulsing size)
        core_r = 2 + int(math.sin(f * 0.8) * 0.8)
        for dx in range(-core_r, core_r + 1):
            for dy in range(-core_r, core_r + 1):
                dist = math.sqrt(dx * dx + dy * dy)
                if dist <= core_r:
                    alpha = int(255 - dist * 40)
                    c = ef.highlight("magic_blue") if dist < core_r * 0.5 else ef.base("magic_blue")
                    put_pixel(img, cx + dx, cy + dy, (*c, max(alpha, 100)))

        # Orbiting particles
        for p in range(3):
            pa = (p / 3) * 2 * math.pi + f * 0.5
            orbit_r = 4
            ox = cx + int(math.cos(pa) * orbit_r)
            oy = cy + int(math.sin(pa) * orbit_r)
            put_pixel(img, ox, oy, (*ef.highlight("spark"), 220))

        # Outer glow halo
        halo_r = 5
        for s in range(16):
            angle = (s / 16) * 2 * math.pi
            hx = cx + int(math.cos(angle) * halo_r)
            hy = cy + int(math.sin(angle) * halo_r)
            glow_alpha = 60 + int(40 * math.sin(f * 0.6 + s * 0.5))
            put_pixel(img, hx, hy, (*ef.base("magic_purple"), max(glow_alpha, 30)))

        frames.append(img)
    return SpriteSheet("energy_orb", frames, frame_duration_ms=100)


def generate_frost_burst() -> SpriteSheet:
    """Ice/frost burst effect, 6 frames, crystalline expansion."""
    frames = []
    ice_core = (180, 220, 255)
    ice_edge = (100, 180, 240)
    ice_shard = (220, 240, 255)
    for f in range(6):
        img = new_sprite()
        cx, cy = 7, 7

        # Expanding ice crystal pattern (6-fold symmetry)
        for arm in range(6):
            angle = (arm / 6) * 2 * math.pi
            arm_len = f + 2
            for d in range(arm_len):
                ix = cx + int(math.cos(angle) * d)
                iy = cy + int(math.sin(angle) * d)
                alpha = max(255 - f * 30, 60)
                c = ice_core if d < arm_len // 2 else ice_edge
                put_pixel(img, ix, iy, (*c, alpha))

                # Branch crystals
                if d > 1 and d % 2 == 0:
                    branch_angle = angle + math.pi / 3
                    bx = ix + int(math.cos(branch_angle) * 1)
                    by = iy + int(math.sin(branch_angle) * 1)
                    put_pixel(img, bx, by, (*ice_shard, alpha // 2))
                    branch_angle2 = angle - math.pi / 3
                    bx2 = ix + int(math.cos(branch_angle2) * 1)
                    by2 = iy + int(math.sin(branch_angle2) * 1)
                    put_pixel(img, bx2, by2, (*ice_shard, alpha // 2))

        # Center flash
        if f < 2:
            for dx in range(-1, 2):
                for dy in range(-1, 2):
                    put_pixel(img, cx + dx, cy + dy, (*ice_shard, 255))

        frames.append(img)
    return SpriteSheet("frost_burst", frames, frame_duration_ms=55, loop=False)


def generate_poison_cloud() -> SpriteSheet:
    """Poison cloud, 8 frames, billowing toxic gas."""
    frames = []
    poison_dark = (60, 120, 30)
    poison_mid = (80, 180, 50)
    poison_light = (120, 220, 80)
    for f in range(8):
        img = new_sprite()
        cx, cy = 7, 8

        # Multiple overlapping circles that shift
        blobs = [
            (cx - 2 + (f % 3), cy - 1, 3),
            (cx + 1 - (f % 2), cy, 3),
            (cx + (f % 2), cy - 2, 2),
        ]
        for bx, by, br in blobs:
            for dx in range(-br, br + 1):
                for dy in range(-br, br + 1):
                    dist = abs(dx) + abs(dy)
                    if dist <= br:
                        alpha = max(160 - dist * 30 - f * 5, 30)
                        if dist == 0:
                            c = poison_light
                        elif dist < br:
                            c = poison_mid
                        else:
                            c = poison_dark
                        # Don't overwrite with lower alpha
                        existing = img.getpixel((bx + dx, by + dy)) if 0 <= bx + dx < 16 and 0 <= by + dy < 16 else (0, 0, 0, 0)
                        if existing[3] < alpha:
                            put_pixel(img, bx + dx, by + dy, (*c, alpha))

        # Bubbles rising
        for b in range(2):
            bubble_x = cx + [-2, 2][b] + (f % 2)
            bubble_y = cy - 3 - (f + b * 2) % 4
            if 0 <= bubble_y < 16:
                put_pixel(img, bubble_x, bubble_y, (*poison_light, 140))

        frames.append(img)
    return SpriteSheet("poison_cloud", frames, frame_duration_ms=110)


def _lightning_strike_frame(f, bolt_color, flash_color, glow_color):
    """Draw one frame of lightning_strike."""
    img = new_sprite()
    cx = 7

    if f == 0:
        # Full screen flash
        for x in range(16):
            for y in range(16):
                put_pixel(img, x, y, (*flash_color, 180))
    elif f < 4:
        # Jagged bolt from top to bottom
        alpha = max(255 - (f - 1) * 60, 80)
        x = cx
        segments = [(x, 0)]
        for y in range(1, 15):
            # Zigzag
            if y % 3 == 0:
                x += [-2, -1, 1, 2][(y + f) % 4]
                x = max(2, min(13, x))
            segments.append((x, y))

        for i in range(len(segments) - 1):
            x0, y0 = segments[i]
            x1, y1 = segments[i + 1]
            # Core
            put_pixel(img, x0, y0, (*bolt_color, alpha))
            # Glow around bolt
            for gx in [-1, 1]:
                put_pixel(img, x0 + gx, y0, (*glow_color, alpha // 3))

        # Impact point glow at bottom
        impact_x = segments[-1][0]
        for dx in range(-2, 3):
            for dy in range(-1, 2):
                dist = abs(dx) + abs(dy)
                if dist <= 2:
                    put_pixel(img, impact_x + dx, 14 + dy,
                              (*flash_color, max(alpha - dist * 40, 30)))
    else:
        # Afterglow
        alpha = 40 if f == 4 else 15
        for x in range(16):
            for y in range(16):
                put_pixel(img, x, y, (*glow_color, alpha))
    return img


def generate_lightning_strike() -> SpriteSheet:
    """Lightning bolt strike, 6 frames, flash then jagged bolt."""
    bolt_color = (200, 220, 255)
    glow_color = (150, 180, 255)
    flash_color = (240, 245, 255)
    frames = [_lightning_strike_frame(f, bolt_color, flash_color, glow_color) for f in range(6)]
    return SpriteSheet("lightning_strike", frames, frame_duration_ms=45, loop=False)
