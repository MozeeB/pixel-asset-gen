extends CharacterBody2D

const FramesLoader := preload("res://scripts/frames_loader.gd")
const PLAYER_DIR := "res://assets/characters/player/"
const PLAYER_STATES := ["idle", "walk", "run", "attack", "jump", "hit", "death"]
const PLAYER_DIRECTIONS := ["down", "up", "right", "left"]
const SPEED := 120.0
const RUN_SPEED := 200.0
const ATTACK_DURATION := 0.53

var current_direction := "down"
var is_attacking := false
var attack_timer := 0.0
var current_weapon_idx := 0

var weapons := [
	{"name": "sword", "slash_file": "weapon_sword_slash"},
	{"name": "axe", "slash_file": "weapon_axe_chop"},
	{"name": "mace", "slash_file": "weapon_mace_swing"},
	{"name": "spear", "slash_file": "weapon_spear_thrust"},
	{"name": "dagger", "slash_file": "weapon_dagger_stab"},
	{"name": "fire_sword", "slash_file": "weapon_fire_sword"},
	{"name": "bow", "slash_file": "weapon_bow_shoot"},
]

@onready var sprite: AnimatedSprite2D = $AnimatedSprite2D
@onready var weapon_sprite: AnimatedSprite2D = $WeaponSprite
@onready var held_weapon: Sprite2D = $HeldWeapon
@onready var camera: Camera2D = $Camera2D
@onready var weapon_label: Label = $WeaponLabel


func _ready() -> void:
	_setup_animations()
	_setup_weapon_animations()
	sprite.play("idle_down")
	_equip_weapon(0)


func _physics_process(delta: float) -> void:
	if is_attacking:
		attack_timer -= delta
		if attack_timer <= 0:
			is_attacking = false
			weapon_sprite.visible = false
			held_weapon.visible = true
		velocity = Vector2.ZERO
		move_and_slide()
		return

	var input := Vector2.ZERO
	input.x = Input.get_axis("ui_left", "ui_right")
	input.y = Input.get_axis("ui_up", "ui_down")

	if input != Vector2.ZERO:
		input = input.normalized()
		_update_direction(input)

	var is_running := Input.is_action_pressed("run")
	var speed := RUN_SPEED if is_running else SPEED
	velocity = input * speed

	if Input.is_action_just_pressed("next_weapon"):
		_equip_weapon((current_weapon_idx + 1) % weapons.size())
	elif Input.is_action_just_pressed("prev_weapon"):
		_equip_weapon((current_weapon_idx - 1 + weapons.size()) % weapons.size())

	if Input.is_action_just_pressed("attack"):
		_attack()
	elif input != Vector2.ZERO:
		var anim_prefix := "run_" if is_running else "walk_"
		sprite.play(anim_prefix + current_direction)
	else:
		sprite.play("idle_" + current_direction)

	move_and_slide()


func _update_direction(input: Vector2) -> void:
	if abs(input.x) > abs(input.y):
		current_direction = "right" if input.x > 0 else "left"
	else:
		current_direction = "down" if input.y > 0 else "up"


func _attack() -> void:
	is_attacking = true
	attack_timer = ATTACK_DURATION
	sprite.play("attack_" + current_direction)

	# Hide held weapon, show slash animation
	held_weapon.visible = false
	var weapon: Dictionary = weapons[current_weapon_idx]
	var anim_name: String = weapon["slash_file"]
	if weapon_sprite.sprite_frames and weapon_sprite.sprite_frames.has_animation(anim_name):
		weapon_sprite.visible = true
		weapon_sprite.play(anim_name)


func _equip_weapon(idx: int) -> void:
	current_weapon_idx = idx
	var weapon: Dictionary = weapons[idx]
	weapon_label.text = weapon["name"].replace("_", " ").capitalize()

	# Load static weapon texture for held display
	var static_path: String = "res://assets/weapons/weapon_" + weapon["name"] + ".png"
	if ResourceLoader.exists(static_path):
		held_weapon.texture = load(static_path)
		held_weapon.visible = true
	else:
		held_weapon.visible = false


func _setup_weapon_animations() -> void:
	var frames := FramesLoader.new_frames()
	for weapon: Dictionary in weapons:
		var anim_name: String = weapon["slash_file"]
		FramesLoader.add_animation(frames, "res://assets/weapons/" + anim_name + ".tres", anim_name)
	weapon_sprite.sprite_frames = frames
	weapon_sprite.visible = false


func _setup_animations() -> void:
	var frames := FramesLoader.new_frames()
	for state: String in PLAYER_STATES:
		for dir: String in PLAYER_DIRECTIONS:
			var suffix: String = "right_left" if dir == "left" else dir
			var path := "%splayer_%s_%s.tres" % [PLAYER_DIR, state, suffix]
			FramesLoader.add_animation(frames, path, "%s_%s" % [state, dir])
	sprite.sprite_frames = frames
	sprite.flip_h = false


func _process(_delta: float) -> void:
	sprite.flip_h = current_direction == "left"
	weapon_sprite.flip_h = current_direction == "left"
	held_weapon.flip_h = current_direction == "left"

	# Position weapon sprite (slash animation) relative to direction
	match current_direction:
		"right":
			weapon_sprite.position = Vector2(14, -8)
			held_weapon.position = Vector2(14, -4)
			held_weapon.rotation_degrees = -30.0
		"left":
			weapon_sprite.position = Vector2(-14, -8)
			held_weapon.position = Vector2(-14, -4)
			held_weapon.rotation_degrees = 30.0
		"down":
			weapon_sprite.position = Vector2(10, -2)
			held_weapon.position = Vector2(10, -2)
			held_weapon.rotation_degrees = -45.0
		"up":
			weapon_sprite.position = Vector2(-10, -14)
			held_weapon.position = Vector2(-10, -12)
			held_weapon.rotation_degrees = 45.0

	# Hide held weapon behind player when facing up
	if current_direction == "up":
		held_weapon.z_index = -1
	else:
		held_weapon.z_index = 1
