extends RefCounted

const COYOTE_TIME := 0.15
const AIM_SPEED := 0.55

const WHEEL_PRESETS := {
	"cap": {"id": "cap", "name": "1·红星瓶盖", "radius": 0.62, "half_w": 0.14, "accel": 30.0, "max_spd": 14.0, "grip": 4.4, "min_j": 6.9, "max_j": 12.8, "charge": 0.62, "bounce": 0.18, "turn": 3.3, "stab": 0.82, "col": Color(0.86, 0.16, 0.16)},
	"pblid": {"id": "pblid", "name": "2·花生酱瓶盖", "radius": 0.64, "half_w": 0.21, "accel": 27.0, "max_spd": 12.0, "grip": 9.0, "min_j": 6.1, "max_j": 11.8, "charge": 0.54, "bounce": 0.08, "turn": 3.1, "stab": 1.10, "col": Color(0.84, 0.21, 0.11)},
	"donut": {"id": "donut", "name": "3·糖霜甜甜圈", "radius": 0.68, "half_w": 0.23, "accel": 24.0, "max_spd": 11.5, "grip": 8.5, "min_j": 7.1, "max_j": 13.2, "charge": 0.80, "bounce": 0.42, "turn": 2.6, "stab": 1.15, "col": Color(0.95, 0.55, 0.72)},
	"tin": {"id": "tin", "name": "4·曲奇铁盒盖", "radius": 0.70, "half_w": 0.215, "accel": 21.0, "max_spd": 13.5, "grip": 5.5, "min_j": 6.0, "max_j": 11.5, "charge": 0.86, "bounce": 0.05, "turn": 2.2, "stab": 1.30, "col": Color(0.11, 0.27, 0.61)},
	"cheese": {"id": "cheese", "name": "5·瑞士奶酪轮", "radius": 0.65, "half_w": 0.22, "accel": 26.0, "max_spd": 12.5, "grip": 6.5, "min_j": 6.5, "max_j": 12.4, "charge": 0.72, "bounce": 0.12, "turn": 2.8, "stab": 1.00, "col": Color(0.96, 0.78, 0.22)},
}

const STAGES := [
	{"id": 1, "name": "Stage 1 · 云海木栈道", "floor_y": -4.0, "warp": Vector3(0, 0.5, 0)},
	{"id": 2, "name": "Stage 2 · 平衡木与跨栏", "floor_y": 0.0, "warp": Vector3(0, 3.3, -21.2)},
	{"id": 3, "name": "Stage 3 · 高空斜坡跳台", "floor_y": 3.0, "warp": Vector3(-2.2, 8.2, -50.2)},
	{"id": 4, "name": "Stage 4 · 保龄球窄木道", "floor_y": 12.0, "warp": Vector3(1.2, 17.8, -76.2)},
	{"id": 5, "name": "Stage 5 · 红白格终点", "floor_y": 19.0, "warp": Vector3(0.5, 24.4, -106.8)},
]

const WORLDS := {
	"sky": {
		"name": "高空云海", "floor_y": -4.0, "wheel": "cheese",
		"sky_top": Color(0.26, 0.54, 0.88), "sky_hor": Color(0.76, 0.88, 0.98),
		"platforms": [
			{"id": "s1_start", "stage": 1, "type": "box", "pos": [0,0,0], "size": [5.5,1.0,6.5], "mat": "wood_yellow_trim", "ropes": true},
			{"id": "s1_plank1", "stage": 1, "type": "box", "pos": [0,0.3,-6.2], "size": [2.8,0.5,4.2], "mat": "wood_yellow_trim"},
			{"id": "s1_cap_bridge", "stage": 1, "type": "cylinder", "pos": [0,0.8,-11.2], "size": [3.2,0.6,3.2], "mat": "wood_yellow_trim"},
			{"id": "s1_ramp1", "stage": 1, "type": "ramp", "pos": [0,1.9,-16.2], "size": [3.2,0.6,5.2], "slope": 0.36, "mat": "ramp_yellow"},
			{"id": "s1_cp1", "stage": 1, "type": "box", "pos": [0,2.9,-21.2], "size": [4.8,0.8,4.8], "mat": "wood_yellow_trim", "ropes": true, "pins": true, "cp": 1},
			{"id": "s2_board1", "stage": 2, "type": "box", "pos": [0,3.6,-26.5], "size": [4.2,0.6,4.2], "mat": "wood_yellow_trim", "pins": true},
			{"id": "s2_donut1", "stage": 2, "type": "cylinder", "pos": [2.8,4.5,-31.0], "size": [3.4,0.7,3.4], "mat": "hurdle_red"},
			{"id": "s2_tin1", "stage": 2, "type": "cylinder", "pos": [2.8,5.5,-35.8], "size": [3.2,0.8,3.2], "mat": "hurdle_blue"},
			{"id": "s2_move1", "stage": 2, "type": "moving", "pos": [0,6.2,-40.5], "size": [3.0,0.5,3.0], "axis": "x", "amp": 1.6, "spd": 1.4, "phase": 0.0, "mat": "beam_yellow"},
			{"id": "s2_move2", "stage": 2, "type": "moving", "pos": [-2.2,7.0,-45.2], "size": [3.0,0.5,3.0], "axis": "x", "amp": 1.4, "spd": 1.6, "phase": 1.8, "mat": "beam_yellow"},
			{"id": "s2_cp2", "stage": 2, "type": "box", "pos": [-2.2,7.8,-50.2], "size": [5.0,0.8,5.0], "mat": "wood_yellow_trim", "ropes": true, "cp": 2},
			{"id": "s3_pot1", "stage": 3, "type": "cylinder", "pos": [-2.2,8.8,-55.5], "size": [3.6,1.0,3.6], "mat": "crate_mouse"},
			{"id": "s3_boost1", "stage": 3, "type": "boost", "pos": [-2.2,9.4,-55.5], "size": [1.8,0.25,1.8], "boost": 16.5, "mat": "steam"},
			{"id": "s3_pot_high1", "stage": 3, "type": "cylinder", "pos": [-2.2,12.6,-60.2], "size": [4.2,0.9,4.2], "mat": "wood_yellow_trim", "pins": true},
			{"id": "s3_pan_ramp", "stage": 3, "type": "ramp", "pos": [1.2,13.7,-64.8], "size": [3.0,0.5,5.0], "slope": 0.38, "mat": "ramp_yellow"},
			{"id": "s3_ladle", "stage": 3, "type": "box", "pos": [1.2,14.8,-70.0], "size": [1.9,0.45,4.6], "mat": "beam_yellow"},
			{"id": "s3_boost2", "stage": 3, "type": "boost", "pos": [1.2,15.1,-71.5], "size": [1.6,0.25,1.6], "boost": 16.2, "mat": "steam"},
			{"id": "s3_cp3", "stage": 3, "type": "box", "pos": [1.2,17.4,-76.2], "size": [5.0,0.8,5.0], "mat": "wood_yellow_trim", "ropes": true, "cp": 3},
			{"id": "s4_plank1", "stage": 4, "type": "box", "pos": [1.2,18.2,-81.8], "size": [1.7,0.45,5.0], "mat": "beam_yellow"},
			{"id": "s4_move1", "stage": 4, "type": "moving", "pos": [1.2,19.2,-87.0], "size": [2.8,0.5,2.8], "axis": "z", "amp": 0.9, "spd": 1.5, "phase": 0.5, "mat": "crate_mouse"},
			{"id": "s4_plank2", "stage": 4, "type": "box", "pos": [-2.0,20.2,-91.5], "size": [2.2,0.45,4.2], "mat": "wood_yellow_trim", "pins": true},
			{"id": "s4_ramp", "stage": 4, "type": "ramp", "pos": [-2.0,21.6,-96.8], "size": [2.8,0.5,5.4], "slope": 0.42, "mat": "ramp_yellow"},
			{"id": "s4_move2", "stage": 4, "type": "moving", "pos": [0.5,23.0,-102.0], "size": [3.0,0.5,3.0], "axis": "x", "amp": 1.65, "spd": 1.7, "phase": 0.0, "mat": "hurdle_red"},
			{"id": "s4_cp4", "stage": 4, "type": "box", "pos": [0.5,24.0,-106.8], "size": [5.0,0.8,5.0], "mat": "wood_yellow_trim", "ropes": true, "cp": 4},
			{"id": "s5_step1", "stage": 5, "type": "box", "pos": [0.5,25.0,-112.0], "size": [3.2,0.6,3.5], "mat": "wood_yellow_trim", "pins": true},
			{"id": "s5_step2", "stage": 5, "type": "box", "pos": [3.2,26.2,-115.8], "size": [3.0,0.6,3.2], "mat": "hurdle_blue"},
			{"id": "s5_step3", "stage": 5, "type": "box", "pos": [0.5,27.4,-119.6], "size": [3.0,0.6,3.2], "mat": "beam_yellow"},
			{"id": "s5_boost", "stage": 5, "type": "boost", "pos": [0.5,27.8,-120.2], "size": [1.8,0.25,1.8], "boost": 20.5, "mat": "steam"},
			{"id": "s5_goal", "stage": 5, "type": "box", "pos": [0.5,31.2,-125.5], "size": [7.0,1.0,7.0], "mat": "wood_yellow_trim", "ropes": true, "goal": true},
		]
	},
	"sewer": {
		"name": "下水道", "floor_y": -5.5, "wheel": "cap",
		"sky_top": Color(0.06, 0.09, 0.11), "sky_hor": Color(0.14, 0.20, 0.22),
		"platforms": [
			{"id": "sw_start", "stage": 1, "type": "box", "pos": [0,0,0], "size": [5.2,1.0,5.6], "mat": "stone"},
			{"id": "sw_tire", "stage": 1, "type": "cylinder", "pos": [0,0.15,-6.4], "size": [5.8,0.6,5.8], "mat": "tire_puddle", "sludge": true},
			{"id": "sw_leaf1", "stage": 1, "type": "cylinder", "pos": [-1.1,0.52,-4.8], "size": [1.6,0.14,1.6], "mat": "leaf"},
			{"id": "sw_leaf2", "stage": 1, "type": "cylinder", "pos": [0.9,0.54,-6.4], "size": [1.7,0.14,1.7], "mat": "leaf"},
			{"id": "sw_leaf3", "stage": 1, "type": "cylinder", "pos": [-0.3,0.54,-8.1], "size": [1.6,0.14,1.6], "mat": "leaf"},
			{"id": "sw_paint", "stage": 1, "type": "cylinder", "pos": [0,1.1,-12.2], "size": [3.0,1.2,3.0], "mat": "paint_can"},
			{"id": "sw_ramp1", "stage": 1, "type": "ramp", "pos": [0,2.5,-17.5], "size": [2.4,0.6,5.4], "slope": 0.36, "mat": "matchbox_pipe"},
			{"id": "sw_coins", "stage": 1, "type": "cylinder", "pos": [0,3.55,-22.2], "size": [3.2,0.9,3.2], "mat": "coin_stack", "cp": 1},
			{"id": "sw_ramp2", "stage": 2, "type": "ramp", "pos": [0,4.9,-27.6], "size": [2.8,0.5,5.2], "slope": 0.38, "mat": "hazard_ramp"},
			{"id": "sw_spoon", "stage": 2, "type": "cylinder", "pos": [0,5.9,-32.8], "size": [3.8,0.8,3.8], "mat": "spoon_basin"},
			{"id": "sw_beam", "stage": 2, "type": "box", "pos": [0,6.6,-38.6], "size": [1.5,0.45,5.6], "mat": "beam_yellow"},
			{"id": "sw_boost", "stage": 2, "type": "boost", "pos": [0,6.9,-40.8], "size": [1.6,0.25,1.6], "boost": 16.5, "mat": "steam"},
			{"id": "sw_goal", "stage": 3, "type": "cylinder", "pos": [0,9.8,-46.2], "size": [5.4,0.9,5.4], "mat": "manhole_goal", "goal": true},
		]
	},
	"park": {
		"name": "阳光公园", "floor_y": -4.5, "wheel": "donut",
		"sky_top": Color(0.28, 0.62, 0.92), "sky_hor": Color(0.78, 0.92, 0.96),
		"platforms": [
			{"id": "pk_start", "stage": 1, "type": "box", "pos": [0,0,0], "size": [6.0,1.0,6.2], "mat": "grass_lawn"},
			{"id": "pk_plank1", "stage": 1, "type": "box", "pos": [0,0.5,-6.2], "size": [2.6,0.45,4.6], "mat": "wood_yellow_trim"},
			{"id": "pk_barrel", "stage": 1, "type": "cylinder", "pos": [0,1.3,-11.4], "size": [3.2,1.4,3.2], "mat": "barrel_hazard"},
			{"id": "pk_ramp", "stage": 1, "type": "ramp", "pos": [0,2.8,-17.2], "size": [3.4,0.6,6.0], "slope": 0.40, "mat": "ramp_yellow"},
			{"id": "pk_cp1", "stage": 2, "type": "cylinder", "pos": [0,4.1,-22.8], "size": [3.4,0.9,3.4], "mat": "squeak_bottle", "cp": 1},
			{"id": "pk_move1", "stage": 2, "type": "moving", "pos": [0,4.9,-28.2], "size": [2.8,0.5,2.8], "axis": "x", "amp": 2.0, "spd": 1.5, "phase": 0.0, "mat": "beam_yellow"},
			{"id": "pk_soda", "stage": 2, "type": "cylinder", "pos": [0,5.7,-33.6], "size": [3.0,1.0,3.0], "mat": "soda_can"},
			{"id": "pk_goal", "stage": 3, "type": "box", "pos": [0,6.6,-40.0], "size": [6.5,1.0,6.5], "mat": "grass_lawn", "goal": true},
		]
	}
}

var world_id: String = "sky"
var wheel_key: String = "cheese"
var platforms: Array[Dictionary] = []
var pos: Vector3 = Vector3.ZERO
var vel: Vector3 = Vector3.ZERO
var heading: float = 0.0
var roll_angle: float = 0.0
var tilt_x: float = 0.0
var tilt_z: float = 0.0
var tilt_vx: float = 0.0
var tilt_vz: float = 0.0
var squash: float = 0.0
var grounded: bool = false
var ground_plat: Dictionary = {}
var coyote_timer: float = 0.0
var is_charging: bool = false
var charge_ratio: float = 0.0
var sliding: bool = false
var slide_visual: float = 0.0
var current_stage: int = 1
var cp_pos: Vector3 = Vector3(0, 0.5, 0)
var activated_cps: Dictionary = {}
var sim_time: float = 0.0
var falls: int = 0
var won: bool = false

# Tunable physics config
var cfg_gravity: float = 26.0
var cfg_speed_scale: float = 1.0
var cfg_jump_scale: float = 1.0
var cfg_hardcore: bool = false

signal evt_jump(ratio: float)
signal evt_land(intensity: float)
signal evt_boost()
signal evt_checkpoint(cp_id: int)
signal evt_fall()
signal evt_victory()

func wheel() -> Dictionary:
	return WHEEL_PRESETS[wheel_key]

func load_world(wid: String) -> void:
	world_id = wid
	var wd: Dictionary = WORLDS[wid]
	platforms.clear()
	for p in wd["platforms"]:
		var pd: Dictionary = p.duplicate(true)
		var pa: Array = pd["pos"]
		pd["base_pos"] = Vector3(pa[0], pa[1], pa[2])
		pd["cur_pos"] = pd["base_pos"]
		pd["delta"] = Vector3.ZERO
		platforms.append(pd)
	wheel_key = wd["wheel"]
	sim_time = 0.0
	falls = 0
	won = false
	activated_cps.clear()
	warp_to_stage(1)

func set_wheel(key: String) -> void:
	if not WHEEL_PRESETS.has(key):
		return
	var next_r: float = WHEEL_PRESETS[key]["radius"]
	var old_r: float = wheel()["radius"]
	if grounded or next_r > old_r:
		pos.y += (next_r - old_r)
	wheel_key = key

func warp_to_stage(stage_id: int) -> void:
	won = false
	activated_cps.clear()
	if world_id == "sky":
		var st: Dictionary = STAGES[clampi(stage_id - 1, 0, STAGES.size() - 1)]
		cp_pos = st["warp"]
		current_stage = st["id"]
		for p in platforms:
			if p.has("cp") and p["stage"] < current_stage:
				activated_cps[p["cp"]] = true
	else:
		cp_pos = Vector3(0.0, 0.5, 0.0)
		current_stage = 1
	reset_to_checkpoint()

func reset_to_checkpoint() -> void:
	var r: float = wheel()["radius"]
	pos = Vector3(cp_pos.x, cp_pos.y + r, cp_pos.z)
	vel = Vector3.ZERO
	heading = 0.0
	roll_angle = 0.0
	tilt_x = 0.0; tilt_z = 0.0; tilt_vx = 0.0; tilt_vz = 0.0
	squash = 0.0
	sliding = false; slide_visual = 0.0
	is_charging = false; charge_ratio = 0.0
	grounded = false; ground_plat = {}
	coyote_timer = COYOTE_TIME

static func surface_at(p: Dictionary, x: float, z: float, margin: float = 0.0) -> Variant:
	var cp: Vector3 = p["cur_pos"]
	var dx := x - cp.x
	var dz := z - cp.z
	var sz: Array = p["size"]
	var hw: float = float(sz[0]) * 0.5 + margin
	if absf(dx) > hw:
		return null
	if p["type"] == "ramp":
		var slope: float = float(p.get("slope", 0.35))
		var factor := sqrt(1.0 + slope * slope)
		var lz: float = dz * factor - float(sz[1]) * 0.5 * slope
		if absf(lz) > float(sz[2]) * 0.5 + margin:
			return null
		return cp.y + (float(sz[1]) * 0.5 - slope * clampf(lz, -float(sz[2]) * 0.5, float(sz[2]) * 0.5)) / factor
	elif p["type"] == "cylinder":
		if dx * dx + dz * dz > hw * hw:
			return null
	else:
		if absf(dz) > float(sz[2]) * 0.5 + margin:
			return null
	return cp.y + float(sz[1]) * 0.5

func _wheel_radius_along(nx: float, ny: float, nz: float) -> float:
	var fx := -sin(heading)
	var fz := -cos(heading)
	var ax := cos(heading)
	var az := -sin(heading)
	var r: float = wheel()["radius"]
	var t: float = wheel()["half_w"]
	var along_f := nx * fx + nz * fz
	var along_a := nx * ax + nz * az
	return Vector3(along_f * r, along_a * t, ny * r).length()

func step(dt: float, forward: float, steer: float, brake: bool, jump_held: bool, jump_pressed: bool, jump_released: bool) -> void:
	if won:
		return
	sim_time += dt
	for p in platforms:
		if p["type"] == "moving":
			var prev: Vector3 = p["cur_pos"]
			var next: Vector3 = p["base_pos"]
			var off := sin(sim_time * float(p.get("spd", 1.4)) + float(p.get("phase", 0.0))) * float(p.get("amp", 1.5))
			if p.get("axis", "x") == "x": next.x += off
			else: next.z += off
			p["delta"] = next - prev
			p["cur_pos"] = next

	if grounded and not ground_plat.is_empty() and ground_plat["type"] == "moving":
		pos += ground_plat["delta"]

	var w := wheel()
	var spd_xz := Vector2(vel.x, vel.z).length()
	var slow_fac := 1.45 if spd_xz < 4.0 else 0.72
	var chg_turn := 0.6 if is_charging else 1.0
	heading += steer * float(w["turn"]) * slow_fac * chg_turn * (0.65 if brake else 1.0) * dt
	var fx := -sin(heading)
	var fz := -cos(heading)

	var can_charge := (grounded or coyote_timer > 0.0) and not sliding
	if not can_charge:
		is_charging = false; charge_ratio = 0.0
	if can_charge and not is_charging and (jump_held or jump_pressed):
		is_charging = true
		vel.x *= AIM_SPEED; vel.z *= AIM_SPEED
	if is_charging and not jump_released:
		charge_ratio = minf(1.0, charge_ratio + dt / float(w["charge"]))
	var auto_jump := is_charging and charge_ratio >= 1.0
	squash += ((charge_ratio if is_charging else 0.0) - squash) * (1.0 - exp(-20.0 * dt))

	# Drive
	var factor := AIM_SPEED if is_charging else 1.0
	var accel: float = float(w["accel"]) * factor
	var limit: float = float(w["max_spd"]) * cfg_speed_scale * factor
	if grounded:
		var side_drag: float = 0.6 if sliding else float(w["grip"])
		var side := (-vel.x * fz + vel.z * fx) * exp(-side_drag * dt)
		var along: float = (vel.x * fx + vel.z * fz) + (0.0 if sliding else accel * forward * dt)
		var mud: float = 5.5 if (not sliding and ground_plat.get("sludge", false)) else 0.0
		var fdrag: float = 0.55 if sliding else (13.0 if brake else (mud if forward != 0.0 else 2.2 + mud))
		along = clampf(along * exp(-fdrag * dt), -limit, limit)
		vel.x = fx * along - fz * side
		vel.z = fz * along + fx * side
		var slope: float = float(ground_plat.get("slope", 0.0))
		if not brake and slope != 0.0:
			vel.z += cfg_gravity * slope / (1.0 + slope * slope) * dt * factor
	else:
		vel.x += fx * forward * accel * 0.42 * dt
		vel.z += fz * forward * accel * 0.42 * dt

	if is_charging and (jump_released or auto_jump):
		var ratio := 0.0 if charge_ratio * float(w["charge"]) <= 0.05 else charge_ratio
		var sludge_sc := 0.72 if (not sliding and ground_plat.get("sludge", false)) else 1.0
		vel.y = lerpf(float(w["min_j"]), float(w["max_j"]), pow(ratio, 0.85)) * cfg_jump_scale * sludge_sc
		vel.x += fx * 1.8 * ratio
		vel.z += fz * 1.8 * ratio
		grounded = false; ground_plat = {}; coyote_timer = 0.0
		is_charging = false; charge_ratio = 0.0
		evt_jump.emit(ratio)
	else:
		vel.y -= cfg_gravity * dt

	var prev_bottom: float = pos.y - float(w["radius"])
	var prev_z: float = pos.z
	pos += vel * dt
	roll_angle -= (vel.x * fx + vel.z * fz) * dt / float(w["radius"])

	_land(prev_bottom, prev_z)
	_resolve_solid_collisions()
	if won:
		return

	if not grounded:
		coyote_timer = maxf(0.0, coyote_timer - dt)
		if coyote_timer < 1e-6:
			coyote_timer = 0.0; is_charging = false; charge_ratio = 0.0

	var sens: float = 1.0 / float(w["stab"])
	var lean: float = steer * (0.5 + 0.55 * Vector2(vel.x, vel.z).length() / float(w["max_spd"]))
	var tx := 0.0 if brake else -forward * 0.42 * sens
	var tz := 0.0 if brake else lean * sens
	var spr := 28.0 if brake else 14.0
	tilt_vx += ((tx - tilt_x) * spr - tilt_vx * 5.0) * dt
	tilt_vz += ((tz - tilt_z) * spr - tilt_vz * 5.0) * dt
	tilt_x = clampf(tilt_x + tilt_vx * dt, -1.2, 1.2)
	tilt_z = clampf(tilt_z + tilt_vz * dt, -1.2, 1.2)

	var floor_lim: float = float(STAGES[current_stage - 1]["floor_y"]) if world_id == "sky" else float(WORLDS[world_id]["floor_y"])
	var unbal := cfg_hardcore and grounded and Vector2(tilt_x, tilt_z).length() > 1.05
	if unbal or pos.y < floor_lim:
		falls += 1
		reset_to_checkpoint()
		evt_fall.emit()

func _land(prev_bottom: float, prev_z: float) -> void:
	var was_grounded := grounded
	grounded = false
	ground_plat = {}
	if vel.y > 0.0:
		return
	var r: float = wheel()["radius"]
	var best_y := -INF
	var hit: Dictionary = {}
	var hit_clear := r
	for p in platforms:
		var top = surface_at(p, pos.x, pos.z, 0.02)
		if top == null or float(top) <= best_y:
			continue
		var clear := r * sqrt(1.0 + pow(float(p.get("slope", 0.35)), 2.0)) if p["type"] == "ramp" else r
		var step_up := (0.27 if p["type"] == "boost" else 0.09) if was_grounded else 0.001
		var step_down := 0.09 if was_grounded else 0.0
		var prev_top: float = float(top)
		if p["type"] == "ramp":
			var pt = surface_at(p, pos.x, prev_z, 0.02)
			if pt != null: prev_top = float(pt)
		elif not was_grounded:
			prev_top = float(top) - p["delta"].y
		if prev_bottom + step_up >= prev_top and pos.y - clear <= float(top) + step_down:
			best_y = float(top)
			hit = p
			hit_clear = clear
	if hit.is_empty():
		return
	pos.y = best_y + hit_clear
	current_stage = maxi(current_stage, int(hit.get("stage", 1)))
	if hit["type"] == "boost":
		is_charging = false; charge_ratio = 0.0; coyote_timer = 0.0
		squash = 0.8
		vel.y = float(hit.get("boost", 16.5))
		evt_boost.emit()
		return

	var impact := -vel.y
	if not was_grounded and impact > 3.5:
		var inten := minf(1.0, impact / 18.0)
		squash = inten
		evt_land.emit(inten)

	if hit.has("cp"):
		var cp_id: int = hit["cp"]
		current_stage = maxi(current_stage, int(hit["stage"]) + 1)
		if not activated_cps.has(cp_id):
			activated_cps[cp_id] = true
			cp_pos = Vector3(hit["cur_pos"].x, best_y, hit["cur_pos"].z)
			evt_checkpoint.emit(cp_id)

	var bnc: float = wheel()["bounce"]
	if impact > 7.0 and bnc > 0.2 and not hit.get("goal", false) and not hit.has("cp"):
		vel.y = impact * bnc
		coyote_timer = 0.0
		return

	vel.y = 0.0
	grounded = true
	ground_plat = hit
	coyote_timer = COYOTE_TIME
	if hit.get("goal", false):
		won = true
		is_charging = false; charge_ratio = 0.0
		vel.x = 0.0; vel.z = 0.0
		evt_victory.emit()

func _resolve_solid_collisions() -> void:
	var r: float = wheel()["radius"]
	for p in platforms:
		if p["type"] == "boost":
			continue
		var cp: Vector3 = p["cur_pos"]
		var sz: Array = p["size"]
		var w: float = sz[0]; var h: float = sz[1]; var d: float = sz[2]
		var top := cp.y + h * 0.5
		var bottom := cp.y - h * 0.5
		if p.get("ropes", false) and pos.y + r > top and pos.y - r < top + 0.85 and absf(pos.z - cp.z) <= d * 0.5:
			var rail_x := w * 0.5 - 0.08
			var r_side := _wheel_radius_along(1.0, 0.0, 0.0)
			if pos.x < cp.x - rail_x + r_side:
				pos.x = cp.x - rail_x + r_side
				if vel.x < 0.0: vel.x = 0.0
			elif pos.x > cp.x + rail_x - r_side:
				pos.x = cp.x + rail_x - r_side
				if vel.x > 0.0: vel.x = 0.0
		if not ground_plat.is_empty() and p["id"] == ground_plat["id"]:
			continue
		if p["type"] == "ramp":
			continue
		if pos.y - r >= top - 0.08 or pos.y + r <= bottom:
			continue
		if p["type"] == "cylinder":
			var dx := pos.x - cp.x; var dz := pos.z - cp.z
			var xzd := sqrt(dx * dx + dz * dz)
			var rad := w * 0.5
			var cx := cp.x + dx * (rad / xzd) if (xzd > rad and xzd > 1e-6) else pos.x
			var cz := cp.z + dz * (rad / xzd) if (xzd > rad and xzd > 1e-6) else pos.z
			var cy := clampf(pos.y, bottom, top)
			var v := Vector3(pos.x - cx, pos.y - cy, pos.z - cz)
			var dist := v.length()
			if dist > 1e-6:
				var n := v / dist
				var eff_r := _wheel_radius_along(n.x, n.y, n.z)
				if dist < eff_r:
					pos += n * (eff_r - dist)
					var vn := vel.dot(n)
					if vn < 0.0: vel -= n * vn
		else:
			var cx := clampf(pos.x, cp.x - w * 0.5, cp.x + w * 0.5)
			var cy := clampf(pos.y, bottom, top)
			var cz := clampf(pos.z, cp.z - d * 0.5, cp.z + d * 0.5)
			var v := Vector3(pos.x - cx, pos.y - cy, pos.z - cz)
			var dist := v.length()
			if dist > 1e-6:
				var n := v / dist
				var eff_r := _wheel_radius_along(n.x, n.y, n.z)
				if dist < eff_r:
					pos += n * (eff_r - dist)
					var vn := vel.dot(n)
					if vn < 0.0: vel -= n * vn
