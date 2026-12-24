shader_type sky;

// Niebo z chmurami kłębiastymi, które płyną z tym samym wiatrem co ich cienie (cloud_shade.gdshaderinc).
uniform vec3 zenith : source_color = vec3(0.10, 0.26, 0.56);
uniform vec3 middle : source_color = vec3(0.30, 0.52, 0.80);
uniform vec3 haze : source_color = vec3(0.68, 0.78, 0.88);
uniform vec3 below : source_color = vec3(0.36, 0.40, 0.38);
uniform float cover = 0.50;
uniform vec2 drift = vec2(3.1, 7.4);
uniform vec2 pace = vec2(0.0054, 0.0025);        // o ile chmury przesuwają się w sekundę

float hash(vec2 p) {
	vec3 d = fract(vec3(p.xyx) * 0.1031);
	d += dot(d, d.yzx + 33.33);
	return fract((d.x + d.y) * d.z);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0)), f.x), f.y);
}

float billow(vec2 p) {
	float sum = 0.0;
	float weight = 0.5;
	for (int i = 0; i < 6; i++) {
		sum += weight * noise(p);
		p = mat2(vec2(0.80, 0.60), vec2(-0.60, 0.80)) * p * 2.07 + 4.3;
		weight *= 0.5;
	}
	return sum;
}

void sky() {
	float up = EYEDIR.y;
	vec3 colour = mix(haze, middle, smoothstep(0.0, 0.20, up));
	colour = mix(colour, zenith, smoothstep(0.12, 0.75, up));
	colour = mix(colour, below, smoothstep(0.0, -0.12, up));
	vec3 to_sun = LIGHT0_ENABLED ? LIGHT0_DIRECTION : vec3(0.0, 1.0, 0.0);
	float facing = max(dot(EYEDIR, to_sun), 0.0);
	if (up > 0.005) {
		vec2 plane = EYEDIR.xz / (up + 0.11) * 1.15 + drift - pace * TIME;
		float cloud = billow(plane);
		float toward_sun = billow(plane + to_sun.xz * 0.22);
		float body = smoothstep(1.0 - cover, 1.0 - cover + 0.17, cloud);
		float shade = clamp(0.62 + (cloud - toward_sun) * 2.6, 0.0, 1.0);
		vec3 lit = mix(vec3(0.44, 0.50, 0.60), vec3(1.0, 0.97, 0.92), shade) + 0.25 * pow(facing, 12.0);
		float wisps = 0.30 * smoothstep(0.45, 0.80, billow(plane * vec2(0.45, 1.6) + 11.0));
		colour = mix(colour, vec3(0.88, 0.91, 0.95), wisps * smoothstep(0.02, 0.3, up));
		colour = mix(colour, mix(haze, lit, smoothstep(0.0, 0.16, up)), body * 0.94 * smoothstep(0.005, 0.07, up));
	}
	colour += vec3(1.0, 0.86, 0.62) * (0.16 * pow(facing, 8.0) + 2.5 * smoothstep(0.9995, 0.9999, facing));
	COLOR = colour;
}
