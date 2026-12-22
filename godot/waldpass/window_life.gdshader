shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform vec2 pane_min;
uniform vec2 pane_size;
uniform vec4 cloth : source_color;
uniform bool parted;
varying vec2 pane;

void vertex() {
	pane = clamp((VERTEX.xy - pane_min) / pane_size, vec2(0.0), vec2(1.0));
}

void fragment() {
	vec3 glass = mix(vec3(0.022, 0.036, 0.040), vec3(0.078, 0.104, 0.107), pane.y);
	float hem = 0.56 + 0.08 * sin(pane.x * 17.0);
	float cotton = smoothstep(hem - 0.02, hem + 0.02, pane.y);
	if (parted) {
		float separation = 0.15 + 0.08 * pane.y;
		cotton *= smoothstep(separation - 0.025, separation + 0.025, abs(pane.x - 0.5));
	}
	float fold = 0.72 + 0.22 * cos(pane.x * 104.0) + 0.06 * sin(pane.x * 203.0);
	vec3 color = mix(glass, cloth.rgb * fold * 0.64, cotton);
	float sheen = smoothstep(0.965, 0.997, 1.0 - abs(pane.y - 0.75 * pane.x - 0.22));
	ALBEDO = color + (1.0 - cotton * 0.65) * sheen * vec3(0.043, 0.051, 0.057);
	ROUGHNESS = mix(0.25, 0.55, cotton);
	SPECULAR = 0.30;
}
