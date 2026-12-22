shader_type particles;
// Wspólny ruch dymu, pyłu, ognia, odłamków i smugaczy. CUSTOM z emit_particle: rozmiar [m], przyrost, czas życia [s], rodzaj + żar.
uniform vec3 wind = vec3(1.1, 0.0, 0.5);

const float SMOKE = 0.0;      // unosi się i zwalnia
const float DUST = 1.0;       // hamuje i osiada
const float DEBRIS = 2.0;     // leci po paraboli
const float STREAK = 3.0;     // leci prosto, wydłużony wzdłuż lotu
const float SCREEN = 4.0;     // stoi nisko nad ziemią

float hash(uint n) {
	n = (n << 13U) ^ n;
	n = n * (n * n * 15731U + 789221U) + 1376312589U;
	return float(n & 0x7fffffffU) / 2147483647.0;
}

void start() {
	USERDATA1 = CUSTOM;
	USERDATA2 = vec4(0.0, hash(NUMBER + RANDOM_SEED), hash(NUMBER * 7U + 3U), 0.0);
	CUSTOM = vec4(USERDATA2.y * TAU, 0.0, USERDATA2.z, fract(USERDATA1.w));
}

void process() {
	float kind = floor(USERDATA1.w);
	float life = max(USERDATA1.z, 0.01);
	USERDATA2.x += DELTA;
	float phase = USERDATA2.x / life;
	if (phase >= 1.0) {
		ACTIVE = false;
	}
	float drag = 0.0;
	vec3 push = vec3(0.0);
	if (kind == SMOKE) {
		drag = 1.1;
		push = wind * 0.9 + vec3(0.0, 1.5 + 1.2 * USERDATA2.y, 0.0);
	} else if (kind == DUST) {
		drag = 2.4;
		push = wind * 1.5 + vec3(0.0, 0.35 - 0.5 * phase, 0.0);
	} else if (kind == DEBRIS) {
		drag = 0.25;
		push = vec3(0.0, -9.8, 0.0);
	} else if (kind == SCREEN) {
		drag = 1.4;
		push = wind * 0.35 + vec3(0.0, 0.12, 0.0);
	}
	VELOCITY += (push - VELOCITY * drag) * min(DELTA, 0.1);
	vec3 place = TRANSFORM[3].xyz;
	if (kind == STREAK) {
		vec3 along = normalize(VELOCITY + vec3(0.0, 1.0e-4, 0.0));
		vec3 side = normalize(cross(along, abs(along.y) > 0.95 ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 1.0, 0.0)));
		// Smuga wydłuża się od lufy i nie sięga za nią
		float reach = min(USERDATA1.y, length(VELOCITY) * USERDATA2.x + 0.2);
		TRANSFORM = mat4(vec4(side * USERDATA1.x, 0.0), vec4(along * reach, 0.0), vec4(cross(side, along) * USERDATA1.x, 0.0), vec4(place, 1.0));
	} else {
		float size = USERDATA1.x * mix(1.0, USERDATA1.y, 1.0 - (1.0 - phase) * (1.0 - phase));
		TRANSFORM = mat4(vec4(size, 0.0, 0.0, 0.0), vec4(0.0, size, 0.0, 0.0), vec4(0.0, 0.0, size, 0.0), vec4(place, 1.0));
		CUSTOM.x += DELTA * (USERDATA2.z - 0.5) * 0.5;
	}
	CUSTOM.y = min(phase, 1.0);
}
