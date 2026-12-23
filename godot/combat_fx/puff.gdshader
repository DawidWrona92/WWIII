shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, unshaded, shadows_disabled;
// Kłąb dymu, pyłu lub ognia: poszarpany brzeg, cień własny od słońca, żar stygnący w dym, miękkie przecięcie z terenem.
uniform sampler2D billow : filter_linear_mipmap, repeat_enable;
uniform sampler2D scene_depth : hint_depth_texture, repeat_disable, filter_nearest;
uniform vec3 sun_direction = vec3(0.4, 0.7, 0.5);     // ku słońcu
uniform vec3 sun_colour : source_color = vec3(1.0, 0.90, 0.75);
uniform vec3 sky_colour : source_color = vec3(0.55, 0.65, 0.80);

varying flat vec4 state;      // obrót, wiek 0-1, ziarno, żar
varying flat vec3 sun_view;
varying flat float size;

void vertex() {
	state = INSTANCE_CUSTOM;
	size = length(MODEL_MATRIX[0].xyz);
	vec3 centre = (VIEW_MATRIX * vec4(MODEL_MATRIX[3].xyz, 1.0)).xyz;
	MODELVIEW_MATRIX = mat4(vec4(size, 0.0, 0.0, 0.0), vec4(0.0, size, 0.0, 0.0), vec4(0.0, 0.0, size, 0.0), vec4(centre, 1.0));
	sun_view = normalize((VIEW_MATRIX * vec4(sun_direction, 0.0)).xyz);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	p.y = -p.y;
	float r = length(p);
	if (r > 1.0) {
		discard;
	}
	float c = cos(state.x);
	float s = sin(state.x);
	vec2 turned = mat2(vec2(c, s), vec2(-s, c)) * p;
	vec2 uv = turned * 0.21 + vec2(state.z, state.z * 7.31);
	vec2 toward = mat2(vec2(c, s), vec2(-s, c)) * sun_view.xy;
	float here = texture(billow, uv).r;
	float lit_side = texture(billow, uv + toward * 0.035).r;
	float age = state.y;
	float vast = smoothstep(3.0, 11.0, size);          // wielkie kłęby zasłony są rzadsze i bardziej miękkie
	float thick = (1.0 - r) * 1.55 + (here - 0.5) * mix(1.5, 0.95, vast) - 0.18 - age * age * 0.62;
	float cover = smoothstep(0.0, mix(0.42, 1.05, vast), thick);
	// Kula z nierównościami: strona ku słońcu jaśnieje, spód zostaje w cieniu nieba
	float bulge = sqrt(max(0.0, 1.0 - r * r));
	float facing = dot(normalize(vec3(p, bulge + 0.25)), sun_view);
	float sunlit = clamp(0.42 + 0.48 * facing + (here - lit_side) * mix(2.6, 1.3, vast), 0.0, 1.0);
	vec3 colour = COLOR.rgb * (sky_colour * (0.50 + 0.18 * p.y) + sun_colour * sunlit * 0.85);
	float heat = state.w * 1.02;
	if (heat > 0.01) {
		float fire = clamp(heat * (1.25 - age * 2.6) + (here - 0.5) * 1.3 * heat - r * 0.25, 0.0, 1.0);
		vec3 ember = mix(vec3(1.1, 0.16, 0.02), vec3(1.9, 0.78, 0.15), smoothstep(0.30, 1.0, fire));
		colour = mix(colour, ember, smoothstep(0.04, 0.34, fire));
	}
	float behind = texture(scene_depth, SCREEN_UV).r;
	vec4 hit = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, behind, 1.0);
	float gap = (hit.z / hit.w - VERTEX.z) * -1.0;
	float soft = clamp(gap / max(size * mix(0.30, 0.75, vast), 0.15), 0.0, 1.0);
	float close = smoothstep(1.0, 5.0 + size * 0.5, -VERTEX.z);
	ALBEDO = colour;
	ALPHA = clamp(cover * COLOR.a * soft * close * smoothstep(0.0, 0.05, age + state.w) * (1.0 - smoothstep(0.55, 1.0, age)), 0.0, 1.0);
}
