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

var by_site: Dictionary   # site id -> Array of cover dicts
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
	var boxes: Dictionary = manifest.get("dressingBoxes", {}).duplicate()
	boxes.merge(manifest.get("tactical", {}).get("collisionBoxes", {}))
	for site: Dictionary in manifest.map.sites:
		sites[site.id] = Vector2(site.x, site.y)
		site_radii[site.id] = maxf(SITE_RADIUS_M, float(site.get("radiusM", SITE_RADIUS_M)))
		by_site[site.id] = []
	homes = {"US": sites.get("US:HOME", Vector2.ZERO), "VDV": sites.get("VDV:HOME", Vector2.ZERO)}
	var objects: Array = []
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
			objects.append(obj)
	for building: Dictionary in manifest.buildings:
		var centre := Vector2.ZERO
		for corner: Array in building.footprint:
			centre += Vector2(corner[0], corner[1])
		centre /= building.footprint.size()
		objects.append({"point": centre, "class": classes.get(BUILDING_KITS, "physical"), "kind": "building",
			"radius": Vector2(building.footprint[0][0], building.footprint[0][1]).distance_to(centre)})
	for object: Dictionary in objects:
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
	var across := Vector2(-toward.y, toward.x)
	var standoff := 0.0
	if object.get("kind", "") != "open":
		if object.has("half_extents"):
			var he: Vector2 = object.half_extents
			var yaw: float = float(object.get("yaw", 0.0))
			var ax := Vector2(cos(yaw), -sin(yaw))
			var az := Vector2(sin(yaw), cos(yaw))
			var depth := absf(toward.dot(ax)) * he.x + absf(toward.dot(az)) * he.y
			standoff = depth + BOX_STANDOFF_M
		else:
			standoff = float(object.get("radius", 0.0)) + STANDOFF_M
	var centre: Vector2 = object.point - toward * standoff
	var points: Array = []
	for i in members:
		var offset := (float(i) - (members - 1) * 0.5) * SPACING_M
		var p := centre + across * offset - toward * (0.4 if i % 2 else 0.0)
		points.append(Vector3(p.x, terrain.height_at(p.x, p.y), p.y))
	return {"points": points, "facing": Vector3(toward.x, 0.0, toward.y), "class": object.class, "kind": object.kind,
		"centre": Vector3(centre.x, terrain.height_at(centre.x, centre.y), centre.y)}


## Cover objects around `site` within `reach_m` of `point` (measured to surface), nearest first.
func around(site: String, point: Vector2, reach_m: float) -> Array:
	var out: Array = by_site.get(site, []).filter(func(o): return _surface_distance(o, point) <= reach_m)
	out.sort_custom(func(a, b): return _surface_distance(a, point) < _surface_distance(b, point))
	return out


func enemy_direction(side: String, from: Vector2) -> Vector2:
	return ((homes["VDV" if side == "US" else "US"] as Vector2) - from).normalized()


func nearest(site: String, point: Vector2, reach_m := 22.0) -> Dictionary:
	var best := {}
	var best_d := reach_m
	for object: Dictionary in by_site.get(site, []):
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
