shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;

varying vec3 v_world_pos;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float noise2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash21(i);
	float b = hash21(i + vec2(1.0, 0.0));
	float c = hash21(i + vec2(0.0, 1.0));
	float d = hash21(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbm(vec2 p) {
	float v = 0.0;
	float a = 0.5;
	for (int i = 0; i < 4; i++) {
		v += a * noise2(p);
		p *= 2.05;
		a *= 0.5;
	}
	return v;
}

void vertex() {
	v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 wp = v_world_pos.xz;
	float n_macro = fbm(wp * 0.14);
	float n_micro = fbm(wp * 1.85);
	float n_fine = noise2(wp * 9.5);

	// COLOR.r = road weight, COLOR.g = damp bank weight, COLOR.b = wheel rut weight
	float path_w = COLOR.r;
	float damp_w = COLOR.g;
	float wheel_w = COLOR.b;

	vec3 grass_a = vec3(0.28, 0.37, 0.17);
	vec3 grass_b = vec3(0.42, 0.48, 0.23);
	vec3 grass_col = mix(grass_a, grass_b, clamp(n_macro * 0.8 + n_micro * 0.35, 0.0, 1.0));
	grass_col *= 0.88 + 0.24 * n_fine;

	vec3 road_a = vec3(0.56, 0.45, 0.31);
	vec3 road_b = vec3(0.68, 0.57, 0.41);
	vec3 road_col = mix(road_a, road_b, clamp(n_micro * 0.7 + n_macro * 0.3, 0.0, 1.0));
	// Pebbles on dirt road
	float pebble = smoothstep(0.76, 0.88, n_fine);
	road_col = mix(road_col, vec3(0.46, 0.40, 0.33), pebble * 0.45);
	road_col *= 1.0 - wheel_w * 0.22;

	vec3 col = mix(grass_col, road_col, path_w);
	// Damp muddy riverbank
	col = mix(col, vec3(0.24, 0.21, 0.15) * (0.85 + 0.3 * n_micro), damp_w * 0.75);

	ALBEDO = col;
	ROUGHNESS = mix(0.94, 0.58, damp_w * 0.7);
	METALLIC = 0.0;

	// Subtle procedural normal perturbation
	float eps = 0.08;
	float h0 = fbm(wp * 2.2);
	float hx = fbm((wp + vec2(eps, 0.0)) * 2.2);
	float hz = fbm((wp + vec2(0.0, eps)) * 2.2);
	vec3 n_pert = normalize(vec3((h0 - hx) * 1.4, 1.0, (h0 - hz) * 1.4));
	NORMAL = normalize((VIEW_MATRIX * vec4(n_pert, 0.0)).xyz);
}
