"""Read-only commands: --list, --count, --info."""
from engine.sprite import Asset, DirectionalSprite, SpriteSheet
from pipeline.build import asset_name, filter_assets
from sprites.registry import CATEGORIES, Category

RULE = "=" * 55
DIRECTIONS = ("down", "up", "right", "left")


def _generate(cat: Category) -> list[Asset] | None:
    """The category's assets, or None (after printing why) when its generator fails."""
    try:
        return cat.generate()
    except Exception as error:
        print(f"  (error listing {cat.key}: {type(error).__name__}: {error})")
        return None


def describe(asset: Asset) -> str:
    """One-line summary of an asset."""
    name = asset_name(asset)
    if isinstance(asset, DirectionalSprite):
        dirs = ", ".join(d for d in DIRECTIONS if getattr(asset, d, None) is not None)
        return f"{name}  (directional: {dirs})"
    if isinstance(asset, SpriteSheet):
        loop = "loop" if asset.loop else "once"
        return (f"{name}  ({asset.frame_count} frames, {asset.total_duration_ms}ms, "
                f"{round(asset.effective_fps, 1)}fps, "
                f"{asset.frame_width}x{asset.frame_height}, {loop})")
    sub = f", {asset.category}" if asset.category else ""
    return f"{name}  (static {asset.image.width}x{asset.image.height}{sub})"


def list_assets(grep: str | None = None) -> bool:
    """Print every asset. Returns False when any generator failed."""
    title = "Available Asset Categories & Types" + (f"  (filter: '{grep}')" if grep else "")
    print(f"{RULE}\n  {title}\n{RULE}")
    total, ok = 0, True
    for cat in CATEGORIES.values():
        generated = _generate(cat)
        if generated is None:
            ok = False
            continue
        assets = filter_assets(generated, None, None, grep)
        if not assets and grep:
            continue
        print(f"\n  [{cat.key}] {cat.label}  ({len(assets)} assets)")
        for asset in assets:
            print(f"    - {describe(asset)}")
        total += len(assets)
    print(f"\n  Total: {total} assets")
    return ok


def count_assets() -> bool:
    """Print counts per category. Returns False when any generator failed."""
    print(f"{'=' * 45}\n  Asset Count Summary\n{'=' * 45}")
    grand = animated = 0
    ok = True
    for cat in CATEGORIES.values():
        assets = _generate(cat)
        if assets is None:
            ok = False
            continue
        moving = sum(isinstance(a, (SpriteSheet, DirectionalSprite)) for a in assets)
        still = len(assets) - moving
        print(f"  {cat.label:<25} {len(assets):>4}  ({moving} animated, {still} static)")
        grand += len(assets)
        animated += moving
    print("  " + "-" * 43)
    print(f"  {'TOTAL':<25} {grand:>4}  ({animated} animated, {grand - animated} static)")
    print("=" * 45)
    return ok


def _print_sheet(sheet: SpriteSheet, indent: int) -> None:
    pad = " " * indent
    meta = sheet.to_metadata()
    timing = (f"Per-frame timing: {sheet.frame_durations_ms}" if sheet.frame_durations_ms
              else f"Frame duration: {sheet.frame_duration_ms}ms")
    for line in (f"Frame size: {sheet.frame_width}x{sheet.frame_height}",
                 f"Frame count: {sheet.frame_count}",
                 f"Duration: {sheet.total_duration_ms}ms",
                 f"FPS: {round(sheet.effective_fps, 1)}",
                 f"Loop: {sheet.loop}", timing,
                 f"Hitbox: {sheet.hitbox()}", f"Anchor: {sheet.anchor()}",
                 f"Recommended FPS: mobile={meta['recommended_fps']['mobile']}, "
                 f"desktop={meta['recommended_fps']['desktop']}"):
        print(pad + line)


def _print_asset(asset: Asset) -> None:
    if isinstance(asset, DirectionalSprite):
        print("  Type: DirectionalSprite")
        for sheet in asset.all_sheets():
            print(f"    Direction: {sheet.name}")
            _print_sheet(sheet, 6)
    elif isinstance(asset, SpriteSheet):
        print("  Type: SpriteSheet")
        _print_sheet(asset, 4)
    else:
        print("  Type: StaticSprite")
        print(f"    Size: {asset.image.width}x{asset.image.height}")
        print(f"    Sub-category: {asset.category}")
        print(f"    Hitbox: {asset.hitbox()}")


def show_info(name: str) -> bool:
    """Print details for one asset. Returns False when it does not exist."""
    for cat in CATEGORIES.values():
        for asset in _generate(cat) or []:
            if asset_name(asset) == name:
                print(f"  Asset: {name}\n  Category: {cat.key} ({cat.label})")
                _print_asset(asset)
                return True
    print(f"  Asset '{name}' not found. Use --list to see available assets.")
    return False
