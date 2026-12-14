shader_type spatial;
render_mode cull_disabled;

// Coordinates stay on the original mesh even as the vehicle and its wheels turn.
uniform bool canvas = false;
uniform float roughness;
uniform vec3 rim_color : source_color = vec3(0.19, 0.215, 0.16);
uniform bool glass = false;
varying vec3 local;

void vertex() {
	local = VERTEX;
}

void fragment() {
	vec3 base = COLOR.rgb;
	ROUGHNESS = roughness;
	if (glass) {
		// Opaque glazing with a cool sky gradient. No extra transparent pass.
		float height = smoothstep(1.69, 2.09, local.y);
		float reflection = smoothstep(1.84, 1.92, local.y + 0.07 * local.z - 0.07);
		ALBEDO = base * (0.67 + 0.72 * height + 0.23 * reflection);
		SPECULAR = 0.62;
	} else if (canvas) {
		// Four spans between the hoops. Fade the narrow seams before they alias.
		float span = (local.z + 3.32) / 0.90;
		float width = max(fwidth(span), 0.001);
		float side = smoothstep(0.66, 1.10, abs(local.x));
		float seam = abs(fract(span + 0.5) - 0.5);
		float fold = cos(span * 6.283 + side * (local.y - 2.2) * 1.6);
		float band = (1.0 - smoothstep(0.012, 0.026 + width, seam)) * (1.0 - smoothstep(0.04, 0.16, width));
		float hem = 1.0 - smoothstep(1.69, 1.87, local.y);
		float fade = 1.0 - smoothstep(0.18, 0.5, width);
		ALBEDO = base * (1.0 - 0.30 * hem + fade * (0.055 * fold - 0.19 * band));
		SPECULAR = 0.30;
	} else {
		// The flat tyre end cap covers the original rim. Shade the inset in the same pass.
		float r = length(local.yz);
		float edge = max(fwidth(r), 0.003);
		float rim = 1.0 - smoothstep(0.29 - edge, 0.29 + edge, r);
		float lip = 1.0 - smoothstep(0.009, 0.023 + edge, abs(r - 0.266));
		float hub = 1.0 - smoothstep(0.095 - edge, 0.095 + edge, r);
		float bevel = smoothstep(0.30, 0.38, r) * (1.0 - smoothstep(0.45, 0.53, r));
		// A repeated ring of recesses is visible only in close views.
		vec2 dir = local.yz / max(r, 0.001);
		vec2 twice = vec2(dir.x * dir.x - dir.y * dir.y, 2.0 * dir.x * dir.y);
		float four = 2.0 * twice.x * twice.x - 1.0;
		float spacing = four * four;
		float inset = smoothstep(0.0, 0.52, spacing - 290.0 * (r - 0.19) * (r - 0.19));
		inset *= 1.0 - smoothstep(0.015, 0.043, edge);
		vec3 steel = mix(base, rim_color, 0.70) * (0.78 + 0.27 * lip + 0.26 * hub - 0.52 * inset);
		ALBEDO = mix(base * (0.73 + 0.36 * bevel), steel, rim);
		ROUGHNESS = mix(roughness, 0.58, rim);
		METALLIC = 0.12 * rim;
	}
}
