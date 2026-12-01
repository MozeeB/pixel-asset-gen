"""Generate, filter, recolor and save every selected asset."""
import math
import os
import shutil
import traceback
from collections.abc import Callable, Set
from dataclasses import dataclass, field

from PIL import Image

from engine.atlas import pack_atlas, save_atlas
from engine.metadata import export_tileset_metadata
from engine.noise import seed_offset
from engine.palette import recolor
from engine.quality import validate_atlas_size, validate_sprite_size
from engine.sprite import Asset, DirectionalSprite, SpriteSheet, StaticSprite
from pipeline.look import look_fn
from pipeline.options import BuildOptions, Filters
from pipeline.preview import contact_sheet
from pipeline.save import save_directional, save_sheet, save_static
from sprites.registry import CATEGORIES, Category

ATLAS_MAX_SPRITE = 20
OUTPUT_MARKER = ".pixel-asset-gen"
IGNORED_ENTRIES = {".DS_Store"}  # never counts as someone's files
TILESET_SKIP = ("autotile", "tileset", "water", "lava")
DEFAULT_ATLAS_SIZE = 512


@dataclass
class BuildResult:
    atlas_entries: list[tuple[str, Image.Image]] = field(default_factory=list)
    previews: list[tuple[str, Image.Image]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    manifest: list[dict] = field(default_factory=list)
    files: int = 0
    errors: list[str] = field(default_factory=list)
    seen_names: set[str] = field(default_factory=set)


def asset_name(asset: Asset) -> str:
    return getattr(asset, "name", "")


def filter_assets(assets: list, types: Set[str] | None, exclude: Set[str] | None,
                  grep: str | None) -> list:
    """Keep assets matching all given filters (each filter is optional)."""
    if types is not None:
        assets = [a for a in assets if asset_name(a) in types]
    if exclude is not None:
        assets = [a for a in assets if asset_name(a) not in exclude]
    if grep is not None:
        assets = [a for a in assets if grep.lower() in asset_name(a).lower()]
    return assets


def map_images(asset: Asset, fn: Callable[[Image.Image], Image.Image]) -> Asset:
    """Return a copy of the asset with `fn` applied to every frame or image."""
    return asset.map_frames(fn)


def _shift_image(img: Image.Image, degrees: float) -> Image.Image:
    shifted = img.copy()
    pixels = shifted.load()
    for y in range(shifted.height):
        for x in range(shifted.width):
            r, g, b, a = pixels[x, y]
            if a > 0:
                pixels[x, y] = (*recolor((r, g, b), degrees), a)
    return shifted


def apply_hue_shift(asset: Asset, degrees: float) -> Asset:
    """Return a recolored copy of the asset. Degrees of 0 returns the asset itself."""
    if degrees == 0:
        return asset
    return map_images(asset, lambda img: _shift_image(img, degrees))


def apply_look(asset: Asset, style: str, category: str) -> Asset:
    """Return the asset with the chosen look applied. The classic look returns it unchanged."""
    sub_category = getattr(asset, "category", "")
    fn = look_fn(style, asset_name(asset), category, sub_category)
    if fn is None:
        return asset
    if isinstance(asset, DirectionalSprite):
        asset = asset.with_explicit_left()  # light the left sheet itself, not a lit mirror
    return map_images(asset, fn)


def owned_entries() -> set[str]:
    """Top-level names this tool writes into an output folder."""
    names = {"atlas", "preview", OUTPUT_MARKER}
    for cat in CATEGORIES.values():
        names.update(folder.split("/")[0] for folder in cat.all_dirs())
    return names


def clean_output(output_dir: str) -> None:
    """Delete the generated folders, in a fixed order. The marker and other files stay."""
    for name in sorted(owned_entries() - {OUTPUT_MARKER}):
        path = os.path.join(output_dir, name)
        if os.path.isdir(path) and not os.path.islink(path):
            shutil.rmtree(path)
        elif os.path.lexists(path):
            os.remove(path)


def _is_fresh(output_dir: str) -> bool:
    """True when the folder is missing, empty, or already ours (so it is safe to mark)."""
    if not os.path.isdir(output_dir):
        return True
    entries = set(os.listdir(output_dir)) - IGNORED_ENTRIES
    return not entries or OUTPUT_MARKER in entries


def create_dirs(categories: list[Category], output_dir: str, preview: bool = False) -> None:
    fresh = _is_fresh(output_dir)
    folders = ["atlas", *(["preview"] if preview else [])]
    for cat in categories:
        folders.extend(cat.all_dirs())
    os.makedirs(output_dir, exist_ok=True)
    if fresh:  # mark first, and never a folder that already held someone else's files
        with open(os.path.join(output_dir, OUTPUT_MARKER), "w", encoding="utf-8") as marker:
            marker.write("Written by pixel-asset-gen. --clean may delete this folder.\n")
    for folder in folders:
        os.makedirs(os.path.join(output_dir, folder), exist_ok=True)


def _validate(opts: BuildOptions, img: Image.Image, sprite_type: str) -> list[str]:
    if not opts.profile:
        return []
    return validate_sprite_size(img.width, img.height, opts.profile, sprite_type)


def _log(paths: list[str], opts: BuildOptions, result: BuildResult,
         quiet: bool = False) -> None:
    result.files += len(paths)
    if quiet:
        return
    for path in paths:
        extra = [s for s in opts.scales if s > min(opts.scales)]
        if opts.verbose or not any(f"_{s}x" in path for s in extra):
            print(f"  [OK] {path}")


def _process_directional(asset: Asset, cat: Category, opts: BuildOptions,
                         result: BuildResult) -> None:
    for sheet in asset.all_sheets():
        result.warnings.extend(_validate(opts, sheet.frames[0], cat.sprite_type))
    if opts.validate_only:
        return
    saved, strips = save_directional(asset, cat.out_dir, opts)
    result.atlas_entries.extend(strips)
    result.previews.append((asset.name, asset.all_sheets()[0].frames[0]))
    _log(saved, opts, result)


def _process_sheet(asset: Asset, cat: Category, opts: BuildOptions,
                   result: BuildResult) -> None:
    result.warnings.extend(_validate(opts, asset.frames[0], cat.sprite_type))
    if opts.validate_only:
        return
    saved, strip = save_sheet(asset, f"{cat.out_dir}/{asset.name}.png", opts)
    result.atlas_entries.append((asset.name, strip))
    result.previews.append((asset.name, asset.frames[0]))
    _log(saved, opts, result)


def _process_static(asset: Asset, cat: Category, opts: BuildOptions,
                    result: BuildResult) -> None:
    result.warnings.extend(_validate(opts, asset.image, cat.sprite_type))
    if opts.validate_only:
        return
    folder = cat.subdir_for(asset.category)
    metadata = cat.writes_metadata(asset.category)
    saved = save_static(asset, f"{folder}/{asset.name}.png", opts, metadata)
    result.atlas_entries.append((asset.name, asset.image))
    result.previews.append((asset.name, asset.image))
    _log(saved, opts, result, quiet=not metadata)


def _process_asset(asset: Asset, cat: Category, opts: BuildOptions,
                   result: BuildResult) -> None:
    if opts.dry_run:
        result.manifest.append({"name": asset_name(asset), "category": cat.key,
                                "type": type(asset).__name__})
        print(f"  [DRY] {asset_name(asset)}")
        return
    asset = apply_look(apply_hue_shift(asset, opts.hue_shift), opts.look, cat.key)
    if isinstance(asset, DirectionalSprite):
        _process_directional(asset, cat, opts, result)
    elif isinstance(asset, SpriteSheet):
        _process_sheet(asset, cat, opts, result)
    elif isinstance(asset, StaticSprite):
        _process_static(asset, cat, opts, result)


def _report_error(result: BuildResult, where: str, error: Exception, verbose: bool = False) -> None:
    message = f"{where}: {type(error).__name__}: {error}"
    result.errors.append(message)
    print(f"  [ERROR] {message}")
    if verbose:
        print(traceback.format_exc())


def _guarded(opts: BuildOptions, result: BuildResult, step: str, fn: Callable, *args) -> bool:
    """Run a build step; report a failure instead of raising. True when it worked."""
    try:
        fn(*args)
        return True
    except Exception as error:
        _report_error(result, step, error, opts.verbose)
        return False


def build_category(cat: Category, opts: BuildOptions, result: BuildResult) -> None:
    f: Filters = opts.filters
    try:
        generated = cat.generate()
        result.seen_names.update(asset_name(a) for a in generated)
        assets = filter_assets(generated, f.types, f.exclude, f.grep)
    except Exception as error:
        _report_error(result, cat.key, error, opts.verbose)
        return
    if not assets:
        return
    print(f">> {cat.label}")
    start = len(result.atlas_entries)
    for asset in assets:
        try:
            _process_asset(asset, cat, opts, result)
        except Exception as error:
            _report_error(result, f"{cat.key}/{asset_name(asset)}", error, opts.verbose)
    hook = POST_BUILD.get(cat.key)
    if hook and opts.writes_files:
        try:
            for line in hook(result.atlas_entries[start:], opts.output_dir, opts.write_metadata):
                print(f"  [OK] {line}")
        except Exception as error:
            _report_error(result, f"{cat.key} (after build)", error, opts.verbose)


def _terrain_tileset(built: list[tuple[str, Image.Image]], output_dir: str,
                     write_metadata: bool) -> list[str]:
    """Report autotiles and write tileset.json for the plain 16x16 tiles."""
    lines = []
    autotiles = [n for n, _ in built if "autotile" in n]
    if autotiles:
        lines.append(f"{len(autotiles)} auto-tile variants")
    tiles = [StaticSprite(n, img) for n, img in built
             if not any(k in n for k in TILESET_SKIP) and img.size == (16, 16)]
    if tiles and write_metadata:
        export_tileset_metadata(tiles, f"{output_dir}/terrain/tileset.png")
    return lines


# Extra files a category writes after its assets, keyed by category. Output policy lives here,
# not in sprites/registry.py, so the registry stays a plain list.
POST_BUILD: dict[str, Callable[[list, str, bool], list[str]]] = {"terrain": _terrain_tileset}


def build_atlas(opts: BuildOptions, result: BuildResult) -> None:
    sprites = [(n, img) for n, img in result.atlas_entries
               if img.width <= ATLAS_MAX_SPRITE and img.height <= ATLAS_MAX_SPRITE]
    if not sprites:
        return
    print("\n>> Texture Atlas")
    max_size = opts.profile.max_atlas_size if opts.profile else DEFAULT_ATLAS_SIZE
    area = sum(im.width * im.height for _, im in sprites)
    width = min(max_size, max(128, int(math.sqrt(area) * 1.5)))
    atlas, mapping = pack_atlas(sprites, max_width=width, padding=1)
    files = save_atlas(atlas, mapping, os.path.join(opts.output_dir, "atlas"),
                       name="atlas", scales=list(opts.scales))
    result.files += len(files)
    if 1 in opts.scales:
        print(f"  [OK] atlas.png ({atlas.width}x{atlas.height}, {len(sprites)} sprites)")
    for scale in (s for s in opts.scales if s > 1):
        print(f"  [OK] atlas_{scale}x.png ({atlas.width * scale}x{atlas.height * scale})")
    if opts.profile:
        for scale in opts.scales:
            result.warnings.extend(validate_atlas_size(atlas.width * scale,
                                                       atlas.height * scale, opts.profile))


def build_preview(opts: BuildOptions, result: BuildResult) -> None:
    sheet = contact_sheet(result.previews)
    sheet.save(os.path.join(opts.output_dir, "preview", "contact_sheet.png"))
    result.files += 1
    print(f"\n>> Contact sheet\n  [OK] preview/contact_sheet.png ({len(result.previews)} assets)")


def _warn_unmatched_names(opts: BuildOptions, result: BuildResult) -> None:
    wanted = (opts.filters.types or frozenset()) | (opts.filters.exclude or frozenset())
    for name in sorted(wanted - result.seen_names):
        print(f"  [WARN] no asset named '{name}' in the selected categories")


def run_build(opts: BuildOptions) -> BuildResult:
    """Run the whole pipeline for the selected categories. The seed applies for this build only."""
    selected = [c for k, c in CATEGORIES.items() if k in opts.filters.categories]
    result = BuildResult()
    with seed_offset(opts.seed):
        if opts.writes_files and not _guarded(opts, result, "output folder", create_dirs,
                                              selected, opts.output_dir, opts.preview):
            return result
        for cat in selected:
            build_category(cat, opts, result)
        _warn_unmatched_names(opts, result)
        if opts.writes_files and opts.write_atlas:
            _guarded(opts, result, "texture atlas", build_atlas, opts, result)
        if opts.writes_files and opts.preview:
            _guarded(opts, result, "contact sheet", build_preview, opts, result)
    return result
