shader_type spatial;
render_mode cull_disabled;

uniform sampler2D wear : filter_linear_mipmap, repeat_disable;
uniform vec3 pivot;
const vec3 DUST = vec3(.32, .254, .175);
const vec3 INK = vec3(.018, .020, .019);
const vec3 LABEL = vec3(.52, .45, .26);
varying vec3 rest;
varying vec3 local_normal;

void vertex() {
	// Door meshes stay in their closed coordinates throughout the slide.
	rest = VERTEX + pivot;
	local_normal = NORMAL;
}

vec2 atlas(float z, float y) {
	return vec2((7.0 - z) / 18.0, 1.0 - y / 4.5);
}

void fragment() {
	float side = smoothstep(.34, .82, abs(local_normal.x));
	// Slant the projection on horizontal surfaces to avoid streaks across the roof.
	vec2 uv = atlas(rest.z, rest.y + (1.0-side)*rest.x*.28);
	vec3 mask = texture(wear, uv).rgb;
	float ink = mask.b;
	if (rest.x < 0.0 && rest.z < -2.0) {
		// Mirror only the lettering within its own field, leaving panel seams aligned.
		float center = rest.z < -7.0 ? -8.91 : -4.42;
		ink = texture(wear, atlas(2.0*center-rest.z, rest.y)).b;
	}
	float patina = mask.r - .5;
	float fade = smoothstep(1.9, 3.35, rest.y);
	vec3 base = COLOR.rgb * vec3(1.13, 1.15, 1.01);
	vec3 paint = base * (1.0 + patina*1.48 + fade*.085);
	float chips = smoothstep(.65, .92, mask.r);
	paint = mix(paint, vec3(.43), .42*chips);
	float outer = smoothstep(.38, .92, abs(rest.x));
	float lettering = ink * side * smoothstep(.02, .10, abs(rest.x)) * (rest.z > 0.0 ? outer : 1.0);
	paint = mix(paint, rest.z > 0.0 ? LABEL : INK, lettering);
	ALBEDO = mix(paint, DUST, mask.g * .55);
	ROUGHNESS = clamp(.81 - patina*.26 + mask.g*.26, .56, .97);
	METALLIC = .095 + .22*chips;
}
