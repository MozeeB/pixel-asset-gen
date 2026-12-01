"""Contact sheet: every asset's first frame with its name, for a quick visual review."""
from PIL import Image, ImageDraw, ImageFont

COLUMNS = 12
CELL_W, CELL_H = 76, 66
IMAGE_BOX = 48
LABEL_CHARS = 12  # fits the cell width with the default bitmap font
BACKGROUND = (92, 84, 74, 255)
LABEL_COLOR = (240, 230, 210, 255)


def _fit(img: Image.Image) -> Image.Image:
    """Fit the image box: whole-number upscale when small, nearest-neighbor shrink when large."""
    if img.width > IMAGE_BOX or img.height > IMAGE_BOX:
        ratio = min(IMAGE_BOX / img.width, IMAGE_BOX / img.height)
        return img.resize((max(1, int(img.width * ratio)), max(1, int(img.height * ratio))),
                          Image.NEAREST)
    factor = max(1, min(IMAGE_BOX // img.width, IMAGE_BOX // img.height))
    if factor == 1:
        return img
    return img.resize((img.width * factor, img.height * factor), Image.NEAREST)


def _label(name: str) -> str:
    """Shorten long names but keep the end, which tells autotile variants apart."""
    if len(name) <= LABEL_CHARS:
        return name
    return name[:LABEL_CHARS - 5] + "~" + name[-4:]


def contact_sheet(sprites: list[tuple[str, Image.Image]]) -> Image.Image:
    """Lay out (name, image) pairs on a grid. An empty list gives a single blank cell."""
    rows = max(1, -(-len(sprites) // COLUMNS))
    sheet = Image.new("RGBA", (COLUMNS * CELL_W, rows * CELL_H), BACKGROUND)
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    for i, (name, img) in enumerate(sprites):
        x, y = (i % COLUMNS) * CELL_W, (i // COLUMNS) * CELL_H
        fitted = _fit(img.convert("RGBA"))
        sheet.alpha_composite(fitted, (x + (CELL_W - fitted.width) // 2,
                                       y + 2 + (IMAGE_BOX - fitted.height) // 2))
        draw.text((x + 3, y + IMAGE_BOX + 6), _label(name), fill=LABEL_COLOR, font=font)
    return sheet
