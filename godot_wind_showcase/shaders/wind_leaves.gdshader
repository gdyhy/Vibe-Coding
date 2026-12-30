shader_type spatial;
render_mode cull_disabled, depth_draw_opaque;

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
uniform float leaf_flutter_weight : hint_range(0.0, 1.0) = 1.0;
uniform float model_height = 5.5;
uniform bool use_alpha_scissor = false;

void vertex() {
	vec3 world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	mat3 inv_model = mat3(inverse(MODEL_MATRIX));
	float h_norm = clamp(world_pos.y / max(model_height, 0.1), 0.0, 1.0);
	float trunk_sway = pow(h_norm, 1.75);
	float phase = world_pos.x * 12.9898 + world_pos.y * 78.233 + world_pos.z * 37.719;
	float t = TIME * wind_speed;
	vec3 dir = length(wind_dir) > 0.001 ? normalize(wind_dir) : vec3(1.0, 0.0, 0.0);

	float sway = sin(t * 1.1 + phase * 0.15) * 0.5 + 0.5;
	float gust = mix(1.0, 0.65 + 0.55 * sin(dot(world_pos.xz, dir.xz) * 0.65 - t * 1.4), wind_gust);

	vec3 world_offset = dir * (wind_strength * 0.22 * trunk_sway * (0.4 + 0.6 * sway) * gust);
	float flutter = sin(t * 5.4 + phase + world_pos.x * 3.1 + world_pos.z * 2.7);
	vec3 world_norm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	world_offset += world_norm * (flutter * wind_strength * 0.045 * leaf_flutter_weight * gust);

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
	if (use_alpha_scissor) {
		ALPHA = tex.a * albedo_color.a;
		ALPHA_SCISSOR_THRESHOLD = 0.35;
	}
}
