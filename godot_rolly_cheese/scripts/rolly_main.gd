extends Node3D

const RollyPhysics = preload("res://scripts/rolly_physics.gd")
const RollyVisuals = preload("res://scripts/rolly_visuals.gd")
const RollyAudio = preload("res://scripts/rolly_audio.gd")

@onready var _camera: Camera3D = $Camera3D
@onready var _world_env: WorldEnvironment = $WorldEnvironment

var _phys := RollyPhysics.new()
var _audio: Node
var _world_root: Node3D
var _player_root: Node3D
var _wheel_node: Node3D
var _mouse_node: Node3D
var _mouse_skel: Skeleton3D
var _bone_idx: Dictionary = {}
var _bone_rest_q: Dictionary = {}
var _bone_rest_p: Dictionary = {}
var _shadow_disc: MeshInstance3D
var _particles: GPUParticles3D

var _plat_nodes: Array[Dictionary] = []
var _cp_flags: Dictionary = {}
var _prev_jump_held := false
var _cam_yaw_off: float = 0.0
var _cam_pitch: float = 0.38
var _cam_dist: float = 8.4
var _cam_dragging: bool = false

var _hud_info: Label
var _charge_bar: ProgressBar
var _stage_row: HBoxContainer
var _tune_panel: PanelContainer
var _build_panel: PanelContainer

func _ready() -> void:
	_audio = RollyAudio.new()
	add_child(_audio)
	_phys.evt_jump.connect(func(r: float) -> void:
		_audio.play_jump(r); _emit_burst(Color(1.0, 0.92, 0.45)))
	_phys.evt_land.connect(func(inten: float) -> void:
		_audio.play_land(inten); _emit_burst(Color(0.85, 0.85, 0.85)))
	_phys.evt_boost.connect(func() -> void:
		_audio.play_boost(); _emit_burst(Color(0.35, 0.92, 1.0)))
	_phys.evt_checkpoint.connect(func(cp_id: int) -> void:
		_audio.play_checkpoint()
		if _cp_flags.has(cp_id):
			var fm: StandardMaterial3D = _cp_flags[cp_id]
			fm.albedo_color = Color(0.21, 0.93, 0.58)
			fm.emission = Color(0.05, 0.45, 0.28)
		_emit_burst(Color(0.21, 0.93, 0.58)))
	_phys.evt_fall.connect(func() -> void: _audio.play_fall())
	_phys.evt_victory.connect(func() -> void:
		_audio.play_victory(); _emit_burst(Color(1.0, 0.85, 0.2)))

	_build_hud()
	_build_player()
	load_world("sky")
	if OS.get_cmdline_user_args().has("--capture-preview"):
		_capture_preview_and_quit()

func _capture_preview_and_quit() -> void:
	for pair in [["sky", "res://rolly_sky.png", "ROLLY_SKY_SAVED"], ["sewer", "res://rolly_sewer.png", "ROLLY_SEWER_SAVED"], ["park", "res://rolly_park.png", "ROLLY_PARK_SAVED"]]:
		load_world(pair[0])
		for i in range(4):
			await get_tree().process_frame
		var img := get_viewport().get_texture().get_image()
		if img != null:
			img.save_png(pair[1])
			print("%s=%s" % [pair[2], pair[1]])
	get_tree().quit(0)

func _build_player() -> void:
	_player_root = Node3D.new()
	add_child(_player_root)

	if ResourceLoader.exists("res://assets/rolly_mouse.glb"):
		var packed := ResourceLoader.load("res://assets/rolly_mouse.glb") as PackedScene
		if packed != null:
			_mouse_node = packed.instantiate() as Node3D
			if _mouse_node != null:
				_scale_to_height(_mouse_node, 0.55)
				_mouse_node.rotation.y = 0.0
				_player_root.add_child(_mouse_node)
				_init_mouse_skeleton()

	_shadow_disc = MeshInstance3D.new()
	var dm := CylinderMesh.new(); dm.top_radius = 0.55; dm.bottom_radius = 0.55; dm.height = 0.02
	_shadow_disc.mesh = dm
	var sm := StandardMaterial3D.new(); sm.albedo_color = Color(0.0, 0.0, 0.0, 0.35)
	sm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; sm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_shadow_disc.material_override = sm
	_shadow_disc.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_shadow_disc)

	_particles = GPUParticles3D.new()
	_particles.emitting = false; _particles.one_shot = true; _particles.explosiveness = 0.9; _particles.amount = 18; _particles.lifetime = 0.45
	var pm := ParticleProcessMaterial.new()
	pm.direction = Vector3(0, 1, 0); pm.spread = 70.0; pm.initial_velocity_min = 2.0; pm.initial_velocity_max = 5.0; pm.gravity = Vector3(0, -9.8, 0)
	_particles.process_material = pm
	var bm := BoxMesh.new(); bm.size = Vector3(0.08, 0.08, 0.08)
	_particles.draw_pass_1 = bm
	add_child(_particles)

	_apply_wheel_visual()

func _emit_burst(col: Color) -> void:
	if _particles == null: return
	_particles.position = _phys.pos - Vector3(0, _phys.wheel()["radius"] * 0.7, 0)
	var m := StandardMaterial3D.new(); m.albedo_color = col; m.emission_enabled = true; m.emission = col
	_particles.material_override = m
	_particles.restart(); _particles.emitting = true

func _apply_wheel_visual() -> void:
	var w := _phys.wheel()
	if _wheel_node != null:
		_wheel_node.queue_free()
		_wheel_node = null
	var wpath := "res://assets/wheel_%s.glb" % _phys.wheel_key
	if ResourceLoader.exists(wpath):
		var packed := ResourceLoader.load(wpath) as PackedScene
		if packed != null:
			_wheel_node = packed.instantiate() as Node3D
	if _wheel_node == null:
		_wheel_node = RollyVisuals.build_wheel_node(_phys.wheel_key, w)
	_player_root.add_child(_wheel_node)
	if _mouse_node != null:
		_mouse_node.position = Vector3(0.0, float(w["radius"]) - 0.02, 0.0)

func load_world(wid: String) -> void:
	_phys.load_world(wid)
	var wd: Dictionary = RollyPhysics.WORLDS[wid]
	if _world_root != null:
		_world_root.queue_free()
	_plat_nodes.clear()
	_cp_flags.clear()

	var glb_path := "res://assets/world_%s.glb" % wid
	if ResourceLoader.exists(glb_path):
		var packed := ResourceLoader.load(glb_path) as PackedScene
		if packed != null:
			_world_root = packed.instantiate() as Node3D
	if _world_root == null:
		_world_root = Node3D.new()
		RollyVisuals.build_world_backdrop(_world_root, wid)
	add_child(_world_root)

	var env := _world_env.environment
	if env != null and env.sky != null and env.sky.sky_material is ProceduralSkyMaterial:
		var sm := env.sky.sky_material as ProceduralSkyMaterial
		sm.sky_top_color = wd["sky_top"]
		sm.sky_horizon_color = wd["sky_hor"]
		env.ambient_light_energy = 0.36 if wid == "sewer" else 0.24

	for p in _phys.platforms:
		if p["type"] == "moving":
			var mnode := _world_root.find_child(p["id"], true, false) as Node3D
			if mnode != null:
				_plat_nodes.append({"p": p, "root": mnode})

	_apply_wheel_visual()
	if _stage_row != null:
		_stage_row.visible = (wid == "sky")
	_sync_visuals(1.0)

func _physics_process(delta: float) -> void:
	var fwd := (1.0 if Input.is_key_pressed(KEY_W) else 0.0) - (1.0 if Input.is_key_pressed(KEY_S) else 0.0)
	var steer := (1.0 if Input.is_key_pressed(KEY_A) else 0.0) - (1.0 if Input.is_key_pressed(KEY_D) else 0.0)
	var brake := Input.is_key_pressed(KEY_SHIFT)
	var j_held := Input.is_key_pressed(KEY_SPACE)
	var j_pressed := j_held and not _prev_jump_held
	var j_released := not j_held and _prev_jump_held
	_prev_jump_held = j_held

	_phys.step(delta, fwd, steer, brake, j_held, j_pressed, j_released)
	_animate_mouse_skeleton(steer, Input.is_key_pressed(KEY_A), Input.is_key_pressed(KEY_D))
	_sync_visuals(delta)

func _sync_visuals(delta: float) -> void:
	for item in _plat_nodes:
		var p: Dictionary = item["p"]
		var mroot: Node3D = item["root"]
		if p["type"] == "moving" and is_instance_valid(mroot):
			mroot.position = p["cur_pos"]

	var sq := _phys.squash
	_player_root.position = _phys.pos - Vector3(0.0, sq * 0.14, 0.0)
	_player_root.rotation = Vector3(_phys.tilt_x * 0.28, _phys.heading, _phys.tilt_z * 0.35)
	_player_root.scale = Vector3(1.0 + sq * 0.18, 1.0 - sq * 0.24, 1.0 + sq * 0.18)
	if _wheel_node != null:
		_wheel_node.rotation.x = _phys.roll_angle

	if _shadow_disc != null:
		_shadow_disc.visible = _phys.grounded
		_shadow_disc.position = Vector3(_phys.pos.x, _phys.pos.y - float(_phys.wheel()["radius"]) + 0.02, _phys.pos.z)

	if _camera != null:
		var yaw := _phys.heading + _cam_yaw_off
		var horiz := cos(_cam_pitch) * _cam_dist
		var vert := sin(_cam_pitch) * _cam_dist
		var target := _phys.pos + Vector3(sin(yaw) * horiz, vert + 0.5, cos(yaw) * horiz)
		_camera.position = _camera.position.lerp(target, clampf(delta * 10.5, 0.0, 1.0))
		_camera.look_at(_phys.pos + Vector3(0.0, 0.55, 0.0), Vector3.UP)

	if _hud_info != null:
		var win_txt := "  🎉 通关成功！" if _phys.won else ""
		_hud_info.text = "Rolly Cheese · %s | 轮子: %s | 用时: %.1fs | 掉落: %d%s" % [RollyPhysics.WORLDS[_phys.world_id]["name"], _phys.wheel()["name"], _phys.sim_time, _phys.falls, win_txt]
	if _charge_bar != null:
		_charge_bar.value = _phys.charge_ratio * 100.0

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_LEFT or mb.button_index == MOUSE_BUTTON_RIGHT:
			_cam_dragging = mb.pressed
		elif mb.button_index == MOUSE_BUTTON_WHEEL_UP and mb.pressed:
			_cam_dist = clampf(_cam_dist - 0.6, 1.5, 18.0)
		elif mb.button_index == MOUSE_BUTTON_WHEEL_DOWN and mb.pressed:
			_cam_dist = clampf(_cam_dist + 0.6, 1.5, 18.0)
	elif event is InputEventMouseMotion and _cam_dragging:
		var mm := event as InputEventMouseMotion
		_cam_yaw_off -= mm.relative.x * 0.008
		_cam_pitch = clampf(_cam_pitch + mm.relative.y * 0.008, -0.25, 1.25)
	elif event is InputEventKey and event.pressed:
		var ke := event as InputEventKey
		if ke.keycode == KEY_R: _phys.reset_to_checkpoint()
		elif ke.keycode == KEY_C: _cam_yaw_off = 0.0; _cam_pitch = 0.38; _cam_dist = 8.4
		elif ke.keycode == KEY_1: _phys.set_wheel("cap"); _apply_wheel_visual()
		elif ke.keycode == KEY_2: _phys.set_wheel("pblid"); _apply_wheel_visual()
		elif ke.keycode == KEY_3: _phys.set_wheel("donut"); _apply_wheel_visual()
		elif ke.keycode == KEY_4: _phys.set_wheel("tin"); _apply_wheel_visual()
		elif ke.keycode == KEY_5: _phys.set_wheel("cheese"); _apply_wheel_visual()
		elif ke.keycode == KEY_M: _audio.set_muted(not _audio.muted)
		elif ke.keycode == KEY_P and _tune_panel != null: _tune_panel.visible = not _tune_panel.visible
		elif ke.keycode == KEY_B and _build_panel != null: _build_panel.visible = not _build_panel.visible

func _build_hud() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var panel := PanelContainer.new(); panel.position = Vector2(14, 14)
	layer.add_child(panel)
	var vbox := VBoxContainer.new(); panel.add_child(vbox)
	_hud_info = Label.new(); vbox.add_child(_hud_info)

	var row := HBoxContainer.new(); vbox.add_child(row)
	for wid in ["sky", "sewer", "park"]:
		var btn := Button.new(); btn.text = RollyPhysics.WORLDS[wid]["name"]
		var w_id: String = wid
		btn.pressed.connect(func() -> void: load_world(w_id))
		row.add_child(btn)
	for pair in [["重生(R)", func(): _phys.reset_to_checkpoint()], ["调参(P)", func(): _tune_panel.visible = not _tune_panel.visible], ["建造(B)", func(): _build_panel.visible = not _build_panel.visible], ["静音(M)", func(): _audio.set_muted(not _audio.muted)]]:
		var b := Button.new(); b.text = pair[0]; b.pressed.connect(pair[1]); row.add_child(b)

	var wrow := HBoxContainer.new(); vbox.add_child(wrow)
	for wk in ["cap", "pblid", "donut", "tin", "cheese"]:
		var b := Button.new(); b.text = RollyPhysics.WHEEL_PRESETS[wk]["name"]
		var k: String = wk
		b.pressed.connect(func() -> void: _phys.set_wheel(k); _apply_wheel_visual())
		wrow.add_child(b)

	_stage_row = HBoxContainer.new(); vbox.add_child(_stage_row)
	for i in range(5):
		var b := Button.new(); b.text = "S%d" % (i + 1)
		var sid := i + 1
		b.pressed.connect(func() -> void: _phys.warp_to_stage(sid))
		_stage_row.add_child(b)

	_charge_bar = ProgressBar.new(); _charge_bar.custom_minimum_size = Vector2(360, 14); _charge_bar.show_percentage = false
	vbox.add_child(_charge_bar)

	# Physics Tuning Panel (P)
	_tune_panel = PanelContainer.new(); _tune_panel.position = Vector2(14, 165); _tune_panel.visible = false
	layer.add_child(_tune_panel)
	var tv := VBoxContainer.new(); _tune_panel.add_child(tv)
	var tl := Label.new(); tl.text = "物理参数实时微调"; tv.add_child(tl)
	for sp in [["重力", 14.0, 40.0, 26.0, func(v: float): _phys.cfg_gravity = v], ["极速倍率", 0.5, 2.0, 1.0, func(v: float): _phys.cfg_speed_scale = v], ["跳跃倍率", 0.5, 2.0, 1.0, func(v: float): _phys.cfg_jump_scale = v]]:
		var h := HBoxContainer.new(); tv.add_child(h)
		var lb := Label.new(); lb.text = sp[0]; lb.custom_minimum_size.x = 70; h.add_child(lb)
		var sl := HSlider.new(); sl.min_value = sp[1]; sl.max_value = sp[2]; sl.step = 0.05; sl.value = sp[3]; sl.custom_minimum_size.x = 140
		sl.value_changed.connect(sp[4]); h.add_child(sl)

	# Build Mode Panel (B)
	_build_panel = PanelContainer.new(); _build_panel.position = Vector2(14, 165); _build_panel.visible = false
	layer.add_child(_build_panel)
	var bv := VBoxContainer.new(); _build_panel.add_child(bv)
	var bl := Label.new(); bl.text = "关卡建造模式 (在前方生成平台)"; bv.add_child(bl)
	for bp in [["木栈道", "box", "wood_yellow_trim", [3.2, 0.5, 4.8]], ["黄色斜坡", "ramp", "ramp_yellow", [3.0, 0.5, 5.2]], ["蒸汽跳台", "boost", "steam", [1.8, 0.25, 1.8]]]:
		var btn := Button.new(); btn.text = "+ " + bp[0]
		var spec: Array = bp
		btn.pressed.connect(func() -> void:
			var fx := -sin(_phys.heading); var fz := -cos(_phys.heading)
			var ppos := _phys.pos + Vector3(fx * 4.5, -0.5, fz * 4.5)
			var pd := {"id": "custom_%d" % _phys.platforms.size(), "stage": _phys.current_stage, "type": spec[1], "pos": [ppos.x, ppos.y, ppos.z], "cur_pos": ppos, "base_pos": ppos, "delta": Vector3.ZERO, "size": spec[3], "mat": spec[2], "slope": 0.36, "boost": 16.5}
			_phys.platforms.append(pd)
			var res := RollyVisuals.build_platform_node(pd)
			_world_root.add_child(res["root"])
			_plat_nodes.append({"p": pd, "res": res})
		)
		bv.add_child(btn)

func _init_mouse_skeleton() -> void:
	for n in _find_all_by_class(_mouse_node, "Skeleton3D"):
		_mouse_skel = n as Skeleton3D
		break
	if _mouse_skel == null:
		return
	for bname in ["Hips", "Chest", "Head", "EarL", "EarR", "LegL", "LegR", "ArmL", "ArmR", "Tail"]:
		var idx := _mouse_skel.find_bone(bname)
		if idx != -1:
			_bone_idx[bname] = idx
			var rest := _mouse_skel.get_bone_rest(idx)
			_bone_rest_q[bname] = rest.basis.get_rotation_quaternion()
			_bone_rest_p[bname] = rest.origin
	print("BONES_BOUND=", _bone_idx.size())

func _set_bone(bname: String, rx: float, ry: float, rz: float) -> void:
	if _mouse_skel == null or not _bone_idx.has(bname):
		return
	var q: Quaternion = _bone_rest_q[bname] * Quaternion.from_euler(Vector3(rx, ry, rz))
	_mouse_skel.set_bone_pose_rotation(_bone_idx[bname], q)

func _animate_mouse_skeleton(steer: float, left_foot: bool, right_foot: bool) -> void:
	if _mouse_skel == null or _bone_idx.is_empty():
		return
	var spd := Vector2(_phys.vel.x, _phys.vel.z).length()
	var run := clampf(spd / 7.0, 0.0, 1.0) if _phys.grounded else 0.0
	var stride := _phys.roll_angle * 2.2
	var q := _phys.charge_ratio
	var air := 0.0 if _phys.grounded else 1.0
	var clock := _phys.sim_time
	var bob := absf(sin(stride)) * 0.035 * run
	var pitch := _phys.tilt_x * 0.45
	var lean := _phys.tilt_z * 0.55
	var tremor := smoothstep(0.85, 1.0, q) * 0.06 * sin(clock * 81.0)

	if _bone_idx.has("Hips"):
		_mouse_skel.set_bone_pose_position(_bone_idx["Hips"], _bone_rest_p["Hips"] + Vector3(0.0, bob - 0.11 * q, 0.0))
	_set_bone("Hips", pitch - 0.55 * q, steer * 0.08, lean)
	_set_bone("Chest", -0.68 * q + 0.05 * run * absf(sin(stride)), 0.12 * run * sin(stride), lean * 0.35)
	_set_bone("Head", 0.82 * q + 0.12 * air + 0.03 * sin(clock * 3.0) * (1.0 - q), 0.25 * steer, lean * 0.4)
	_set_bone("EarL", 0.65 * q - 0.2 * air + 0.08 * run * sin(stride), 0.0, -0.22 * q + 0.12 * air)
	_set_bone("EarR", 0.65 * q - 0.2 * air - 0.08 * run * sin(stride), 0.0, 0.22 * q - 0.12 * air)

	var foot_l := (0.35 if (left_foot and not right_foot) else 0.0) + 0.75 * run * sin(stride)
	var foot_r := (0.35 if (right_foot and not left_foot) else 0.0) - 0.75 * run * sin(stride)
	_set_bone("LegL", -0.95 * q - 0.35 * air + foot_l, 0.0, 0.22 * q + 0.12 * air)
	_set_bone("LegR", -0.95 * q - 0.35 * air + foot_r, 0.0, -0.22 * q - 0.12 * air)

	var arm_bal := (-0.45 if (left_foot and not right_foot) else 0.0) + (0.45 if (right_foot and not left_foot) else 0.0)
	_set_bone("ArmL", 0.65 * q + 0.55 * run * cos(stride) - 0.4 * air, 0.0, 0.15 - 0.12 * q + 0.45 * air + arm_bal)
	_set_bone("ArmR", 0.65 * q - 0.55 * run * cos(stride) - 0.4 * air, 0.0, -0.15 + 0.12 * q - 0.45 * air + arm_bal)
	_set_bone("Tail", -1.35 * q - 0.25 * air, 0.25 * sin(clock * 5.0) * (1.0 - q) + tremor, 0.0)

func _scale_to_height(inst: Node3D, target_h: float) -> void:
	var min_y := INF; var max_y := -INF
	for mi in _find_all_by_class(inst, "MeshInstance3D"):
		var mesh_inst := mi as MeshInstance3D
		if mesh_inst != null and mesh_inst.mesh != null:
			var aabb := mesh_inst.get_aabb()
			min_y = minf(min_y, aabb.position.y); max_y = maxf(max_y, aabb.position.y + aabb.size.y)
	if max_y > min_y and min_y < INF:
		inst.scale = Vector3.ONE * (target_h / (max_y - min_y))

func _find_all_by_class(root: Node, target_class: String) -> Array[Node]:
	var res: Array[Node] = []
	if root.is_class(target_class): res.append(root)
	for c in root.get_children():
		res.append_array(_find_all_by_class(c, target_class))
	return res
