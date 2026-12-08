shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform sampler2D land_use : filter_linear_mipmap, repeat_disable;
uniform sampler2D paving_repairs : hint_default_black, filter_linear_mipmap, repeat_disable;
uniform sampler2D hydrology : hint_default_black, filter_linear_mipmap, repeat_disable;
uniform sampler2D meadow : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D forest : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D rock : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D asphalt : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D gravel : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D earth : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D meadow_normal : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D rock_normal : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D asphalt_normal : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D gravel_normal : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D meadow_roughness : filter_linear_mipmap_anisotropic;
uniform sampler2D asphalt_roughness : filter_linear_mipmap_anisotropic;
uniform vec2 extent = vec2(3200.0, 2000.0);
uniform bool neutral = false;
uniform bool survey = false;
uniform sampler2D surface_colors : source_color, filter_nearest, repeat_disable;

varying vec3 ground_position;
varying vec3 ground_normal;

void vertex() {
	ground_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	ground_normal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}

float terrain_hash(vec2 p) {
	vec3 d = fract(vec3(p.xyx) * 0.1031);
	d += dot(d, d.yzx + 33.33);
	return fract((d.x + d.y) * d.z);
}

float variation(vec2 p) {
	vec2 cell = floor(p);
	vec2 local = fract(p);
	vec2 fade = local * local * (3.0 - 2.0 * local);
	return mix(mix(terrain_hash(cell), terrain_hash(cell + vec2(1.0, 0.0)), fade.x),
		mix(terrain_hash(cell + vec2(0.0, 1.0)), terrain_hash(cell + vec2(1.0)), fade.x), fade.y);
}

void fragment() {
	vec2 xz = ground_position.xz;
	vec4 mask = texture(land_use, xz / extent);
	if (survey) {
		vec3 key = texture(surface_colors, xz / extent).rgb;
		ALBEDO = key * 0.27;
		EMISSION = key * 0.56;
		ROUGHNESS = 0.91;
	} else if (neutral) {
		ALBEDO = mix(vec3(0.36, 0.39, 0.37), vec3(0.21, 0.24, 0.22), mask.r + mask.g * 0.45);
		ROUGHNESS = 0.87;
	} else {
		float slope = 1.0 - clamp(ground_normal.y, 0.0, 1.0);
		float detail = variation(xz / 31.0);
		float dry = smoothstep(0.61, 0.93, detail) * (1.0 - mask.a);
		float exposed = smoothstep(0.17, 0.49, slope + 0.11 * detail);
		float stone = exposed * (0.63 + 0.37 * smoothstep(755.0, 935.0, ground_position.y));
		vec2 grass_uv = (xz + vec2(0.35, 0.81) * detail) / 15.0;
		vec2 rock_uv = vec2(xz.x + 0.08 * xz.y, ground_position.y * 0.72 + xz.y * 0.68) / 2.7;
		vec2 road_uv = xz / 2.1;
		float pixel_span = max(length(dFdx(xz)), length(dFdy(xz)));
		float distinct = 1.0 - smoothstep(0.12, 1.4, pixel_span);
		vec2 diagonal = vec2(xz.x * 0.79 - xz.y * 0.61, xz.x * 0.61 + xz.y * 0.79);
		vec3 turf = mix(texture(meadow, grass_uv).rgb, texture(meadow, diagonal / 9.7 + 0.37).rgb, detail * 0.73);
		vec3 distant_turf = mix(vec3(0.094, 0.134, 0.052), vec3(0.169, 0.185, 0.076), detail);
		vec3 grass_col = mix(distant_turf, turf * vec3(0.49, 0.64, 0.53), distinct * 0.68);
		vec3 forest_col = mix(vec3(0.056, 0.075, 0.045),
			texture(forest, xz / 3.15).rgb * vec3(0.49, 0.53, 0.36), distinct);
		vec3 soil_col = texture(earth, xz / 1.3).rgb * vec3(0.84, 0.79, 0.68);
		vec3 ground = mix(grass_col, forest_col, mask.a * 0.78);
		ground = mix(ground, soil_col, dry * 0.24);
		float meadow_mask = smoothstep(0.0, 0.12, mask.b);
		float mowing = 0.019 * cos(diagonal.x * 2.15 + 0.48 * sin(diagonal.y * 0.17)) * distinct;
		vec3 cultivated = mix(vec3(0.087, 0.121, 0.046), vec3(0.168, 0.172, 0.074), mask.b * 1.75);
		ground = mix(ground, cultivated * (0.88 + 0.23 * detail) + mowing, meadow_mask * 0.70);
		vec3 rock_col = texture(rock, rock_uv).rgb * vec3(0.99, 0.94, 0.85);
		ground = mix(ground, rock_col, stone);
		float repair = texture(paving_repairs, xz / extent).r;
		vec3 bitumen = texture(asphalt, road_uv).rgb;
		float grey = dot(bitumen, vec3(0.2126, 0.7152, 0.0722));
		vec3 road_col = mix(bitumen, vec3(grey), 0.76) * mix(0.66, 0.91, detail) * (1.0 - repair * 0.41);
		vec3 dirt_col = texture(gravel, xz / 2.0).rgb * vec3(0.74, 0.71, 0.62);
		ground = mix(ground, dirt_col, mask.g);
		ground = mix(ground, road_col, mask.r);
		float wet = texture(hydrology, xz / extent).r;
		float mud = wet * smoothstep(0.22, 0.92, wet) * (1.0 - mask.r);
		ground = mix(ground, soil_col * vec3(0.57, 0.60, 0.49), mud * 0.75);
		ground *= mix(0.82, 1.15, variation(xz / 84.0)) * (1.0 - wet * 0.23);
		ALBEDO = ground;
		float roughness = mix(texture(meadow_roughness, grass_uv).r, texture(asphalt_roughness, road_uv).r, mask.r);
		ROUGHNESS = mix(roughness, 0.58, wet * 0.71);
		vec3 detail_normal = texture(meadow_normal, grass_uv).rgb;
		detail_normal = mix(detail_normal, texture(rock_normal, rock_uv).rgb, stone);
		detail_normal = mix(detail_normal, texture(gravel_normal, xz / 2.0).rgb, mask.g);
		NORMAL_MAP = mix(detail_normal, texture(asphalt_normal, road_uv).rgb, mask.r);
		NORMAL_MAP_DEPTH = 0.47 * distinct;
	}
}
