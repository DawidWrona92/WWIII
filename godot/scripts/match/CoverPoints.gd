extends RefCounted
## Positions behind cover around the simulation's sites (stages I3 and I5).
## The baked map knows every cover object and its class (world.tactical.coverClasses: physical or partial);
## a position is the side of the object away from the enemy. MatchEngine still settles cover per site (its measured
## `cover` value): a chosen position only decides where the squad stands in the picture, never the hit chance.

const SITE_RADIUS_M := 70.0
const STANDOFF_M := 1.4
const BOX_STANDOFF_M := 1.05
const SPACING_M := 1.7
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
	boxes.merge(manifest.get("dressingBoxes", {}), true)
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


## Where a squad of `members` from `side` stands behind `object`: a line across the direction of the threat.
## `facing` (from the player's cursor side or drag) replaces the default direction towards the enemy home.
func formation(object: Dictionary, side: String, members: int, facing := Vector2.ZERO) -> Dictionary:
	var enemy: Vector2 = homes["VDV" if side == "US" else "US"]
	var toward := facing.normalized() if facing.length() > 0.01 else (enemy - (object.point as Vector2)).normalized()
	var standoff := 0.0
	if object.get("kind", "") != "open":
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
			else:
				toward = az * (1.0 if dz >= 0.0 else -1.0)
				standoff = he.y + BOX_STANDOFF_M
		else:
			standoff = float(object.get("radius", 0.0)) + STANDOFF_M
	var across := Vector2(-toward.y, toward.x)
	var centre: Vector2 = object.point - toward * standoff
	var points: Array = []
	for i in members:
		var offset := (float(i) - (members - 1) * 0.5) * SPACING_M
		var p := centre + across * offset - toward * (0.35 if i % 2 else 0.0)
		points.append(Vector3(p.x, terrain.height_at(p.x, p.y), p.y))
	return {"points": points, "facing": Vector3(toward.x, 0.0, toward.y), "class": object.class, "kind": object.kind,
		"centre": Vector3(centre.x, terrain.height_at(centre.x, centre.y), centre.y)}


## Cover objects near `point` within `reach_m` (measured to surface), nearest first.
func around(_site: String, point: Vector2, reach_m: float) -> Array:
	var out: Array = all_objects.filter(func(o): return _surface_distance(o, point) <= reach_m)
	out.sort_custom(func(a, b): return _surface_distance(a, point) < _surface_distance(b, point))
	return out


func enemy_direction(side: String, from: Vector2) -> Vector2:
	return ((homes["VDV" if side == "US" else "US"] as Vector2) - from).normalized()


func building_at(point: Vector2) -> Dictionary:
	for object: Dictionary in all_objects:
		if object.get("kind", "") == "building" and _surface_distance(object, point) <= 1.2:
			return object
	return {}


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
