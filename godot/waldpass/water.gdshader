shader_type spatial;
render_mode cull_disabled, depth_prepass_alpha;

uniform sampler2D hydrology : hint_default_black, filter_linear_mipmap, repeat_disable;
uniform vec2 extent = vec2(2000.0, 1300.0);

// The ground maps hold one texel per metre, the first and the last on the map's edges.
vec2 ground_uv(vec2 xz) {
	return (xz + 0.5) / (extent + 1.0);
}
varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float depth = texture(hydrology, ground_uv(world.xz)).g;
	if (depth < 0.016) {
		discard;
	}
	// Each wave train fades out once a pixel spans about half a wave: farther off it would only show as a grid.
	vec2 phase = vec2(world.x * 6.7 + world.z * 3.8 - TIME * 1.9, world.x * 4.1 - world.z * 9.1 + TIME * 2.2);
	vec2 near = 1.0 - smoothstep(vec2(0.5), vec2(1.8), fwidth(phase));
	float ripples = sin(phase.x) * near.x + 0.45 * sin(phase.y) * near.y;
	vec3 clear_bank = vec3(0.13, 0.16, 0.089);
	vec3 silty_water = vec3(0.038, 0.086, 0.077);
	ALBEDO = mix(clear_bank, silty_water, smoothstep(0.028, 0.48, depth)) * (0.95 + 0.047 * ripples);
	SPECULAR = 0.28;
	ROUGHNESS = 0.42 + 0.045 * ripples;
	ALPHA = mix(0.74, 0.96, smoothstep(0.035, 0.38, depth));
}
