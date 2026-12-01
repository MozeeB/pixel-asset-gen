extends CharacterBody2D

const FramesLoader := preload("res://scripts/frames_loader.gd")

@export var enemy_type: String = "slime"
@export var wander_speed: float = 30.0
@export var wander_range: float = 50.0

var start_pos: Vector2
var wander_target: Vector2
var wander_timer: float = 0.0
var has_animations := false

@onready var sprite: AnimatedSprite2D = $AnimatedSprite2D


func _ready() -> void:
	start_pos = global_position
	_setup_animations()
	if has_animations:
		sprite.play("idle")
	_pick_wander_target()


func _physics_process(delta: float) -> void:
	wander_timer -= delta
	if wander_timer <= 0:
		_pick_wander_target()

	var dir := (wander_target - global_position)
	if dir.length() < 5.0:
		_pick_wander_target()
		velocity = Vector2.ZERO
	else:
		velocity = dir.normalized() * wander_speed
		# Flip sprite based on movement direction
		if dir.x < 0:
			sprite.flip_h = true
		elif dir.x > 0:
			sprite.flip_h = false

	move_and_slide()


func _pick_wander_target() -> void:
	wander_target = start_pos + Vector2(
		randf_range(-wander_range, wander_range),
		randf_range(-wander_range, wander_range)
	)
	wander_timer = randf_range(1.5, 4.0)


func _setup_animations() -> void:
	var frames := FramesLoader.new_frames()
	var base := "res://assets/characters/enemies/" + enemy_type
	if FramesLoader.add_animation(frames, base + ".tres", "idle"):
		FramesLoader.add_animation(frames, base + "_hit.tres", "hit")
		FramesLoader.add_animation(frames, base + "_death.tres", "death")
		has_animations = true
	sprite.sprite_frames = frames


