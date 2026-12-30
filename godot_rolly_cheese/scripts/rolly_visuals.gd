extends RefCounted

static func make_checker_texture(c1: Color, c2: Color, cells: int = 8) -> ImageTexture:
	var img := Image.create(128, 128, false, Image.FORMAT_RGBA8)
	var step := maxi(1, 128 / cells)
	for y in range(128):
		for x in range(128):
			var even := ((x / step) + (y / step)) % 2 == 0
			img.set_pixel(x, y, c1 if even else c2)
	return ImageTexture.create_from_image(img)

static func make_stripe_texture(c1: Color, c2: Color) -> ImageTexture:
	var img := Image.create(128, 128, false, Image.FORMAT_RGBA8)
	for y in range(128):
		for x in range(128):
			var stripe := ((x + y) / 16) % 2 == 0
			img.set_pixel(x, y, c1 if stripe else c2)
	return ImageTexture.create_from_image(img)

static func make_wood_texture() -> ImageTexture:
	var img := Image.create(128, 128, false, Image.FORMAT_RGBA8)
	for y in range(128):
		for x in range(128):
			var plank := (y / 32)
			var seam := (y % 32) < 2
			var grain := sin(float(x) * 0.25 + float(plank) * 1.7) * 0.04
			var col := Color(0.68 + grain, 0.48 + grain * 0.8, 0.25 + grain * 0.5)
			if seam: col = col.darkened(0.35)
			if x < 6 or x > 121: col = Color(0.95, 0.78, 0.16)
			img.set_pixel(x, y, col)
	return ImageTexture.create_from_image(img)

static func _std_mat(col: Color, rough: float = 0.65, metal: float = 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = col; m.roughness = rough; m.metallic = metal
	return m

static func build_wheel_node(key: String, w: Dictionary) -> Node3D:
	var root := Node3D.new()
	var r: float = w["radius"]
	var hw: float = w["half_w"]
	if key == "donut":
		var dough := MeshInstance3D.new()
		var tm := TorusMesh.new(); tm.inner_radius = 0.22; tm.outer_radius = r
		dough.mesh = tm; dough.rotation.z = PI * 0.5
		dough.material_override = _std_mat(Color(0.80, 0.47, 0.24), 0.78)
		root.add_child(dough)

		var icing := MeshInstance3D.new()
		var im := TorusMesh.new(); im.inner_radius = 0.24; im.outer_radius = r * 1.02
		icing.mesh = im; icing.rotation.z = PI * 0.5; icing.scale = Vector3(1.03, 0.65, 1.03)
		icing.position.x = 0.04
		icing.material_override = _std_mat(Color(0.96, 0.54, 0.72), 0.24)
		root.add_child(icing)

		var sp_cols := [Color(1,0.95,0.7), Color(1,0.8,0.2), Color(0.25,0.85,0.85), Color(0.7,0.2,0.4)]
		for i in range(18):
			var sp := MeshInstance3D.new()
			var bm := BoxMesh.new(); bm.size = Vector3(0.02, 0.06, 0.02)
			sp.mesh = bm; sp.material_override = _std_mat(sp_cols[i % 4], 0.35)
			var ang := float(i) * TAU / 18.0
			var rad := r * 0.68
			sp.position = Vector3(hw * 0.52, cos(ang) * rad, sin(ang) * rad)
			sp.rotation.x = ang + 0.5
			root.add_child(sp)
		return root

	var body := MeshInstance3D.new()
	var cm := CylinderMesh.new(); cm.top_radius = r; cm.bottom_radius = r; cm.height = hw * 2.0
	body.mesh = cm; body.rotation.z = PI * 0.5

	if key == "cheese":
		body.material_override = _std_mat(Color(0.96, 0.78, 0.22), 0.70)
		root.add_child(body)
		var wax := MeshInstance3D.new()
		var wm := TorusMesh.new(); wm.inner_radius = r * 0.86; wm.outer_radius = r * 1.02
		wax.mesh = wm; wax.rotation.z = PI * 0.5
		wax.material_override = _std_mat(Color(0.84, 0.16, 0.16), 0.25)
		root.add_child(wax)
		var hole_mat := _std_mat(Color(0.76, 0.54, 0.14), 0.85)
		for hp in [[0.22, 0.24, 0.10], [-0.24, 0.18, 0.09], [0.12, -0.26, 0.11], [-0.18, -0.22, 0.08]]:
			for sx in [-1.0, 1.0]:
				var h := MeshInstance3D.new()
				var sm := SphereMesh.new(); sm.radius = hp[2]; sm.height = hp[2] * 1.4
				h.mesh = sm; h.material_override = hole_mat
				h.position = Vector3(sx * hw * 0.96, hp[0], hp[1])
				h.scale = Vector3(0.35, 1.0, 1.0)
				root.add_child(h)
	elif key == "cap":
		body.material_override = _std_mat(Color(0.85, 0.14, 0.16), 0.28, 0.55)
		root.add_child(body)
		var rim_mat := _std_mat(Color(0.82, 0.84, 0.88), 0.25, 0.85)
		for i in range(20):
			var tooth := MeshInstance3D.new()
			var bm := BoxMesh.new(); bm.size = Vector3(hw * 2.1, 0.06, 0.06)
			tooth.mesh = bm; tooth.material_override = rim_mat
			var a := float(i) * TAU / 20.0
			tooth.position = Vector3(0.0, cos(a) * r, sin(a) * r)
			tooth.rotation.x = a
			root.add_child(tooth)
	elif key == "pblid":
		body.material_override = _std_mat(Color(0.84, 0.21, 0.11), 0.42)
		root.add_child(body)
		var rib_mat := _std_mat(Color(0.92, 0.30, 0.16), 0.45)
		for i in range(24):
			var rib := MeshInstance3D.new()
			var bm := BoxMesh.new(); bm.size = Vector3(hw * 1.9, 0.03, 0.03)
			rib.mesh = bm; rib.material_override = rib_mat
			var a := float(i) * TAU / 24.0
			rib.position = Vector3(0.0, cos(a) * r, sin(a) * r)
			root.add_child(rib)
	else: # tin
		body.material_override = _std_mat(Color(0.11, 0.27, 0.61), 0.30, 0.55)
		root.add_child(body)
		var trim := MeshInstance3D.new()
		var tm := TorusMesh.new(); tm.inner_radius = r * 0.90; tm.outer_radius = r * 1.02
		trim.mesh = tm; trim.rotation.z = PI * 0.5
		trim.material_override = _std_mat(Color(1.0, 0.81, 0.40), 0.22, 0.82)
		root.add_child(trim)
	return root

static func build_platform_node(p: Dictionary) -> Dictionary:
	var root := Node3D.new()
	root.position = p["cur_pos"]
	var sz: Array = p["size"]
	var w: float = sz[0]; var h: float = sz[1]; var d: float = sz[2]
	var mi := MeshInstance3D.new()
	if p["type"] == "cylinder":
		var cm := CylinderMesh.new(); cm.top_radius = w * 0.5; cm.bottom_radius = w * 0.5; cm.height = h
		mi.mesh = cm
	else:
		var bm := BoxMesh.new(); bm.size = Vector3(w, h, d)
		mi.mesh = bm
		if p["type"] == "ramp":
			mi.rotation.x = atan(float(p.get("slope", 0.35)))

	var mkey: String = p.get("mat", "wood_yellow_trim")
	var mat := StandardMaterial3D.new()
	mat.roughness = 0.72
	match mkey:
		"wood_yellow_trim": mat.albedo_texture = make_wood_texture()
		"ramp_yellow": mat.albedo_texture = make_stripe_texture(Color(0.95, 0.78, 0.18), Color(0.84, 0.66, 0.14))
		"hazard_ramp": mat.albedo_texture = make_stripe_texture(Color(0.95, 0.78, 0.18), Color(0.18, 0.18, 0.18))
		"beam_yellow": mat.albedo_color = Color(0.90, 0.68, 0.18)
		"hurdle_red": mat.albedo_color = Color(0.84, 0.28, 0.24)
		"hurdle_blue": mat.albedo_color = Color(0.24, 0.52, 0.86)
		"crate_mouse": mat.albedo_color = Color(0.62, 0.44, 0.28)
		"steam":
			mat.albedo_color = Color(0.35, 0.92, 1.0); mat.emission_enabled = true
			mat.emission = Color(0.35, 0.90, 1.0); mat.emission_energy_multiplier = 1.8
		"stone": mat.albedo_texture = make_checker_texture(Color(0.42, 0.45, 0.48), Color(0.36, 0.39, 0.42), 6)
		"tire_puddle": mat.albedo_color = Color(0.15, 0.20, 0.14)
		"leaf": mat.albedo_color = Color(0.78, 0.48, 0.21)
		"paint_can": mat.albedo_color = Color(0.18, 0.43, 0.43)
		"matchbox_pipe": mat.albedo_color = Color(0.45, 0.48, 0.52)
		"coin_stack": mat.albedo_color = Color(0.78, 0.80, 0.84); mat.metallic = 0.75; mat.roughness = 0.28
		"spoon_basin": mat.albedo_color = Color(0.32, 0.24, 0.16)
		"manhole_goal": mat.albedo_color = Color(0.28, 0.30, 0.33); mat.metallic = 0.6; mat.roughness = 0.4
		"grass_lawn": mat.albedo_color = Color(0.32, 0.64, 0.26)
		"barrel_hazard": mat.albedo_color = Color(0.92, 0.72, 0.12)
		"squeak_bottle": mat.albedo_color = Color(0.92, 0.88, 0.32)
		"soda_can": mat.albedo_color = Color(0.84, 0.18, 0.22); mat.metallic = 0.6; mat.roughness = 0.25
	mi.material_override = mat
	root.add_child(mi)

	# Special prop decorations
	if mkey == "tire_puddle":
		var tire := MeshInstance3D.new()
		var tm := TorusMesh.new(); tm.inner_radius = w * 0.42; tm.outer_radius = w * 0.54
		tire.mesh = tm; tire.rotation.x = PI * 0.5; tire.position.y = h * 0.45
		tire.material_override = _std_mat(Color(0.10, 0.11, 0.13), 0.85)
		root.add_child(tire)
	elif mkey == "paint_can":
		var handle := MeshInstance3D.new()
		var tm := TorusMesh.new(); tm.inner_radius = w * 0.48; tm.outer_radius = w * 0.53
		handle.mesh = tm; handle.position.y = h * 0.2; handle.material_override = _std_mat(Color(0.75, 0.78, 0.82), 0.3, 0.8)
		root.add_child(handle)
	elif mkey == "barrel_hazard":
		for sy in [-0.2, 0.2]:
			var band := MeshInstance3D.new()
			var tm := TorusMesh.new(); tm.inner_radius = w * 0.48; tm.outer_radius = w * 0.53
			band.mesh = tm; band.rotation.x = PI * 0.5; band.position.y = h * sy
			band.material_override = _std_mat(Color(0.15, 0.15, 0.18), 0.6, 0.5)
			root.add_child(band)
	elif mkey == "squeak_bottle":
		var cap := MeshInstance3D.new()
		var cm := CylinderMesh.new(); cm.top_radius = w * 0.28; cm.bottom_radius = w * 0.28; cm.height = 0.22
		cap.mesh = cm; cap.position.y = h * 0.5 + 0.11
		cap.material_override = _std_mat(Color(0.88, 0.18, 0.18), 0.4)
		root.add_child(cap)

	if p.get("ropes", false):
		var pmat := _std_mat(Color(0.85, 0.66, 0.20), 0.4, 0.5)
		for sx in [-1.0, 1.0]:
			for sz_s in [-1.0, 1.0]:
				var post := MeshInstance3D.new()
				var pm := CylinderMesh.new(); pm.top_radius = 0.06; pm.bottom_radius = 0.06; pm.height = 0.75
				post.mesh = pm; post.material_override = pmat
				post.position = Vector3(sx * (w * 0.46), h * 0.5 + 0.37, sz_s * (d * 0.46))
				root.add_child(post)

	if p.get("pins", false):
		var pin_mat := _std_mat(Color(0.88, 0.20, 0.20), 0.45)
		for i in range(4):
			var pin := MeshInstance3D.new()
			var cm := CylinderMesh.new(); cm.top_radius = 0.07; cm.bottom_radius = 0.12; cm.height = 0.55
			pin.mesh = cm; pin.material_override = pin_mat
			pin.position = Vector3((float(i) - 1.5) * 0.62, h * 0.5 + 0.27, 0.0)
			root.add_child(pin)

	var flag_mat: StandardMaterial3D = null
	if p.has("cp"):
		var pole := MeshInstance3D.new()
		var pm := CylinderMesh.new(); pm.top_radius = 0.045; pm.bottom_radius = 0.045; pm.height = 2.1
		pole.mesh = pm; pole.material_override = _std_mat(Color(0.88, 0.72, 0.24), 0.3, 0.7)
		pole.position = Vector3(w * 0.42, h * 0.5 + 1.05, 0.0)
		root.add_child(pole)
		var flag := MeshInstance3D.new()
		var bm := BoxMesh.new(); bm.size = Vector3(0.80, 0.46, 0.04)
		flag.mesh = bm; flag.position = Vector3(w * 0.42 - 0.40, h * 0.5 + 1.82, 0.0)
		flag_mat = _std_mat(Color(0.95, 0.22, 0.22), 0.6)
		flag_mat.emission_enabled = true; flag_mat.emission = Color(0.45, 0.08, 0.05)
		flag.material_override = flag_mat
		root.add_child(flag)

	var steam_puffs: Array[MeshInstance3D] = []
	if p["type"] == "boost":
		for i in range(3):
			var puff := MeshInstance3D.new()
			var tm := TorusMesh.new(); tm.inner_radius = 0.45; tm.outer_radius = 0.58
			puff.mesh = tm; puff.rotation.x = PI * 0.5
			var sm := _std_mat(Color(0.75, 0.96, 1.0, 0.55), 1.0)
			sm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			puff.material_override = sm
			root.add_child(puff)
			steam_puffs.append(puff)

	var trophy: Node3D = null
	if p.get("goal", false):
		var pil_mat := _std_mat(Color(0.86, 0.20, 0.20), 0.5)
		for sx in [-1.0, 1.0]:
			var pil := MeshInstance3D.new()
			var bm := BoxMesh.new(); bm.size = Vector3(0.45, 4.2, 0.45)
			pil.mesh = bm; pil.material_override = pil_mat
			pil.position = Vector3(sx * (w * 0.44), h * 0.5 + 2.1, 0.0)
			root.add_child(pil)
		var banner := MeshInstance3D.new()
		var bbm := BoxMesh.new(); bbm.size = Vector3(w * 0.94, 0.85, 0.48)
		banner.mesh = bbm; banner.position = Vector3(0.0, h * 0.5 + 4.0, 0.0)
		var bmat := StandardMaterial3D.new()
		bmat.albedo_texture = make_checker_texture(Color(0.95, 0.16, 0.16), Color(0.98, 0.98, 0.98), 8)
		banner.material_override = bmat
		root.add_child(banner)
		trophy = build_wheel_node("cheese", {"radius": 0.65, "half_w": 0.22})
		trophy.position = Vector3(0.0, h * 0.5 + 1.5, 0.0)
		trophy.scale = Vector3.ONE * 1.5
		root.add_child(trophy)

	return {"root": root, "flag_mat": flag_mat, "steam_puffs": steam_puffs, "trophy": trophy}

static func build_world_backdrop(world_root: Node3D, wid: String) -> void:
	if wid == "sky":
		var cmat := _std_mat(Color(0.98, 0.99, 1.0), 1.0)
		var rng := RandomNumberGenerator.new(); rng.seed = 777
		for i in range(28):
			var cloud := MeshInstance3D.new()
			var sm := SphereMesh.new(); sm.radius = rng.randf_range(3.5, 7.5); sm.height = sm.radius * 0.7
			cloud.mesh = sm; cloud.material_override = cmat
			var side_x := (1.0 if i % 2 == 0 else -1.0) * rng.randf_range(18.0, 48.0)
			cloud.position = Vector3(side_x, rng.randf_range(-14.0, 18.0), rng.randf_range(-135.0, -8.0))
			cloud.scale = Vector3(1.8, 0.65, 1.2)
			cloud.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			world_root.add_child(cloud)
	elif wid == "sewer":
		var wall_mat := StandardMaterial3D.new()
		wall_mat.albedo_texture = make_checker_texture(Color(0.24, 0.27, 0.28), Color(0.20, 0.23, 0.24), 8)
		wall_mat.roughness = 0.9
		for i in range(12):
			var arch := MeshInstance3D.new()
			var tm := TorusMesh.new(); tm.inner_radius = 9.5; tm.outer_radius = 11.0
			arch.mesh = tm; arch.material_override = wall_mat
			arch.rotation.x = PI * 0.5
			arch.position = Vector3(0.0, 2.5 + float(i) * 0.7, 2.0 - float(i) * 4.5)
			world_root.add_child(arch)
			if i % 3 == 0:
				var lamp := OmniLight3D.new()
				lamp.light_color = Color(0.45, 0.95, 0.55); lamp.light_energy = 2.4; lamp.omni_range = 15.0
				lamp.position = Vector3(0.0, 7.5 + float(i) * 0.7, 2.0 - float(i) * 4.5)
				world_root.add_child(lamp)
		var water := MeshInstance3D.new()
		var pm := PlaneMesh.new(); pm.size = Vector2(24.0, 70.0)
		water.mesh = pm; water.position = Vector3(0.0, -3.8, -25.0)
		var wm := _std_mat(Color(0.14, 0.34, 0.18), 0.3)
		wm.emission_enabled = true; wm.emission = Color(0.12, 0.38, 0.16); wm.emission_energy_multiplier = 0.6
		water.material_override = wm
		world_root.add_child(water)
	elif wid == "park":
		var floor_m := MeshInstance3D.new()
		var pm := PlaneMesh.new(); pm.size = Vector2(140.0, 140.0)
		floor_m.mesh = pm; floor_m.position = Vector3(0.0, -4.5, -25.0)
		floor_m.material_override = _std_mat(Color(0.32, 0.62, 0.25), 0.92)
		world_root.add_child(floor_m)
		var trunk_m := _std_mat(Color(0.42, 0.28, 0.16), 0.85)
		var leaf_m := _std_mat(Color(0.22, 0.54, 0.20), 0.80)
		for i in range(14):
			var sx := -1.0 if i % 2 == 0 else 1.0
			var tx := sx * (12.0 + float(i % 3) * 4.5)
			var tz := -float(i) * 3.5 + 2.0
			var tr := MeshInstance3D.new(); var cm := CylinderMesh.new(); cm.top_radius = 0.3; cm.bottom_radius = 0.45; cm.height = 3.2
			tr.mesh = cm; tr.material_override = trunk_m; tr.position = Vector3(tx, -2.9, tz)
			world_root.add_child(tr)
			var lf := MeshInstance3D.new(); var sm := SphereMesh.new(); sm.radius = 2.1; sm.height = 3.4
			lf.mesh = sm; lf.material_override = leaf_m; lf.position = Vector3(tx, -0.6, tz)
			world_root.add_child(lf)
