extends RefCounted
## Reads the SpriteFrames .tres files written by `python generate_assets.py --godot`.
## Frame counts, timing and looping come from the generated file, not from this project.


## A SpriteFrames with no animations (Godot adds an empty "default" one).
static func new_frames() -> SpriteFrames:
	var frames := SpriteFrames.new()
	frames.remove_animation("default")
	return frames


## Copy the animation stored in `tres_path` into `target` under `anim_name`.
## Returns false when the file does not exist.
static func add_animation(target: SpriteFrames, tres_path: String, anim_name: String) -> bool:
	if not ResourceLoader.exists(tres_path):
		push_warning("Missing SpriteFrames: %s (generate with --godot)" % tres_path)
		return false
	var source: SpriteFrames = load(tres_path)
	var source_name: StringName = source.get_animation_names()[0]
	target.add_animation(anim_name)
	target.set_animation_speed(anim_name, source.get_animation_speed(source_name))
	target.set_animation_loop(anim_name, source.get_animation_loop(source_name))
	for i in source.get_frame_count(source_name):
		target.add_frame(anim_name, source.get_frame_texture(source_name, i),
				source.get_frame_duration(source_name, i))
	return true


## A SpriteFrames holding one animation called `anim_name`, or null when the file is missing.
static func single(tres_path: String, anim_name: String = "default") -> SpriteFrames:
	var frames := new_frames()
	if not add_animation(frames, tres_path, anim_name):
		return null
	return frames
