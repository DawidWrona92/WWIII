// Cienie chmur sunące po ziemi: wspólne dla terenu, roślin, domów i wody. Zwraca, ile światła zostaje w danym miejscu.
const vec2 CLOUD_WIND = vec2(0.906, 0.423);      // kierunek jak w sway.gdshaderinc
const float CLOUD_M_S = 7.0;
const float CLOUD_M = 210.0;                     // rozmiar kłębu
const float CLOUD_DEEP = 0.34;                   // tyle światła zabiera środek chmury

float cloud_hash(vec2 p) {
	vec3 d = fract(vec3(p.xyx) * 0.1031);
	d += dot(d, d.yzx + 33.33);
	return fract((d.x + d.y) * d.z);
}

float cloud_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(cloud_hash(i), cloud_hash(i + vec2(1.0, 0.0)), f.x), mix(cloud_hash(i + vec2(0.0, 1.0)), cloud_hash(i + vec2(1.0)), f.x), f.y);
}

float cloud_light(vec2 xz, float time) {
	vec2 p = (xz - CLOUD_WIND * time * CLOUD_M_S) / CLOUD_M;
	float body = cloud_noise(p) * 0.68 + cloud_noise(p * 2.7 + 5.2) * 0.23 + cloud_noise(p * 7.1 + 1.7) * 0.09;
	return 1.0 - CLOUD_DEEP * smoothstep(0.52, 0.68, body);
}
