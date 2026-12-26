shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

#include "res://godot/landscape_look/ground_look.gdshaderinc"
#include "res://godot/landscape_look/rock_look.gdshaderinc"
#include "res://godot/war_wear/wear_look.gdshaderinc"
#include "res://godot/air_life/cloud_shade.gdshaderinc"

uniform sampler2D pit_map : hint_default_black, filter_linear, repeat_disable;     // pits.gd: craters open the road's sheet too
uniform sampler2D land_use : filter_linear_mipmap, repeat_disable;
uniform sampler2D hydrology : hint_default_black, filter_linear_mipmap, repeat_disable;
uniform sampler2D crops : hint_default_black, filter_linear_mipmap, repeat_disable;     // bare soil, rows: cos and sin of twice their angle, how tall the grass stands
uniform sampler2D canopy : source_color, hint_default_transparent, filter_linear_mipmap_anisotropic, repeat_disable;     // the crops from afar
uniform float canopy_m = 300.0;                    // where their plants end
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
uniform vec2 extent = vec2(2000.0, 1300.0);
uniform bool neutral = false;
uniform bool carriageway = false;                 // the sheet of the ways, not the ground: UV (metres from the centre, half the width), UV2.x kind
uniform bool surroundings_enabled = false;
const int OUTER_SEGMENTS = 12;
uniform vec4 outer_segments[192];                 // the ways that leave the map (surroundings.gd): 16 of 12 segments
uniform vec4 outer_boxes[16];                     // least x, z, greatest x, z
uniform vec2 outer_kinds[16];                     // half the width; 0 road, 1 stream, 2 rail
uniform int outer_count = 0;
uniform bool survey = false;
uniform sampler2D war_map : hint_default_black, filter_linear, repeat_disable;   // bare soil, wall dust, burnt
uniform vec4 war_rect = vec4(0.0, 0.0, 1.0, 1.0);
uniform vec4 war_zone = vec4(0.0);                // centre, all harm within, none beyond
uniform sampler2D surface_colors : source_color, filter_nearest, repeat_disable;

// The ground maps hold one texel per metre, the first and the last on the map's edges.
vec2 ground_uv(vec2 xz) {
	return (xz + 0.5) / (extent + 1.0);
}

varying vec3 ground_position;
varying vec3 ground_normal;
varying flat float way_kind;                      // 1 asphalt, 2 track, 3 path, 4 verge, 5 drive, gravel yard

void vertex() {
	ground_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	ground_normal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	way_kind = UV2.x;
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

float crumble(vec2 p) {
	return variation(p / 0.30) * 0.50 + variation(p / 0.115 + 3.3) * 0.32 + variation(p / 0.045 + 8.1) * 0.18;
}

float outer_path(vec2 p, int start) {
	float best = 1.0e12;
	for (int i = 0; i < OUTER_SEGMENTS; i++) {
		vec4 segment = outer_segments[start + i];
		vec2 delta = segment.zw - segment.xy;
		float ll = dot(delta, delta);
		if (ll > 0.1) {
			float t = clamp(dot(p - segment.xy, delta) / ll, 0.0, 1.0);
			vec2 local = p - segment.xy - t * delta;
			best = min(best, dot(local, local));
		}
	}
	return sqrt(best);
}

// The ground under an earth way: a rough edge, two wheel ruts with grass between them on a track.
vec4 earthen(vec2 xz, float off, float half_width, vec4 mask) {
	float ragged = (variation(xz / 1.1) - 0.5) * 0.46 + (variation(xz / 0.27 + 7.7) - 0.5) * 0.24;
	float cover = smoothstep(-0.06, 0.10, half_width - off + ragged);
	float gravel_here = 0.62;
	if (way_kind < 2.5) {
		float rut = 1.0 - smoothstep(0.24, 0.46, abs(off - 0.78) + ragged * 0.35);
		float middle = (1.0 - smoothstep(0.10, 0.38, off + ragged * 0.6)) * smoothstep(0.28, 0.62, variation(xz / 3.7 + 3.1));
		gravel_here = mix(0.70, 0.92, rut) * (1.0 - 0.72 * middle);
	} else if (way_kind > 4.5) {
		gravel_here = 0.70;
	} else if (way_kind > 3.5) {
		gravel_here = 0.52;
	}
	mask.g = max(mask.g, cover * gravel_here);
	mask.ba *= 1.0 - cover;
	return mask;
}

void fragment() {
	vec2 xz = ground_position.xz;
	// Beyond the edge the land use of the mirrored place goes on, as the trees of surroundings.gd do.
	vec2 inland = extent - abs(extent - abs(xz));
	vec4 mask = texture(land_use, ground_uv(inland));
	vec2 limit = max(-xz, xz - extent);
	float exterior = max(0.0, max(limit.x, limit.y));
	float road_out = 0.0;
	float road_shoulder = 0.0;
	float river_out = 0.0;
	float ballast_out = 0.0;
	if (surroundings_enabled && exterior > 0.0 && exterior < 1600.0) {
		float taper = 1.0 - smoothstep(1390.0, 1530.0, exterior);
		for (int i = 0; i < outer_count; i++) {
			vec4 box = outer_boxes[i];
			if (xz.x < box.x || xz.y < box.y || xz.x > box.z || xz.y > box.w) {
				continue;
			}
			float gap = outer_path(xz, i * OUTER_SEGMENTS) - outer_kinds[i].x;
			if (outer_kinds[i].y < 0.5) {
				road_out = max(road_out, (1.0 - smoothstep(-0.15, 0.35, gap)) * taper);
				road_shoulder = max(road_shoulder, (1.0 - smoothstep(0.35, 1.8, gap)) * taper);
			} else if (outer_kinds[i].y < 1.5) {
				river_out = max(river_out, (1.0 - smoothstep(-0.2, 0.75, gap)) * taper);
			} else {
				ballast_out = max(ballast_out, (1.0 - smoothstep(-0.2, 0.5, gap)) * taper);
			}
		}
	}
	if (exterior > 0.0) {
		float match_edge = 1.0 - smoothstep(90.0, 320.0, exterior);
		float forest_patches = smoothstep(0.32, 0.67, variation(xz / 165.0));
		float altitude = 1.0 - smoothstep(1320.0, 1650.0, ground_position.y);
		float wooded = forest_patches * altitude;
		float fields = 0.33 * smoothstep(0.47, 0.81, variation(floor(xz / vec2(98.0, 140.0))))
			* (1.0 - wooded) * (1.0 - smoothstep(1150.0, 1500.0, exterior));
		mask = mix(vec4(0.0, 0.0, fields, wooded), mask, match_edge);
	}
	mask.rg *= 1.0 - smoothstep(0.0, 6.0, exterior);  // a way ends at the edge or goes on as an outer one, never as a smear
	// The sheets of the roads carry the asphalt to its edge; the paint only backs them up from the inside.
	mask.r = smoothstep(0.55, 0.9, mask.r);
	// Tracks, paths, verges and yards are drawn by the sheet alone.
	mask.g = 0.0;
	float opened = 0.0;
	if (carriageway) {
		opened = texture(pit_map, ground_uv(xz)).r + 0.16 * (variation(xz / 0.33) - 0.5);
		if (opened > 0.52) {
			discard;
		}
		if (way_kind < 1.5) {
			mask = vec4(1.0, 0.0, 0.0, 0.0);
		} else {
			mask = earthen(xz, abs(UV.x), UV.y, mask);
		}
	}
	mask.r = max(mask.r, road_out);
	mask.g = max(mask.g, road_shoulder * 0.36 * (1.0 - road_out));
	if (survey) {
		vec3 key = texture(surface_colors, ground_uv(xz)).rgb;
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
		// Thrown-up soil: the dense patches of pits.gd are marked by way_kind and carry the distance from the crater's middle in UV.x.
		float thrown = 0.0;
		vec3 crumbs = vec3(0.5, 0.5, 1.0);
		if (!carriageway && way_kind > 8.5) {
			float edge = UV.x + (variation(xz / 0.62) - 0.5) * 0.24 + (variation(xz / 0.17) - 0.5) * 0.12;
			thrown = 1.0 - smoothstep(1.28, 1.44, edge);
			vec2 step_m = vec2(0.02, 0.0);
			float h = crumble(xz);
			crumbs = normalize(vec3((h - crumble(xz + step_m)) * 2.6, (h - crumble(xz + step_m.yx)) * 2.6, 1.0)) * 0.5 + 0.5;
			stone *= 1.0 - thrown;
		} else if (carriageway) {
			thrown = 0.85 * smoothstep(0.10, 0.42, opened);
		}
		vec2 grass_uv = (xz + vec2(0.35, 0.81) * detail) / 15.0;
		vec2 road_uv = xz / 2.1;
		float pixel_span = max(length(dFdx(xz)), length(dFdy(xz)));
		float distinct = 1.0 - smoothstep(0.12, 1.4, pixel_span);
		vec2 diagonal = vec2(xz.x * 0.79 - xz.y * 0.61, xz.x * 0.61 + xz.y * 0.79);
		vec3 distant_turf = mix(vec3(0.094, 0.134, 0.052), vec3(0.169, 0.185, 0.076), detail);
		vec3 grass_col = distant_turf;
		if (distinct > 0.01) {
			vec3 turf = mix(texture(meadow, grass_uv).rgb, texture(meadow, diagonal / 9.7 + 0.37).rgb, detail * 0.73);
			grass_col = mix(distant_turf, turf * vec3(0.49, 0.64, 0.53), distinct * 0.68);
		}
		// Dry September patches share the existing field pattern at both zoom levels.
		grass_col *= mix(vec3(1.0), vec3(1.36, 1.04, 0.88), dry);
		vec3 ground = grass_col;
		if (mask.a > 0.005) {
			vec3 forest_col = vec3(0.036, 0.054, 0.030);
			if (distinct > 0.01) {
				forest_col = mix(forest_col, texture(forest, xz / 3.15).rgb * vec3(0.38, 0.44, 0.28), distinct);
			}
			ground = mix(ground, forest_col, mask.a * 0.90);
		}
		float wet = texture(hydrology, ground_uv(xz)).r * (1.0 - smoothstep(0.0, 34.0, exterior));
		float mud = wet * smoothstep(0.22, 0.92, wet) * (1.0 - mask.r);
		vec3 soil_col = vec3(0.26, 0.24, 0.20);
		if (dry > 0.005 || mud > 0.005) {
			soil_col = texture(earth, xz / 1.3).rgb * vec3(0.84, 0.79, 0.68);
			ground = mix(ground, soil_col, dry * 0.24);
		}
		float soil_noise = variation(xz / 4.2) * 0.55 + variation(xz / 1.8 + 11.3) * 0.45;
		float meadow_mask = smoothstep(0.04, 0.18, mask.b) * (1.0 - smoothstep(0.16, 0.32, slope));
		if (meadow_mask > 0.005) {
			// Blue encodes parcel tone. Reuse the soil noise to break up dry patches and cut rows.
			float tone = smoothstep(0.18, 0.44, mask.b);
			float straw = smoothstep(0.26, 0.78, detail * 0.72 + soil_noise * 0.28 + tone * 0.12)
				* (1.0 - wet);
			float phase = diagonal.x * 2.15 + 2.8 * detail + 0.55 * soil_noise;
			float mowing = cos(phase) * (0.018 + 0.061 * soil_noise) * distinct;
			vec3 tint = mix(vec3(0.85, 0.96, 1.02), vec3(1.11, 1.05, 0.93), straw);
			vec3 cut_grass = ground * tint * (0.92 + 0.13 * tone + mowing);
			ground = mix(ground, cut_grass + vec3(0.0, 0.0, 0.014), meadow_mask);
		}
		// The mirrored fields go on over the edge and give way to the drawn parcels of the country round the map.
		float ours = 1.0 - smoothstep(60.0, 260.0, exterior);
		vec4 field = texture(crops, ground_uv(inland));
		field.r *= ours;
		float turn = 0.5 * atan(field.b - 0.5, field.g - 0.5) * ((limit.x > 0.0) == (limit.y > 0.0) ? 1.0 : -1.0);
		float across = dot(xz, vec2(sin(turn), cos(turn)));
		float mown = (1.0 - field.a) * (1.0 - mask.a) * ours;
		if (mown > 0.02) {
			// Each parcel by how long ago it was cut: fresh green stubble pale, aftergrowth deep; the mower's passes up and down.
			vec3 cut = mix(vec3(0.105, 0.165, 0.045), vec3(0.330, 0.345, 0.130), mown);
			cut *= 0.90 + 0.20 * soil_noise + 0.055 * smoothstep(-0.35, 0.35, cos(across * 1.0472)) * (1.0 - smoothstep(0.6, 2.4, pixel_span));
			ground = mix(ground, mix(cut, cut * ground / max(dot(ground, vec3(0.2126, 0.7152, 0.0722)), 0.02) * 0.16, 0.30 * distinct), smoothstep(0.02, 0.12, mown) * 0.85);
		}
		if (field.r > 0.02) {
			vec3 tilth = texture(earth, xz / 2.3).rgb * vec3(0.66, 0.52, 0.38) * mix(0.82, 1.12, soil_noise);
			tilth *= 1.0 + 0.16 * cos(across * 8.3776) * (1.0 - smoothstep(0.08, 0.30, pixel_span));      // a row every 0.75 m
			tilth *= 1.0 + 0.06 * cos(across * 2.0944) * distinct;                                       // and every pass of the tractor
			ground = mix(ground, tilth, smoothstep(0.02, 0.45, field.r + (soil_noise - 0.5) * 0.25) * mix(0.55, 1.0, field.r));
		}
		vec4 plants = texture(canopy, ground_uv(inland));
		float afar = smoothstep(0.72 * canopy_m, 0.95 * canopy_m, length(VERTEX));
		afar = max(afar, step(0.001, exterior)) * plants.a * ours;      // nothing stands beyond the edge: there the crop is always painted
		if (afar > 0.0) {
			ground = mix(ground, plants.rgb * (0.90 + 0.20 * soil_noise), afar);
		}
		vec3 rock_col = vec3(0.45, 0.43, 0.39);
		vec3 rock_up = ground_normal;
		float rock_shelf = 0.0;
		if (stone > 0.005 || exterior > 0.0) {
			rock_col = look_rock(rock, rock_normal, ground_position, ground_normal, pixel_span, rock_up, rock_shelf) * 1.45;
			// Turf holds on the ledges and in the breaks of a face that is not sheer.
			stone *= 1.0 - 0.85 * max(smoothstep(0.35, 0.8, rock_shelf), smoothstep(0.60, 0.72, look_noise(xz / 11.0 + ground_position.y / 23.0))) * (1.0 - smoothstep(0.40, 0.62, slope));
			ground = mix(ground, rock_col, stone);
		}
		float gravel_cover = mask.g;
		float asphalt_cover = mask.r;
		if (mask.g > 0.005) {
			vec3 dirt_col = texture(gravel, xz / 2.0).rgb * vec3(0.74, 0.71, 0.62);
			float track = smoothstep(0.75, 0.85, mask.g);
			if (track > 0.005) {
				vec3 wheel_track = texture(earth, xz / 2.40).rgb * vec3(0.58, 0.57, 0.50);
				wheel_track *= mix(0.69, 1.14, variation(xz / 3.8));
				dirt_col = mix(dirt_col, wheel_track, track);
			}
			// A coarser red mip finds nearby asphalt even on the grass side of the verge.
			// Keep the original masks for drainage, paths and distant views.
			if (distinct > 0.01 && mask.g < 0.65) {
				float nearby = textureLod(land_use, ground_uv(xz), 2.0).r;
				float verge = smoothstep(0.035, 0.24, nearby) * distinct
					* (1.0 - smoothstep(0.45, 0.65, mask.g));
				if (verge > 0.005) {
					float fine = 1.0 - smoothstep(0.06, 0.20, pixel_span);
					float chips = (variation(xz / 0.18) - 0.5) * fine;
					float wear = (soil_noise - 0.5) * 0.23 + chips * 0.13;
					float shoulder = smoothstep(0.09, 0.39, mask.g + wear);
					gravel_cover = mix(mask.g, shoulder * 0.88, verge);
					// Tighten the blend around the original half-coverage contour.
					asphalt_cover = mix(mask.r, smoothstep(0.27, 0.73, mask.r), verge);
					vec3 aggregate = dirt_col * vec3(0.78, 0.96, 1.16) * (1.0 + chips * 0.39);
					dirt_col = mix(dirt_col, aggregate, verge);
				}
			}
			if (carriageway && way_kind > 3.5 && way_kind < 4.5) {
				dirt_col = mix(dirt_col, vec3(dot(dirt_col, vec3(0.2126, 0.7152, 0.0722))) * vec3(1.02, 1.0, 0.95), 0.72);    // crushed stone, not soil
			}
			ground = mix(ground, dirt_col, gravel_cover);
		}
		float harm = war_zone.w > 0.0 ? 1.0 - smoothstep(war_zone.z, war_zone.w, distance(xz, war_zone.xy)) : 0.0;
		vec3 war = vec3(0.0);
		float pothole = 0.0;
		float tarnish = 0.0;              // soil and holes keep their own colour
		if (harm > 0.0) {
			war = texture(war_map, (xz - war_rect.xy) / war_rect.zw).rgb;
			war.r = clamp(war.r * (0.65 + 0.8 * soil_noise), 0.0, 1.0);
			vec3 churned = texture(earth, xz / 1.7).rgb * vec3(0.93, 0.81, 0.64);
			ground = mix(ground, churned, smoothstep(0.12, 0.62, war.r) * (1.0 - 0.45 * mask.r));
		}
		if (mask.r > 0.005) {
			vec3 bitumen = texture(asphalt, road_uv).rgb;
			float grey = dot(bitumen, vec3(0.2126, 0.7152, 0.0722));
			vec3 road_col = mix(bitumen, vec3(grey), 0.76) * mix(0.66, 0.91, detail);
			float spilt = 0.0;
			if (carriageway) {
				road_col = wear_road(road_col, xz, UV.y - abs(UV.x), harm, pixel_span, spilt, pothole);
				road_col = mix(road_col, texture(earth, xz / 1.7).rgb * vec3(0.50, 0.43, 0.34), max(spilt * 0.85, war.r * 0.7));
				tarnish = 0.7 * max(max(spilt * 0.85, war.r * 0.7), pothole);
			}
			ground = mix(ground, road_col, asphalt_cover);
		}
		if (mud > 0.005) {
			ground = mix(ground, soil_col * vec3(0.57, 0.60, 0.49), mud * 0.75);
		}
		ground = mix(ground, vec3(0.30, 0.275, 0.235) * (0.75 + 0.5 * soil_noise), war.g * 0.72 * smoothstep(0.10, 0.55, war.g + soil_noise * 0.5));
		ground *= 1.0 - war.b * 0.55;
		ground *= mix(0.82, 1.15, variation(xz / 84.0)) * (1.0 - wet * 0.23);
		if (exterior > 0.0) {
			float scree = smoothstep(1250.0, 1790.0, ground_position.y) * smoothstep(0.02, 0.44, slope + 0.14);
			ground = mix(ground, rock_col * vec3(0.88, 0.92, 0.98), scree * 0.86);
			float hedge;
			vec3 parcels = look_parcels(xz, pixel_span, hedge);
			float farmed = smoothstep(60.0, 260.0, exterior) * (1.0 - smoothstep(0.35, 0.65, mask.a)) * (1.0 - smoothstep(0.03, 0.12, slope))
				* (1.0 - smoothstep(820.0, 980.0, ground_position.y)) * (1.0 - road_out) * (1.0 - road_shoulder);
			ground = mix(ground, mix(parcels, vec3(0.030, 0.042, 0.016), hedge) * 1.15, farmed);
			float snow = smoothstep(1830.0, 2010.0, ground_position.y + 110.0 * detail)
				* (1.0 - smoothstep(0.15, 0.52, slope)) * smoothstep(1250.0, 3300.0, exterior);
			ground = mix(ground, vec3(0.56, 0.64, 0.68), snow);
		}
		ground = look_grade(ground);
		ground = mix(ground, mix(vec3(0.038, 0.082, 0.084), vec3(0.052, 0.104, 0.106), variation(xz / 9.0)), river_out);
		ground = mix(ground, vec3(0.235, 0.215, 0.195) * (0.75 + 0.5 * variation(xz / 0.4)), ballast_out);
		ground = mix(ground, ground * vec3(1.95, 1.98, 2.00), asphalt_cover * (1.0 - tarnish));
		// Rain puddles & wet surfaces: localized 2-5 m puddles on flat ground (slope < 0.06),
		// concentrated in dirt track ruts, road shoulders, and hydrological depressions.
		float flat_ground = 1.0 - smoothstep(0.015, 0.06, slope);
		float puddle_bias = wet * 0.34 + mask.g * 0.16;
		// Grass drains outside baked wet zones and asphalt to its gutters; compacted tracks retain rain independently.
		float retention = smoothstep(0.08, 0.52, max(wet, mask.g * (1.0 - mask.r))) * (1.0 - smoothstep(0.1, 0.5, mask.r));
		float pooling = retention * flat_ground * (1.0 - smoothstep(0.0, 34.0, exterior))
			* (1.0 - 0.85 * smoothstep(0.15, 0.5, wet));      // beside a stream whole flat triangles would shine
		// Unsealed tracks scatter the reflection. Keep standing water in the wettest pockets.
		float porous = (1.0 - mask.r) * (1.0 - smoothstep(0.55, 0.90, wet));
		float puddle = smoothstep(0.79, 0.88, soil_noise + puddle_bias - porous * 0.055) * pooling;
		float wet_rim = clamp(smoothstep(0.68, 0.81, soil_noise + puddle_bias) * pooling + wet * 0.55, 0.0, 1.0);
		puddle = max(puddle, smoothstep(0.75, 1.0, pothole) * smoothstep(0.45, 0.60, terrain_hash(floor(xz / 3.4) + 41.0)) * 0.9);
		// Dampen and darken wet soil/asphalt; puddles pick up subtle cool sky reflection tint.
		ground *= mix(1.0, 0.72, wet_rim * 0.45);
		ground = mix(ground, ground * 0.50 + vec3(0.045, 0.062, 0.080), puddle * 0.72);
		if (thrown > 0.0) {
			vec3 clay = mix(texture(earth, xz / 1.1).rgb, texture(earth, xz.yx / 0.37 + 0.31).rgb, 0.45);
			clay *= vec3(0.98, 0.90, 0.78) * mix(0.50, 1.30, crumble(xz)) * (carriageway ? 0.7 : mix(0.58, 1.0, smoothstep(0.05, 0.95, UV.x)));
			ground = mix(ground, clay, thrown);
			puddle *= 1.0 - thrown;
			wet_rim *= 1.0 - thrown;
		}
		ALBEDO = ground * cloud_light(ground_position.xz, TIME);
		float roughness = 0.86 - mask.r * 0.17;
		if (distinct > 0.01) {
			float r_sample = texture(meadow_roughness, grass_uv).r;
			if (mask.r > 0.005) {
				r_sample = mix(r_sample, texture(asphalt_roughness, road_uv).r, asphalt_cover);
			}
			roughness = max(r_sample, roughness);
		}
		roughness = mix(roughness, mix(0.28, 0.18, mask.r) + 0.34 * wet, wet_rim * (0.70 - porous * 0.23));      // a wet bank is dull, a puddle shines
		ROUGHNESS = mix(roughness, mix(0.46, 0.24, distinct) + porous * 0.20 + 0.22 * wet, puddle);
		float spec = mix(0.14 + mask.r * 0.08, 0.44, wet_rim * 0.65);
		SPECULAR = mix(spec, 0.42, puddle) * (1.0 - 0.32 * porous * wet_rim) * (1.0 - 0.75 * wet);
		if (stone > 0.005) {
			NORMAL = normalize(mix(NORMAL, (VIEW_MATRIX * vec4(rock_up, 0.0)).xyz, stone));
		}
		if (distinct > 0.01) {
			vec3 detail_normal = texture(meadow_normal, grass_uv).rgb;
			detail_normal = mix(detail_normal, vec3(0.5, 0.5, 1.0), stone);
			if (mask.g > 0.005) {
				detail_normal = mix(detail_normal, texture(gravel_normal, xz / 2.0).rgb, gravel_cover);
			}
			if (mask.r > 0.005) {
				detail_normal = mix(detail_normal, texture(asphalt_normal, road_uv).rgb, asphalt_cover);
			}
			// Puddle surface flattens underlying ground bumps into a calm water mirror.
			detail_normal = mix(detail_normal, crumbs, thrown);
			NORMAL_MAP = mix(detail_normal, vec3(0.5, 0.5, 1.0), puddle);
			NORMAL_MAP_DEPTH = 0.47 * distinct * (1.0 - puddle * 0.92);
		}
	}
}
