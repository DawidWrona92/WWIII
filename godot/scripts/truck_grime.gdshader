shader_type spatial;
render_mode cull_disabled;

// One local projection across the paint, side strip and mudflaps.
uniform sampler2D grime : filter_linear_mipmap, repeat_disable;
uniform vec3 dust : source_color = vec3(0.44, 0.37, 0.27);
uniform float roughness;
uniform float metallic;
varying vec2 side_uv;

void vertex() {
	// A slight skew across the width avoids stretching a single texel over the end panels.
	// Fold the projection over horizontal panels so the fenders also sample a patch.
	float height = VERTEX.y + 0.65 * (1.0 - min(abs(VERTEX.x), 1.15));
	side_uv = vec2((VERTEX.z + VERTEX.x * 0.25) / 8.0 + 0.5, height / 2.0);
}

void fragment() {
	float dirt = texture(grime, side_uv).r;
	ALBEDO = mix(COLOR.rgb, dust, dirt * 0.53);
	ROUGHNESS = mix(roughness, 0.93, dirt);
	METALLIC = metallic * (1.0 - dirt);
}
