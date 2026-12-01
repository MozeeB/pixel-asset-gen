"""Hash what a PNG shows (size, mode, pixels), not how it was compressed."""
import hashlib
from pathlib import Path

from PIL import Image


def pixel_hash(path: Path) -> str:
    with Image.open(path) as img:
        rgba = img.convert("RGBA")
        digest = hashlib.sha256(f"{rgba.size}{rgba.mode}".encode())
        digest.update(rgba.tobytes())
    return digest.hexdigest()


def hash_tree(root: Path) -> dict[str, str]:
    return {str(p.relative_to(root)): pixel_hash(p) for p in sorted(root.rglob("*.png"))}


def hash_json_tree(root: Path) -> dict[str, str]:
    """Hash every .json file by its parsed content (key order and spacing do not matter)."""
    import json
    return {str(p.relative_to(root)): hashlib.sha256(
        json.dumps(json.loads(p.read_text()), sort_keys=True).encode()).hexdigest()
        for p in sorted(root.rglob("*.json"))}
