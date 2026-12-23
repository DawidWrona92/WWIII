// Ślady ludzi i ostrzału na drodze, ścianie, dachu i w oknie. Wszystko liczone z miejsca w metrach, bez tekstur.

float wear_hash(vec2 p) {
	vec3 d = fract(vec3(p.xyx) * 0.1031);
	d += dot(d, d.yzx + 33.33);
	return fract((d.x + d.y) * d.z);
}

float wear_noise(vec2 p) {
	vec2 cell = floor(p);
	vec2 at = fract(p);
	at = at * at * (3.0 - 2.0 * at);
	return mix(mix(wear_hash(cell), wear_hash(cell + vec2(1.0, 0.0)), at.x),
		mix(wear_hash(cell + vec2(0.0, 1.0)), wear_hash(cell + vec2(1.0)), at.x), at.y);
}

// Asfalt: łaty, spękania, dziury i ziemia od brzegów. `edge` = metry do krawędzi jezdni, `ruin` = 0..1 ostrzał, `span` = metry na piksel.
// `soil`: ile ziemi leży na asfalcie, `hole`: wnętrze dziury (z wodą, gdy bliskie 1).
vec3 wear_road(vec3 road, vec2 xz, float edge, float ruin, float span, out float soil, out float hole) {
	vec2 tilt = vec2(xz.x * 0.966 + xz.y * 0.259, xz.y * 0.966 - xz.x * 0.259);
	float rough = wear_noise(xz / 0.55) * 0.6 + wear_noise(xz / 0.17) * 0.4;
	// Prostokątne łaty z zalanym szwem
	vec2 grid = tilt / vec2(6.5, 4.6);
	vec2 cell = floor(grid);
	float pick = wear_hash(cell + 3.7);
	if (pick < 0.30) {
		vec2 size = vec2(1.0 + 1.9 * wear_hash(cell + 9.1), 0.5 + 1.0 * wear_hash(cell + 5.3));
		vec2 off = abs((fract(grid) - 0.5) * vec2(6.5, 4.6)) - size;
		float side = max(off.x, off.y) + (rough - 0.5) * 0.10;
		float inside = 1.0 - smoothstep(-0.02, 0.03 + span, side);
		float seam = inside * smoothstep(-0.13 - span, -0.03, side);
		road *= mix(1.0, pick < 0.19 ? 0.72 : 1.20, inside);
		road *= 1.0 - 0.35 * seam;
	}
	// Spękania gęstnieją tam, gdzie jezdnia oberwała
	float bend = wear_noise(xz / 1.7) * 0.7 + wear_noise(xz / 0.6 + 4.1) * 0.3;
	float where = smoothstep(0.50 - 0.22 * ruin, 0.72, wear_noise(xz / 7.5 + 17.0));
	float crack = 1.0 - smoothstep(0.006, 0.022 + 0.05 * span, abs(bend - 0.5));
	float net = 1.0 - smoothstep(0.008, 0.030 + 0.05 * span, abs(wear_noise(xz / 0.75 + 31.0) - 0.5));
	road *= 1.0 - (crack * 0.62 + net * 0.38 * ruin) * where * (1.0 - smoothstep(0.12, 0.7, span));
	// Dziury: postrzępiony brzeg, jasny tłuczeń na dnie
	hole = 0.0;
	vec2 pit_cell = floor(xz / 3.4);
	if (wear_hash(pit_cell + 21.0) < 0.05 + 0.09 * ruin) {
		vec2 middle = (pit_cell + 0.28 + 0.44 * vec2(wear_hash(pit_cell + 1.3), wear_hash(pit_cell + 6.9))) * 3.4;
		float size = mix(0.28, 0.85, pow(wear_hash(pit_cell + 13.0), 2.0));
		float far = length((xz - middle) * vec2(1.0, 1.25)) + (rough - 0.5) * 0.45 * size;
		hole = 1.0 - smoothstep(size * 0.86, size + 0.03 + span, far);
		float lip = smoothstep(size * 1.55, size, far) * (1.0 - hole);
		road = mix(road * (1.0 - 0.35 * lip), vec3(0.115, 0.098, 0.074) * (0.6 + 0.8 * rough) * mix(0.55, 1.0, smoothstep(size, size * 0.5, far)), hole);
	}
	// Ziemia wchodzi od pobocza płatami, a koła zostawiły ją też na środku
	float clods = wear_noise(xz / 2.6 + 8.0) * 0.62 + rough * 0.38;
	soil = smoothstep(0.0, 0.30, clods * (0.75 + 0.45 * ruin) - 0.22 - edge * 0.60);
	soil = max(soil, smoothstep(0.70 - 0.08 * ruin, 0.92, clods) * (0.25 + 0.35 * ruin));
	return road;
}

// Sadza nad wypalonym otworem: `mark` = środek górnej krawędzi i połowa szerokości, w układzie budynku
float wear_soot(vec3 p, vec4 mark, float ragged) {
	if (mark.w <= 0.0) {
		return 0.0;
	}
	float up = p.y - mark.y;
	float aside = length(p.xz - mark.xz) + (ragged - 0.5) * 0.45;
	return (1.0 - smoothstep(mark.w * 0.55, mark.w * 1.25 + max(up, 0.0) * 0.34, aside))
		* smoothstep(-0.95, 0.05, up) * (1.0 - smoothstep(0.35, 2.7, up + ragged * 0.7));
}

// Ściana: odpadnięty tynk nad cegłą, ślady odłamków i sadza. `blast` = najbliższy lej i jego promień w układzie budynku. `spread` = metry wzdłuż ściany i w górę, `struck` = trafienia (środek, promień).
vec3 wear_wall(vec3 face, vec3 p, vec3 outward, vec2 spread, float ruin, vec4 blast, vec4 struck[4], vec4 smoke[4], float seed, float span) {
	vec2 q = spread + seed * vec2(37.0, 19.0);
	float coarse = wear_noise(q / 1.5);
	float fine = wear_noise(q / 0.34) * 0.6 + wear_noise(q / 0.11) * 0.4;
	float bare = coarse * 0.72 + fine * 0.28 + 0.16 * (1.0 - smoothstep(0.0, 1.1, p.y)) - (0.97 - 0.27 * ruin);
	float core = 0.0;
	for (int i = 0; i < 4; i++) {
		if (struck[i].w > 0.0) {
			float far = length(p - struck[i].xyz) / struck[i].w + (fine - 0.5) * 0.75 + (coarse - 0.5) * 0.5;
			bare = max(bare, (1.0 - far) * 0.5);
			core = max(core, 1.0 - smoothstep(0.24, 0.34, far));
		}
	}
	float open = smoothstep(0.0, 0.012 + 0.25 * span, bare);
	float rim = open * (1.0 - smoothstep(0.02, 0.075, bare));
	// Cegła 25 × 7,5 cm w przesuniętych rzędach
	float row = floor(spread.y / 0.083);
	vec2 brick = vec2(spread.x / 0.26 + 0.5 * mod(row, 2.0), spread.y / 0.083);
	vec2 within = abs(fract(brick) - 0.5);
	float joint = max(smoothstep(0.455, 0.485, within.x), smoothstep(0.38, 0.46, within.y)) * (1.0 - smoothstep(0.02, 0.08, span));
	vec3 clay = mix(vec3(0.235, 0.088, 0.050), vec3(0.330, 0.150, 0.085), wear_hash(floor(brick))) * (0.78 + 0.4 * fine);
	clay = mix(clay, vec3(0.30, 0.275, 0.235), joint * 0.75);
	clay = mix(clay, vec3(0.38, 0.35, 0.30), rim * 0.8);
	face = mix(face, clay, open);
	face = mix(face, vec3(0.012, 0.010, 0.009), core);
	// Odłamki najbliższego wybuchu: gęsto naprzeciw leja i nisko, rzadko dalej, nic na ścianach odwróconych
	float spray = 0.0;
	if (blast.w > 0.0 && span < 0.16) {
		vec3 toward = blast.xyz - p;
		float far = length(toward);
		spray = clamp(dot(outward, toward / far) * 1.6, 0.0, 1.0) * (1.0 - smoothstep(blast.w * 1.5, blast.w * 9.0, far)) * (0.35 + 0.9 * coarse);
	}
	if (spray > 0.0) {
		vec2 spot = floor(q / 0.34);
		vec2 middle = (spot + 0.18 + 0.64 * vec2(wear_hash(spot + 2.0), wear_hash(spot + 8.0))) * 0.34;
		float size = 0.018 + 0.060 * pow(wear_hash(spot + 5.0), 3.0);
		vec2 skew = (q - middle) * vec2(1.0, mix(0.6, 1.5, wear_hash(spot + 14.0)));
		float far = length(skew) + (fine - 0.5) * 0.045;
		float shot = step(wear_hash(spot + 11.0), spray * 0.6) * (1.0 - smoothstep(0.07, 0.16, span));
		face = mix(face, vec3(0.34, 0.31, 0.27), shot * (1.0 - smoothstep(size, size + 0.014 + span * 0.5, far)));
		face = mix(face, vec3(0.075, 0.062, 0.050), shot * (1.0 - smoothstep(size * 0.45, size * 0.45 + 0.01 + span * 0.5, far)));
	}
	float black = 0.0;
	for (int i = 0; i < 4; i++) {
		black = max(black, wear_soot(p, smoke[i], fine));
	}
	return mix(face, vec3(0.017, 0.015, 0.014), black * 0.93) * mix(vec3(1.0), vec3(0.74, 0.69, 0.60), ruin * clamp(coarse * 0.8 + 0.5 * wear_noise(vec2(q.x / 0.45, q.y / 5.0)) - 0.15, 0.0, 1.0));
}

// Dach: zerwane dachówki nad łatami, wymienione połacie i wybite dziury. `spread` jak dla ściany.
vec3 wear_roof(vec3 shingles, vec3 p, vec2 spread, float ruin, vec4 struck[4], vec4 smoke[4], float seed, float span) {
	vec2 tile = floor(vec2(spread.x / 0.30, spread.y / 0.36));
	vec2 middle = tile + seed * vec2(53.0, 29.0);
	float mend = step(0.79, wear_noise(floor(middle / vec2(7.0, 5.0)) * 1.7 + 3.0));
	shingles = mix(shingles, shingles * vec3(1.55, 1.30, 1.15), mend * 0.75);
	shingles *= 0.88 + 0.24 * wear_hash(middle);
	float loss = wear_noise(middle / 6.5) * 0.74 + wear_hash(middle + 7.0) * 0.26;
	float gone = smoothstep(0.0, 0.02, loss - (1.02 - 0.33 * ruin)) * smoothstep(0.0, 0.2, ruin);
	float pit = 0.0;
	float charred = 0.0;
	for (int i = 0; i < 4; i++) {
		if (struck[i].w > 0.0) {
			float far = length(p - struck[i].xyz) / struck[i].w + (wear_hash(middle + 3.0) - 0.5) * 0.55;
			gone = max(gone, 1.0 - step(1.0, far));
			pit = max(pit, 1.0 - step(0.72, far));
			charred = max(charred, (1.0 - smoothstep(0.7, 2.3, far)) * 0.55);
		}
	}
	float lath = smoothstep(0.30, 0.36, abs(fract(spread.y / 0.36) - 0.5)) * (1.0 - pit * 0.35);
	float rafter = smoothstep(0.42, 0.45, abs(fract(spread.x / 0.9) - 0.5));
	vec3 below = mix(vec3(0.011, 0.010, 0.009), vec3(0.120, 0.088, 0.058), max(lath * (1.0 - 0.8 * pit), rafter) * 0.8);
	shingles *= 1.0 - charred;
	shingles = mix(shingles, below, gone);
	float black = 0.0;
	for (int i = 0; i < 4; i++) {
		black = max(black, wear_soot(p, smoke[i], wear_noise(spread / 0.4)));
	}
	return mix(shingles, vec3(0.017, 0.015, 0.014), black * 0.8);
}

// Okno: `state` 1 wybite, 2 zabite deskami, 3 wypalone; `pane` = miejsce w oknie 0..1. Zwraca barwę, w `gloss` ile szyby zostało.
vec3 wear_window(vec3 window, vec2 pane, float state, float seed, out float gloss) {
	gloss = 1.0;
	if (state < 0.5) {
		return window;
	}
	if (state > 1.5 && state < 2.5) {
		float slot = pane.y * 4.0 + (pane.x - 0.5) * (wear_hash(vec2(floor(pane.y * 4.0), seed)) - 0.5) * 0.5;
		float gap = smoothstep(0.40, 0.46, abs(fract(slot) - 0.5));
		float plank = wear_hash(vec2(floor(slot), seed * 7.0));
		float grain = wear_noise(vec2(pane.x * 5.0, pane.y * 90.0) + seed * 31.0);
		gloss = 0.0;
		return mix(mix(vec3(0.150, 0.108, 0.066), vec3(0.265, 0.205, 0.130), plank) * (0.72 + 0.45 * grain), vec3(0.012), gap);
	}
	vec2 from = pane - vec2(0.35 + 0.3 * wear_hash(vec2(seed, 1.0)), 0.35 + 0.3 * wear_hash(vec2(seed, 2.0)));
	float turn = atan(from.y, from.x) * 2.2;
	float shard = mix(wear_hash(vec2(floor(turn), seed)), wear_hash(vec2(floor(turn) + 1.0, seed)), fract(turn));
	float left = state > 2.5 ? 0.0 : step(0.24 + 0.34 * shard, length(from));
	gloss = left;
	return mix(vec3(0.010, 0.009, 0.009), window, left);
}
