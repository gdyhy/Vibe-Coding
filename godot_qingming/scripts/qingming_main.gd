extends Node3D

@onready var _camera: Camera3D = $Camera3D
@onready var _key_light: DirectionalLight3D = $DirectionalLight3D
@onready var _fill_light: DirectionalLight3D = $FillLight
@onready var _world_env: WorldEnvironment = $WorldEnvironment

const WATER_LEVEL: float = -0.26
const EYE_HEIGHT: float = 1.65

var _player_pos: Vector3 = Vector3(124.0, 0.0, 7.0)
var _yaw: float = 0.85
var _pitch: float = -0.15
var _dragging: bool = false
var _time_acc: float = 0.0
var _tod: String = "morning"
var _ink_amount: float = 0.42

var _lantern_pivots: Array[Node3D] = []
var _lantern_lights: Array[OmniLight3D] = []
var _lantern_mats: Array[StandardMaterial3D] = []
var _npcs: Array[Dictionary] = []
var _solids: Array[Dictionary] = []
var _active_npc_idx: int = -1
var _active_line_idx: int = 0

var _ink_rect: ColorRect
var _zone_label: Label
var _prompt_label: Label
var _dlg_panel: PanelContainer
var _dlg_speaker: Label
var _dlg_text: Label
var _dlg_btn: Button

const ZONES := [
	{"id": "1A", "name": "疏林浅汊", "min": 146.0, "max": 185.0, "pos": Vector3(173.0, 0.0, 1.5)},
	{"id": "1B", "name": "东郊茅舍", "min": 128.0, "max": 146.0, "pos": Vector3(137.0, 0.0, 2.5)},
	{"id": "1C", "name": "驮炭驴队与溪桥", "min": 104.0, "max": 128.0, "pos": Vector3(123.0, 0.0, 3.2)},
	{"id": "1D", "name": "郊村路市与小酒铺", "min": 85.0, "max": 104.0, "pos": Vector3(95.0, 0.0, 2.5)},
]

const NPC_DATA := [
	{
		"name": "柳老丈", "x": 176.0, "z": -1.3, "rot": 2.4,
		"lines": [
			{"text": "客官，且住脚！那边草色虽好，底下却是条浅汊。昨夜一阵雨，水把脚印儿都漫了。", "choice": "多谢老丈。往东京城里，打哪边走？"},
			{"text": "顺着这条土路往西。见了几间茅舍，便到了东郊村。再往前过座木桥，闻得酒香，路就宽啦。", "choice": "天才麻麻亮，路上怎的已有车辙？"},
			{"text": "头一拨是送菜的。城里人早起吃一碗热汤饼，那几茎青菜，三更天就得从地里拔出来哩。", "choice": "老丈也在此候人么？"},
			{"text": "候我那小孙儿。他替娘送柳条去了，答应给我捎个炊饼。你若见井旁有个小娘子，烦问一声，饼可曾买得？", "choice": "记下了。老丈少待，我这便去问。"},
		]
	},
	{
		"name": "柳二娘", "x": 139.0, "z": 1.5, "rot": -0.4,
		"lines": [
			{"text": "行路的客官，吃碗水么？井里刚提上来的，凉得很。我这厢有滚过的熟水，且暖暖肚肠。", "choice": "叨扰了。林边老丈托我问一声炊饼的事。"},
			{"text": "瞧我爹爹，旁的都忘了，独记得那张饼！孩子早从田埂上抄近道回去啦，还给他添了芝麻。", "choice": "方才听说送柳条，莫非城里也缺柳树？"},
			{"text": "清明时节，家家门上插柳。城里铺席多，哪好都去折街边的树？咱们剪些新枝，扎成小把儿，正好换几个钱。", "choice": "这一把嫩柳，倒也养活一家人。"},
			{"text": "可不是么！客官若往溪桥去，听见铜铃响，便让驮炭的先过。桥窄，驴儿一拧性子，谁也走不成。", "choice": "多谢二娘指点，告辞了。"},
		]
	},
	{
		"name": "石书生", "x": 120.0, "z": -1.55, "rot": 2.7,
		"lines": [
			{"text": "这位兄台请了！小生石子敬，正要过桥往汴京赴考，却见前头驴队正往桥上赶。", "choice": "石兄有礼。这溪桥窄，莫非也要等驴队先过？"},
			{"text": "头两驮送桥西酒铺，余下的才进城。前日掌柜捎话来，明说要硬炭，烧得久，还少烟。", "choice": "春日和暖，怎还用得许多炭？"},
			{"text": "你道只是烘手的？酒要烫，茶要煎，那一锅羊肉从五更炖到日头高，灶底下断不得火。", "choice": "驴背上两只筐，一边轻了可怎么好？"},
			{"text": "有眼力！上桥前先掂一掂，轻的那头添几块。宁可老汉多弯一回腰，莫教小灰在桥心打个趔趄。", "choice": "我且让开，您先牵它过桥。"},
			{"text": "借光，借光！过桥认准那面酒旗，向九娘讨碗热汤。只说小生随后就到，教她留一盏姜茶。", "choice": "一定把话带到。石兄慢行！"},
		]
	},
	{
		"name": "村店掌柜娘子·九娘", "x": 94.0, "z": 1.4, "rot": -0.3,
		"lines": [
			{"text": "客官里边坐！新蒸的馒头，热腾腾的羊汤。若还要赶路，吃盏姜茶也使得。", "choice": "先替桥边石伯讨一碗汤，他的炭就到了。"},
			{"text": "早给他留在灶边了，连葱花也没搁。他那口牙呀，偏吃不得葱白。客官从东边来，可见插柳的人家？", "choice": "见了。井边二娘还请我吃了碗熟水。"},
			{"text": "我门前这把柳便是她家的。清早那孩子拿来，攥着钱跑得飞快，说要趁炊饼还热，送去孝敬外翁。", "choice": "原来是这般！再往西，便是汴河了么？"},
			{"text": "往西走，听得橹声、号子声，便近河了。那里的船，有的从江南来，舱里装着新米，船头还养着鸡呢！", "choice": "听九娘一说，倒想去河岸瞧瞧。"},
			{"text": "且把这一盏吃尽再走。春风一吹，河上雾散，站在岸边望过去，满眼都是帆樯。那才是咱东京的好景致！", "choice": "谢过九娘。待我沿河看罢，再来吃茶。"},
		]
	},
]

func _channel(z: float) -> float:
	return 115.0 + 1.55 * sin(0.185 * z) * smoothstep(2.0, 10.0, absf(z))

func _bank(x: float, z: float) -> float:
	return absf(x - _channel(z)) - 0.28 * sin(0.83 * z) * smoothstep(2.0, 6.0, absf(z))

func _road_center(x: float) -> float:
	return (0.34 * sin(x * 0.29) + 0.21 * cos(x * 0.53)) * smoothstep(4.0, 9.0, absf(x - 115.0))

func _road_width(x: float) -> float:
	return 2.07 + 0.14 * sin(x * 0.86)

func height_at(x: float, z: float) -> float:
	var hump := (0.22 * sin(x * 0.54 + z * 0.26) + 0.13 * cos(z * 0.83) + 0.22 * sin(x * 0.13 - z * 0.47)) * smoothstep(3.0, 15.0, absf(z))
	var edge := smoothstep(80.0, 86.0, x) * (1.0 - smoothstep(184.0, 190.0, x)) * (1.0 - smoothstep(24.0, 33.0, absf(z)))
	return (-0.84 + (0.84 + hump) * smoothstep(2.13, 3.58, _bank(x, z))) * edge

func ground_at(x: float, z: float) -> float:
	var dx := absf(x - 115.0)
	if dx < 4.25 and absf(z) < 1.05:
		return 0.97 * (1.0 - pow(dx / 4.25, 2.0))
	return height_at(x, z)

func _ready() -> void:
	_build_hud()
	_build_terrain()
	_build_verge_grass()
	_build_water()
	_build_distant_mountains()
	_spawn_world_assets()
	set_time_of_day("morning")
	_player_pos.y = ground_at(_player_pos.x, _player_pos.z) + EYE_HEIGHT
	_update_camera()
	if OS.get_cmdline_user_args().has("--capture-preview"):
		_capture_preview_and_quit()

func _capture_preview_and_quit() -> void:
	_player_pos = Vector3(124.0, ground_at(124.0, 7.0) + 2.3, 7.0)
	_yaw = 0.82
	_pitch = -0.15
	_update_camera()
	set_time_of_day("morning")
	for i in range(4):
		await get_tree().process_frame
	var day_img := get_viewport().get_texture().get_image()
	if day_img != null:
		day_img.save_png("res://qingming_day.png")
		print("QINGMING_DAY_SAVED=res://qingming_day.png")

	set_time_of_day("night")
	for i in range(4):
		await get_tree().process_frame
	var night_img := get_viewport().get_texture().get_image()
	if night_img != null:
		night_img.save_png("res://qingming_night.png")
		print("QINGMING_NIGHT_SAVED=res://qingming_night.png")
	get_tree().quit(0)

func _build_terrain() -> void:
	var nx := 160
	var nz := 70
	var x0 := 80.0
	var x1 := 190.0
	var z0 := -35.0
	var z1 := 35.0

	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var verts := PackedVector3Array()
	var uvs := PackedVector2Array()
	verts.resize((nx + 1) * (nz + 1))
	uvs.resize((nx + 1) * (nz + 1))

	for j in range(nz + 1):
		var v_coord := float(j) / float(nz)
		var z := lerpf(z0, z1, v_coord)
		for i in range(nx + 1):
			var u_coord := float(i) / float(nx)
			var x := lerpf(x0, x1, u_coord)
			var y := height_at(x, z)
			var idx := j * (nx + 1) + i
			verts[idx] = Vector3(x, y, z)
			uvs[idx] = Vector2(u_coord, v_coord)

	for j in range(nz):
		for i in range(nx):
			var i0 := j * (nx + 1) + i
			var i1 := i0 + 1
			var i2 := i0 + (nx + 1)
			var i3 := i2 + 1
			st.set_uv(uvs[i0]); st.add_vertex(verts[i0])
			st.set_uv(uvs[i1]); st.add_vertex(verts[i1])
			st.set_uv(uvs[i2]); st.add_vertex(verts[i2])
			st.set_uv(uvs[i1]); st.add_vertex(verts[i1])
			st.set_uv(uvs[i3]); st.add_vertex(verts[i3])
			st.set_uv(uvs[i2]); st.add_vertex(verts[i2])

	st.generate_normals()
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	var tmat := StandardMaterial3D.new()
	if ResourceLoader.exists("res://assets/terrain_albedo.png"):
		tmat.albedo_texture = load("res://assets/terrain_albedo.png")
	tmat.albedo_color = Color(0.84, 0.82, 0.76)
	tmat.roughness = 0.94
	tmat.metallic = 0.0
	mi.material_override = tmat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)

	var fringe := MeshInstance3D.new()
	var fp := PlaneMesh.new()
	fp.size = Vector2(420.0, 340.0)
	fringe.mesh = fp
	fringe.position = Vector3(135.0, -1.15, 0.0)
	var fm := StandardMaterial3D.new()
	fm.albedo_color = Color(0.32, 0.39, 0.20, 1.0)
	fm.roughness = 0.95
	fringe.material_override = fm
	add_child(fringe)

func _build_verge_grass() -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_color(Color(0.34, 0.42, 0.18)); st.add_vertex(Vector3(-0.02, 0.0, 0.0))
	st.set_color(Color(0.34, 0.42, 0.18)); st.add_vertex(Vector3(0.02, 0.0, 0.0))
	st.set_color(Color(0.62, 0.68, 0.32)); st.add_vertex(Vector3(0.01, 0.22, 0.04))
	st.generate_normals()
	var blade_mesh := st.commit()

	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = blade_mesh
	mm.instance_count = 8000

	var rng := RandomNumberGenerator.new()
	rng.seed = 2411
	var count := 0
	for _i in range(16000):
		if count >= 8000:
			break
		var x := rng.randf_range(82.0, 188.0)
		var side := 1.0 if rng.randf() > 0.5 else -1.0
		var z := _road_center(x) + side * (_road_width(x) - 0.15 + pow(rng.randf(), 2.0) * 6.0)
		if _bank(x, z) < 3.4:
			continue
		var y := height_at(x, z) - 0.02
		var sc := rng.randf_range(0.6, 1.35)
		var xf := Transform3D(Basis().rotated(Vector3.UP, rng.randf_range(0.0, TAU)).scaled(Vector3(sc, sc, sc)), Vector3(x, y, z))
		mm.set_instance_transform(count, xf)
		mm.set_instance_color(count, Color(rng.randf_range(0.75, 1.15), rng.randf_range(0.85, 1.15), rng.randf_range(0.70, 1.0)))
		count += 1
	mm.visible_instance_count = count

	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	var mat := StandardMaterial3D.new()
	mat.vertex_color_use_as_albedo = true
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.roughness = 0.85
	mmi.material_override = mat
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mmi)

func _build_distant_mountains() -> void:
	if not ResourceLoader.exists("res://assets/mountains_panorama.png"):
		return
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = load("res://assets/mountains_panorama.png")
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	var m := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 155.0
	cm.bottom_radius = 155.0
	cm.height = 48.0
	cm.cap_top = false
	cm.cap_bottom = false
	m.mesh = cm
	m.material_override = mat
	m.position = Vector3(135.0, 14.0, 0.0)
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(m)

func _build_water() -> void:
	var water := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(13.0, 70.0)
	pm.subdivide_width = 16
	pm.subdivide_depth = 48
	water.mesh = pm
	water.position = Vector3(115.0, WATER_LEVEL, 0.0)
	var sm := ShaderMaterial.new()
	sm.shader = load("res://shaders/song_water.gdshader")
	water.material_override = sm
	water.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(water)

func _spawn_world_assets() -> void:
	_instantiate_glb("res://assets/Arch_WoodenFootbridge.glb", Vector3(115.0, -0.38, 0.0), 0.0, 1.0)

	# Two Northern Song houses with doorway lanterns & collision
	for hpos in [Vector3(133.0, height_at(133.0, -5.8), -5.8), Vector3(93.0, height_at(93.0, -5.8), -5.8)]:
		_instantiate_glb("res://assets/song_house.glb", hpos, 0.0, 1.0)
		_attach_door_lanterns(hpos)
		_solids.append({"x": hpos.x, "z": hpos.z, "w": 3.1, "d": 2.3})

	# Yak & Mouse near village
	var yak := _instantiate_glb("res://assets/yak_hunyuan_rigged.glb", Vector3(137.5, height_at(137.5, -4.5), -4.5), -0.6, 1.0)
	if yak != null:
		var ap := _find_first_by_class(yak, "AnimationPlayer") as AnimationPlayer
		if ap != null and ap.has_animation("Idle"):
			ap.get_animation("Idle").loop_mode = Animation.LOOP_LINEAR
			ap.play("Idle")
	var mouse := _instantiate_glb("res://assets/mouse_rigged.glb", Vector3(92.0, height_at(92.0, 3.0), 3.0), 0.5, 1.0)
	if mouse != null:
		_scale_to_height(mouse, 0.11)

	# Props
	var props := [
		["res://assets/Prop_StoneWell.glb", 137.0, 4.0, 0.0, 2.2, 0.9],
		["res://assets/Prop_Table.glb", 95.0, -3.4, 0.0, 0.8, 0.6],
		["res://assets/Prop_StallUmbrella.glb", 92.0, 3.8, 0.0, 3.3, 0.3],
		["res://assets/Prop_WineJar.glb", 96.6, -3.4, 0.0, 0.73, 0.4],
		["res://assets/Prop_WineJar.glb", 97.5, -3.6, 0.0, 0.60, 0.4],
		["res://assets/Prop_GrainSack.glb", 91.0, 3.2, 0.0, 0.66, 0.5],
	]
	for p in props:
		var inst := _instantiate_glb(p[0], Vector3(p[1], height_at(p[1], p[2]), p[2]), p[3], 1.0)
		if inst != null:
			_scale_to_height(inst, p[4])
		_solids.append({"x": p[1], "z": p[2], "w": p[5], "d": p[5]})

	for rock in [[119.0, 3.0, 0.75], [111.0, -3.0, 0.85], [120.0, -4.0, 0.65], [110.0, 5.0, 0.90], [159.0, -6.0, 0.80], [164.0, 3.0, 0.70], [174.0, -3.0, 0.85]]:
		var r := _instantiate_glb("res://assets/Rock_Boulder_01.glb", Vector3(rock[0], height_at(rock[0], rock[1]), rock[1]), rock[0], 1.0)
		if r != null:
			_scale_to_height(r, rock[2])
		_solids.append({"x": rock[0], "z": rock[1], "w": rock[2] * 0.6, "d": rock[2] * 0.6})

	var leaves_shader := load("res://shaders/wind_leaves.gdshader") as Shader
	var tree_pts := [
		[127.0, -7.2, 1.0], [108.0, 7.0, 0.92], [148.0, -9.0, 1.05], [162.0, -6.0, 0.95],
		[99.0, -10.5, 0.90], [88.0, 5.5, 1.0], [174.0, 5.0, 1.05], [157.0, 9.0, 0.95],
		[143.0, 6.0, 0.90], [128.0, -10.0, 1.0], [109.0, -6.0, 0.92], [98.0, 8.0, 0.95]
	]
	for tpos in tree_pts:
		var tree := _instantiate_glb("res://assets/tree_opensource.glb", Vector3(tpos[0], height_at(tpos[0], tpos[1]) - 0.15, tpos[1]), tpos[0] * 1.7, tpos[2])
		if tree != null:
			_apply_tree_wind_shader(tree, leaves_shader, 5.5)
		_solids.append({"x": tpos[0], "z": tpos[1], "w": 0.45, "d": 0.45})

	var rng := RandomNumberGenerator.new()
	rng.seed = 4242
	for i in range(60):
		var gx := rng.randf_range(84.0, 184.0)
		var gz := (1.0 if i % 2 == 0 else -1.0) * rng.randf_range(2.6, 12.0)
		if height_at(gx, gz) < -0.13:
			continue
		var path := "res://assets/Foliage_Fern_01.glb" if i % 3 == 0 else "res://assets/Foliage_Grass_01.glb"
		var grass := _instantiate_glb(path, Vector3(gx, height_at(gx, gz) - 0.04, gz), rng.randf() * TAU, rng.randf_range(0.65, 1.2))
		if grass != null:
			_apply_tree_wind_shader(grass, leaves_shader, 0.7)

	for nd in NPC_DATA:
		var npc := _instantiate_glb("res://assets/song_tpose_mixamo.glb", Vector3(nd["x"], height_at(nd["x"], nd["z"]), nd["z"]), nd["rot"], 1.0)
		if npc != null:
			var ap := _find_first_by_class(npc, "AnimationPlayer") as AnimationPlayer
			if ap != null and ap.has_animation("Idle"):
				ap.get_animation("Idle").loop_mode = Animation.LOOP_LINEAR
				ap.play("Idle")
			_npcs.append({"node": npc, "data": nd})

func _attach_door_lanterns(house_pos: Vector3) -> void:
	var wood_mat := StandardMaterial3D.new()
	wood_mat.albedo_color = Color(0.18, 0.11, 0.07, 1.0)
	wood_mat.roughness = 0.85
	var lantern_packed := ResourceLoader.load("res://assets/chinese_lantern.glb") as PackedScene

	for side_x in [-0.72, 0.72]:
		var bracket := MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = Vector3(0.045, 0.045, 0.34)
		bracket.mesh = bm
		bracket.material_override = wood_mat
		bracket.position = Vector3(house_pos.x + side_x, house_pos.y + 2.38, house_pos.z + 2.05)
		add_child(bracket)

		var pivot := Node3D.new()
		pivot.position = Vector3(house_pos.x + side_x, house_pos.y + 2.36, house_pos.z + 2.20)
		add_child(pivot)
		_lantern_pivots.append(pivot)

		if lantern_packed != null:
			var inst := lantern_packed.instantiate() as Node3D
			if inst != null:
				pivot.add_child(inst)
				for mi in _find_all_by_class(inst, "MeshInstance3D"):
					var mesh_inst := mi as MeshInstance3D
					if mesh_inst == null or mesh_inst.mesh == null:
						continue
					mesh_inst.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
					if not mesh_inst.name.to_lower().contains("glow"):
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

func _instantiate_glb(path: String, pos: Vector3, rot_y: float, sc: float) -> Node3D:
	if not ResourceLoader.exists(path):
		return null
	var packed := ResourceLoader.load(path) as PackedScene
	if packed == null:
		return null
	var inst := packed.instantiate() as Node3D
	if inst == null:
		return null
	inst.position = pos
	inst.rotation.y = rot_y
	inst.scale = Vector3.ONE * sc
	add_child(inst)
	return inst

func _scale_to_height(inst: Node3D, target_h: float) -> void:
	var min_y := INF
	var max_y := -INF
	for mi in _find_all_by_class(inst, "MeshInstance3D"):
		var mesh_inst := mi as MeshInstance3D
		if mesh_inst != null and mesh_inst.mesh != null:
			var aabb := mesh_inst.get_aabb()
			min_y = minf(min_y, aabb.position.y)
			max_y = maxf(max_y, aabb.position.y + aabb.size.y)
	if max_y > min_y and min_y < INF:
		inst.scale = Vector3.ONE * (target_h / (max_y - min_y))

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
			var sm := ShaderMaterial.new()
			sm.shader = shader
			sm.set_shader_parameter("model_height", height_val)
			sm.set_shader_parameter("leaf_flutter_weight", 1.0 if is_leaf else 0.0)
			sm.set_shader_parameter("use_alpha_scissor", is_leaf)
			if orig is StandardMaterial3D:
				var std := orig as StandardMaterial3D
				sm.set_shader_parameter("albedo_color", std.albedo_color)
				sm.set_shader_parameter("roughness_val", std.roughness)
				if std.albedo_texture != null:
					sm.set_shader_parameter("albedo_tex", std.albedo_texture)
					sm.set_shader_parameter("use_albedo_tex", true)
			mesh_inst.set_surface_override_material(s_idx, sm)

func set_time_of_day(mode: String) -> void:
	_tod = mode
	var env := _world_env.environment
	var sky_mat := (env.sky.sky_material as ProceduralSkyMaterial) if env != null and env.sky != null else null
	var is_night := (mode == "night")
	match mode:
		"morning":
			_key_light.light_color = Color(1.0, 0.92, 0.78); _key_light.light_energy = 0.76; _fill_light.light_energy = 0.16
			if env != null: env.tonemap_exposure = 0.62; env.ambient_light_energy = 0.22; env.fog_light_color = Color(0.76, 0.78, 0.71); env.fog_density = 0.009
			if sky_mat != null: sky_mat.sky_top_color = Color(0.56, 0.73, 0.76); sky_mat.sky_horizon_color = Color(0.82, 0.84, 0.78)
		"noon":
			_key_light.light_color = Color(1.0, 0.97, 0.90); _key_light.light_energy = 0.88; _fill_light.light_energy = 0.18
			if env != null: env.tonemap_exposure = 0.60; env.ambient_light_energy = 0.24; env.fog_light_color = Color(0.78, 0.82, 0.76); env.fog_density = 0.005
			if sky_mat != null: sky_mat.sky_top_color = Color(0.38, 0.66, 0.84); sky_mat.sky_horizon_color = Color(0.78, 0.82, 0.80)
		"dusk":
			_key_light.light_color = Color(1.0, 0.68, 0.42); _key_light.light_energy = 0.72; _fill_light.light_energy = 0.14
			if env != null: env.tonemap_exposure = 0.66; env.ambient_light_energy = 0.18; env.fog_light_color = Color(0.78, 0.66, 0.56); env.fog_density = 0.011
			if sky_mat != null: sky_mat.sky_top_color = Color(0.35, 0.44, 0.56); sky_mat.sky_horizon_color = Color(0.84, 0.66, 0.52)
		"night":
			_key_light.light_color = Color(0.56, 0.70, 1.0); _key_light.light_energy = 0.20; _fill_light.light_energy = 0.05
			if env != null: env.tonemap_exposure = 0.82; env.ambient_light_energy = 0.12; env.fog_light_color = Color(0.05, 0.08, 0.14); env.fog_density = 0.008
			if sky_mat != null: sky_mat.sky_top_color = Color(0.018, 0.032, 0.075); sky_mat.sky_horizon_color = Color(0.045, 0.070, 0.130)

	for m in _lantern_mats:
		m.emission_energy_multiplier = 1.35 if is_night else 0.0
	for l in _lantern_lights:
		l.light_energy = 1.85 if is_night else 0.0

func _is_blocked(x: float, z: float) -> bool:
	if x < 84.0 or x > 185.0 or absf(z) > 25.0:
		return true
	if absf(x - 115.0) < 4.25 and absf(z) > 0.76 and absf(z) < 1.32:
		return true
	if height_at(x, z) < -0.21 and (absf(x - 115.0) > 4.25 or absf(z) > 0.76):
		return true
	for s in _solids:
		if absf(s["x"] - x) < s["w"] and absf(s["z"] - z) < s["d"]:
			return true
	return false

func _process(delta: float) -> void:
	_time_acc += delta
	for i in range(_lantern_pivots.size()):
		var p := _lantern_pivots[i]
		if is_instance_valid(p):
			p.rotation.z = sin(_time_acc * 2.2 + float(i)) * 0.04
	var move := Vector3.ZERO
	var fwd := Vector3(-sin(_yaw), 0.0, -cos(_yaw))
	var right := Vector3(cos(_yaw), 0.0, -sin(_yaw))
	if Input.is_key_pressed(KEY_W): move += fwd
	if Input.is_key_pressed(KEY_S): move -= fwd
	if Input.is_key_pressed(KEY_D): move += right
	if Input.is_key_pressed(KEY_A): move -= right
	if move.length_squared() > 0.001:
		var spd := 8.5 if Input.is_key_pressed(KEY_SHIFT) else 4.8
		var step := move.normalized() * spd * delta
		var nx := _player_pos.x + step.x
		var nz := _player_pos.z + step.z
		if not _is_blocked(nx, _player_pos.z):
			_player_pos.x = nx
		if not _is_blocked(_player_pos.x, nz):
			_player_pos.z = nz
		_player_pos.y = ground_at(_player_pos.x, _player_pos.z) + EYE_HEIGHT
		_update_camera()
	_update_hud_state()

func _update_hud_state() -> void:
	if _zone_label != null:
		var zname := "汴京郊野"
		for z in ZONES:
			if _player_pos.x >= z["min"] and _player_pos.x <= z["max"]:
				zname = "%s · %s" % [z["id"], z["name"]]
				break
		_zone_label.text = "清明上河图 · %s  (WASD行走 拖拽视角 E对话 1-4传送 N昼夜 I水墨)" % zname
	var nearest := _find_nearest_npc()
	if _prompt_label != null:
		if nearest >= 0 and not _dlg_panel.visible:
			_prompt_label.text = "按 [E] 与 %s 对话" % _npcs[nearest]["data"]["name"]
			_prompt_label.visible = true
		else:
			_prompt_label.visible = false

func _find_nearest_npc() -> int:
	var best := -1
	var best_d := 4.0
	for i in range(_npcs.size()):
		var n: Node3D = _npcs[i]["node"]
		var d := Vector2(_player_pos.x - n.position.x, _player_pos.z - n.position.z).length()
		if d < best_d:
			best_d = d
			best = i
	return best

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_LEFT:
			_dragging = mb.pressed
	elif event is InputEventMouseMotion and _dragging:
		var mm := event as InputEventMouseMotion
		_yaw -= mm.relative.x * 0.004
		_pitch = clampf(_pitch - mm.relative.y * 0.004, -1.1, 0.7)
		_update_camera()
	elif event is InputEventKey and event.pressed:
		var ke := event as InputEventKey
		if ke.keycode == KEY_N:
			var order := ["morning", "noon", "dusk", "night"]
			set_time_of_day(order[(order.find(_tod) + 1) % 4])
		elif ke.keycode == KEY_I:
			_ink_amount = 0.0 if _ink_amount > 0.05 else 0.28
			if _ink_rect != null and _ink_rect.material is ShaderMaterial:
				(_ink_rect.material as ShaderMaterial).set_shader_parameter("ink_amount", _ink_amount)
		elif ke.keycode == KEY_E:
			if _dlg_panel.visible:
				_advance_dialogue()
			else:
				var idx := _find_nearest_npc()
				if idx >= 0:
					_open_dialogue(idx)
		elif ke.keycode >= KEY_1 and ke.keycode <= KEY_4:
			var zi := ke.keycode - KEY_1
			_player_pos = ZONES[zi]["pos"]
			_player_pos.y = ground_at(_player_pos.x, _player_pos.z) + EYE_HEIGHT
			_update_camera()

func _open_dialogue(idx: int) -> void:
	_active_npc_idx = idx
	_active_line_idx = 0
	_dlg_panel.visible = true
	_refresh_dialogue()

func _advance_dialogue() -> void:
	var lines: Array = _npcs[_active_npc_idx]["data"]["lines"]
	_active_line_idx += 1
	if _active_line_idx >= lines.size():
		_dlg_panel.visible = false
	else:
		_refresh_dialogue()

func _refresh_dialogue() -> void:
	var nd: Dictionary = _npcs[_active_npc_idx]["data"]
	var line: Dictionary = nd["lines"][_active_line_idx]
	_dlg_speaker.text = nd["name"]
	_dlg_text.text = line["text"]
	_dlg_btn.text = line["choice"]

func _update_camera() -> void:
	if _camera == null:
		return
	_camera.position = _player_pos
	_camera.rotation = Vector3(_pitch, _yaw, 0.0)

func _build_hud() -> void:
	var post_layer := CanvasLayer.new()
	post_layer.layer = 0
	add_child(post_layer)
	_ink_rect = ColorRect.new()
	_ink_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	_ink_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var im := ShaderMaterial.new()
	im.shader = load("res://shaders/ink_wash_post.gdshader")
	im.set_shader_parameter("ink_amount", _ink_amount)
	_ink_rect.material = im
	post_layer.add_child(_ink_rect)

	var layer := CanvasLayer.new()
	layer.layer = 1
	add_child(layer)
	var top := PanelContainer.new()
	top.position = Vector2(14, 14)
	layer.add_child(top)
	var vbox := VBoxContainer.new()
	top.add_child(vbox)
	_zone_label = Label.new()
	vbox.add_child(_zone_label)
	var row := HBoxContainer.new()
	vbox.add_child(row)
	for i in range(ZONES.size()):
		var btn := Button.new()
		btn.text = ZONES[i]["name"]
		var idx := i
		btn.pressed.connect(func() -> void:
			_player_pos = ZONES[idx]["pos"]
			_player_pos.y = ground_at(_player_pos.x, _player_pos.z) + EYE_HEIGHT
			_update_camera()
		)
		row.add_child(btn)
	for tod_pair in [["晨晓", "morning"], ["正午", "noon"], ["黄昏", "dusk"], ["夜晚", "night"]]:
		var btn := Button.new()
		btn.text = tod_pair[0]
		var m: String = tod_pair[1]
		btn.pressed.connect(func() -> void: set_time_of_day(m))
		row.add_child(btn)
	var ink_lbl := Label.new()
	ink_lbl.text = " 水墨:"
	row.add_child(ink_lbl)
	var ink_sl := HSlider.new()
	ink_sl.min_value = 0.0; ink_sl.max_value = 1.0; ink_sl.step = 0.02; ink_sl.value = _ink_amount
	ink_sl.custom_minimum_size.x = 110
	ink_sl.value_changed.connect(func(v: float) -> void:
		_ink_amount = v
		if _ink_rect != null and _ink_rect.material is ShaderMaterial:
			(_ink_rect.material as ShaderMaterial).set_shader_parameter("ink_amount", v)
	)
	row.add_child(ink_sl)

	_prompt_label = Label.new()
	_prompt_label.position = Vector2(560, 720)
	_prompt_label.visible = false
	layer.add_child(_prompt_label)

	_dlg_panel = PanelContainer.new()
	_dlg_panel.position = Vector2(320, 660)
	_dlg_panel.custom_minimum_size = Vector2(800, 160)
	_dlg_panel.visible = false
	layer.add_child(_dlg_panel)
	var dv := VBoxContainer.new()
	_dlg_panel.add_child(dv)
	_dlg_speaker = Label.new()
	dv.add_child(_dlg_speaker)
	_dlg_text = Label.new()
	_dlg_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	dv.add_child(_dlg_text)
	_dlg_btn = Button.new()
	_dlg_btn.pressed.connect(_advance_dialogue)
	dv.add_child(_dlg_btn)

func _find_first_by_class(root: Node, target_class: String) -> Node:
	if root.is_class(target_class): return root
	for c in root.get_children():
		var f := _find_first_by_class(c, target_class)
		if f != null: return f
	return null

func _find_all_by_class(root: Node, target_class: String) -> Array[Node]:
	var res: Array[Node] = []
	if root.is_class(target_class): res.append(root)
	for c in root.get_children():
		res.append_array(_find_all_by_class(c, target_class))
	return res
