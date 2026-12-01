"""Rebuild the classic and vivid looks and rewrite the baselines.

    python tests/regen_baselines.py            # rewrite tests/baseline_*.json
    python tests/regen_baselines.py <folder>   # write them into <folder> instead (tests use this)

Review the contact sheets (`generate_assets.py --preview`) before blessing a visual change.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from pixel_hash import hash_json_tree, hash_tree

ROOT = Path(__file__).resolve().parent.parent
TARGET = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "tests"


def build(look: str, folder: Path) -> None:
    subprocess.run([sys.executable, "generate_assets.py", "--look", look, "--output", str(folder)],
                   cwd=ROOT, check=True, capture_output=True)


def write(name: str, data: dict[str, str]) -> None:
    TARGET.mkdir(parents=True, exist_ok=True)
    (TARGET / name).write_text(json.dumps(data, indent=0, sort_keys=True) + "\n")
    print(f"{name}: {len(data)} entries")


with tempfile.TemporaryDirectory() as tmp:
    classic, vivid = Path(tmp) / "classic", Path(tmp) / "vivid"
    build("classic", classic)
    build("vivid", vivid)
    write("baseline_hashes.json", hash_tree(classic))
    write("baseline_vivid_hashes.json", hash_tree(vivid))
    write("baseline_json_hashes.json", hash_json_tree(classic))
    write("baseline_vivid_json_hashes.json", hash_json_tree(vivid))
