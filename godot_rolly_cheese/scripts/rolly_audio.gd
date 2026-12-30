extends Node

var muted: bool = false
var _player: AudioStreamPlayer

func _ready() -> void:
	_player = AudioStreamPlayer.new()
	add_child(_player)

func set_muted(m: bool) -> void:
	muted = m

func _play_tone(freq_start: float, freq_end: float, dur: float, vol: float = 0.35, wave: String = "sine") -> void:
	if muted or _player == null:
		return
	var rate := 22050
	var count := int(rate * dur)
	var data := PackedByteArray()
	data.resize(count * 2)
	var phase := 0.0
	for i in range(count):
		var t := float(i) / float(count)
		var f := lerpf(freq_start, freq_end, t)
		phase += f * TAU / float(rate)
		var s := sin(phase)
		if wave == "tri":
			s = 2.0 * absf(2.0 * (phase / TAU - floorf(phase / TAU + 0.5))) - 1.0
		elif wave == "noise":
			s = randf_range(-1.0, 1.0)
		var env := (1.0 - t) * minf(1.0, float(i) / 120.0)
		var sample := int(clampf(s * env * vol, -1.0, 1.0) * 32767.0)
		data.encode_s16(i * 2, sample)
	var stream := AudioStreamWAV.new()
	stream.format = AudioStreamWAV.FORMAT_16_BITS
	stream.mix_rate = rate
	stream.data = data
	_player.stream = stream
	_player.play()

func play_jump(ratio: float = 0.0) -> void:
	_play_tone(240.0 + ratio * 120.0, 520.0 + ratio * 220.0, 0.16, 0.32, "sine")

func play_land(intensity: float = 0.5) -> void:
	_play_tone(140.0, 55.0, 0.12, clampf(0.2 + intensity * 0.3, 0.15, 0.5), "tri")

func play_boost() -> void:
	_play_tone(320.0, 980.0, 0.28, 0.36, "sine")

func play_checkpoint() -> void:
	_play_tone(523.25, 783.99, 0.26, 0.34, "tri")

func play_fall() -> void:
	_play_tone(420.0, 110.0, 0.38, 0.32, "sine")

func play_victory() -> void:
	_play_tone(523.25, 1046.5, 0.48, 0.40, "tri")
