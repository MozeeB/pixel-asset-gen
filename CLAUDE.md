# pixel-asset-gen

Procedural pixel art generator in a cel-shaded style. Python 3.10+ and Pillow only. 186 assets across 10 categories, written as PNG sheets, JSON, atlas, optional GIF, Godot `.tres` and a contact sheet.

Command line options: README.md. Architecture and how to extend: GUIDE.md.

## Layout

```
engine/     drawing, sprite classes, palette, noise, look (vivid), metadata, atlas, quality, scaling
sprites/    one module or package per category, each with generate_all()
            registry.py lists every category (the only place to register one)
pipeline/   build, save, godot, preview, look (which steps per asset), listing, ownership (marker and --clean), cli, options
tests/      pytest; baseline_hashes.json guards the exact pixels
godot-sample/  Godot 4.6 demo that loads the generated .tres files
generate_assets.py  entry point (calls pipeline.cli.main; importing the pipeline package checks the Python version)
```

Imports go one way: `engine` <- `sprites` <- `pipeline`. Never import upward.

## Commands

```bash
python generate_assets.py                  # build everything into ./assets
python generate_assets.py --list           # see what exists
pytest --cov                               # needs requirements-dev.txt; fails below 85% coverage
python -m pyflakes generate_assets.py engine sprites pipeline
```

## Conventions

- Pixel primitives (`put_pixel`, `draw_line`, `flood_fill`) paint onto an image you own and return nothing. Functions that make a new picture (`draw_outline_thick`, `apply_shading_auto`, `apply_flash`, the look steps) return a new image: always use the result. A test fails if a result is thrown away.
- Colors are `(r, g, b)` or `(r, g, b, a)` tuples. Palettes live in `engine/palette.py`, referenced by key.
- Darkest color is `OUTLINE = (50, 35, 25)`. Classic shading never puts a shadow below `SHADOW_FLOOR` (0.20 lightness); the vivid grade stops at 0.12. A test fails on any pure black.
- Seeds are explicit integers. Same flags give the same bytes.
- Functions under 50 lines, files under 800 lines.
- No em dashes or en dashes anywhere (a test enforces it), no banner comments.
- Output must stay byte-identical unless the change is meant to alter art. Then run `python tests/regen_baselines.py` (all four baselines, steps in GUIDE.md).

## TDD

Write the test first and watch it fail before writing code. A bug fix starts with a test that reproduces the bug. Run `pytest -x --lf` while working, full `pytest` before finishing. Details in GUIDE.md.

## Adding things

- Asset: write a generator in `sprites/`, add it to that module's `generate_all()`.
- Category: a new module or package in `sprites/`, plus one `Category(...)` line (and its import) in `sprites/registry.py`. Extra files after a category's assets go in `POST_BUILD` in `pipeline/build.py`.
- Flag: `build_parser` and `options_from_args` in `pipeline/cli.py`, field in `pipeline/options.py` (even `--seed`: `run_build` applies it inside a context manager that restores the previous value).
- Vivid traits per category: `vivid_rim`, `vivid_shadow`, `vivid_glow` on the `Category` in `sprites/registry.py`.
