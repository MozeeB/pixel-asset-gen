"""Which output folders this tool owns, and the guarded --clean that deletes them."""
import os
import shutil
from collections.abc import Iterable
from pathlib import Path

from sprites.registry import CATEGORIES, Category

OUTPUT_MARKER = ".pixel-asset-gen"
IGNORED_ENTRIES = {".DS_Store"}  # never counts as someone's files
EXTRA_FOLDERS = ("atlas", "preview")


def _has_marker(target: Path) -> bool:
    marker = target / OUTPUT_MARKER
    return marker.is_file() and not marker.is_symlink()


def is_ours(target: str | Path) -> bool:
    """Missing, empty (ignoring .DS_Store), or marked. Folder names alone never prove ownership."""
    target = Path(target)
    if not target.exists():
        return True
    entries = {p.name for p in target.iterdir()} - IGNORED_ENTRIES
    return not entries or _has_marker(target)


def write_marker(output_dir: str | Path) -> None:
    with open(os.path.join(output_dir, OUTPUT_MARKER), "w", encoding="utf-8") as marker:
        marker.write("Written by pixel-asset-gen. --clean may delete the generated folders here.\n")


def clean_refusal(path: str) -> str | None:
    """Why --clean must not run on this folder, or None when it is fine."""
    given = Path(path)
    if given.is_symlink():
        return "it is a symlink"
    if given.exists() and not given.is_dir():
        return "it is not a folder"
    target = given.resolve()
    cwd, home = Path.cwd().resolve(), Path.home().resolve()
    if target.parent == target:
        return "it is a filesystem root"
    if target in (home, cwd):
        return "it is your home or current folder"
    if target in cwd.parents or target in home.parents:
        return "it contains your home or current folder"
    try:
        ours = is_ours(target)
    except OSError:
        return "it cannot be read"
    if not ours:
        return (f"it is not a pixel-asset-gen output folder (no {OUTPUT_MARKER} marker). If it is "
                f"one from an older build, create an empty file named {OUTPUT_MARKER} in it")
    return None


def cleanable_paths(categories: Iterable[Category] | None = None, atlas: bool = True,
                    preview: bool = True) -> list[str]:
    """Folders (relative to the output folder) a build of these categories regenerates.

    Every folder of a category sits under its out_dir (a test checks it), so out_dir covers all.
    """
    chosen = CATEGORIES.values() if categories is None else categories
    extra = [name for name, wanted in zip(EXTRA_FOLDERS, (atlas, preview)) if wanted]
    return sorted({cat.out_dir for cat in chosen} | set(extra))


def _refuse_symlinked_ancestors(root: Path, path: Path) -> None:
    """Never delete through a symlinked folder: it may lead outside the output folder."""
    for parent in path.parents:
        if parent == root:
            return
        if parent.is_symlink():
            shown = os.path.relpath(parent, root)
            raise PermissionError(f"{shown} is a symlink, refusing to clean through it")


def _raise(error: OSError) -> None:
    raise error


def _check_deletable(root: Path, targets: list[Path]) -> None:
    """Fail before deleting anything when part of it could not be removed."""
    for path in targets:
        _refuse_symlinked_ancestors(root, path)
        folders = [path.parent]
        if path.is_dir() and not path.is_symlink():
            folders += [Path(d) for d, _, _ in os.walk(path, onerror=_raise)]
        for folder in folders:
            if not os.access(folder, os.R_OK | os.W_OK | os.X_OK):
                shown = os.path.relpath(path, root)
                raise PermissionError(f"cannot delete {shown}: {folder} is not accessible")


def _remove(path: Path) -> None:
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    else:
        os.remove(path)


def _prune_empty_parents(folder: Path, root: Path) -> None:
    """Remove folders left empty by a delete, never a symlink and never above the root."""
    while (folder != root and folder.is_dir() and not folder.is_symlink()
           and not any(folder.iterdir())):
        folder.rmdir()
        folder = folder.parent


def _with_context(error: OSError, removed: list[str], partial: str) -> OSError:
    context = f"already removed: {', '.join(removed) or 'nothing'}; partly removed: {partial}"
    if error.errno is None:
        return OSError(f"{error}; {context}")
    reason = error.strerror or os.strerror(error.errno)
    return error.__class__(error.errno, f"{reason}; {context}")


def clean_output(output_dir: str, categories: Iterable[Category] | None = None,
                 atlas: bool = True, preview: bool = True) -> None:
    """Delete the generated folders of these categories (all by default).

    atlas and preview are included when asked for. The marker and every other file stay.
    Nothing is deleted unless everything can be.
    """
    root = Path(output_dir)
    wanted = cleanable_paths(categories, atlas=atlas, preview=preview)
    targets = [root / rel for rel in wanted if os.path.lexists(root / rel)]
    _check_deletable(root, targets)
    removed: list[str] = []
    for path in targets:
        try:
            _remove(path)
        except OSError as error:
            raise _with_context(error, removed, os.path.relpath(path, root)) from error
        removed.append(os.path.relpath(path, root))
        try:
            _prune_empty_parents(path.parent, root)
        except OSError:
            pass  # a leftover empty folder is harmless
