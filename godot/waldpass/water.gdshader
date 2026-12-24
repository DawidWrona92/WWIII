shader_type spatial;
render_mode cull_disabled, specular_schlick_ggx;

// Woda: nurt i piana w potokach, drobna fala i mokra linia brzegu na jeziorach, odbicie nieba.
// UV: w poprzek 0..1 i metry wzdłuż nurtu; UV2.x: prędkość nurtu w m/s (0 = jezioro), UV2.y: spadek.
uniform sampler2D hydrology : hint_default_black, filter_linear_mipmap, repeat_disable;
uniform sampler2D scene_depth : hint_depth_texture, repeat_disable, filter_nearest;
uniform vec2 extent = vec2(2000.0, 1300.0);

// The ground maps hold one texel per metre, the first and the last on the map's edges.
vec2 ground_uv(vec2 xz) {
	return (xz + 0.5) / (extent + 1.0);
}
#include "res://godot/air_life/cloud_shade.gdshaderinc"

varying vec3 world;

float water_hash(vec2 p) {
	vec3 d = fract(vec3(p.xyx) * 0.1031);
	d += dot(d, d.yzx + 33.33);
	return fract((d.x + d.y) * d.z);
}

float water_noise(vec2 p) {
	vec2 cell = floor(p);
	vec2 at = fract(p);
	at = at * at * (3.0 - 2.0 * at);
	return mix(mix(water_hash(cell), water_hash(cell + vec2(1.0, 0.0)), at.x),
		mix(water_hash(cell + vec2(0.0, 1.0)), water_hash(cell + vec2(1.0)), at.x), at.y);
}

// Wysokość drobnej fali; każda warstwa gaśnie, gdy piksel jest większy od jej połowy
float ripples(vec2 p, float span, float speed) {
	float high = 0.0;
	if (speed > 0.0) {
		vec2 q = vec2(p.x, p.y - TIME * speed);
		high += (water_noise(q * vec2(1.7, 0.75)) - 0.5) * 0.10 * (1.0 - smoothstep(0.25, 0.9, span));
		high += (water_noise(q * vec2(4.6, 2.2) + 7.0) - 0.5) * 0.045 * (1.0 - smoothstep(0.08, 0.35, span));
	} else {
		high += (water_noise(p * 0.55 - vec2(0.906, 0.423) * TIME * 0.35) - 0.5) * 0.075 * (1.0 - smoothstep(0.7, 2.6, span));
		high += (water_noise(p * vec2(1.5, 1.9) - vec2(0.75, 0.62) * TIME * 0.8 + 5.0) - 0.5) * 0.034 * (1.0 - smoothstep(0.25, 0.9, span));
		high += (water_noise(p * 4.3 - vec2(1.0, 0.2) * TIME * 1.5) - 0.5) * 0.012 * (1.0 - smoothstep(0.08, 0.35, span));
	}
	return high;
}

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float depth = texture(hydrology, ground_uv(world.xz)).g;
	if (depth < 0.012) {
		discard;
	}
	float speed = UV2.x;
	float span = max(length(dFdx(world.xz)), length(dFdy(world.xz)));
	vec2 along = vec2(0.0, 1.0);
	vec2 across = vec2(1.0, 0.0);
	vec2 place = world.xz;
	if (speed > 0.0) {
		place = vec2((UV.x - 0.5) * 3.6, UV.y);
		vec2 flow = UV2.y > 0.0 ? COLOR.rg * 2.0 - 1.0 : vec2(0.0, 1.0);
		along = normalize(flow + vec2(0.0001));
		across = vec2(-along.y, along.x);
	}
	float step_m = max(0.12, span * 0.6);
	float here = ripples(place, span, speed);
	vec2 tilt = vec2(ripples(place + vec2(step_m, 0.0), span, speed) - here, ripples(place + vec2(0.0, step_m), span, speed) - here) / step_m;
	vec2 lean = across * tilt.x + along * tilt.y;
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(vec3(-lean.x, 1.0, -lean.y)), 0.0)).xyz);

	float shallow = 1.0 - smoothstep(0.02, 0.42, depth);
	vec3 bed = mix(vec3(0.110, 0.105, 0.066), vec3(0.150, 0.125, 0.080), water_noise(world.xz / 0.7));
	vec3 deep = speed > 0.0 ? vec3(0.030, 0.062, 0.054) : vec3(0.016, 0.050, 0.058);
	vec3 colour = mix(deep, bed, shallow * 0.85) * (1.0 + here * 2.0);

	float foam = 0.0;
	if (speed > 0.0) {
		// Piana na bystrzach: pasma ciągnięte nurtem, gęstsze na spadkach i przy brzegach
		vec2 q = vec2(place.x, place.y - TIME * speed);
		float strands = water_noise(q * vec2(3.4, 0.9)) * 0.55 + water_noise(q * vec2(8.0, 3.0) + 3.0) * 0.45;
		float rapids = smoothstep(0.03, 0.22, UV2.y) * (0.55 + 0.45 * water_noise(vec2(3.0, place.y / 5.0)));
		float side = smoothstep(0.25, 0.5, abs(UV.x - 0.5));
		foam = smoothstep(0.84 - 0.40 * rapids - 0.10 * side, 0.98 - 0.26 * rapids, strands);
	} else {
		// Fala liże brzeg: cienka linia, która powoli przychodzi i cofa się
		float lap = 0.055 + 0.022 * sin(TIME * 0.7 + water_noise(world.xz / 6.0) * 9.0);
		float line = 1.0 - smoothstep(0.0, 0.022 + span * 0.01, abs(depth - lap));
		foam = line * smoothstep(0.35, 0.75, water_noise(world.xz / 0.8 + TIME * 0.15)) * 0.45 * (1.0 - smoothstep(0.15, 0.6, span));
	}
	ALBEDO = mix(colour, vec3(0.62, 0.66, 0.66), foam * 0.85) * cloud_light(world.xz, TIME);
	SPECULAR = 0.5 * (1.0 - foam);
	ROUGHNESS = mix(clamp(0.10 + span * 0.10, 0.10, 0.32), 0.85, foam);
	// Grunt pod wodą blisko lustra: brzeg rozpływa się, zamiast ciąć teren po trójkątach
	float behind = texture(scene_depth, SCREEN_UV).r;
	vec4 hit = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, behind, 1.0);
	float sunk = max(0.0, VERTEX.z - hit.z / hit.w) * abs(dot(normalize(VERTEX), (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz));
	ALPHA = smoothstep(0.0, speed > 0.0 ? 0.10 : 0.22, sunk) * max(smoothstep(0.012, 0.11, depth) * mix(0.70, 0.97, smoothstep(0.05, 0.40, depth)), foam * smoothstep(0.012, 0.05, depth));
}
