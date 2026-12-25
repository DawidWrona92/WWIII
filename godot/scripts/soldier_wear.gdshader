shader_type spatial;
render_mode cull_disabled;

// Żołnierz z Kuźni Replik po kilku dniach w polu: kurz i błoto od butów po kolana, spłowienie, każdy trochę inny.
// Brud liczy się od wysokości nad stopami w bieżącej pozie: kto leży, ma go na całym mundurze. Plamy trzymają się UV, więc nie płyną w ruchu.
uniform sampler2D color_map : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D normal_map : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D orm_map : hint_default_white, filter_linear_mipmap_anisotropic;
uniform vec3 dust : source_color = vec3(0.46, 0.39, 0.29);
uniform vec3 mud : source_color = vec3(0.21, 0.165, 0.115);
instance uniform float wear = 0.5;   // 0 = czysty, 1 = ubłocony po uda

varying float high;

float hash21(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash21(i), hash21(i + vec2(1.0, 0.0)), f.x), mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	high = VERTEX.y;
}

void fragment() {
	vec4 orm = texture(orm_map, UV);
	vec3 col = texture(color_map, UV).rgb * COLOR.rgb;
	float cloth = 1.0 - orm.b;
	float blot = 0.6 * vnoise(UV * 46.0 + wear * 31.0) + 0.4 * vnoise(UV * 150.0);

	// Spłowiały materiał: trochę jaśniejszy i bledszy, u każdego w innym stopniu.
	float grey = dot(col, vec3(0.3, 0.59, 0.11));
	float old = fract(wear * 7.3) * 0.22 * cloth;
	col = mix(col, vec3(grey) * vec3(1.18, 1.12, 0.98), old);

	float up = high + (blot - 0.5) * 0.34;
	float dusty = (1.0 - smoothstep(0.05, 0.30 + 0.55 * wear, up)) * (0.12 + 0.40 * wear) * (0.45 + 1.1 * blot);
	float muddy = (1.0 - smoothstep(0.02, 0.10 + 0.28 * wear, up)) * smoothstep(0.46, 0.66, blot) * (0.25 + 0.55 * wear);
	col = mix(col, dust, dusty * mix(0.45, 1.0, cloth));
	col = mix(col, mud, muddy);

	ALBEDO = col;
	NORMAL_MAP = texture(normal_map, UV).rgb;
	AO = orm.r;
	ROUGHNESS = mix(orm.g, 0.95, max(dusty, muddy));
	METALLIC = orm.b * (1.0 - max(dusty, muddy));
}
