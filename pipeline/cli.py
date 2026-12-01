"""Command line: parse arguments, run the build, print the report."""
import argparse
import os
import sys
from pathlib import Path

from engine.quality import PROFILES, get_profile
from pipeline.build import (
    IGNORED_ENTRIES,
    OUTPUT_MARKER,
    BuildResult,
    clean_output,
    run_build,
)
from pipeline.listing import count_assets, list_assets, show_info
from pipeline.look import LOOKS
from pipeline.options import DEFAULT_SCALES, BuildOptions, Filters
from sprites.registry import CATEGORIES

DEFAULT_OUTPUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
RULE = "=" * 55


def scales_arg(value: str) -> tuple[int, ...]:
    """argparse type for --scales: positive whole numbers, comma separated."""
    try:
        scales = {int(s) for s in value.split(",")}
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{value}' is not a list of whole numbers like 1,2,4")
    if min(scales) < 1:
        raise argparse.ArgumentTypeError("scale factors must be 1 or more")
    return tuple(sorted(scales))


def positive_int(value: str) -> int:
    """argparse type for options that must be a whole number of 1 or more."""
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{value}' is not a whole number")
    if number < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return number


def _looks_like_our_output(target: Path) -> bool:
    """Missing, empty, or marked by a build. Folder names alone never prove ownership."""
    if not target.exists():
        return True
    entries = {p.name for p in target.iterdir()} - IGNORED_ENTRIES
    return not entries or OUTPUT_MARKER in entries


def clean_refusal(path: str) -> str | None:
    """Why --clean must not delete this folder, or None when it is fine."""
    if Path(path).is_symlink():
        return "it is a symlink"
    if Path(path).exists() and not Path(path).is_dir():
        return "it is not a folder"
    target = Path(path).resolve()
    cwd, home = Path.cwd().resolve(), Path.home().resolve()
    if target.parent == target:
        return "it is a filesystem root"
    if target in (home, cwd):
        return "it is your home or current folder"
    if target in cwd.parents or target in home.parents:
        return "it contains your home or current folder"
    try:
        ours = _looks_like_our_output(target)
    except OSError:
        return "it cannot be read"
    if not ours:
        return (f"it is not a pixel-asset-gen output folder (no {OUTPUT_MARKER} marker). If it is "
                f"one from an older build, create an empty file named {OUTPUT_MARKER} in it")
    return None


def _csv(value: str | None) -> frozenset[str] | None:
    names = frozenset(v.strip() for v in (value or "").split(",") if v.strip())
    return names or None


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Procedural pixel art asset generator")
    sel = p.add_argument_group("Filtering")
    sel.add_argument("--only", help="Categories: " + ", ".join(CATEGORIES))
    sel.add_argument("--types", help="Asset names to build")
    sel.add_argument("--exclude", help="Asset names to skip")
    sel.add_argument("--grep", help="Substring match on asset names (case-insensitive)")
    out = p.add_argument_group("Output")
    out.add_argument("--output", "-o", help="Output folder (default: ./assets)")
    out.add_argument("--scales", type=scales_arg, help="Scale factors, e.g. 1,2,4,8")
    out.add_argument("--profile", choices=list(PROFILES), help="Quality profile")
    out.add_argument("--no-atlas", action="store_true", help="Skip the texture atlas")
    out.add_argument("--no-metadata", action="store_true", help="Skip JSON metadata")
    out.add_argument("--gif", action="store_true", help="Export animated GIFs")
    out.add_argument("--gif-scale", type=positive_int, default=4, help="GIF scale (default 4)")
    out.add_argument("--godot", action="store_true",
                     help="Write a SpriteFrames .tres per animation")
    out.add_argument("--preview", action="store_true", help="Write preview/contact_sheet.png")
    proc = p.add_argument_group("Procedural")
    proc.add_argument("--seed", type=int, default=0, help="Shift every noise seed")
    proc.add_argument("--look", choices=LOOKS, default="classic",
                      help="classic (default) or vivid: saturated, rim light, shadows, glow")
    proc.add_argument("--hue-shift", type=float, default=0.0, help="Rotate colors by N degrees")
    insp = p.add_argument_group("Inspection")
    insp.add_argument("--list", action="store_true", help="List assets")
    insp.add_argument("--count", action="store_true", help="Count assets per category")
    insp.add_argument("--info", metavar="NAME", help="Details for one asset")
    insp.add_argument("--dry-run", action="store_true", help="Show what would be built")
    insp.add_argument("--validate-only", action="store_true", help="Check against the profile")
    p.add_argument("--clean", action="store_true", help="Delete the output folder first")
    p.add_argument("--verbose", "-v", action="store_true", help="Show every scale variant")
    return p


def options_from_args(args: argparse.Namespace) -> BuildOptions:
    profile = get_profile(args.profile) if args.profile else None
    if args.scales:
        scales = args.scales
    else:
        scales = tuple(profile.scale_factors) if profile else DEFAULT_SCALES
    filters = Filters(_csv(args.only) or frozenset(CATEGORIES), _csv(args.types),
                      _csv(args.exclude), args.grep)
    return BuildOptions(
        output_dir=os.path.abspath(args.output) if args.output else DEFAULT_OUTPUT,
        filters=filters, scales=scales, profile=profile, hue_shift=args.hue_shift,
        seed=args.seed, look=args.look,
        export_gif=args.gif, gif_scale=args.gif_scale,
        write_metadata=not args.no_metadata, write_atlas=not args.no_atlas,
        godot=args.godot, preview=args.preview, dry_run=args.dry_run,
        validate_only=args.validate_only, verbose=args.verbose)


def print_header(opts: BuildOptions) -> None:
    f = opts.filters
    print(f"{RULE}\n  Pixel Art Asset Generator")
    if opts.profile:
        print(f"  Profile: {opts.profile.name}, {opts.profile.description}")
    if f.categories != frozenset(CATEGORIES):
        print(f"  Categories: {', '.join(sorted(f.categories))}")
    for label, value in (("Types", f.types), ("Exclude", f.exclude)):
        if value:
            print(f"  {label}: {', '.join(sorted(value))}")
    if f.grep:
        print(f"  Grep: '{f.grep}'")
    print(f"  Scales: {', '.join(f'{s}x' for s in opts.scales)}")
    if opts.hue_shift:
        print(f"  Hue shift: {opts.hue_shift} degrees")
    if opts.look != "classic":
        print(f"  Look: {opts.look}")
    if opts.seed:
        print(f"  Seed offset: {opts.seed}")
    if opts.export_gif:
        print(f"  GIF export: {opts.gif_scale}x")
    if opts.dry_run or opts.validate_only:
        print("  MODE: " + ("DRY RUN (no files written)" if opts.dry_run else "VALIDATE ONLY"))
    print(f"  Output: {opts.output_dir}\n{RULE}\n")


def print_summary(opts: BuildOptions, result: BuildResult) -> None:
    if result.warnings:
        print(f"\n{RULE}\n  QUALITY WARNINGS ({len(result.warnings)})\n{RULE}")
        for w in result.warnings:
            print(f"  [!] {w}")
    if result.errors:
        print(f"\n{RULE}\n  ERRORS ({len(result.errors)})\n{RULE}")
        for error in result.errors:
            print(f"  [ERROR] {error}")
    print(f"\n{RULE}")
    if result.errors:
        count = len(result.errors)
        mode = "DRY RUN" if opts.dry_run else "VALIDATION" if opts.validate_only else "BUILD"
        print(f"  {mode} FINISHED WITH {count} ERROR{'S' if count != 1 else ''}"
              f"\n  Output: {opts.output_dir}")
    elif opts.dry_run:
        print(f"  DRY RUN: Would generate {len(result.manifest)} assets")
        for item in result.manifest:
            print(f"    {item['category']}/{item['name']}  ({item['type']})")
    elif opts.validate_only:
        status = "PASS" if not result.warnings else f"WARN ({len(result.warnings)} issues)"
        print(f"  VALIDATION: {status}")
    else:
        print(f"  DONE! Generated {result.files}+ files\n  Output: {opts.output_dir}")
    print(RULE)
    if opts.writes_files and result.atlas_entries:
        print(f"\n  Sprites built: {len(result.atlas_entries)}")
        print(f"  Scale variants: {', '.join(f'{s}x' for s in opts.scales)}")


def _unknown_categories(args: argparse.Namespace) -> list[str]:
    return sorted((_csv(args.only) or frozenset()) - set(CATEGORIES))


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.count:
        return 0 if count_assets() else 1
    if args.info:
        return 0 if show_info(args.info) else 1
    if args.list:
        return 0 if list_assets(args.grep) else 1
    unknown = _unknown_categories(args)
    if unknown:
        print(f"ERROR: Unknown categories: {', '.join(unknown)}")
        print(f"Available: {', '.join(CATEGORIES)}")
        return 1
    opts = options_from_args(args)
    if os.path.exists(opts.output_dir) and not os.path.isdir(opts.output_dir):
        print(f"ERROR: {opts.output_dir} is not a folder.")
        return 1
    if args.clean and opts.writes_files and os.path.exists(opts.output_dir):
        reason = clean_refusal(opts.output_dir)
        if reason:
            print(f"ERROR: Refusing to clean {opts.output_dir}: {reason}.")
            return 1
        print(f"  Cleaning {opts.output_dir}...")
        try:
            clean_output(opts.output_dir)
        except OSError as error:
            print(f"ERROR: could not clean {opts.output_dir}: {error}")
            return 1
    print_header(opts)
    result = run_build(opts)
    print_summary(opts, result)
    return 1 if result.errors else 0


if __name__ == "__main__":
    sys.exit(main())
