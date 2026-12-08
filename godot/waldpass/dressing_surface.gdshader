shader_type spatial;
render_mode cull_disabled, depth_draw_opaque;

uniform sampler2D finish : source_color, filter_linear_mipmap_anisotropic;
uniform vec4 tint : source_color = vec4(0.7, 0.7, 0.7, 1.0);
uniform float opacity : hint_range(0.0, 1.0) = 1.0;
uniform float edge_softness : hint_range(0.01, 0.5) = 0.15;
uniform float texture_weight : hint_range(0.0, 1.0) = 0.6;
uniform bool stipple = true;
varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 base = texture(finish, world.xz / 2.8).rgb;
	vec3 grain = texture(finish, world.xz / 0.82).rgb;
	float side = 1.0 - abs(UV.x * 2.0 - 1.0);
	float breakup = stipple ? 0.77 + 0.36 * grain.r : 1.0;
	float edge = smoothstep(0.0, edge_softness, side * breakup);
	ALBEDO = tint.rgb * mix(vec3(1.0), base * 2.18, texture_weight);
	ROUGHNESS = 0.94;
	ALPHA = opacity * edge * breakup;
}
