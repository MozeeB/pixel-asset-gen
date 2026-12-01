# Simplify the codebase, improve its architecture and asset generation

**Status:** Approval waived by user (2026-12-01): "must polish like that if not dont stop until same". Covers criteria 17 to 29.

## Overview
The generator works, but it has dead code, a Python-version crash, and noisy comments and docs. It also leaves the Godot side to hand-build `SpriteFrames` in five GDScript files. This change cleans the code, restructures it, and adds a Godot export so assets import with no glue code. Output pixels must not change.

## Acceptance Criteria
1. Cleanup: no em dashes or en dashes remain in `*.py`, `*.md`, `*.gd`. No `# ====` or `# ----` banner comments remain. Comments that restate the code are removed.
2. Cleanup: `pyflakes` reports zero issues for `generate_assets.py`, `engine/`, `sprites/` (unused imports, unused variables, the undefined `Image` in `sprites/enemies.py`, placeholder-less f-strings).
3. Cleanup: Python 3.10+ is required. `generate_assets.py` checks the version first and exits with a clear message on older Pythons (no traceback).
4. Cleanup: the helpers `_apply_flash`, `_shade_and_outline`, `_finalize` that are duplicated across sprite modules live once in `engine/` and are imported.
5. No regression: for seed 0 and no hue shift, every generated PNG is byte-identical before and after the change (checked by a hash manifest). Exception: the PNGs changed on purpose by criterion 17.
6. Speed: measured baseline on 2026-12-01 is 0.96 s for a full default run and 1.04 s with `--gif`. The restructure must not make either slower than 1.5 s. No parallelism and no cache are added (nothing to gain at this size).
7. Deterministic: two runs with the same flags give identical PNG hashes (verified on the baseline).
8. Godot export: `--godot` writes one `.tres` `SpriteFrames` resource per animated asset, using the existing frame timing, loop flag, and 1x PNG sheets. The sample project loads them and the hand-built `SpriteFrames` code in `godot-sample/scripts/*.gd` is removed.
9. Contact sheet: `--preview` writes one `preview/contact_sheet.png` showing every asset's first frame with its name, so output can be reviewed at a glance.
10. Tests: a `tests/` folder covers palette shading, `SpriteSheet` metadata, hue shift, filters, and the byte-identical check from criterion 5. All pass.
11. Docs: README.md is already simplified (330 to 82 lines). CLAUDE.md and GUIDE.md are shrunk the same way: duplicated command lists removed, CLAUDE.md keeps only structure and conventions, GUIDE.md keeps architecture and how to add assets. All three document the new flags and have no em/en dashes.
12. `sprites/weapons.py` and `sprites/buildings.py` are each split into a package whose `generate_all()` import path is unchanged. No file is over 800 lines.

13. Architecture: a single `Category` record (key, label, output folder, sprite type, `generate`) in `sprites/registry.py` replaces `CATEGORIES`, `GENERATORS`, `create_dirs`, `cat_dirs` and `cat_sprite_types`. Adding a category means one new `sprites/<name>.py` and one registry line.
14. Architecture: a new `pipeline/` package holds `build.py` (generate and filter), `save.py` (PNG, GIF, sheets, atlas), `godot.py`, `preview.py` and `cli.py` (argument parsing, printing). `generate_assets.py` is a thin entry point of about 10 lines. No function is over 50 lines, including what is `main()` today.
15. Architecture: the terrain special cases (autotile folder, tileset metadata) and the items sub-folders move out of the main loop into per-category hooks on `Category`. The `sys.path.insert` hack is removed.
16. Architecture: `engine/` never imports from `sprites/` or `pipeline/`, and `sprites/` never imports from `pipeline/`. A test checks this.

17. No pure black (revision, 2026-12-01): shading never produces `(0, 0, 0)`. In `engine/palette.py`, one function computes the shadow tone for both `ShadedColor.from_base` and `shading_tiers`: shadow lightness is `max(l - drop, min(l, SHADOW_FLOOR))`, so a shadow is never darker than the floor and never lighter than its own base. `SHADOW_FLOOR` is a named constant with value 0.20 (the outline brown is 0.147, so shadows stay a little lighter than the outline).
18. No pure black, output: no generated 1x PNG has a pixel with alpha above 0 and RGB `(0, 0, 0)`. No palette tone is `(0, 0, 0)`. A test checks both, and the expected-failure marker on `test_no_pure_black_in_shadow` is removed.
19. Controlled change (corrected after measuring): the floor lifts every shadow tone below lightness 0.20, not only the pure black ones. Allowed differences from the old baseline: pixels that come from those shadow tones, and pixels derived from them (hit flash, recolor). Never allowed: a pixel getting darker, an alpha change, or a pixel moving. Measured: 127 of the 1x PNGs change (11047 pixels, 0 got darker, 0 alpha changes); 0 PNGs contain pure black afterwards. `tests/baseline_hashes.json` is regenerated.

20. Rename: `KR_OUTLINE` and `KR_OUTLINE_LIGHT` become `OUTLINE` and `OUTLINE_LIGHT` in code, tests and docs. No pixel changes from the rename alone.

30. TDD support (added on request): `pytest --cov` reports coverage for `engine`, `pipeline` and `sprites` and fails below 85% (configured in `.coveragerc`, so running a single test file still works). The test first workflow is documented in GUIDE.md and CLAUDE.md. CLI behavior is tested in-process.

## Inputs / Outputs
New flags: `--godot`, `--preview`.
New files: `<name>.tres` next to each animated asset, `preview/contact_sheet.png`.
Existing flags and output file names do not change.

## Data Schema
None. The `.tres` files follow Godot 4's text `SpriteFrames` format.

## Edge Cases
- A generator raises: report the asset name and error, exit non-zero, leave other categories' output intact.
- `--dry-run` and `--validate-only` never write files.
- `--godot` on a static sprite: skipped (no animation to describe).
- `--preview` with `--only`: the contact sheet shows only the selected assets.

## Non-Functional Requirements
- Pillow stays the only dependency (`tests/` may use `pytest`, dev only).
- Functions under 50 lines, files under 800 lines. `sprites/weapons.py` (1043) and `sprites/buildings.py` (943) are split to fit.
- Deterministic output (criterion 7).

## Out of Scope
- New art, new asset categories, or changes to the art style (criterion 17 only removes pure black from shadows).
- Unity or other engine exports.
- A GUI or web preview.
- Renaming the project into an installable package or adding `pyproject.toml` (chosen: registry plus `pipeline/`, not a full rename).
- Rewriting the Godot sample's gameplay.

## Open Questions
Resolved with the user: Godot export and contact sheet in scope; require Python 3.10+; split the two big files; shrink all three docs; architecture as registry plus `pipeline/` package.

Resolved earlier: criteria 6 and 7 (parallel workers, incremental cache) were approved on the belief that builds were slow. Measured: a full build takes about 1 second. Proposed change: drop them and the `--jobs`, `--force` flags and `cache.py` (done in this revision). If you want something else for "improve generating", say what (for example: more variants per asset, a `--watch` mode that rebuilds one asset on save, or better GIF previews).

## Assumptions
- "AI slop" means: em/en dashes, decorative banner comments, comments that restate the code, and over-long docs. Not code style choices like type hints.
- Byte-identical PNG output is the definition of "nothing broke".
- The `.venv/` created for baseline runs is gitignored (`.venv/` is already in `.gitignore`).
- Work stays on branch `refactor/simplify-and-improve-generation`; nothing is committed until you ask.
- Godot `.tres` paths are `res://<output folder name>/...`, so `--godot` output is meant to live in a folder called `assets` inside the Godot project.

## Implementation notes (2026-12-01)
- Bug found and fixed (test first): 33 sprites (29 weapons, 3 objects) never had an outline because `draw_outline_thick(img)` was called without using its return value. 33 PNGs in the classic look changed (baseline regenerated).
- Criterion 23 refined: the rim light lifts the first interior pixels next to an upper-left outline (not the outline itself). Criterion 24 refined: nearly every sprite reaches the bottom row of the 16x16 canvas, so the contact shadow only appears where there are free rows under the sprite.
- Two bugs found and fixed under the bug-fix rule, with tests: `--seed` was parsed but never reached any generator, and `--no-metadata` still wrote per-sprite JSON. Seed 0 and the default run are unchanged.
- Pure black fixed (criteria 17 to 20): see criterion 19 for what changed.
- Criterion 1, "comments that restate the code are removed", was only done for banners and dashes. A full comment review was not done.
- Metadata JSON versus HEAD: 49 JSON files differ in a default build. About 41 are `hitbox` values, which now ignore pixels fainter than alpha 128 (vivid shadows and glows, plus the outlines added to 33 sprites). The rest are timing fields (`frame_durations_ms`, `total_duration_ms`, `effective_fps`, `recommended_fps`) of the mirrored left-facing sheets and their parent files, because `DirectionalSprite.left` used to drop per-frame durations. That is an intentional fix, covered by `test_left_sheet_keeps_per_frame_durations`.
- Timing, interleaved on the same machine: original 1.28 to 1.36 s, new 1.24 to 1.33 s for a default run.

## Open Questions (revision)
None. Resolved with the user: `SHADOW_FLOOR` = 0.20; rename `KR_*` to `OUTLINE*`.

## Style polish (revision 2, draft 2026-12-01)
Goal: move the art toward a reference screenshot the user supplied (a vivid fantasy tower-defense scene). The reference is high resolution painted art, so only its palette, lighting and outline traits can carry over to 16x16 pixel sprites. No shapes, characters or assets from it are copied.

Traits seen in the reference:
- Saturated warm earth tones (terracotta, ochre) with complementary accents (teal, purple, green) and glowing lava (bright yellow core, orange rim).
- Heavy dark-brown outlines, with a second darker line inside the shapes.
- Light from the top left: bright rim on upper-left edges, shadow lower right.
- A soft contact shadow under every standing object.
- Ground with cobble or hex texture, and paths that are lighter than the ground with a darker border.

Conflicts with current rules: the docs and palette say "muted, grey-shifted". The reference is not muted.

Decisions (user, 2026-12-01): delivered as a new `--look vivid` flag, default output unchanged; all four traits (contact shadows, rim light, saturated accents with glow, cobble ground with path border); all 10 categories; done after the pure-black fix (criteria 17 to 20), as a separate step with its own baseline.

Acceptance criteria (numbering continues):
21. `--look classic|vivid`, default `classic`. `classic` output equals the baseline recorded after criteria 17 to 20 byte for byte. `--look` works together with `--hue-shift`, `--only`, `--types`, `--gif`, `--godot` and `--preview`. Order: hue shift first, then look.
22. Grade: `vivid` raises the mean HSL saturation of opaque pixels, over all 1x PNGs, by at least 25% compared with `classic`. No pixel is `(0, 0, 0)`. UI sprites get the grade only.
23. Rim light: in `vivid`, opaque pixels on the upper-left silhouette edge (upper-left neighbor transparent) are lighter than in `classic` by at least 0.10 lightness, for all categories except `ui` and `effects`. Checked on `slime`, `house_idle`, `tree_sway`, `sword`.
24. Contact shadow: in `vivid`, `player`, `enemies`, `npcs`, `objects` and `buildings` get a soft dark ellipse (alpha 60 to 120) in transparent pixels just under the lowest opaque row, only where the canvas has free room. Sprites that fill the full height are unchanged. Existing opaque pixels are never covered. Checked on `slime` and `house_idle`.
25. Glow: in `vivid`, `effects` get a 1px halo (alpha at most 90) in transparent pixels next to opaque ones, and the `lava` tile has a bright core (a pixel with lightness at least 0.75).
26. Cobble and path: in `vivid`, `stone` and `dirt` tiles carry a cobble pattern (at least 4 distinct tones, mortar darker than stone by at least 0.10 lightness), and autotile edge pixels are darker than the tile base by at least 0.10 lightness.
27. The look lives in `engine/look.py` as pure functions on images (no project imports besides `engine`). `pipeline` chooses and applies them. Asset count stays 186, base size stays 16x16, output stays deterministic, and a `vivid` build stays under 3 s.
28. Review aid: `--look vivid --preview` and `--look classic --preview` each write a contact sheet, so the two looks can be compared by eye. Docs describe `--look`.
29. Tests: one test per criterion 21 to 26 on the named assets, plus a determinism test for `vivid`.

Assumptions (style): shadows, rim light, glow and cobble are post-processing on finished frames, so they only recolor or add pixels and never move existing ones. Where a sprite has no free canvas room, no shadow is added. The look is judged by eye on the contact sheets in addition to the tests.
