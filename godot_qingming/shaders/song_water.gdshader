shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_disabled, specular_schlick_ggx;

uniform sampler2D depth_tex : hint_depth_texture, filter_linear_mipmap;
uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap;

uniform vec3 shallow_color : source_color = vec3(0.08, 0.21, 0.18);
uniform vec3 deep_color : source_color = vec3(0.03, 0.10, 0.09);
uniform vec3 sky_tint : source_color = vec3(0.46, 0.58, 0.60);
uniform float flow_speed = 1.5;

void fragment() {
	vec3 world_pos = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float t = TIME * flow_speed;
	float ch = 115.0 + 1.55 * sin(0.185 * world_pos.z) * smoothstep(2.0, 10.0, abs(world_pos.z));
	if (abs(world_pos.x - ch) > 3.85) {
		discard;
	}

	float a = sin(12.0 * world_pos.z + 2.7 * world_pos.x - t * 1.4 + sin(11.0 * world_pos.x + t));
	float b = sin(23.0 * world_pos.z - 4.0 * world_pos.x - t * 1.7 + sin(world_pos.z * 3.2 + t));
	float c = cos(7.0 * world_pos.z + 5.0 * world_pos.x + t * 0.7);
	float ripple = (a + b + c) * 0.333;

	vec3 n_perturb = normalize(vec3(ripple * 0.16, 1.0, (a - b) * 0.14));
	NORMAL = normalize((VIEW_MATRIX * vec4(n_perturb, 0.0)).xyz);

	// Depth-based shoreline foam & translucency
	float depth_raw = texture(depth_tex, SCREEN_UV).r;
	vec3 ndc = vec3(SCREEN_UV * 2.0 - 1.0, depth_raw);
	vec4 view_pos = INV_PROJECTION_MATRIX * vec4(ndc, 1.0);
	view_pos.xyz /= view_pos.w;
	float water_depth = max(0.0, -view_pos.z - (-VERTEX.z));

	vec2 refr_uv = clamp(SCREEN_UV + vec2(ripple, a - b) * 0.005, vec2(0.001), vec2(0.999));
	vec3 under_col = texture(screen_tex, refr_uv).rgb;

	float fresnel = pow(1.0 - clamp(dot(normalize(VIEW), NORMAL), 0.0, 1.0), 3.0);
	float glint = smoothstep(0.65, 0.94, ripple + 0.2 * sin(16.0 * world_pos.x + 8.0 * world_pos.z + t));
	vec3 water_col = mix(shallow_color, deep_color, clamp(water_depth * 0.85, 0.0, 1.0));
	water_col = mix(under_col, water_col, clamp(0.45 + water_depth * 0.45, 0.35, 0.92));
	water_col = mix(water_col, sky_tint, 0.16 + 0.42 * fresnel) + vec3(0.16, 0.18, 0.15) * glint;

	float foam = (1.0 - smoothstep(0.0, 0.22, water_depth)) * (0.45 + 0.35 * sin(world_pos.z * 8.0 - t * 2.0));
	ALBEDO = mix(water_col, vec3(0.86, 0.89, 0.84), clamp(foam, 0.0, 0.65));
	ROUGHNESS = 0.07;
	METALLIC = 0.05;
}
