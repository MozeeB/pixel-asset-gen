# pixel-asset-gen

A Python script that draws 186 game sprites in code, in a cel-shaded style with thick warm outlines, muted colors. It writes sprite sheets, JSON metadata, a texture atlas and optional GIF previews. No hand-drawn art, and Pillow is the only dependency.

<p>
  <img src="preview/player_idle.gif" alt="Player idle" width="64">
  <img src="preview/slime.png" alt="Slime" height="64">
  <img src="preview/tree_sway.gif" alt="Tree" width="64">
  <img src="preview/fire.gif" alt="Fire" width="64">
  <img src="preview/castle_idle.gif" alt="Castle" width="64">
  <img src="preview/legendary_sword.png" alt="Sword" width="64">
</p>

## Setup

Needs Python 3.10 or newer. Run the tests with `pip install -r requirements-dev.txt && pytest`.

```bash
git clone https://github.com/MozeeB/pixel-asset-gen.git
cd pixel-asset-gen
pip install -r requirements.txt
python generate_assets.py
```

Output goes to `assets/`.

## Common commands

```bash
python generate_assets.py --list                           # what exists
python generate_assets.py --only enemies --types slime     # one asset
python generate_assets.py --grep fire --gif                # search, with GIF preview
python generate_assets.py --profile mobile --clean         # production build
python generate_assets.py --hue-shift 200 --output ./ice   # recolored variant
python generate_assets.py --look vivid --preview           # vivid look plus a contact sheet
```

## Options

| Flag | What it does |
|------|--------------|
| `--only a,b` | Categories to build |
| `--types a,b` | Assets to build, by name |
| `--exclude a,b` | Assets to skip |
| `--grep text` | Assets whose name contains the text |
| `--output DIR` | Output folder (default `assets/`) |
| `--scales 1,2,4` | Scale factors to export |
| `--profile mobile\|desktop` | Preset scales and atlas size |
| `--gif`, `--gif-scale N` | Export animated GIFs (default scale 4) |
| `--godot` | Write a Godot 4 SpriteFrames `.tres` next to each animated PNG |
| `--preview` | Write `preview/contact_sheet.png`, every asset in one image |
| `--no-atlas`, `--no-metadata` | Skip the atlas or the JSON |
| `--seed N` | Change the random seed |
| `--look classic\|vivid` | `vivid` adds saturated warm color, rim light, shadows, glow and cobble (default `classic`) |
| `--hue-shift DEG` | Rotate every color by this many degrees |
| `--list`, `--count`, `--info NAME` | Inspect assets |
| `--dry-run`, `--validate-only` | Check without writing files |
| `--clean` | First delete the generated folders of the categories being built (plus `atlas` and `preview`, only after a full build that makes them: `--no-atlas` keeps the old atlas, no `--preview` keeps the old preview). Only in a folder this tool created (see GUIDE.md), other files stay; it cannot be combined with `--types`, `--exclude` or `--grep` |
| `-v` | Show every scale variant in the log |

## Categories

| Key | Count | Contents |
|-----|-------|----------|
| `player` | 7 | 7 states, 4 directions each |
| `enemies` | 21 | slime, skeleton, bat, ghost, goblin |
| `npcs` | 4 | villager, merchant |
| `terrain` | 42 | 9 tiles, 32 autotile edges |
| `items` | 13 | weapons, potions, gems |
| `ui` | 13 | hearts, bars, buttons, inventory |
| `effects` | 24 | explosions, magic, particles |
| `objects` | 12 | rock, sky, leaf, tree, water, grass |
| `weapons` | 29 | melee, ranged, magic, shields |
| `buildings` | 21 | houses, castle, shops, windmill |

## Output

Each sprite produces `name.png`, `name_2x.png`, `name_4x.png` and `name.json` (frames, timing, hitbox, anchor, FPS). With `--gif` it also produces `name_4x.gif`, with `--godot` a `name.tres`. Output is the same every run for a given seed.

## Godot

`godot-sample/` is a Godot 4.6 project that loads the `.tres` files from `--godot`. See [godot-sample/README.md](godot-sample/README.md). The PNG sheets and JSON also work in other engines.

## More

[GUIDE.md](GUIDE.md) explains the code and how to add new assets. MIT license.
