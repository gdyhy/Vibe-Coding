extends SceneTree

func _init() -> void:
	var failed := false
	var packed := ResourceLoader.load("res://scenes/main.tscn") as PackedScene
	if packed == null:
		printerr("FAIL: Could not load res://scenes/main.tscn")
		quit(1)
		return

	var scene := packed.instantiate()
	root.add_child(scene)
	await process_frame
	await process_frame

	var anim_count: int = scene._anim_players.size()
	var spring_count: int = scene._spring_count
	print("ANIM_PLAYERS=", anim_count, " SPRING_CHAINS=", spring_count)

	if anim_count < 3:
		printerr("FAIL: Expected >=3 AnimationPlayers, got ", anim_count)
		failed = true
	if spring_count < 3:
		printerr("FAIL: Expected >=3 SpringBoneSimulator3D chains, got ", spring_count)
		failed = true

	for s_path in ["res://shaders/wind_leaves.gdshader", "res://shaders/wind_cloth.gdshader", "res://shaders/wind_fur_hair.gdshader"]:
		var sh := ResourceLoader.load(s_path) as Shader
		if sh == null or sh.code.is_empty():
			printerr("FAIL: Shader invalid: ", s_path)
			failed = true

	RenderingServer.global_shader_parameter_set(&"wind_strength", 1.5)
	scene.queue_free()

	if failed:
		print("GODOT_SHOWCASE_FAIL")
		quit(1)
	else:
		print("GODOT_SHOWCASE_PASS")
		quit(0)
