// Barwy gruntu wspólne dla terenu i trawy oraz mozaika pól za granicą mapy.
float look_hash(vec2 p) {
	vec3 d = fract(vec3(p.xyx) * 0.1031);
	d += dot(d, d.yzx + 33.33);
	return fract((d.x + d.y) * d.z);
}

float look_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(look_hash(i), look_hash(i + vec2(1.0, 0.0)), f.x), mix(look_hash(i + vec2(0.0, 1.0)), look_hash(i + vec2(1.0)), f.x), f.y);
}

// Wrzesień: zieleń schodzi w oliwkę, jasne barwy ciemnieją i nabierają nasycenia.
vec3 look_grade(vec3 colour) {
	float grey = dot(colour, vec3(0.2126, 0.7152, 0.0722));
	float green = smoothstep(0.0, 0.05, colour.g - max(colour.r, colour.b));
	colour *= mix(vec3(1.0), vec3(1.02, 0.80, 0.86), green);
	float cold = smoothstep(-0.02, 0.01, colour.b - colour.r * 0.82) * (1.0 - green);
	colour = mix(colour, vec3(grey) * vec3(1.10, 1.0, 0.84), cold * 0.9);
	colour = mix(vec3(dot(colour, vec3(0.2126, 0.7152, 0.0722))), colour, 0.98);
	return max(colour, 0.0) * mix(0.96, 0.66, smoothstep(0.10, 0.34, grey));
}

// Pola za granicą mapy: niwy po 150 m pocięte na zagony, każdy z własną uprawą, z ciemną miedzą.
vec3 look_parcels(vec2 xz, float span, out float hedge) {
	vec2 bent = xz + 26.0 * vec2(look_noise(xz / 260.0), look_noise(xz / 260.0 + 17.0));
	vec2 p = mat2(vec2(0.93, 0.37), vec2(-0.37, 0.93)) * bent;
	float row = floor(p.y / 150.0);
	float wide = mix(38.0, 88.0, look_hash(vec2(row, 3.0)));
	float along = p.x / wide + 9.0 * look_hash(vec2(row, 8.0));
	float pick = look_hash(vec2(row, floor(along)));
	vec2 gap = min(fract(vec2(along, p.y / 150.0)), 1.0 - fract(vec2(along, p.y / 150.0))) * vec2(wide, 150.0);
	float ragged = 1.6 + 2.6 * look_noise(xz / 9.0);
	hedge = 1.0 - smoothstep(ragged, ragged + max(1.5, span), min(gap.x, gap.y));
	hedge *= step(0.45, look_hash(vec2(row, floor(along)) + (gap.x < gap.y ? 31.0 : 57.0)));
	vec3 crop = vec3(0.115, 0.135, 0.038);
	crop = mix(crop, vec3(0.185, 0.180, 0.062), step(0.24, pick));
	crop = mix(crop, vec3(0.265, 0.190, 0.078), step(0.44, pick));
	crop = mix(crop, vec3(0.105, 0.068, 0.040), step(0.62, pick));
	crop = mix(crop, vec3(0.060, 0.082, 0.024), step(0.74, pick));
	crop = mix(crop, vec3(0.200, 0.155, 0.088), step(0.88, pick));
	return crop * mix(0.88, 1.10, look_noise(xz / 13.0));
}
