shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform sampler2D ground_albedo : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D terrain_splat : filter_linear_mipmap, repeat_disable;

uniform sampler2D tex_meadow : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D norm_meadow : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_asphalt : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D norm_asphalt : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_gravel : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D norm_gravel : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_rock : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D norm_rock : hint_normal, filter_linear_mipmap, repeat_enable;

uniform vec2 extent = vec2(2200.0, 1500.0);
varying vec3 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

vec3 detail_sample(sampler2D t, vec2 p, float scale) {
	vec3 a = texture(t, p / scale).rgb;
	vec3 b = texture(t, p / (scale * 2.73) + vec2(0.37, 0.61)).rgb;
	return mix(a, b, 0.38);
}

void fragment() {
	vec2 uv = clamp(world_pos.xz / extent, vec2(0.0), vec2(1.0));
	vec3 macro = texture(ground_albedo, uv).rgb;
	vec4 splat = texture(terrain_splat, uv);
	float w_asph = splat.r;
	float w_grav = splat.g;
	float w_rock = splat.a;
	float w_mead = max(0.0, 1.0 - clamp(w_asph + w_grav + w_rock, 0.0, 1.0));

	vec2 p = world_pos.xz;
	vec3 d_mead = detail_sample(tex_meadow, p, 22.0);
	vec3 d_asph = detail_sample(tex_asphalt, p, 11.0);
	vec3 d_grav = detail_sample(tex_gravel, p, 14.0);
	vec3 d_rock = detail_sample(tex_rock, p, 18.0);

	// Modulate macro city map with real CC0 PBR micro-detail (eliminates flat plastic look)
	vec3 detail_col = d_mead * w_mead + d_asph * w_asph + d_grav * w_grav + d_rock * w_rock;
	vec3 detail_norm = (detail_col / max(vec3(0.18), vec3(0.45))) ;
	vec3 blended = macro * mix(vec3(1.0), clamp(detail_norm, 0.55, 1.45), 0.52);

	// Wet dark riverbank tint near water level (~298.6m)
	float wet = 1.0 - smoothstep(298.8, 300.6, world_pos.y);
	blended *= mix(1.0, 0.62, wet);

	ALBEDO = blended * 0.72;

	vec3 n_m = texture(norm_meadow, p / 20.0).rgb;
	vec3 n_a = texture(norm_asphalt, p / 10.0).rgb;
	vec3 n_g = texture(norm_gravel, p / 13.0).rgb;
	vec3 n_r = texture(norm_rock, p / 16.0).rgb;
	NORMAL_MAP = normalize(n_m * w_mead + n_a * w_asph + n_g * w_grav + n_r * w_rock);
	NORMAL_MAP_DEPTH = 0.75;

	float rough = 0.94 * w_mead + 0.74 * w_asph + 0.88 * w_grav + 0.86 * w_rock;
	ROUGHNESS = mix(rough, 0.35, wet);
	SPECULAR = mix(0.25, 0.55, wet + w_asph * 0.25);
}
