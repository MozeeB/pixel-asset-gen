"""Spec criterion 9: contact sheet."""
from PIL import Image

from pipeline.preview import contact_sheet


def sprites(n):
    return [(f"asset_{i}", Image.new("RGBA", (16, 16), (200, 80, 80, 255))) for i in range(n)]


def test_contact_sheet_is_nonempty_rgba():
    img = contact_sheet(sprites(5))
    assert img.mode == "RGBA" and img.width > 0 and img.height > 0


def test_contact_sheet_grows_with_asset_count():
    assert contact_sheet(sprites(40)).height > contact_sheet(sprites(4)).height


def test_contact_sheet_of_nothing_is_a_valid_image():
    assert contact_sheet([]).size[0] > 0
