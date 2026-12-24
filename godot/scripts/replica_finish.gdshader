shader_type spatial;

// Wspólne wykończenie replik: farba nierówna i spłowiała od góry, kurz od dołu, zacieki, kamuflaż MERDC.
// Kolor bazowy = kolor wierzchołków. Drobny szum gaśnie z odległością, żeby nie migotał.
uniform float roughness = 0.7;
uniform float metallic = 0.0;
uniform float paint = 1.0;      // 1 = blacha malowana, 0 = guma, płótno, drewno
uniform float merdc = 0.0;      // 1 = czterobarwny wzór armii USA, 2 = zieleń i piasek z błękitnym spodem (śmigłowce ZSRR)
uniform float belly = 0.0;      // wysokość, poniżej której zaczyna się błękit spodu
uniform float dirt = 1.0;
uniform vec3 dust_color : source_color = vec3(0.44, 0.38, 0.28);
instance uniform vec3 pivot = vec3(0.0);
instance uniform float wheel = 0.0;  // 1 = część obrotowa: kurz równo na całym obwodzie

varying vec3 at;
varying vec3 up;

float hash31(vec3 p) {
	p = fract(p * 0.1031);
	p += dot(p, p.yzx + 33.33);
	return fract((p.x + p.y) * p.z);
}

float vnoise(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float x00 = mix(hash31(i), hash31(i + vec3(1.0, 0.0, 0.0)), f.x);
	float x10 = mix(hash31(i + vec3(0.0, 1.0, 0.0)), hash31(i + vec3(1.0, 1.0, 0.0)), f.x);
	float x01 = mix(hash31(i + vec3(0.0, 0.0, 1.0)), hash31(i + vec3(1.0, 0.0, 1.0)), f.x);
	float x11 = mix(hash31(i + vec3(0.0, 1.0, 1.0)), hash31(i + vec3(1.0, 1.0, 1.0)), f.x);
	return mix(mix(x00, x10, f.y), mix(x01, x11, f.y), f.z);
}

void vertex() {
	at = VERTEX + pivot;
	up = NORMAL;
}

void fragment() {
	vec3 n = normalize(up);
	float near = 1.0 - smoothstep(0.012, 0.07, length(fwidth(at)));
	float big = vnoise(at * 2.3 + 7.0);
	float fine = near > 0.02 ? vnoise(at * 23.0) : 0.5;
	vec3 col = COLOR.rgb;

	if (merdc > 1.5) {
		float shade = clamp(dot(col, vec3(0.3, 0.6, 0.1)) / 0.085, 0.4, 1.5);
		vec3 q = at * vec3(0.72, 0.95, 0.72) + 0.45 * vec3(vnoise(at * 1.6), vnoise(at * 1.6 + 19.0), vnoise(at * 1.6 + 41.0));
		float field = 0.75 * vnoise(q + 11.0) + 0.25 * vnoise(q * 2.1 + 5.0);
		float edge = fwidth(field) + 0.012;
		vec3 c = mix(vec3(0.232, 0.205, 0.140), vec3(0.066, 0.084, 0.034), smoothstep(0.49 - edge, 0.49 + edge, field));
		float under = max((1.0 - smoothstep(belly - 0.01, belly + 0.01, at.y)) * step(abs(at.x), 1.3), 1.0 - smoothstep(-0.62, -0.50, n.y));
		col = mix(c, vec3(0.190, 0.285, 0.330), under) * shade;
	} else if (merdc > 0.5) {
		// Jasność wierzchołka zostaje, wzór zmienia barwę. Zieleń i brąz po połowie, czerń i piasek wąsko na granicach.
		float shade = dot(col, vec3(0.3, 0.6, 0.1)) / 0.062;
		vec3 q = at * vec3(0.85, 1.0, 0.72) + 0.55 * vec3(vnoise(at * 1.7), vnoise(at * 1.7 + 19.0), vnoise(at * 1.7 + 41.0));
		float field = vnoise(q + 3.0);
		float side = vnoise(q * 1.25 + 60.0);
		float edge = fwidth(field) + 0.008;
		vec3 green = vec3(0.047, 0.062, 0.026);
		vec3 drab = vec3(0.108, 0.082, 0.042);
		vec3 c = mix(drab, green, smoothstep(0.50 - edge, 0.50 + edge, field));
		float band = 1.0 - smoothstep(0.050, 0.050 + edge, abs(field - 0.555));
		c = mix(c, vec3(0.012), band * smoothstep(0.58, 0.58 + edge, side));
		band = 1.0 - smoothstep(0.040, 0.040 + edge, abs(field - 0.455));
		c = mix(c, vec3(0.250, 0.205, 0.120), band * (1.0 - smoothstep(0.36, 0.36 + edge, side)));
		col = c * clamp(shade, 0.35, 1.5);
	}

	float top = smoothstep(0.45, 0.95, n.y) * (1.0 - wheel);
	float flank = 1.0 - smoothstep(0.35, 0.8, abs(n.y));
	col *= 0.90 + 0.20 * big;
	col = mix(col, col * vec3(1.16, 1.14, 1.06), top * 0.5 * paint);
	col *= 1.0 + near * (fine - 0.5) * mix(0.20, 0.10, paint);
	float streak = near > 0.02 ? vnoise(vec3(at.x * 15.0, at.y * 1.8, at.z * 15.0)) : 0.5;
	col *= 1.0 - near * flank * paint * smoothstep(0.58, 0.9, streak) * 0.16;

	float low = 1.0 - smoothstep(0.30, 1.35, mix(at.y, 0.55, wheel));
	float d = low * low * (0.35 + 0.60 * big) + top * 0.13 * big + low * smoothstep(0.55, 0.85, fine) * near * 0.25;
	d = clamp(d * dirt, 0.0, 0.72);
	ALBEDO = mix(col, dust_color * (0.62 + 0.38 * big), d * 0.62);
	ROUGHNESS = clamp(mix(roughness + (big - 0.5) * 0.14, 0.95, d), 0.2, 1.0);
	METALLIC = metallic * (1.0 - d);
	SPECULAR = mix(0.42, 0.2, d);
}
