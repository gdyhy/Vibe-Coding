shader_type canvas_item;

uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap;
uniform float ink_amount : hint_range(0.0, 1.0) = 0.42;

float luma(vec3 c) {
	return dot(c, vec3(0.2126, 0.7152, 0.0722));
}

void fragment() {
	vec3 src = texture(screen_tex, SCREEN_UV).rgb;
	if (ink_amount <= 0.001) {
		COLOR = vec4(src, 1.0);
	} else {
		float lumin = luma(src);
		float value = pow(max(lumin, 0.001), 0.86);
		float paper = fract(52.982 * fract(dot(FRAGCOORD.xy, vec2(0.06711, 0.00584)))) - 0.5;
		vec3 wash = mix(vec3(0.042, 0.068, 0.062), vec3(0.95, 0.90, 0.78), value);
		wash += 0.015 * paper + 0.012 * sin(value * 34.0);

		// Subtle Sobel ink-line edge
		vec2 px = SCREEN_PIXEL_SIZE;
		float tl = luma(texture(screen_tex, SCREEN_UV + vec2(-px.x, -px.y)).rgb);
		float tr = luma(texture(screen_tex, SCREEN_UV + vec2( px.x, -px.y)).rgb);
		float bl = luma(texture(screen_tex, SCREEN_UV + vec2(-px.x,  px.y)).rgb);
		float br = luma(texture(screen_tex, SCREEN_UV + vec2( px.x,  px.y)).rgb);
		float edge = smoothstep(0.10, 0.35, abs(tl - br) + abs(tr - bl));

		vec3 blended = mix(src, wash, ink_amount * 0.78);
		blended = mix(blended, vec3(0.05, 0.07, 0.06), edge * ink_amount * 0.38);
		COLOR = vec4(blended, 1.0);
	}
}
