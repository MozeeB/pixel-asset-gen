"""
Visual effects: explosion, magic sparkle, smoke puff, fire,
and advanced effects: dash afterimage, hit sparks, dust puff,
slash arc, heal aura, charge up, shockwave, portal, level up,
screen flash.
"""

from sprites.effects.basic import (
    generate_explosion,
    generate_fire,
    generate_magic_sparkle,
    generate_smoke_puff,
)
from sprites.effects.combat import (
    generate_dash_afterimage,
    generate_dust_puff_landing,
    generate_hit_sparks,
    generate_slash_arc,
)
from sprites.effects.magic import (
    generate_charge_up,
    generate_heal_aura,
    generate_level_up,
    generate_portal,
    generate_shockwave,
)
from sprites.effects.status import (
    generate_combo_counter,
    generate_energy_orb,
    generate_frost_burst,
    generate_lightning_strike,
    generate_poison_cloud,
    generate_screen_flash,
    generate_shield_bash,
)


def generate_all() -> list:
    all_effects = [
        # Original effects
        generate_explosion(),
        generate_magic_sparkle(),
        generate_smoke_puff(),
        generate_fire(),
        # Advanced effects
        generate_dash_afterimage(),
        generate_hit_sparks(),
        generate_dust_puff_landing(),
        generate_slash_arc(),
        generate_heal_aura(),
        generate_charge_up(),
        generate_shockwave(),
        generate_portal(),
        generate_level_up(),
        generate_screen_flash(),
        generate_shield_bash(),
        generate_energy_orb(),
        generate_frost_burst(),
        generate_poison_cloud(),
        generate_lightning_strike(),
    ]
    # Add combo counter sprites (list of SpriteSheets)
    all_effects.extend(generate_combo_counter())
    return all_effects
