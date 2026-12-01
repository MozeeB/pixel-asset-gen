"""Spec criteria 5, 6, 7: output matches the recorded baselines (pixels, not compression)."""
import json
import subprocess
import sys
import time
from pathlib import Path

import pytest

from tests.pixel_hash import hash_tree

ROOT = Path(__file__).resolve().parent.parent
BASELINES = {look: json.loads((ROOT / "tests" / name).read_text()) for look, name in
             (("classic", "baseline_hashes.json"), ("vivid", "baseline_vivid_hashes.json"))}


def build(out: Path, look: str) -> float:
    start = time.perf_counter()
    subprocess.run([sys.executable, "generate_assets.py", "--output", str(out), "--look", look],
                   cwd=ROOT, check=True, capture_output=True)
    return time.perf_counter() - start


@pytest.fixture(scope="module", params=["classic", "vivid"])
def built(request, tmp_path_factory):
    out = tmp_path_factory.mktemp(request.param)
    return request.param, out, build(out, request.param)


def test_pixels_match_baseline(built):
    look, out, _ = built
    assert hash_tree(out) == BASELINES[look]


def test_build_is_not_pathologically_slow(built):
    _, _, seconds = built
    assert seconds < 10  # about 1 s normally; this only catches an accidental blow-up
