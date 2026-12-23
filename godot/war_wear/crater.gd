extends RefCounted
## Tekstury leja liczone przy starcie: misa, wał ziemi i promienie wyrzuconego gruntu.

const SIDE := 256
static var _made: Dictionary = {}


static func crater(normal: bool) -> ImageTexture:
	if _made.is_empty():
		_make()
	return _made[normal]


static func _make() -> void:
	var noise := FastNoiseLite.new()
	noise.seed = 85
	noise.frequency = 0.028
	noise.fractal_octaves = 4
	var heights := PackedFloat32Array()
	heights.resize(SIDE * SIDE)
	var colour := Image.create(SIDE, SIDE, true, Image.FORMAT_RGBA8)
	for y in SIDE:
		for x in SIDE:
			var p := (Vector2(x, y) + Vector2(0.5, 0.5)) / SIDE * 2.0 - Vector2.ONE
			var grain := noise.get_noise_2d(x, y)
			var far := p.length() * 2.0 + grain * 0.42                 # 1 = brzeg misy
			var ray := noise.get_noise_2d(p.angle() * 34.0, 400.0 + p.length() * 14.0)
			var bank := exp(-pow((far - 1.05) / 0.24, 2.0))
			heights[y * SIDE + x] = -0.9 * (1.0 - smoothstep(0.0, 1.0, far)) + 0.42 * bank + grain * 0.10
			var soil := Color(0.150, 0.112, 0.074).lerp(Color(0.40, 0.32, 0.225), clampf(bank * 0.9 + grain * 0.5, 0.0, 1.0))
			soil = soil.lerp(Color(0.050, 0.043, 0.036), (1.0 - smoothstep(0.15, 0.95, far)) * 0.8)
			var cover := maxf(1.0 - smoothstep(1.12, 1.42, far), (1.0 - smoothstep(1.2, 1.95, far)) * smoothstep(0.0, 0.32, ray) * 0.75)
			soil.a = cover * (1.0 - smoothstep(0.88, 1.0, p.length()))
			colour.set_pixel(x, y, soil)
	var bumps := Image.create(SIDE, SIDE, true, Image.FORMAT_RGBA8)
	for y in SIDE:
		for x in SIDE:
			var east := heights[y * SIDE + mini(x + 1, SIDE - 1)] - heights[y * SIDE + maxi(x - 1, 0)]
			var south := heights[mini(y + 1, SIDE - 1) * SIDE + x] - heights[maxi(y - 1, 0) * SIDE + x]
			var n := Vector3(-east * 14.0, south * 14.0, 1.0).normalized()
			bumps.set_pixel(x, y, Color(n.x * 0.5 + 0.5, n.y * 0.5 + 0.5, n.z * 0.5 + 0.5, colour.get_pixel(x, y).a))
	colour.generate_mipmaps()
	bumps.generate_mipmaps()
	_made = {false: ImageTexture.create_from_image(colour), true: ImageTexture.create_from_image(bumps)}
