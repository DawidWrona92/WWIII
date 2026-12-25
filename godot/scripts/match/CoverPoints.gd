extends RefCounted
## Positions behind cover around the simulation's sites (stages I3 and I5).
## The baked map knows every cover object and its class (world.tactical.coverClasses: physical or partial);
## a position is the side of the object away from the enemy. MatchEngine still settles cover per site (its measured
## `cover` value): a chosen position only decides where the squad stands in the picture, never the hit chance.

const SITE_RADIUS_M := 70.0
const STANDOFF_M := 1.4
const BOX_STANDOFF_M := 1.05
const SPACING_M := 1.7
const END_M := 1.0                  # a man this close to the end of a wall can lean out round it
const BUILDING_KITS := "building"

const EXTRA_COVER_CLASSES := {
	"outcrop": "physical",
	"bus_shelter": "physical",
	"kiosk": "physical",
	"forest_shelter": "physical",
	"pump_island": "physical",
	"guardrail": "partial",
	"trough": "partial",
	"feed_rack": "partial",
	"roadworks": "partial",
	"fence_broken": "partial",
}

const DEFAULT_PROP_BOXES := {
	"woodpile": [4.6, 1.4, 2.2],
	"logs": [5.0, 1.0, 1.8],
	"stonewall": [5.2, 1.2, 0.9],
	"fence": [4.2, 1.2, 0.45],
	"rock": [3.0, 1.8, 2.6],
	"outcrop": [4.0, 2.2, 3.4],
	"barrels": [1.8, 1.1, 1.4],
	"pallets": [2.2, 0.9, 1.6],
	"branch_pile": [2.8, 0.9, 2.0],
	"spill_crate": [1.8, 1.0, 1.4],
	"hay_stack": [3.2, 1.8, 2.4],
}
const BUILDING_HEIGHT_M := 6.0

var by_site: Dictionary   # site id -> Array of cover dicts
var all_objects: Array = []
var homes: Dictionary     # side -> Vector2
var sites: Dictionary     # id -> Vector2
var site_radii: Dictionary # id -> float
var terrain: RefCounted


static func _cover_class_for(key: String, classes: Dictionary) -> String:
	if classes.has(key):
		return String(classes[key])
	if key.begins_with("vehicle__postbus"):
		return "physical"
	if key.begins_with("vehicle__"):
		return "partial"
	return String(EXTRA_COVER_CLASSES.get(key, ""))


func _init(manifest: Dictionary, land: RefCounted) -> void:
	terrain = land
	var classes: Dictionary = manifest.get("tactical", {}).get("coverClasses", {})
	var boxes: Dictionary = DEFAULT_PROP_BOXES.duplicate()
	boxes.merge(manifest.get("tactical", {}).get("collisionBoxes", {}), true)
	for site: Dictionary in manifest.map.sites:
		sites[site.id] = Vector2(site.x, site.y)
		site_radii[site.id] = maxf(SITE_RADIUS_M, float(site.get("radiusM", SITE_RADIUS_M)))
		by_site[site.id] = []
	homes = {"US": sites.get("US:HOME", Vector2.ZERO), "VDV": sites.get("VDV:HOME", Vector2.ZERO)}
	all_objects = []
	for row: Array in manifest.props:
		var key: String = row[0]
		var cover_class := _cover_class_for(key, classes)
		if not cover_class.is_empty():
			var obj := {"point": Vector2(row[1], row[3]), "class": cover_class, "kind": key}
			if boxes.has(key):
				var dims: Array = boxes[key]
				var prop_scale: float = float(row[5]) if row.size() > 5 else 1.0
				var hx: float = float(dims[0]) * 0.5 * prop_scale
				var hz: float = float(dims[2]) * 0.5 * prop_scale
				obj["half_extents"] = Vector2(hx, hz)
				obj["yaw"] = deg_to_rad(float(row[4]) if row.size() > 4 else 0.0)
				obj["radius"] = maxf(hx, hz)
				obj["height"] = float(dims[1]) * prop_scale
			all_objects.append(obj)
	for b_idx in manifest.buildings.size():
		var building: Dictionary = manifest.buildings[b_idx]
		var fp: Array = building.footprint
		var centre := Vector2.ZERO
		for corner: Array in fp:
			centre += Vector2(corner[0], corner[1])
		centre /= fp.size()
		var obj := {
			"point": centre,
			"class": classes.get(BUILDING_KITS, "physical"),
			"kind": "building",
			"building_idx": b_idx,
			"height": BUILDING_HEIGHT_M,
			"radius": Vector2(fp[0][0], fp[0][1]).distance_to(centre),
		}
		if fp.size() >= 4:
			var c0 := Vector2(fp[0][0], fp[0][1])
			var c1 := Vector2(fp[1][0], fp[1][1])
			var c3 := Vector2(fp[3][0], fp[3][1])
			var e0 := c1 - c0
			var e1 := c3 - c0
			if e0.length() > 0.5 and e1.length() > 0.5:
				obj["half_extents"] = Vector2(e0.length() * 0.5, e1.length() * 0.5)
				obj["yaw"] = atan2(-e0.y, e0.x)
		all_objects.append(obj)
	for object: Dictionary in all_objects:
		for id: String in sites:
			if (object.point as Vector2).distance_to(sites[id]) <= float(site_radii[id]):
				by_site[id].append(object)


## What the shells have destroyed hides nobody any more.
func forget(places: Array) -> void:
	if places.is_empty():
		return
	var gone := func(object: Dictionary) -> bool: return object.kind not in ["building", "crater"] and places.any(func(p): return p.distance_to(object.point) < 0.05)
	all_objects = all_objects.filter(func(o): return not gone.call(o))
	for id: String in by_site:
		by_site[id] = by_site[id].filter(func(o): return not gone.call(o))


## A crater of the match: a few soldiers kneel in it, the others lie behind its bank.
func add_crater(point: Vector2, radius: float) -> void:
	var object := {"point": point, "class": "physical", "kind": "crater", "radius": radius}
	all_objects.append(object)
	for id: String in sites:
		if point.distance_to(sites[id]) <= float(site_radii[id]):
			by_site[id].append(object)


static func _surface_distance(object: Dictionary, point: Vector2) -> float:
	var rel := point - (object.point as Vector2)
	if object.has("half_extents"):
		var he: Vector2 = object.half_extents
		var yaw: float = float(object.get("yaw", 0.0))
		var ax := Vector2(cos(yaw), -sin(yaw))
		var az := Vector2(sin(yaw), cos(yaw))
		var dx := maxf(absf(rel.dot(ax)) - he.x, 0.0)
		var dz := maxf(absf(rel.dot(az)) - he.y, 0.0)
		return Vector2(dx, dz).length()
	return maxf(rel.length() - float(object.get("radius", 0.0)), 0.0)


## Where a squad of `members` from `side` stands behind `object`: tightly tucked behind the obstacle's actual width
## (stacking into 2–3 close depth rows if the obstacle is narrower than the squad, so nobody stands exposed beside it).
## `facing` (from the player's cursor side or drag) replaces the default direction towards the enemy home.
func formation(object: Dictionary, side: String, members: int, facing := Vector2.ZERO) -> Dictionary:
	if object.get("garrison", false):
		return garrison_slots(object, members)
	var enemy: Vector2 = homes["VDV" if side == "US" else "US"]
	var toward := facing.normalized() if facing.length() > 0.01 else (enemy - (object.point as Vector2)).normalized()
	if object.get("kind") == "crater":
		return _in_crater(object, members, toward)
	var standoff := 0.0
	var face_width := 0.0
	var is_cover: bool = object.get("kind", "") != "open"
	if is_cover:
		if object.has("half_extents"):
			var he: Vector2 = object.half_extents
			var yaw: float = float(object.get("yaw", 0.0))
			var ax := Vector2(cos(yaw), -sin(yaw))
			var az := Vector2(sin(yaw), cos(yaw))
			# Snap cover line to the nearest flat face of the obstacle so soldiers hug the wall cleanly.
			var dx := toward.dot(ax)
			var dz := toward.dot(az)
			if absf(dx) / maxf(he.x, 0.5) >= absf(dz) / maxf(he.y, 0.5):
				toward = ax * (1.0 if dx >= 0.0 else -1.0)
				standoff = he.x + BOX_STANDOFF_M
				face_width = maxf(he.y * 2.0 - 0.5, 1.0)
			else:
				toward = az * (1.0 if dz >= 0.0 else -1.0)
				standoff = he.y + BOX_STANDOFF_M
				face_width = maxf(he.x * 2.0 - 0.5, 1.0)
		else:
			var rad: float = float(object.get("radius", 0.0))
			standoff = rad + STANDOFF_M
			face_width = maxf(rad * 1.65, 1.1)
	var across := Vector2(-toward.y, toward.x)
	var centre: Vector2 = object.point - toward * standoff
	var points: Array = []
	if is_cover and face_width > 0.0:
		# Tightly pack soldiers within the obstacle's true width; overflow stacks closely behind in staggered rows.
		var per_row := clampi(int(floor(face_width / 1.0)) + 1, 1, maxi(members, 1))
		var idx := 0
		var row := 0
		while idx < members:
			var row_count := mini(per_row, members - idx)
			var span := minf(face_width, float(maxi(row_count - 1, 0)) * 1.25)
			var row_depth := float(row) * 0.95
			for c in row_count:
				var frac := (float(c) / float(row_count - 1) - 0.5) if row_count > 1 else 0.0
				var stagger := (0.22 if (c + row) % 2 == 1 else 0.0)
				var lat := frac * span
				if row_count == 1 and row > 0:
					lat = 0.35 if row % 2 == 1 else -0.35
				var p := centre + across * lat - toward * (row_depth + stagger)
				points.append(Vector3(p.x, terrain.height_at(p.x, p.y), p.y))
				idx += 1
			row += 1
	else:
		for i in members:
			var offset := (float(i) - (members - 1) * 0.5) * SPACING_M
			var p := centre + across * offset - toward * (0.35 if i % 2 else 0.0)
			points.append(Vector3(p.x, terrain.height_at(p.x, p.y), p.y))
	return {"points": points, "facing": Vector3(toward.x, 0.0, toward.y), "class": object.class, "kind": object.kind,
		"centre": Vector3(centre.x, terrain.height_at(centre.x, centre.y), centre.y), "garrison": false}


## How far each place is from the wall it hides behind and how high that wall is (what a man there can do: sit against
## it, look over it). A crater has no wall.
func wall(object: Dictionary, points: Array) -> Dictionary:
	if not object.has("half_extents") or object.get("garrison", false):
		return {"gaps": [], "ends": [], "height": 0.0}
	return {"gaps": points.map(func(p): return _surface_distance(object, Vector2(p.x, p.z))),
		"ends": points.map(func(p): return _end_of_wall(object, Vector2(p.x, p.z))), "height": float(object.get("height", 1.0))}


## The way along the wall to its near end (its length = metres to go), or zero when no end is close.
static func _end_of_wall(object: Dictionary, point: Vector2) -> Vector2:
	var rel := point - (object.point as Vector2)
	var he: Vector2 = object.half_extents
	var yaw: float = float(object.get("yaw", 0.0))
	for face: Array in [[Vector2(cos(yaw), -sin(yaw)), he.x, Vector2(sin(yaw), cos(yaw)), he.y], [Vector2(sin(yaw), cos(yaw)), he.y, Vector2(cos(yaw), -sin(yaw)), he.x]]:
		var along := rel.dot(face[0])
		var left: float = face[1] - absf(along)
		if left > 0.0 and left < END_M and absf(rel.dot(face[2])) > face[3]:
			return (face[0] as Vector2) * signf(along) * left
	return Vector2.ZERO


func _in_crater(object: Dictionary, members: int, toward: Vector2) -> Dictionary:
	var at: Vector2 = object.point
	var inside := mini(members, clampi(int(object.radius * 2.0), 3, 5))
	var points: Array = []
	for i in members:
		var row := i if i < inside else i - inside
		var share := (row + 0.5) / (inside if i < inside else maxi(members - inside, 1)) - 0.5
		# In the bowl along the slope towards the enemy; behind it across the far bank, so that it covers the men lying there.
		var p: Vector2 = at + toward.rotated(share * 3.4) * object.radius * 0.62 if i < inside \
			else at - toward.rotated(share * 2.3) * (object.radius * 1.35 + 1.2)
		points.append(Vector3(p.x, terrain.height_at(p.x, p.y), p.y))
	return {"points": points, "facing": Vector3(toward.x, 0.0, toward.y), "class": object.class, "low_from": inside, "kind": object.kind,
		"centre": Vector3(at.x, terrain.height_at(at.x, at.y), at.y), "garrison": false}


## Yellow interior preview positions inside a building footprint (for garrisoning, distinct from cover outside walls).
func garrison_slots(building: Dictionary, members: int) -> Dictionary:
	var c: Vector2 = building.point
	var he: Vector2 = building.get("half_extents", Vector2(4.0, 4.0))
	var yaw: float = float(building.get("yaw", 0.0))
	var ax := Vector2(cos(yaw), -sin(yaw))
	var az := Vector2(sin(yaw), cos(yaw))
	var ix := maxf(he.x - 1.2, 0.8)
	var iz := maxf(he.y - 1.2, 0.8)
	var points: Array = []
	var cols := clampi(int(ceil(sqrt(float(maxi(members, 1))))), 2, 4)
	var rows := int(ceil(float(maxi(members, 1)) / float(cols)))
	for i in members:
		var r := int(i / cols)
		var col := i % cols
		var fx := (float(col) / float(maxi(cols - 1, 1)) - 0.5) * 2.0 * ix * 0.72
		var fz := (float(r) / float(maxi(rows - 1, 1)) - 0.5) * 2.0 * iz * 0.72
		var p := c + ax * fx + az * fz
		points.append(Vector3(p.x, terrain.height_at(p.x, p.y) + 0.35, p.y))
	return {
		"points": points,
		"facing": Vector3(ax.x, 0.0, ax.y),
		"class": "garrison",
		"kind": "building",
		"centre": Vector3(c.x, terrain.height_at(c.x, c.y), c.y),
		"garrison": true,
	}


## Cover objects near `point` within `reach_m` (measured to surface), nearest first.
func around(_site: String, point: Vector2, reach_m: float) -> Array:
	var out: Array = all_objects.filter(func(o): return _surface_distance(o, point) <= reach_m)
	out.sort_custom(func(a, b): return _surface_distance(a, point) < _surface_distance(b, point))
	return out


func enemy_direction(side: String, from: Vector2) -> Vector2:
	return ((homes["VDV" if side == "US" else "US"] as Vector2) - from).normalized()


## Strictly inside a building's footprint (cursor on/inside building = garrison; outside wall = cover behind building).
func point_inside_building(point: Vector2) -> Dictionary:
	for object: Dictionary in all_objects:
		if object.get("kind", "") == "building" and _surface_distance(object, point) <= 0.05:
			return object
	return {}


func building_at(point: Vector2) -> Dictionary:
	return point_inside_building(point)


func nearest(_site: String, point: Vector2, reach_m := 22.0) -> Dictionary:
	var best := {}
	var best_d := reach_m
	for object: Dictionary in all_objects:
		var d := _surface_distance(object, point)
		if d < best_d:
			best_d = d
			best = object
	return best


## The best free cover object at a site for a side: physical before partial, then nearest the site.
func best_free(site: String, taken: Array) -> Dictionary:
	var best := {}
	var best_score := INF
	for object: Dictionary in by_site.get(site, []):
		if taken.has(object):
			continue
		var score := (object.point as Vector2).distance_to(sites[site]) + (0.0 if object.class == "physical" else 30.0)
		if score < best_score:
			best_score = score
			best = object
	return best
