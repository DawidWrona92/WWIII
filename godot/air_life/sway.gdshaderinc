// Wspólny słaby wiatr roślin: podmuch wędruje z wiatrem przez całą mapę, więc drzewa i łany kłaniają się po kolei.
const vec2 SWAY_WIND = vec2(0.906, 0.423);      // ten sam kierunek co dym w combat_fx.gd i drift.gdshader

// Siła podmuchu 0..1 w miejscu na mapie
float sway_gust(vec2 xz, float time) {
	vec2 along = xz - SWAY_WIND * time * 5.5;
	float wide = sin(along.x * 0.031 + 1.7 * sin(along.y * 0.019)) * sin(along.y * 0.037 + 1.3 * sin(along.x * 0.023));
	return smoothstep(-0.35, 0.75, wide);
}

// Wychylenie wierzchołka w układzie rośliny. `tall`: przy jakiej wysokości wychyla się o `reach`.
vec3 sway(vec3 vertex, mat4 model, float time, float tall, float reach) {
	mat3 turn = mat3(model);
	float scale2 = max(dot(turn[0], turn[0]), 0.0001);
	vec2 root = model[3].xz;
	float own = fract(sin(dot(root, vec2(12.9898, 78.233))) * 43758.5453) * 6.2832;
	float up = max(vertex.y, 0.0) * sqrt(scale2) / tall;
	float gust = sway_gust(root, time);
	float pace = 1.35 + 0.35 * sin(own);
	float lean = 0.35 * gust + (0.18 + 0.55 * gust) * sin(time * pace + own);
	float across = (0.10 + 0.28 * gust) * sin(time * pace * 0.73 + own * 2.1);
	float flutter = (0.05 + 0.10 * gust) * sin(time * 4.3 + own + dot(vertex, vec3(1.9, 1.1, 2.3)));
	vec2 off = (SWAY_WIND * (lean + flutter) + vec2(-SWAY_WIND.y, SWAY_WIND.x) * across) * reach * up * up;
	return vec3(off.x, -0.25 * length(off) * up, off.y) * turn / scale2;
}
