"""The single list of asset categories. Add a category here and in its own module."""
from dataclasses import dataclass
from typing import Callable

from sprites import (
    buildings,
    effects,
    enemies,
    items,
    npcs,
    objects,
    player,
    terrain,
    ui,
    weapons,
)


@dataclass(frozen=True)
class SubDir:
    """Static sprites whose sub-category contains `marker` go to `folder`."""
    marker: str
    folder: str
    metadata: bool = True


@dataclass(frozen=True)
class Category:
    key: str
    label: str
    out_dir: str
    sprite_type: str
    generate: Callable[[], list]
    sub_dirs: tuple[SubDir, ...] = ()
    sub_by_category: bool = False
    extra_dirs: tuple[str, ...] = ()
    vivid_rim: bool = True       # --look vivid: rim light and edge shade
    vivid_shadow: bool = False   # --look vivid: contact shadow under the sprite
    vivid_glow: bool = False     # --look vivid: soft halo around the sprite

    def _match(self, sub_category: str) -> SubDir | None:
        return next((s for s in self.sub_dirs if s.marker in sub_category), None)

    def subdir_for(self, sub_category: str = "") -> str:
        """Folder (relative to the output dir) for a static sprite of this sub-category."""
        match = self._match(sub_category)
        if match:
            return f"{self.out_dir}/{match.folder}"
        if self.sub_by_category and sub_category:
            return f"{self.out_dir}/{sub_category}"
        return self.out_dir

    def writes_metadata(self, sub_category: str = "") -> bool:
        match = self._match(sub_category)
        return match.metadata if match else True

    def all_dirs(self) -> list[str]:
        folders = [f"{self.out_dir}/{s.folder}" for s in self.sub_dirs]
        return [self.out_dir, *folders, *self.extra_dirs]


CATEGORIES: dict[str, Category] = {c.key: c for c in (
    Category("player", "Characters (Player)", "characters/player", "character",
             player.generate_all, vivid_shadow=True),
    Category("enemies", "Characters (Enemies)", "characters/enemies", "character",
             enemies.generate_all, vivid_shadow=True),
    Category("npcs", "Characters (NPCs)", "characters/npcs", "character", npcs.generate_all,
             vivid_shadow=True),
    Category("terrain", "Terrain", "terrain", "terrain", terrain.generate_all,
             sub_dirs=(SubDir("autotile", "autotile", metadata=False),)),
    Category("items", "Items", "items", "item", items.generate_all, sub_by_category=True,
             extra_dirs=("items/weapons", "items/potions", "items/gems", "items/misc")),
    Category("ui", "UI", "ui", "ui", ui.generate_all, vivid_rim=False),
    Category("effects", "Effects", "effects", "effect", effects.generate_all, vivid_rim=False,
             vivid_glow=True),
    Category("objects", "Objects (Natural)", "objects", "object", objects.generate_all,
             vivid_shadow=True),
    Category("weapons", "Weapons & Shields", "weapons", "weapon", weapons.generate_all),
    Category("buildings", "Buildings & Structures", "buildings", "building",
             buildings.generate_all, vivid_shadow=True),
)}
