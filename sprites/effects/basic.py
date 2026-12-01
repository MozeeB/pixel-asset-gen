"""Basic effects: explosion, sparkle, smoke, fire."""

from engine.drawing import new_sprite, put_pixel
from engine.palette import EFFECTS
from engine.sprite import SpriteSheet


def generate_explosion() -> SpriteSheet:
    ef = EFFECTS
    frames = []
    for f in range(8):
        img = new_sprite()
        # Radius grows then shrinks
        if f < 5:
            radius = f + 1
        else:
            radius = 8 - f

        cx, cy = 7, 7
        colors = [ef.highlight("fire_hot"), ef.base("fire_mid"),
                  ef.base("fire_cool"), ef.base("smoke")]

        for dx in range(-radius - 1, radius + 2):
            for dy in range(-radius - 1, radius + 2):
                dist = abs(dx) + abs(dy)
                if dist <= radius:
                    ci = min(dist * len(colors) // (radius + 1), len(colors) - 1)
                    if f >= 5:
                        ci = min(ci + 1, len(colors) - 1)
                    put_pixel(img, cx + dx, cy + dy, colors[ci])

        # Sparks
        if f < 5:
            spark = ef.highlight("spark")
            for sx, sy in [(-radius, -1), (radius, 1), (0, -radius), (1, radius)]:
                put_pixel(img, cx + sx, cy + sy, spark)
                put_pixel(img, cx + sx + 1, cy + sy, ef.base("fire_hot"))

        frames.append(img)
    return SpriteSheet("explosion", frames, frame_duration_ms=60, loop=False)


def generate_magic_sparkle() -> SpriteSheet:
    ef = EFFECTS
    frames = []
    for f in range(8):
        img = new_sprite()
        cx, cy = 7, 7
        size = 2 + (f % 3)

        # Cross pattern
        for i in range(-size, size + 1):
            intensity = 1.0 - abs(i) / (size + 1)
            if intensity > 0.5:
                put_pixel(img, cx + i, cy, ef.highlight("magic_blue"))
                put_pixel(img, cx, cy + i, ef.highlight("magic_blue"))
            else:
                put_pixel(img, cx + i, cy, ef.base("magic_blue"))
                put_pixel(img, cx, cy + i, ef.base("magic_blue"))

        # X pattern
        for i in range(-size + 1, size):
            put_pixel(img, cx + i, cy + i, ef.base("magic_purple"))
            put_pixel(img, cx + i, cy - i, ef.base("magic_purple"))

        # Center glow
        put_pixel(img, cx, cy, ef.highlight("spark"))
        put_pixel(img, cx - 1, cy, ef.highlight("magic_blue"))
        put_pixel(img, cx + 1, cy, ef.highlight("magic_blue"))

        # Rotating outer sparkles
        angle_idx = f % 4
        offsets = [
            (-size - 1, 0), (size + 1, 0),
            (0, -size - 1), (0, size + 1),
        ]
        for j, (ox, oy) in enumerate(offsets):
            if (j + angle_idx) % 2 == 0:
                put_pixel(img, cx + ox, cy + oy, ef.highlight("spark"))

        frames.append(img)
    return SpriteSheet("magic_sparkle", frames, frame_duration_ms=80)


def generate_smoke_puff() -> SpriteSheet:
    ef = EFFECTS
    frames = []
    for f in range(8):
        img = new_sprite()
        radius = min(f + 2, 6)
        cx, cy = 7, 9 - f  # rises upward
        alpha = max(220 - f * 30, 30)

        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                dist = abs(dx) + abs(dy)
                if dist <= radius:
                    # Fade from center
                    fade = max(alpha - dist * 20, 20)
                    c = ef.base("smoke") if (dx + dy) % 2 == 0 else ef.highlight("smoke")
                    put_pixel(img, cx + dx, cy + dy, (*c, fade))

        frames.append(img)
    return SpriteSheet("smoke_puff", frames, frame_duration_ms=100, loop=False)


def generate_fire() -> SpriteSheet:
    """Flickering fire effect."""
    ef = EFFECTS
    frames = []
    for f in range(8):
        img = new_sprite()
        cx = 7

        # Base (wide, hot)
        for x in range(cx - 3, cx + 4):
            for y in range(11, 14):
                put_pixel(img, x, y, ef.base("fire_cool"))

        # Middle (medium)
        for x in range(cx - 2, cx + 3):
            for y in range(8, 12):
                c = ef.base("fire_mid") if (x + y + f) % 2 == 0 else ef.highlight("fire_hot")
                put_pixel(img, x, y, c)

        # Top (narrow, brightest)
        top_h = 3 + (f % 2)
        for y in range(8 - top_h, 8):
            w = max(1, (8 - y) // 2)
            for x in range(cx - w, cx + w + 1):
                put_pixel(img, x, y, ef.highlight("fire_hot"))

        # Sparks
        spark_y = 8 - top_h - 1
        if f % 3 == 0:
            put_pixel(img, cx - 1, spark_y, ef.highlight("spark"))
        if f % 3 == 1:
            put_pixel(img, cx + 1, spark_y, ef.highlight("spark"))

        frames.append(img)
    return SpriteSheet("fire", frames, frame_duration_ms=100)
