shader_type spatial;
render_mode cull_disabled;

uniform sampler2D wear : filter_linear_mipmap, repeat_enable;
uniform vec3 pivot;
uniform bool canvas;
uniform bool wheel;
uniform float roughness;
uniform float metallic;
varying vec3 rest;

void vertex() {
	// Keep the pattern aligned across closed seams and fixed to the moving leaf.
	rest = VERTEX + pivot;
}

void fragment() {
	vec2 uv = vec2(rest.z + rest.x * 0.74, rest.y + rest.x * 0.52) * 0.5;
	if (wheel) {
		uv = rest.zy + rest.x * vec2(0.52, 0.36);
	}
	vec3 mask = texture(wear, uv).rgb;
	float grain = mask.b - 0.5;
	vec3 base = COLOR.rgb * (1.0 + grain * 0.55);
	if (wheel) {
		float rim = smoothstep(0.17, 0.39, length(rest.yz));
		ALBEDO = mix(base, vec3(0.36, 0.29, 0.21), mask.r * (0.23 + 0.44 * rim));
		ROUGHNESS = 0.93;
	} else if (canvas) {
		float seam = 1.0 - smoothstep(0.0, 0.024 + fwidth(rest.z), abs(rest.z + 1.12));
		ALBEDO = COLOR.rgb * (1.0 + grain * 0.25 - 0.13 * seam);
		ROUGHNESS = 0.98;
	} else {
		float arch = length(vec2(abs(rest.z) - 1.19, rest.y - 0.385));
		float spray = 1.0 - smoothstep(0.47, 0.85, arch);
		float edge = min(abs(arch - 0.48), min(abs(rest.y - 0.635), abs(rest.y - 1.17)));
		float exposed = smoothstep(0.69, 0.85, abs(rest.x));
		float ends = smoothstep(1.78, 1.93, abs(rest.z));
		float outer = max(exposed, ends);
		float reach = 0.92 + 0.23 * spray + 0.48 * grain;
		float dirt = (1.0 - smoothstep(0.38, reach, rest.y)) * outer;
		dirt *= 0.14 + 0.67 * mask.r + 0.24 * smoothstep(0.61, 0.79, mask.r);
		float rubbed = (1.0 - smoothstep(0.0, 0.041, edge)) * outer;
		float chips = mask.g * (0.13 + 0.75 * rubbed + 0.15 * ends);
		vec3 paint = mix(base, vec3(0.49, 0.46, 0.38), chips);
		ALBEDO = mix(paint, vec3(0.46, 0.37, 0.255), dirt);
		ROUGHNESS = mix(roughness, 0.96, dirt);
		METALLIC = mix(metallic, 0.39, chips) * (1.0 - dirt);
	}
}
