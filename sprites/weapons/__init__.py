"""
Advanced weapon sprite and animation generator.

Melee: sword slash, axe chop, mace swing, spear thrust, dagger stab, hammer smash, scythe sweep
Ranged: bow draw/release, crossbow fire, shuriken spin, throwing knife
Magic: staff charge, wand cast, orb pulse, tome open
Shields: round shield, kite shield, tower shield
Enchantments: fire, ice, lightning, poison, shadow overlays
Rarity: common, uncommon, rare, epic, legendary glow tiers
"""

from sprites.weapons.magic import (
    generate_orb_pulse,
    generate_staff,
    generate_staff_charge,
    generate_wand,
)
from sprites.weapons.melee import (
    generate_axe,
    generate_axe_chop,
    generate_dagger,
    generate_dagger_stab,
    generate_hammer,
    generate_mace,
    generate_mace_swing,
    generate_scythe,
    generate_spear,
    generate_spear_thrust,
    generate_sword,
    generate_sword_slash,
)
from sprites.weapons.ranged import (
    generate_bow,
    generate_bow_shoot,
    generate_crossbow,
    generate_shuriken_spin,
)
from sprites.weapons.shields import (
    generate_kite_shield,
    generate_round_shield,
    generate_tower_shield,
)
from sprites.weapons.variants import (
    generate_epic_staff,
    generate_fire_sword,
    generate_ice_sword,
    generate_legendary_sword,
    generate_lightning_axe,
    generate_poison_dagger,
)

# GENERATE ALL

def generate_all() -> list:
    """Generate all weapon sprites and animations."""
    return [
        # --- Static Weapons ---
        generate_sword(),
        generate_axe(),
        generate_mace(),
        generate_spear(),
        generate_dagger(),
        generate_hammer(),
        generate_scythe(),
        generate_bow(),
        generate_crossbow(),
        generate_wand(),
        generate_staff(),
        # --- Shields ---
        generate_round_shield(),
        generate_kite_shield(),
        generate_tower_shield(),
        # --- Attack Animations ---
        generate_sword_slash(),
        generate_axe_chop(),
        generate_mace_swing(),
        generate_spear_thrust(),
        generate_dagger_stab(),
        generate_bow_shoot(),
        generate_shuriken_spin(),
        generate_staff_charge(),
        generate_orb_pulse(),
        # --- Enchanted Variants ---
        generate_fire_sword(),
        generate_ice_sword(),
        generate_lightning_axe(),
        generate_poison_dagger(),
        # --- Rarity Variants ---
        generate_legendary_sword(),
        generate_epic_staff(),
    ]
