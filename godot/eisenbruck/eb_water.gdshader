shader_type spatial;
render_mode cull_disabled, depth_prepass_alpha;

varying vec3 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = world_pos.xz;
	float w1 = sin(p.x * 0.42 + p.y * 0.26 - TIME * 1.4);
	float w2 = sin(p.x * 0.19 - p.y * 0.53 + TIME * 1.8) * 0.6;
	float w3 = cos(p.x * 1.35 + p.y * 1.15 - TIME * 2.4) * 0.35;
	float ripple = (w1 + w2 + w3) * 0.5;

	// Deep alpine river teal-blue with realistic Fresnel sky reflection
	vec3 deep_col = vec3(0.055, 0.125, 0.165);
	vec3 shallow_col = vec3(0.11, 0.19, 0.18);
	vec3 sky_col = vec3(0.46, 0.58, 0.72);

	float ndotv = clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0);
	float fresnel = pow(1.0 - ndotv, 3.2);

	vec3 base = mix(deep_col, shallow_col, clamp(0.35 + ripple * 0.25, 0.0, 1.0));
	ALBEDO = mix(base, sky_col, fresnel * 0.62) * (0.94 + 0.07 * ripple);
	ROUGHNESS = clamp(0.14 + 0.06 * ripple, 0.06, 0.32);
	METALLIC = 0.08;
	SPECULAR = 0.65;
	ALPHA = 0.90;
}
