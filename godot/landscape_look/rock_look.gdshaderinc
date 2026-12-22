// Ściany skalne: faktura rzutowana na boki ściany, ławice z półkami, pionowe spękania i zacieki.
// Korzysta z look_noise i look_hash z ground_look.gdshaderinc.

// Kanciasty blok, w którym leży punkt: dwie losowe liczby bloku i odległość od szczeliny.
vec3 look_block(vec2 p) {
	vec2 cell = floor(p);
	float first = 9.0;
	float second = 9.0;
	vec2 pick = vec2(0.0);
	for (int j = -1; j <= 1; j++) {
		for (int i = -1; i <= 1; i++) {
			vec2 near = cell + vec2(float(i), float(j));
			vec2 dice = vec2(look_hash(near), look_hash(near + 41.7));
			vec2 away = abs(near + 0.15 + 0.7 * dice - p);
			float gap = max(away.x, away.y) + 0.35 * min(away.x, away.y);
			if (gap < first) {
				second = first;
				first = gap;
				pick = dice;
			} else {
				second = min(second, gap);
			}
		}
	}
	return vec3(pick, second - first);
}

// Jedna płaszczyzna rzutu: `place` = (metry wzdłuż ściany, wysokość). Zwraca barwę, a w `tilt` nachylenie powierzchni (wzdłuż, w górę).
vec3 look_rock_side(sampler2D rock_map, sampler2D rock_bump, vec2 place, float beds, float span, out vec2 tilt, out float shelf) {
	float close = 1.0 - smoothstep(0.10, 0.9, span);
	float middle = 1.0 - smoothstep(1.2, 5.0, span);
	vec2 broad = vec2(place.x, -place.y) / 17.0;
	vec2 fine = mat2(vec2(0.96, 0.28), vec2(-0.28, 0.96)) * vec2(place.x, -place.y) / 4.7 + 0.37;
	vec3 colour = mix(texture(rock_map, broad).rgb, texture(rock_map, fine).rgb, 0.45 * close);
	vec2 bump = (texture(rock_bump, broad).rg * 2.0 - 1.0) * 0.8 + (texture(rock_bump, fine).rg * 2.0 - 1.0) * close;

	vec2 bent = place + 2.4 * vec2(look_noise(place / 6.0), look_noise(place / 6.0 + 21.0)) + 0.9 * vec2(look_noise(place / 1.3 + 5.0), look_noise(place / 1.1)) * middle;
	bent.x += 0.45 * bent.y;
	vec3 slab = look_block(bent / vec2(5.5, 9.5));
	vec3 chip = middle > 0.01 ? look_block(bent / vec2(1.5, 2.6) + 7.0) : vec3(0.5);
	beds += (slab.x - 0.5) * 0.34 + (chip.x - 0.5) * 0.10 * middle;         // półki łamią się na blokach

	// Ławice: co kilkanaście metrów półka, miejscami urwana
	float bed = floor(beds);
	float within = beds - bed;
	float run = smoothstep(0.46, 0.74, look_noise(vec2(place.x / 23.0 + bed * 7.3, bed * 3.1)));
	float deep = mix(0.10, 0.34, look_hash(vec2(bed, 9.0)));
	float lip = smoothstep(1.0 - deep, 0.97, within) * run;
	float undercut = (1.0 - smoothstep(0.0, deep, within)) * smoothstep(0.42, 0.70, look_noise(vec2(place.x / 23.0 + (bed - 1.0) * 7.3, (bed - 1.0) * 3.1)));
	float thin = fract(beds * 4.3 + 0.35 * look_noise(place / vec2(9.0, 5.0)));
	float seam = (1.0 - smoothstep(0.0, 0.22, min(thin, 1.0 - thin))) * middle * smoothstep(0.35, 0.7, look_noise(place / 19.0 + 3.0));

	// Spękania pionowe w dwóch skalach
	float wobble = 1.6 * look_noise(vec2(place.x / 5.0, place.y / 13.0));
	float crack_far = abs(look_noise(vec2((place.x + wobble * 2.0) / 9.0, place.y / 60.0)) - 0.5);
	float crack_near = abs(look_noise(vec2((place.x + wobble) / 2.6, place.y / 15.0 + bed * 5.0)) - 0.5);
	float crack = (1.0 - smoothstep(0.0, 0.055, crack_far)) * 0.8 + (1.0 - smoothstep(0.0, 0.06, crack_near)) * 0.5 * middle;

	float streak = smoothstep(0.58, 0.86, look_noise(vec2(place.x / 3.4, place.y / 48.0 + 9.0))) * smoothstep(0.35, 0.7, look_noise(place / 55.0));
	float grey = dot(colour, vec3(0.2126, 0.7152, 0.0722));
	colour = mix(vec3(grey), colour, 0.30) * vec3(0.95, 1.01, 0.99);
	colour *= mix(vec3(1.22, 1.17, 1.06), vec3(0.90, 0.85, 0.76), 0.35 * look_hash(vec2(bed, 4.0)) + 0.65 * smoothstep(0.3, 0.7, look_noise(place / vec2(41.0, 27.0))));           // płaty i ławice jaśniejsze i ciemniejsze
	colour *= mix(1.0, 0.66, streak) * mix(1.0, 0.50, min(crack, 1.0)) * mix(1.0, 0.62, undercut) * mix(1.0, 0.86, seam);
	colour *= mix(mix(0.80, 1.18, slab.y), mix(0.90, 1.09, slab.y), middle) * mix(1.0, mix(0.84, 1.14, chip.y), middle);
	float open = smoothstep(0.48, 0.72, look_noise(place / 3.7 + 13.0));       // szczelina bywa zasypana
	colour *= 1.0 - mix(0.34, 0.30 * open, middle) * (1.0 - smoothstep(0.0, 0.10, slab.z)) - 0.22 * middle * open * (1.0 - smoothstep(0.0, 0.12, chip.z));
	colour *= 1.0 + 0.30 * lip;
	shelf = lip;
	tilt = (slab.xy - 0.5) * vec2(1.25, 0.95) + (chip.yx - 0.5) * 0.85 * middle + bump * 0.55 + vec2(0.0, 0.95 * lip - 0.75 * undercut - 0.25 * seam);
	// Żebra i kominy na kilkanaście metrów łamią światło na wielkiej ścianie
	tilt.x += (look_noise(vec2(place.x / 21.0, place.y / 70.0)) - look_noise(vec2((place.x + 4.0) / 21.0, place.y / 70.0))) * 4.2;
	tilt.x += (look_noise(vec2(place.x / 7.0, place.y / 26.0)) - look_noise(vec2((place.x + 1.4) / 7.0, place.y / 26.0))) * 3.4;
	return colour;
}

// Skała w punkcie `place` o normalnej `up` (obie w świecie). `bumped`: normalna ze szczegółem, `shelf`: półka, na której trzyma się trawa.
vec3 look_rock(sampler2D rock_map, sampler2D rock_bump, vec3 place, vec3 up, float span, out vec3 bumped, out float shelf) {
	vec2 facing = pow(abs(up.xz) + 0.001, vec2(4.0));
	facing /= facing.x + facing.y;
	float beds = (place.y + 0.17 * place.x - 0.11 * place.z + 46.0 * look_noise(place.xz / 130.0) + 11.0 * look_noise(place.xz / 27.0 + place.y / 60.0)) / 15.0;
	beds += 0.32 * sin(beds * 1.7);             // ławice różnej grubości
	vec3 colour = vec3(0.0);
	bumped = up;
	shelf = 0.0;
	vec2 tilt;
	float edge;
	if (facing.x > 0.04) {
		colour += facing.x * look_rock_side(rock_map, rock_bump, place.zy, beds, span, tilt, edge);
		bumped += facing.x * vec3(0.0, tilt.y, tilt.x);
		shelf += facing.x * edge;
	}
	if (facing.y > 0.04) {
		colour += facing.y * look_rock_side(rock_map, rock_bump, place.xy, beds, span, tilt, edge);
		bumped += facing.y * vec3(tilt.x, tilt.y, 0.0);
		shelf += facing.y * edge;
	}
	colour /= (facing.x > 0.04 ? facing.x : 0.0) + (facing.y > 0.04 ? facing.y : 0.0);
	bumped = normalize(bumped);
	return colour;
}
