"""Spec criteria 13, 15: one registry replaces five parallel tables."""
from sprites.registry import CATEGORIES, Category

EXPECTED = {"player", "enemies", "npcs", "terrain", "items", "ui",
            "effects", "objects", "weapons", "buildings"}


def test_registry_has_all_categories():
    assert set(CATEGORIES) == EXPECTED


def test_each_category_is_complete():
    for key, cat in CATEGORIES.items():
        assert isinstance(cat, Category)
        assert cat.key == key
        assert cat.label and cat.out_dir and cat.sprite_type
        assert callable(cat.generate)


def test_total_asset_count_is_186():
    assert sum(len(c.generate()) for c in CATEGORIES.values()) == 186


def test_terrain_autotiles_go_to_subfolder():
    terrain = CATEGORIES["terrain"]
    assert terrain.subdir_for("terrain_autotile") == "terrain/autotile"
    assert terrain.subdir_for("terrain") == "terrain"


def test_items_use_their_own_subcategory_folder():
    from PIL import Image

    from engine.sprite import StaticSprite
    items = CATEGORIES["items"]
    sprite = StaticSprite("x", Image.new("RGBA", (16, 16)), "potions")
    assert items.subdir_for(sprite.category) == "items/potions"
