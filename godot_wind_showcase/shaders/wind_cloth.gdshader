shader_type spatial;
render_mode cull_disabled;

global uniform vec3 wind_dir;
global uniform float wind_strength;
global uniform float wind_speed;
global uniform float wind_gust;

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap;
uniform bool use_albedo_tex = false;
uniform vec4 albedo_color : source_color = vec4(1.0);
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap;
uniform bool use_normal_tex = false;
uniform float normal_scale : hint_range(0.0, 4.0) = 1.0;
uniform sampler2D roughness_tex : filter_linear_mipmap;
uniform bool use_roughness_tex = false;
uniform float roughness_val : hint_range(0.0, 1.0) = 0.85;
uniform float model_height = 1.65;

void vertex() {
	vec3 world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	mat3 inv_model = mat3(inverse(MODEL_MATRIX));
	float h_norm = clamp(world_pos.y / max(model_height, 0.1), 0.0, 1.0);
	float cloth_mask = smoothstep(0.88, 0.12, h_norm) * smoothstep(0.01, 0.08, h_norm);
	float t = TIME * wind_speed;
	vec3 dir = length(wind_dir) > 0.001 ? normalize(wind_dir) : vec3(1.0, 0.0, 0.0);
	float gust = mix(1.0, 0.70 + 0.50 * sin(dot(world_pos.xz, dir.xz) * 1.4 - t * 1.6), wind_gust);

	float wave = sin(t * 4.2 + world_pos.y * 8.5 + world_pos.x * 5.0 + world_pos.z * 5.0);
	vec3 world_norm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 world_offset = dir * (wind_strength * 0.028 * cloth_mask * gust);
	world_offset += world_norm * (wave * wind_strength * 0.016 * cloth_mask * gust);

	VERTEX += inv_model * world_offset;
}

void fragment() {
	vec4 tex = use_albedo_tex ? texture(albedo_tex, UV) : vec4(1.0);
	ALBEDO = tex.rgb * albedo_color.rgb;
	if (use_normal_tex) {
		NORMAL_MAP = texture(normal_tex, UV).rgb;
		NORMAL_MAP_DEPTH = normal_scale;
	}
	float r_map = use_roughness_tex ? texture(roughness_tex, UV).g : 1.0;
	ROUGHNESS = max(r_map * roughness_val, 0.72);
	SPECULAR = 0.12;
	METALLIC = 0.0;
}
