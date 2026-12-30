extends Node3D

@onready var _camera: Camera3D = $Camera3D
@onready var _wind: WindController = $WindController
@onready var _key_light: DirectionalLight3D = $DirectionalLight3D
@onready var _fill_light: DirectionalLight3D = $FillLight
@onready var _world_env: WorldEnvironment = $WorldEnvironment

var _orbit_yaw: float = 0.28
var _orbit_pitch: float = -0.18
var _orbit_dist: float = 6.8
var _orbit_target: Vector3 = Vector3(0.0, 1.45, -1.2)
var _dragging: bool = false

var _anim_players: Dictionary = {}
var _spring_count: int = 0
var _lantern_pivots: Array[Node3D] = []
var _lantern_lights: Array[OmniLight3D] = []
var _lantern_mats: Array[StandardMaterial3D] = []
var _is_night: bool = false
var _time_acc: float = 0.0

func _ready() -> void:
	_build_hud()
	_spawn_showcase_models()
	set_time_of_day(false)
	_update_camera()
	if OS.get_cmdline_user_args().has("--capture-preview"):
		_capture_preview_and_quit()

func _process(delta: float) -> void:
	_time_acc += delta
	var w_str: float = _wind.wind_strength
	var w_spd: float = _wind.wind_speed
	var w_dir: Vector3 = _wind.get_wind_direction()
	for i in range(_lantern_pivots.size()):
		var p: Node3D = _lantern_pivots[i]
		if is_instance_valid(p):
			var sway: float = sin(_time_acc * w_spd * 1.8 + float(i) * 1.3) * 0.07 * w_str
			p.rotation.z = -w_dir.x * (0.06 * w_str + sway)
			p.rotation.x = w_dir.z * (0.06 * w_str + sway * 0.7)
	if _is_night:
		for i in range(_lantern_lights.size()):
			var l: OmniLight3D = _lantern_lights[i]
			if is_instance_valid(l):
				l.light_energy = 1.85 + 0.12 * sin(_time_acc * 9.5 + float(i) * 2.1) + 0.07 * cos(_time_acc * 15.0)

func _capture_preview_and_quit() -> void:
	set_time_of_day(false)
	for i in range(4):
		await get_tree().process_frame
	var day_img := get_viewport().get_texture().get_image()
	if day_img != null:
		day_img.save_png("res://day_check.png")
		print("DAY_SAVED=res://day_check.png")
	set_time_of_day(true)
	for i in range(4):
		await get_tree().process_frame
	var night_img := get_viewport().get_texture().get_image()
	if night_img != null:
		night_img.save_png("res://night_check.png")
		print("NIGHT_SAVED=res://night_check.png")
	_orbit_yaw = 0.14
	_orbit_pitch = -0.05
	_focus_camera(Vector3(0.0, 2.10, -1.40), 2.5)
	for i in range(3):
		await get_tree().process_frame
	var close_img := get_viewport().get_texture().get_image()
	if close_img != null:
		close_img.save_png("res://lantern_closeup.png")
		print("CLOSEUP_SAVED=res://lantern_closeup.png")
	get_tree().quit(0)

func set_time_of_day(night: bool) -> void:
	_is_night = night
	var env: Environment = _world_env.environment
	var sky_mat: ProceduralSkyMaterial = (env.sky.sky_material as ProceduralSkyMaterial) if env != null and env.sky != null else null
	if night:
		_key_light.light_color = Color(0.56, 0.70, 1.0, 1.0)
		_key_light.light_energy = 0.26
		_fill_light.light_color = Color(0.28, 0.36, 0.55, 1.0)
		_fill_light.light_energy = 0.06
		if env != null:
			env.tonemap_exposure = 0.95
			env.ambient_light_energy = 0.15
			env.glow_enabled = true
			env.glow_hdr_threshold = 1.35
			env.glow_intensity = 0.25
			env.glow_bloom = 0.06
		if sky_mat != null:
			sky_mat.sky_top_color = Color(0.018, 0.032, 0.075, 1.0)
			sky_mat.sky_horizon_color = Color(0.045, 0.070, 0.130, 1.0)
			sky_mat.ground_bottom_color = Color(0.02, 0.02, 0.03, 1.0)
			sky_mat.ground_horizon_color = Color(0.04, 0.05, 0.08, 1.0)
		for m in _lantern_mats:
			m.emission_energy_multiplier = 1.35
		for l in _lantern_lights:
			l.light_energy = 1.85
	else:
		_key_light.light_color = Color(1.0, 0.96, 0.90, 1.0)
		_key_light.light_energy = 0.90
		_fill_light.light_color = Color(0.84, 0.90, 1.0, 1.0)
		_fill_light.light_energy = 0.25
		if env != null:
			env.tonemap_exposure = 0.80
			env.ambient_light_energy = 0.35
			env.glow_enabled = false
		if sky_mat != null:
			sky_mat.sky_top_color = Color(0.36, 0.56, 0.82, 1.0)
			sky_mat.sky_horizon_color = Color(0.75, 0.82, 0.90, 1.0)
			sky_mat.ground_bottom_color = Color(0.30, 0.28, 0.24, 1.0)
			sky_mat.ground_horizon_color = Color(0.58, 0.56, 0.52, 1.0)
		for m in _lantern_mats:
			m.emission_energy_multiplier = 0.0
		for l in _lantern_lights:
			l.light_energy = 0.0

func _spawn_showcase_models() -> void:
	var leaves_shader := load("res://shaders/wind_leaves.gdshader") as Shader
	var cloth_shader := load("res://shaders/wind_cloth.gdshader") as Shader
	var fur_shader := load("res://shaders/wind_fur_hair.gdshader") as Shader

	# 0. Northern Song House + Two Doorway Lanterns
	var house_pos := Vector3(0.0, 0.0, -3.6)
	if ResourceLoader.exists("res://assets/song_house.glb"):
		_instantiate_glb("res://assets/song_house.glb", house_pos, 0.0, 1.0)
		_attach_door_lanterns(house_pos)

	# 1. Open-Source Broadleaf Tree (leaves + branches + trunk)
	var tree_node := _instantiate_glb("res://assets/tree_opensource.glb", Vector3(-4.4, 0.0, -1.6), 0.0, 1.0)
	if tree_node != null:
		_apply_tree_wind_shader(tree_node, leaves_shader, 5.5)

	# 2. Optional Grass Tufts near tree
	if ResourceLoader.exists("res://assets/Foliage_Grass_01.glb"):
		var grass_offsets: Array[Vector3] = [
			Vector3(-3.4, 0.0, -0.8),
			Vector3(-4.8, 0.0, -0.9),
			Vector3(-3.8, 0.0, -2.5),
		]
		for gpos in grass_offsets:
			var grass := _instantiate_glb("res://assets/Foliage_Grass_01.glb", gpos, randf() * TAU, 1.0)
			if grass != null:
				_apply_tree_wind_shader(grass, leaves_shader, 0.8)

	# 3. Song Commoner (1.65m tall)
	var commoner := _instantiate_glb("res://assets/song_tpose_mixamo.glb", Vector3(-0.65, 0.0, 0.35), 0.25, 1.0)
	if commoner != null:
		_setup_animations(commoner, "commoner", "Idle")
		_apply_surface_wind_shader(commoner, cloth_shader, 1.65, 0.0)

	# 4. Tibetan Yak (1.55m shoulder height)
	var yak := _instantiate_glb("res://assets/yak_hunyuan_rigged.glb", Vector3(2.2, 0.0, -0.2), -0.45, 1.0)
	if yak != null:
		_setup_animations(yak, "yak", "Idle")
		_apply_surface_wind_shader(yak, fur_shader, 1.55, 0.012)
		_attach_spring_chains(yak, [
			["Tail_01", "Tail_06"],
			["Skirt_L_01", "Skirt_L_02"],
			["Skirt_R_01", "Skirt_R_02"],
		])

	# 5. Northern Song Mouse (auto-measured AABB -> 0.11m real height)
	var mouse := _instantiate_glb("res://assets/mouse_rigged.glb", Vector3(0.42, 0.0, 0.95), -0.35, 1.0)
	if mouse != null:
		_scale_to_real_height(mouse, 0.11)
		_setup_animations(mouse, "mouse", "Idle")
		_apply_surface_wind_shader(mouse, fur_shader, 0.11, 0.002)
		_attach_spring_chains(mouse, [["Tail_01", "Tail_06"]])

func _scale_to_real_height(inst: Node3D, target_height_m: float) -> void:
	var min_y: float = INF
	var max_y: float = -INF
	for mi in _find_all_by_class(inst, "MeshInstance3D"):
		var mesh_inst := mi as MeshInstance3D
		if mesh_inst == null or mesh_inst.mesh == null:
			continue
		var aabb: AABB = mesh_inst.get_aabb()
		min_y = minf(min_y, aabb.position.y)
		max_y = maxf(max_y, aabb.position.y + aabb.size.y)
	if max_y > min_y and min_y < INF:
		var raw_h: float = max_y - min_y
		inst.scale = Vector3.ONE * (target_height_m / raw_h)

func _attach_door_lanterns(house_pos: Vector3) -> void:
	var wood_mat := StandardMaterial3D.new()
	wood_mat.albedo_color = Color(0.18, 0.11, 0.07, 1.0)
	wood_mat.roughness = 0.85

	var lantern_packed := ResourceLoader.load("res://assets/chinese_lantern.glb") as PackedScene

	for side_x in [-0.72, 0.72]:
		var bracket := MeshInstance3D.new()
		var b_mesh := BoxMesh.new()
		b_mesh.size = Vector3(0.045, 0.045, 0.34)
		bracket.mesh = b_mesh
		bracket.material_override = wood_mat
		bracket.position = Vector3(house_pos.x + side_x, 2.38, house_pos.z + 2.05)
		add_child(bracket)

		var pivot := Node3D.new()
		pivot.position = Vector3(house_pos.x + side_x, 2.36, house_pos.z + 2.20)
		add_child(pivot)
		_lantern_pivots.append(pivot)

		if lantern_packed != null:
			var lantern_inst := lantern_packed.instantiate() as Node3D
			if lantern_inst != null:
				pivot.add_child(lantern_inst)
				for mi in _find_all_by_class(lantern_inst, "MeshInstance3D"):
					var mesh_inst := mi as MeshInstance3D
					if mesh_inst == null or mesh_inst.mesh == null:
						continue
					mesh_inst.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
					var mname := mesh_inst.name.to_lower()
					if not mname.contains("glow"):
						continue
					for s_idx in range(mesh_inst.mesh.get_surface_count()):
						var mat := mesh_inst.get_active_material(s_idx)
						if mat is StandardMaterial3D:
							var dup := mat.duplicate() as StandardMaterial3D
							dup.emission_enabled = true
							dup.emission = Color(1.0, 0.36, 0.08, 1.0)
							if dup.albedo_texture != null:
								dup.emission_texture = dup.albedo_texture
								dup.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
							dup.emission_energy_multiplier = 0.0
							mesh_inst.set_surface_override_material(s_idx, dup)
							_lantern_mats.append(dup)

		var light := OmniLight3D.new()
		light.light_color = Color(1.0, 0.62, 0.24, 1.0)
		light.light_energy = 0.0
		light.omni_range = 6.5
		light.omni_attenuation = 1.65
		light.shadow_enabled = true
		light.shadow_bias = 0.06
		light.position = Vector3(0.0, -0.21, 0.0)
		pivot.add_child(light)
		_lantern_lights.append(light)

func _instantiate_glb(path: String, pos: Vector3, rot_y: float, uniform_scale: float) -> Node3D:
	var packed := ResourceLoader.load(path) as PackedScene
	if packed == null:
		push_warning("Failed to load GLB: " + path)
		return null
	var inst := packed.instantiate() as Node3D
	if inst == null:
		return null
	inst.position = pos
	inst.rotation.y = rot_y
	inst.scale = Vector3.ONE * uniform_scale
	add_child(inst)
	return inst

func _setup_animations(root: Node, key: String, default_anim: String) -> void:
	var ap := _find_first_by_class(root, "AnimationPlayer") as AnimationPlayer
	if ap == null:
		return
	for anim_name in ap.get_animation_list():
		var anim := ap.get_animation(anim_name)
		if anim != null:
			anim.loop_mode = Animation.LOOP_LINEAR
	_anim_players[key] = ap
	if ap.has_animation(default_anim):
		ap.play(default_anim)
	elif ap.get_animation_list().size() > 0:
		ap.play(ap.get_animation_list()[0])

func _apply_tree_wind_shader(root: Node, shader: Shader, height_val: float) -> void:
	if shader == null:
		return
	for mi in _find_all_by_class(root, "MeshInstance3D"):
		var mesh_inst := mi as MeshInstance3D
		if mesh_inst == null or mesh_inst.mesh == null:
			continue
		for s_idx in range(mesh_inst.mesh.get_surface_count()):
			var orig := mesh_inst.get_active_material(s_idx)
			var mat_name := (orig.resource_name if orig != null else "").to_lower()
			var is_leaf := mat_name.contains("leaf") or mat_name.contains("leaves") or mat_name.contains("grass") or mat_name.contains("foliage")
			var is_branch := mat_name.contains("branch")
			var sm := ShaderMaterial.new()
			sm.shader = shader
			sm.set_shader_parameter("model_height", height_val)
			sm.set_shader_parameter("leaf_flutter_weight", 1.0 if is_leaf else (0.35 if is_branch else 0.0))
			sm.set_shader_parameter("use_alpha_scissor", is_leaf)
			if orig is StandardMaterial3D:
				var std := orig as StandardMaterial3D
				sm.set_shader_parameter("albedo_color", std.albedo_color)
				sm.set_shader_parameter("roughness_val", std.roughness)
				if std.albedo_texture != null:
					sm.set_shader_parameter("albedo_tex", std.albedo_texture)
					sm.set_shader_parameter("use_albedo_tex", true)
				if std.normal_texture != null:
					sm.set_shader_parameter("normal_tex", std.normal_texture)
					sm.set_shader_parameter("use_normal_tex", true)
					sm.set_shader_parameter("normal_scale", std.normal_scale)
				if std.roughness_texture != null:
					sm.set_shader_parameter("roughness_tex", std.roughness_texture)
					sm.set_shader_parameter("use_roughness_tex", true)
			mesh_inst.set_surface_override_material(s_idx, sm)

func _apply_surface_wind_shader(root: Node, shader: Shader, height_val: float, fur_amp: float) -> void:
	if shader == null:
		return
	for mi in _find_all_by_class(root, "MeshInstance3D"):
		var mesh_inst := mi as MeshInstance3D
		if mesh_inst == null or mesh_inst.mesh == null:
			continue
		for s_idx in range(mesh_inst.mesh.get_surface_count()):
			var orig := mesh_inst.get_active_material(s_idx)
			var mat_name := (orig.resource_name if orig != null else "").to_lower()
			if fur_amp > 0.0:
				if not (mat_name.contains("material_0") or mat_name.contains("agouti") or mat_name.contains("caudal")):
					continue
			var sm := ShaderMaterial.new()
			sm.shader = shader
			sm.set_shader_parameter("model_height", height_val)
			if fur_amp > 0.0:
				sm.set_shader_parameter("fur_amplitude", fur_amp)
			if orig is StandardMaterial3D:
				var std := orig as StandardMaterial3D
				sm.set_shader_parameter("albedo_color", std.albedo_color)
				sm.set_shader_parameter("roughness_val", std.roughness)
				if std.albedo_texture != null:
					sm.set_shader_parameter("albedo_tex", std.albedo_texture)
					sm.set_shader_parameter("use_albedo_tex", true)
				if std.normal_texture != null:
					sm.set_shader_parameter("normal_tex", std.normal_texture)
					sm.set_shader_parameter("use_normal_tex", true)
					sm.set_shader_parameter("normal_scale", std.normal_scale)
				if std.roughness_texture != null:
					sm.set_shader_parameter("roughness_tex", std.roughness_texture)
					sm.set_shader_parameter("use_roughness_tex", true)
			mesh_inst.set_surface_override_material(s_idx, sm)

func _attach_spring_chains(root: Node, chains: Array) -> void:
	var skel := _find_first_by_class(root, "Skeleton3D") as Skeleton3D
	if skel == null:
		return
	var valid_chains: Array = []
	for pair in chains:
		if skel.find_bone(pair[0]) != -1 and skel.find_bone(pair[1]) != -1:
			valid_chains.append(pair)
	if valid_chains.is_empty():
		return
	var sim := SpringBoneSimulator3D.new()
	sim.set_setting_count(valid_chains.size())
	for i in range(valid_chains.size()):
		sim.set_root_bone_name(i, valid_chains[i][0])
		sim.set_end_bone_name(i, valid_chains[i][1])
		sim.set_stiffness(i, 0.35)
		sim.set_drag(i, 0.15)
		sim.set_gravity(i, 0.25)
	skel.add_child(sim)
	_wind.register_spring_simulator(sim)
	_spring_count += valid_chains.size()

func _find_first_by_class(root: Node, target_class: String) -> Node:
	if root.is_class(target_class):
		return root
	for child in root.get_children():
		var found := _find_first_by_class(child, target_class)
		if found != null:
			return found
	return null

func _find_all_by_class(root: Node, target_class: String) -> Array[Node]:
	var result: Array[Node] = []
	if root.is_class(target_class):
		result.append(root)
	for child in root.get_children():
		result.append_array(_find_all_by_class(child, target_class))
	return result

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_LEFT:
			_dragging = mb.pressed
		elif mb.button_index == MOUSE_BUTTON_WHEEL_UP and mb.pressed:
			_orbit_dist = maxf(0.35, _orbit_dist - 0.45)
			_update_camera()
		elif mb.button_index == MOUSE_BUTTON_WHEEL_DOWN and mb.pressed:
			_orbit_dist = minf(16.0, _orbit_dist + 0.45)
			_update_camera()
	elif event is InputEventMouseMotion and _dragging:
		var mm := event as InputEventMouseMotion
		_orbit_yaw -= mm.relative.x * 0.008
		_orbit_pitch = clampf(_orbit_pitch - mm.relative.y * 0.008, -1.2, 0.35)
		_update_camera()
	elif event is InputEventKey and event.pressed:
		var ke := event as InputEventKey
		if ke.keycode == KEY_0:
			_focus_camera(Vector3(0.0, 1.45, -1.2), 6.8)
		elif ke.keycode == KEY_1:
			_focus_camera(Vector3(-4.4, 2.2, -1.6), 5.5)
		elif ke.keycode == KEY_2:
			_focus_camera(Vector3(-0.65, 1.15, 0.35), 2.2)
		elif ke.keycode == KEY_3:
			_focus_camera(Vector3(2.2, 0.85, -0.2), 3.4)
		elif ke.keycode == KEY_4:
			_focus_camera(Vector3(0.42, 0.06, 0.95), 0.55)
		elif ke.keycode == KEY_5:
			_focus_camera(Vector3(0.0, 2.05, -1.40), 2.6)
		elif ke.keycode == KEY_N:
			set_time_of_day(not _is_night)

func _focus_camera(target: Vector3, dist: float) -> void:
	_orbit_target = target
	_orbit_dist = dist
	_update_camera()

func _update_camera() -> void:
	if _camera == null:
		return
	var offset := Vector3(
		cos(_orbit_pitch) * sin(_orbit_yaw),
		-sin(_orbit_pitch),
		cos(_orbit_pitch) * cos(_orbit_yaw)
	) * _orbit_dist
	_camera.position = _orbit_target + offset
	_camera.look_at(_orbit_target, Vector3.UP)

func _build_hud() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var panel := PanelContainer.new()
	panel.position = Vector2(14, 14)
	layer.add_child(panel)
	var vbox := VBoxContainer.new()
	panel.add_child(vbox)

	var title := Label.new()
	title.text = "Godot 4.8 昼夜光影与风场 (0全景 1树 2人 3牛 4鼠 5灯笼 N昼夜)"
	vbox.add_child(title)

	var top_row := HBoxContainer.new()
	vbox.add_child(top_row)
	for mode_item in [["白天", false], ["夜晚", true]]:
		var btn := Button.new()
		btn.text = mode_item[0]
		btn.pressed.connect(func() -> void:
			set_time_of_day(mode_item[1])
		)
		top_row.add_child(btn)
	for item in [["无风", 0.0, 0.8], ["微风", 0.75, 1.3], ["大风", 1.5, 2.1], ["狂风", 2.2, 2.8]]:
		var btn := Button.new()
		btn.text = item[0]
		btn.pressed.connect(func() -> void:
			_wind.set_wind_params(item[1], item[2], _wind.wind_angle_deg, _wind.wind_gust)
		)
		top_row.add_child(btn)

	var anim_row := HBoxContainer.new()
	vbox.add_child(anim_row)
	for pair in [["yak", "KneelDrink", "牦牛跪饮"], ["yak", "Graze", "牦牛吃草"], ["commoner", "Waving", "人物挥手"], ["mouse", "Eat", "老鼠捧食"]]:
		var btn := Button.new()
		btn.text = pair[2]
		btn.pressed.connect(func() -> void:
			var ap: AnimationPlayer = _anim_players.get(pair[0], null)
			if ap != null and ap.has_animation(pair[1]):
				ap.play(pair[1])
		)
		anim_row.add_child(btn)
