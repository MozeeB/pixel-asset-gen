# Godot 4.6 sample

A small game that uses every generated asset: a 50x40 tile world, a player with seven animation states and switchable weapons, wandering enemies, NPCs, buildings and effects. The view is 1280x720 at 1.5x camera zoom.

## Run it

```bash
# from the repo root: write assets and SpriteFrames straight into the project
python generate_assets.py --clean --godot --output godot-sample/assets
```

Open `godot-sample` in Godot 4.6 and run `scenes/world.tscn`. The folder must be named `assets` so the `res://assets/...` paths in the `.tres` files resolve.

## Controls

| Key | Action |
|-----|--------|
| Arrow keys | Move |
| Shift | Run |
| Space | Attack |
| Q / E | Previous / next weapon |

## How animations load

`scripts/frames_loader.gd` reads the generated `.tres` files and copies each animation into one `SpriteFrames` per node. Frame counts, speeds and loop flags come from the generator, so nothing is hardcoded here. If you change an animation in Python, regenerate with `--godot` and the sample follows.
