shader_type spatial;
render_mode blend_add, depth_draw_never, cull_disabled, unshaded, shadows_disabled, fog_disabled;
// Błyski, iskry i smugacze. Smuga ma zawsze co najmniej ułamek szerokości ekranu, żeby była widoczna z kamery RTS.
varying flat vec2 state;      // wiek 0-1, ziarno
varying flat float streak;

void vertex() {
	vec3 along = MODEL_MATRIX[1].xyz;
	float width = length(MODEL_MATRIX[0].xyz);
	vec3 centre = MODEL_MATRIX[3].xyz;
	state = INSTANCE_CUSTOM.yz;
	streak = step(0.001, abs(length(along) - width));
	vec3 eye = CAMERA_POSITION_WORLD - centre;
	vec3 world;
	if (streak > 0.5) {
		float least = length(eye) * 0.0022;
		vec3 side = normalize(cross(along, eye) + vec3(1.0e-5));
		world = centre + along * (VERTEX.y - 0.5) + side * VERTEX.x * 2.0 * max(width, least);
	} else {
		vec3 right = INV_VIEW_MATRIX[0].xyz;
		vec3 up = INV_VIEW_MATRIX[1].xyz;
		world = centre + (right * VERTEX.x + up * VERTEX.y) * width * 2.0;
	}
	VERTEX = (inverse(MODEL_MATRIX) * vec4(world, 1.0)).xyz;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float core;
	float strength = COLOR.a;
	if (streak > 0.5) {
		core = pow(max(0.0, 1.0 - abs(p.x)), 1.6) * smoothstep(0.0, 0.75, 1.0 - UV.y) * smoothstep(0.0, 0.08, UV.y);
		strength *= 1.0 - smoothstep(0.85, 1.0, state.x);
	} else {
		float r = length(p);
		float spikes = 0.65 + 0.35 * cos(atan(p.y, p.x) * 5.0 + state.y * 40.0);
		core = pow(max(0.0, 1.0 - r), 2.2) + 0.5 * pow(max(0.0, 1.0 - r / spikes), 1.5);
		strength *= 1.0 - state.x;
	}
	ALBEDO = mix(COLOR.rgb, vec3(1.0, 0.94, 0.80), clamp(core * core, 0.0, 1.0) * (streak > 0.5 ? 0.22 : 1.0)) * core * (streak > 0.5 ? 1.9 : 3.2) * strength;
}
