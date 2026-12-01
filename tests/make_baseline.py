"""Write a baseline: the pixel hash of every PNG in a build folder.

    python tests/make_baseline.py <build folder> <output .json>
"""
import json
import sys
from pathlib import Path

from pixel_hash import hash_tree

root, out = Path(sys.argv[1]), Path(sys.argv[2])
hashes = hash_tree(root)
out.write_text(json.dumps(hashes, indent=0, sort_keys=True) + "\n")
print(f"{len(hashes)} PNGs hashed")
