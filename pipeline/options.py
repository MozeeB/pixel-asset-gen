"""Settings for one build, parsed once from the command line."""
from dataclasses import dataclass

from engine.quality import QualityProfile
from sprites.registry import CATEGORIES, Category

DEFAULT_SCALES = (1, 2, 4)


@dataclass(frozen=True)
class Filters:
    categories: frozenset[str]
    types: frozenset[str] | None = None
    exclude: frozenset[str] | None = None
    grep: str | None = None


@dataclass(frozen=True)
class BuildOptions:
    output_dir: str
    filters: Filters
    scales: tuple[int, ...] = DEFAULT_SCALES
    profile: QualityProfile | None = None
    hue_shift: float = 0.0
    seed: int = 0
    look: str = "classic"
    export_gif: bool = False
    gif_scale: int = 4
    write_metadata: bool = True
    write_atlas: bool = True
    godot: bool = False
    preview: bool = False
    dry_run: bool = False
    validate_only: bool = False
    verbose: bool = False

    @property
    def writes_files(self) -> bool:
        return not (self.dry_run or self.validate_only)


def selected_categories(opts: BuildOptions) -> list[Category]:
    """The categories this build covers, in registry order."""
    return [cat for key, cat in CATEGORIES.items() if key in opts.filters.categories]


def is_full_build(opts: BuildOptions) -> bool:
    """True when every category is built, the only case that rebuilds atlas and preview."""
    return opts.filters.categories == frozenset(CATEGORIES)


def makes_atlas(opts: BuildOptions) -> bool:
    return opts.writes_files and opts.write_atlas


def makes_preview(opts: BuildOptions) -> bool:
    return opts.writes_files and opts.preview
