class_name WindController
extends Node

@export var wind_strength: float = 0.75
@export var wind_speed: float = 1.3
@export var wind_angle_deg: float = 35.0
@export var wind_gust: float = 1.0

var _elapsed: float = 0.0
var _spring_simulators: Array[SpringBoneSimulator3D] = []

func _ready() -> void:
	_apply_shader_globals()

func register_spring_simulator(sim: SpringBoneSimulator3D) -> void:
	if sim != null and not _spring_simulators.has(sim):
		_spring_simulators.append(sim)

func get_wind_direction() -> Vector3:
	var rad := deg_to_rad(wind_angle_deg)
	return Vector3(cos(rad), 0.0, sin(rad)).normalized()

func set_wind_params(strength: float, speed: float, angle_deg: float, gust: float) -> void:
	wind_strength = strength
	wind_speed = speed
	wind_angle_deg = angle_deg
	wind_gust = gust
	_apply_shader_globals()

func _process(delta: float) -> void:
	_elapsed += delta
	_apply_shader_globals()
	var dir := get_wind_direction()
	var gust_wave := 1.0
	if wind_gust > 0.5:
		gust_wave = 0.7 + 0.5 * sin(_elapsed * wind_speed * 1.4)
	var force := dir * (wind_strength * 2.2 * gust_wave)
	for sim in _spring_simulators:
		if is_instance_valid(sim):
			sim.set_external_force(force)

func _apply_shader_globals() -> void:
	RenderingServer.global_shader_parameter_set(&"wind_dir", get_wind_direction())
	RenderingServer.global_shader_parameter_set(&"wind_strength", wind_strength)
	RenderingServer.global_shader_parameter_set(&"wind_speed", wind_speed)
	RenderingServer.global_shader_parameter_set(&"wind_gust", wind_gust)
