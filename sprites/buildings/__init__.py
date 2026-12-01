"""
Building asset generators: houses, shops, castle, church, tower, inn, blacksmith,
windmill, barn, well, fountain, bridge, ruins, dungeon entrance, lighthouse, tent.

Each building is 16x16 with optional animations (chimney smoke, window glow,
flag wave, windmill spin, fountain splash, torch flicker, lantern sway).
"""

from sprites.buildings.countryside import (
    generate_barn,
    generate_bridge,
    generate_fountain_splash,
    generate_ruins,
    generate_well_idle,
    generate_windmill_spin,
)
from sprites.buildings.outposts import (
    generate_crystal_cave_idle,
    generate_dungeon_entrance_idle,
    generate_lighthouse_idle,
    generate_market_stall,
    generate_tent,
    generate_watchtower_idle,
)
from sprites.buildings.town import (
    generate_blacksmith_idle,
    generate_castle_idle,
    generate_church,
    generate_house_brick,
    generate_house_idle,
    generate_house_wood,
    generate_inn_idle,
    generate_shop_idle,
    generate_tower_idle,
)

# GENERATE ALL

def generate_all() -> list:
    """Generate all building assets. Returns list of SpriteSheet and StaticSprite."""
    return [
        # Animated buildings
        generate_house_idle(seed=1000),
        generate_shop_idle(seed=1100),
        generate_castle_idle(seed=1200),
        generate_tower_idle(seed=1400),
        generate_inn_idle(seed=1500),
        generate_blacksmith_idle(seed=1600),
        generate_windmill_spin(seed=1700),
        generate_well_idle(seed=1900),
        generate_fountain_splash(seed=2000),
        generate_dungeon_entrance_idle(seed=2300),
        generate_lighthouse_idle(seed=2400),
        generate_watchtower_idle(seed=2600),
        generate_crystal_cave_idle(seed=2700),
        # Static buildings
        generate_house_brick(seed=1010),
        generate_house_wood(seed=1020),
        generate_church(seed=1300),
        generate_barn(seed=1800),
        generate_bridge(seed=2100),
        generate_ruins(seed=2200),
        generate_tent(seed=2500),
        generate_market_stall(seed=2800),
    ]
