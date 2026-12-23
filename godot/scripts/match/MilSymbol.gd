extends RefCounted
## NATO military symbols (APP-6 / MIL-STD-2525 style) for the units on the map and in the interface.
## Frame: own side a rectangle, the enemy a diamond, filled with the side's colour. Inside: the branch (infantry X,
## tracked oval, reconnaissance stroke, anti-armour chevron, air defence dome, mortar, engineers, medical cross,
## transport wheel, helicopter bow tie); above: the echelon (team Ø, squad •). Built as SVG, rasterised once per
## symbol and cached.

const SIDE_FILL := {"US": "#1f59b8", "VDV": "#b3261c"}
const INK := "#ffffff"             # white marks on the side's full colour, readable over any ground
const HALO := "#06151b"
const SIZE := 160.0

# Symbol of each unit type: branch marks (drawn in order), optional text inside, echelon above, HQ staff.
const SPECS := {
	"us_cmd": {"marks": ["infantry"], "echelon": "squad", "hq": true},
	"vdv_cmd": {"marks": ["infantry", "airborne"], "echelon": "squad", "hq": true},
	"us_rifle": {"marks": ["infantry", "airmobile"], "echelon": "squad"},
	"vdv_rifle": {"marks": ["infantry", "airborne"], "echelon": "squad"},
	"us_assault": {"marks": ["infantry"], "text": "ASLT", "echelon": "squad"},
	"vdv_assault": {"marks": ["infantry", "airborne"], "text": "ASLT", "echelon": "squad"},
	"us_scout": {"marks": ["recon"], "echelon": "team"},
	"vdv_scout": {"marks": ["recon", "airborne"], "echelon": "team"},
	"us_mg": {"marks": ["infantry"], "text": "MG", "echelon": "team"},
	"vdv_mg": {"marks": ["infantry"], "text": "MG", "echelon": "team"},
	"us_dragon": {"marks": ["antiarmour"], "text": "ATGM", "echelon": "team"},
	"vdv_fagot": {"marks": ["antiarmour"], "text": "ATGM", "echelon": "team"},
	"us_aa": {"marks": ["airdefence"], "text": "MANPADS", "echelon": "team"},
	"vdv_aa": {"marks": ["airdefence"], "text": "MANPADS", "echelon": "team"},
	"vdv_zu": {"marks": ["airdefence", "towed"], "text": "ZU-23", "echelon": "team"},
	"us_mortar": {"marks": ["mortar"], "echelon": "team"},
	"vdv_mortar": {"marks": ["mortar"], "echelon": "team"},
	"us_engineer": {"marks": ["engineer"], "echelon": "squad"},
	"vdv_engineer": {"marks": ["engineer"], "echelon": "squad"},
	"us_medic": {"marks": ["medical"], "echelon": "team"},
	"vdv_medic": {"marks": ["medical"], "echelon": "team"},
	"us_m151": {"marks": ["recon", "wheeled"]},
	"su_uaz": {"marks": ["recon", "wheeled"]},
	"su_uaz_c2": {"marks": ["wheeled"], "text": "C2", "hq": true},
	"su_uaz_med": {"marks": ["medical", "wheeled"]},
	"us_m35": {"marks": ["transport"]},
	"su_gaz": {"marks": ["transport"]},
	"us_m35_service": {"marks": ["supply", "wheeled"]},
	"su_gaz_service": {"marks": ["supply", "wheeled"]},
	"su_bmd1": {"marks": ["infantry", "tracked", "airborne"]},
	"su_bmd1k": {"marks": ["infantry", "tracked", "airborne"], "hq": true},
	"su_btrd": {"marks": ["tracked", "airborne"], "text": "APC"},
	"us_uh60": {"marks": ["rotary"], "text": "U"},
	"us_uh60_c2": {"marks": ["rotary"], "text": "C2"},
	"us_ah1s": {"marks": ["rotary"], "text": "A"},
	"us_oh58a": {"marks": ["rotary"], "text": "R"},
	"us_ch47c": {"marks": ["rotary"], "text": "C"},
	"su_mi8": {"marks": ["rotary"], "text": "U"},
}

static var cache: Dictionary = {}


## The symbol texture for a unit type; `hostile` draws the enemy's diamond.
static func texture(type: String, side: String, hostile: bool) -> Texture2D:
	var key := "%s|%s|%s" % [type, side, hostile]
	if cache.has(key):
		return cache[key]
	var image := Image.new()
	var error := image.load_svg_from_string(svg(type, side, hostile), 1.0)
	if error == OK:
		image.generate_mipmaps()
	var result: Texture2D = ImageTexture.create_from_image(image) if error == OK else null
	cache[key] = result
	return result


static func spec(type: String) -> Dictionary:
	if SPECS.has(type):
		return SPECS[type]
	return {"marks": ["infantry"]}


static func svg(type: String, side: String, hostile: bool) -> String:
	var s := spec(type)
	var fill: String = SIDE_FILL.get(side, "#4d5b60")
	var out := PackedStringArray()
	out.append('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 200 200">' % [SIZE, SIZE])
	# Frame and the area the branch marks are drawn in (the diamond's inner box is smaller).
	var box := Rect2(25, 50, 150, 100)
	if hostile:
		out.append('<polygon points="100,22 178,100 100,178 22,100" fill="%s" stroke="%s" stroke-width="13"/>' % [fill, HALO])
		out.append('<polygon points="100,22 178,100 100,178 22,100" fill="%s" stroke="%s" stroke-width="5"/>' % [fill, INK])
		box = Rect2(61, 70, 78, 60)
		out.append('<clipPath id="f"><polygon points="100,22 178,100 100,178 22,100"/></clipPath>')
	else:
		out.append('<rect x="25" y="50" width="150" height="100" fill="%s" stroke="%s" stroke-width="13"/>' % [fill, HALO])
		out.append('<rect x="25" y="50" width="150" height="100" fill="%s" stroke="%s" stroke-width="5"/>' % [fill, INK])
		out.append('<clipPath id="f"><rect x="25" y="50" width="150" height="100"/></clipPath>')
	out.append('<g fill="none" stroke="#fff" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" clip-path="url(#f)">')
	for mark: String in s.get("marks", []):
		out.append(_mark(mark, box, hostile))
	out.append('</g>')
	if s.has("text"):
		var text: String = s.text
		var height := 20.0 if text.length() <= 3 else (16.0 if text.length() <= 5 else 12.0)
		if hostile:
			height *= 0.75
		out.append(_text(text, Vector2(100, box.position.y + 6.0), height))
	# Echelon above the frame: team Ø, squad •; headquarters: a staff down from the frame's lower left corner.
	var top := 22.0 if hostile else 50.0
	for pass_: Array in [[HALO, 5.0], [INK, 0.0]]:
		var line: float = 4.0 + pass_[1] * 2.0
		match s.get("echelon", ""):
			"squad":
				out.append('<circle cx="100" cy="%d" r="%.1f" fill="%s"/>' % [int(top - 17), 7.0 + pass_[1], pass_[0]])
			"team":
				out.append('<circle cx="100" cy="%d" r="8" fill="none" stroke="%s" stroke-width="%.1f"/>' % [int(top - 17), pass_[0], line])
				out.append('<line x1="89" y1="%d" x2="111" y2="%d" stroke="%s" stroke-width="%.1f"/>' % [int(top - 6), int(top - 28), pass_[0], line])
		if s.get("hq", false):
			var foot := Vector2(22, 100) if hostile else Vector2(25, 150)
			out.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="%.1f"/>' % [foot.x, foot.y, foot.x, 192, pass_[0], line + 1.0])
	out.append('</svg>')
	return "".join(out)


# A stroke font for the few modifier texts (the SVG rasteriser has no fonts): each glyph is polylines on a 4 × 6 grid.
const GLYPHS := {
	"A": [[[0, 6], [0, 2], [2, 0], [4, 2], [4, 6]], [[0, 3.5], [4, 3.5]]],
	"S": [[[4, 1], [3, 0], [1, 0], [0, 1], [0, 2], [1, 3], [3, 3], [4, 4], [4, 5], [3, 6], [1, 6], [0, 5]]],
	"L": [[[0, 0], [0, 6], [4, 6]]],
	"T": [[[0, 0], [4, 0]], [[2, 0], [2, 6]]],
	"M": [[[0, 6], [0, 0], [2, 3], [4, 0], [4, 6]]],
	"G": [[[4, 1], [3, 0], [1, 0], [0, 1], [0, 5], [1, 6], [3, 6], [4, 5], [4, 3], [2, 3]]],
	"N": [[[0, 6], [0, 0], [4, 6], [4, 0]]],
	"P": [[[0, 6], [0, 0], [3, 0], [4, 1], [4, 2], [3, 3], [0, 3]]],
	"D": [[[0, 0], [0, 6], [3, 6], [4, 5], [4, 1], [3, 0], [0, 0]]],
	"U": [[[0, 0], [0, 5], [1, 6], [3, 6], [4, 5], [4, 0]]],
	"R": [[[0, 6], [0, 0], [3, 0], [4, 1], [4, 2], [3, 3], [0, 3]], [[2, 3], [4, 6]]],
	"C": [[[4, 1], [3, 0], [1, 0], [0, 1], [0, 5], [1, 6], [3, 6], [4, 5]]],
	"Z": [[[0, 0], [4, 0], [0, 6], [4, 6]]],
	"2": [[[0, 1], [1, 0], [3, 0], [4, 1], [4, 2], [0, 6], [4, 6]]],
	"3": [[[0, 0], [4, 0], [2, 2.5], [3, 2.5], [4, 3.5], [4, 5], [3, 6], [1, 6], [0, 5]]],
	"-": [[[0.5, 3], [3.5, 3]]],
}


## Text centred on `top_centre.x`, its top at `top_centre.y`, `height` tall, drawn as strokes.
static func _text(text: String, top_centre: Vector2, height: float) -> String:
	var unit := height / 6.0
	var advance := 6.0 * unit
	var width := text.length() * advance - 2.0 * unit
	var x0 := top_centre.x - width * 0.5
	var out := PackedStringArray()
	out.append('<g fill="none" stroke="#fff" stroke-width="%.1f" stroke-linecap="round" stroke-linejoin="round">' % maxf(2.0, unit * 0.9))
	for i in text.length():
		for line: Array in GLYPHS.get(text[i], []):
			var points := PackedStringArray()
			for p: Array in line:
				points.append("%.1f,%.1f" % [x0 + i * advance + float(p[0]) * unit, top_centre.y + float(p[1]) * unit])
			out.append('<polyline points="%s"/>' % " ".join(points))
	out.append('</g>')
	return "".join(out)


static func _mark(mark: String, b: Rect2, hostile: bool) -> String:
	var l := b.position.x
	var t := b.position.y
	var r := b.end.x
	var bt := b.end.y
	var cx := b.get_center().x
	var cy := b.get_center().y
	var w := b.size.x
	var h := b.size.y
	match mark:
		"infantry":
			if hostile:
				return '<line x1="61" y1="61" x2="139" y2="139"/><line x1="61" y1="139" x2="139" y2="61"/>'
			return '<line x1="%d" y1="%d" x2="%d" y2="%d"/><line x1="%d" y1="%d" x2="%d" y2="%d"/>' % [l, t, r, bt, l, bt, r, t]
		"recon":
			if hostile:
				return '<line x1="61" y1="139" x2="139" y2="61"/>'
			return '<line x1="%d" y1="%d" x2="%d" y2="%d"/>' % [l, bt, r, t]
		"tracked":
			return '<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="none"/>' % [cx - w * 0.3, cy - h * 0.2, w * 0.6, h * 0.4, h * 0.2]
		"wheeled", "towed":
			var y := bt - h * 0.14
			var dots := ""
			for i in 3:
				dots += '<circle cx="%d" cy="%d" r="%d"/>' % [cx + (i - 1) * w * 0.12, y, maxf(4.0, w * 0.04)]
			if mark == "towed":
				dots += '<line x1="%d" y1="%d" x2="%d" y2="%d"/>' % [cx - w * 0.2, y, cx + w * 0.2, y]
			return dots
		"airborne":
			var y2 := bt - h * 0.12
			return '<path d="M%d,%d Q%d,%d %d,%d Q%d,%d %d,%d"/>' % [cx - w * 0.16, y2, cx - w * 0.08, y2 - h * 0.16, cx, y2,
				cx + w * 0.08, y2 - h * 0.16, cx + w * 0.16, y2]
		"airmobile":
			var y3 := bt - h * 0.1
			return '<polyline points="%d,%d %d,%d %d,%d"/>' % [cx - w * 0.16, y3 - h * 0.12, cx, y3, cx + w * 0.16, y3 - h * 0.12]
		"antiarmour":
			return '<polyline points="%d,%d %d,%d %d,%d"/>' % [l, bt, cx, t, r, bt]
		"airdefence":
			return '<path d="M%d,%d Q%d,%d %d,%d"/>' % [l, bt, cx, bt - h * 0.55, r, bt]
		"mortar":
			return '<line x1="%d" y1="%d" x2="%d" y2="%d"/><polyline points="%d,%d %d,%d %d,%d"/><circle cx="%d" cy="%d" r="%d"/>' % [
				cx, bt - h * 0.2, cx, t + h * 0.15, cx - w * 0.06, t + h * 0.3, cx, t + h * 0.15, cx + w * 0.06, t + h * 0.3,
				cx, bt - h * 0.14, maxf(5.0, w * 0.04)]
		"engineer":
			return '<path d="M%d,%d V%d H%d V%d M%d,%d V%d"/>' % [cx - w * 0.25, cy + h * 0.2, cy - h * 0.15, cx + w * 0.25, cy + h * 0.2,
				cx, cy - h * 0.15, cy + h * 0.2]
		"medical":
			return '<line x1="%d" y1="%d" x2="%d" y2="%d"/><line x1="%d" y1="%d" x2="%d" y2="%d"/>' % [cx, t, cx, bt, l, cy, r, cy]
		"transport":
			var rad := h * 0.3
			return '<circle cx="%d" cy="%d" r="%d"/><line x1="%d" y1="%d" x2="%d" y2="%d"/><line x1="%d" y1="%d" x2="%d" y2="%d"/>' % [
				cx, cy, rad, cx - rad, cy, cx + rad, cy, cx, cy - rad, cx, cy + rad]
		"supply":
			return '<line x1="%d" y1="%d" x2="%d" y2="%d"/>' % [l, bt - h * 0.3, r, bt - h * 0.3]
		"rotary":
			var hw := w * 0.32
			var hh := h * 0.26
			var y4 := cy + h * 0.1
			return '<polygon fill="#fff" points="%d,%d %d,%d %d,%d"/><polygon fill="#fff" points="%d,%d %d,%d %d,%d"/>' % [
				cx - hw, y4 - hh, cx, y4, cx - hw, y4 + hh, cx + hw, y4 - hh, cx, y4, cx + hw, y4 + hh]
	return ""
