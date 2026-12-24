shader_type spatial;

// Gruda ziemi albo kawał tynku: barwa z instancji, ziarno liczone z miejsca na bryle.
varying vec3 place;
varying flat float own;

float clod_hash(vec3 p) {
	p = fract(p * 0.1031);
	p += dot(p, p.zyx + 31.32);
	return fract((p.x + p.y) * p.z);
}

float clod_noise(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	vec4 low = vec4(clod_hash(i), clod_hash(i + vec3(1, 0, 0)), clod_hash(i + vec3(0, 1, 0)), clod_hash(i + vec3(1, 1, 0)));
	vec4 high = vec4(clod_hash(i + vec3(0, 0, 1)), clod_hash(i + vec3(1, 0, 1)), clod_hash(i + vec3(0, 1, 1)), clod_hash(i + vec3(1, 1, 1)));
	vec4 mid = mix(low, high, f.z);
	return mix(mix(mid.x, mid.y, f.x), mix(mid.z, mid.w, f.x), f.y);
}

void vertex() {
	place = VERTEX * length(MODEL_MATRIX[0].xyz);
	own = fract(MODEL_MATRIX[3].x * 3.7 + MODEL_MATRIX[3].z * 5.3) * 40.0;
}

void fragment() {
	float grain = clod_noise((place + own) * 34.0) * 0.6 + clod_noise((place + own) * 90.0) * 0.4;
	ALBEDO = COLOR.rgb * (0.55 + 0.85 * grain);
	ROUGHNESS = 1.0;
	SPECULAR = 0.08;
}
