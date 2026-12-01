# Guide

How the generator is built and how to extend it. Command line options are listed in [README.md](README.md).

## Art style

- 2px warm dark brown outline `OUTLINE = (50, 35, 25)` from `draw_outline_thick()`.
- Muted, grey-shifted colors with warm undertones. The darkest color should be the outline brown, not black.
- Three tones per surface (highlight +25%, base, shadow -30%) with hard edges, no gradients.
- Texture helpers: brick, planks, stone cracks, grass spikes, thatch.

## How a build runs

```
sprites/<category>   generate_all() returns SpriteSheet, DirectionalSprite or StaticSprite objects
sprites/registry.py  one Category record per category: label, output folder, sprite type
pipeline/build.py    filter by --only/--types/--exclude/--grep, apply --hue-shift then --look, save each asset
pipeline/look.py     which vivid steps apply to which asset (the steps are in engine/look.py)
pipeline/options.py  the settings for one build
pipeline/listing.py  --list, --count, --info
pipeline/ownership.py  the output-folder marker, the --clean guard and the scoped delete
pipeline/save.py     PNG at every scale, JSON, GIF
pipeline/godot.py    SpriteFrames .tres (with --godot)
pipeline/preview.py  contact sheet (with --preview)
pipeline/cli.py      argument parsing and the printed report
```

Layers only import downward: `engine` imports nothing from the project, `sprites` imports `engine`, `pipeline` imports both. A test checks this.

## Looks

`classic` is the default output. `--look vivid` post-processes every finished frame with `engine/look.py`, so no generator changes:

- grade: more saturation and contrast, grey tones pulled toward orange, nothing darker than lightness 0.12
- rim light: first interior pixels under an upper-left outline are lifted, and the pixels beside a lower-right outline are darkened (light from the top left)
- contact shadow: soft shadow in free rows under characters, objects and buildings (most sprites fill the 16x16 canvas, so few have room)
- glow: 1px translucent halo on effects
- lava re-ramped from dark red to a yellow core, `stone` and `dirt` get cobbles, autotile borders are darkened

`pipeline/look.py` decides which steps apply to which asset. Compare looks with `--preview`. Shadow and glow pixels are faint (alpha under 128), so GIFs drop them and hitboxes ignore them.

## Engine helpers

`engine/drawing.py`
- `new_sprite(w, h)`, `put_pixel(img, x, y, color)`, `draw_circle`, `draw_line`, `draw_rect`
- `draw_outline_thick(img)`, `apply_shading_auto(img, shade_map)`, `shade_and_outline(img, shade_map)`
- `apply_flash(img, intensity)` for hit feedback
- `draw_brick_pattern`, `draw_plank_pattern`, `draw_stone_texture`, `draw_grass_spikes`, `draw_thatch_pattern`
- `composite_layers(*layers)`

`engine/palette.py`: ready-made palettes (`PLAYER`, `TERRAIN`, `WEAPONS`, `ITEMS`, `UI`, `ENEMIES`, `OBJECTS`, `EFFECTS`, `BUILDINGS`), `mute_color`, `warm_shift`, `recolor`.

`engine/noise.py`: `value_noise_2d`, `fractal_noise`, `noise_map`. `--seed N` shifts every noise seed by N.

## Add an asset

Write a generator in the matching `sprites/` module, return a sprite object, and add it to that module's `generate_all()`.

```python
from engine.drawing import new_sprite, put_pixel, draw_outline_thick
from engine.palette import OBJECTS
from engine.sprite import SpriteSheet

def generate_my_animation() -> SpriteSheet:
    frames = []
    for f in range(8):
        img = new_sprite()  # 16x16, transparent
        put_pixel(img, 7, 7, OBJECTS.base("rock_gray"))
        frames.append(draw_outline_thick(img))
    return SpriteSheet("my_animation", frames, frame_duration_ms=100, loop=True)
```

Pixel primitives (`put_pixel`, `draw_line`, `flood_fill`) paint onto an image you own and return nothing. Functions that make a new picture (`draw_outline_thick`, `apply_shading_auto`, `apply_flash`, the look steps) return a new image: always use the result. A test fails if a result is thrown away. Keep functions under 50 lines and files under 800 lines; `weapons`, `buildings` and `effects` are packages for that reason.

## Add a category

1. Create a module or package `sprites/<name>` with `generate_all()`.
2. Add one `Category(...)` entry in `sprites/registry.py`. Use `sub_dirs` or `sub_by_category` if static sprites need sub-folders, and the `vivid_rim`, `vivid_shadow` and `vivid_glow` flags to say which vivid steps the category gets. Extra files written after a category (like `tileset.json`) go in `POST_BUILD` in `pipeline/build.py`.

The command line, listing, counting and saving all read the registry, so nothing else changes.

## Add a palette

```python
from engine.palette import _build_palette

MY_PALETTE = _build_palette("my_palette", {"primary": (100, 150, 200)})
MY_PALETTE.highlight("primary")
MY_PALETTE.base("primary")
MY_PALETTE.shadow("primary")
```

## Cleaning

`--clean` deletes the generated folders of the categories being built (every category without `--only`), never other files in the output folder. `atlas` and `preview` are cleaned only by a full build (no `--only`, or `--only` naming every category), because only a full build rebuilds them from everything, and only if that run makes them: `--no-atlas` keeps the old atlas and a run without `--preview` keeps the old preview. A partial build rewrites the atlas from just what it built. `--clean` cannot be combined with `--types`, `--exclude` or `--grep`, since it removes whole category folders. It never goes through a symlinked folder, and it first checks that all of it can be deleted, so a locked or unreadable folder stops it before anything is removed. The marker stays. It refuses a folder that holds other files and has no marker, a symlink, a file, a filesystem root, and your home or current folder. The marker is written only when the folder was missing or empty at its first build. For an older unmarked build, create an empty file named `.pixel-asset-gen` in it to allow `--clean` (folder names alone never prove ownership). A failed delete says what was already removed. `--dry-run` and `--validate-only` never clean. `--seed` is part of the build options; `run_build` applies it with a context manager that restores the previous value, so it never leaks into the next build.

## Tests and TDD

Work test first: write the test, watch it fail, write the least code that passes, then tidy.

```bash
pip install -r requirements-dev.txt
pytest                      # all tests
pytest --cov                # all tests plus coverage, fails below 85%
pytest -x --lf              # stop at the first failure, rerun only what failed last time
pytest tests/test_look.py -k rim    # one test while you work
```

1. Red: add a test that describes the behavior. Run it and check it fails for the right reason.
2. Green: write the smallest change that makes it pass.
3. Refactor with the tests green. Keep `pyflakes` clean.
4. A bug fix starts with a test that reproduces the bug.

What the tests guard:
- `test_regression.py`: every default-run PNG matches `tests/baseline_hashes.json`, so pixels never change by accident.
- `test_look.py`, `test_no_black.py`, `test_outlines.py`: the art rules (vivid look, no pure black, outlines present).
- `test_style.py`, `test_layering.py`: no dashes or banners, size limits, import direction.
- `test_cli_inprocess.py`, `test_cli.py`, `test_godot.py`, `test_preview.py`, `test_registry.py`, `test_engine.py`: behavior of the pipeline and engine.

If the baselines fail after a Pillow upgrade with no code change, compare the contact sheets before regenerating anything, so a real regression is not blessed.

When art changes on purpose, look at the contact sheets first (`--preview`, with and without `--look vivid`), then rewrite all four baselines (classic and vivid, pixels and metadata) in one go:

```bash
python tests/regen_baselines.py
```

## Godot

`python generate_assets.py --godot` writes a `.tres` SpriteFrames next to each animated PNG, with paths like `res://assets/...` (the output folder name). [godot-sample](godot-sample/README.md) loads them through `scripts/frames_loader.gd`.
