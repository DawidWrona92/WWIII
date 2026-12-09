extends RefCounted
## Positions behind cover around the simulation's sites (stages I3 and I5).
## The baked map knows every cover object and its class (world.tactical.coverClasses: physical or partial);
## a position is the side of the object away from the enemy. MatchEngine still settles cover per site (its measured
## `cover` value): a chosen position only decides where the squad stands in the picture, never the hit chance.

const SITE_RADIUS_M := 70.0
const STANDOFF_M := 1.4
const SPACING_M := 1.7
const BUILDING_KITS := "building"

var by_site: Dictionary   # site id -> Array of {"point": Vector2, "class": String, "kind": String}
var homes: Dictionary     # side -> Vector2
var sites: Dictionary     # id -> Vector2
var terrain: RefCounted


func _init(manifest: Dictionary, land: RefCounted) -> void:
	terrain = land
	var classes: Dictionary = manifest.get("tactical", {}).get("coverClasses", {})
	for site: Dictionary in manifest.map.sites:
		sites[site.id] = Vector2(site.x, site.y)
		by_site[site.id] = []
	homes = {"US": sites.get("US:HOME", Vector2.ZERO), "VDV": sites.get("VDV:HOME", Vector2.ZERO)}
	var objects: Array = []
	for row: Array in manifest.props:
		var key: String = row[0]
		var cover_class: String = classes.get(key, "physical" if key == "outcrop" else "")
		if not cover_class.is_empty():
			objects.append({"point": Vector2(row[1], row[3]), "class": cover_class, "kind": key})
	for building: Dictionary in manifest.buildings:
		var centre := Vector2.ZERO
		for corner: Array in building.footprint:
			centre += Vector2(corner[0], corner[1])
		centre /= building.footprint.size()
		objects.append({"point": centre, "class": classes.get(BUILDING_KITS, "physical"), "kind": "building",
			"radius": Vector2(building.footprint[0][0], building.footprint[0][1]).distance_to(centre)})
	for object: Dictionary in objects:
		for id: String in sites:
			if (object.point as Vector2).distance_to(sites[id]) <= SITE_RADIUS_M:
				by_site[id].append(object)


## Where a squad of `members` from `side` stands behind `object`: a line across the direction of the enemy.
## `facing` (optional, the player's drag) replaces the default direction towards the enemy home.
func formation(object: Dictionary, side: String, members: int, facing := Vector2.ZERO) -> Dictionary:
	var enemy: Vector2 = homes["VDV" if side == "US" else "US"]
	var toward := facing.normalized() if facing.length() > 0.01 else (enemy - (object.point as Vector2)).normalized()
	var across := Vector2(-toward.y, toward.x)
	var standoff: float = object.get("radius", 0.0) + STANDOFF_M
	var centre: Vector2 = object.point - toward * standoff
	var points: Array = []
	for i in members:
		var offset := (float(i) - (members - 1) * 0.5) * SPACING_M
		var p := centre + across * offset - toward * (0.4 if i % 2 else 0.0)
		points.append(Vector3(p.x, terrain.height_at(p.x, p.y), p.y))
	return {"points": points, "facing": Vector3(toward.x, 0.0, toward.y), "class": object.class, "kind": object.kind,
		"centre": Vector3(centre.x, terrain.height_at(centre.x, centre.y), centre.y)}


## The cover object nearest to `point` (within `reach_m`) among those around `site`; {} if none.
## Cover objects around `site` within `reach_m` of `point`, nearest first.
func around(site: String, point: Vector2, reach_m: float) -> Array:
	var out: Array = by_site.get(site, []).filter(func(o): return (o.point as Vector2).distance_to(point) <= reach_m)
	out.sort_custom(func(a, b): return (a.point as Vector2).distance_to(point) < (b.point as Vector2).distance_to(point))
	return out


func enemy_direction(side: String, from: Vector2) -> Vector2:
	return ((homes["VDV" if side == "US" else "US"] as Vector2) - from).normalized()


func nearest(site: String, point: Vector2, reach_m := 22.0) -> Dictionary:
	var best := {}
	var best_d := reach_m
	for object: Dictionary in by_site.get(site, []):
		var d := (object.point as Vector2).distance_to(point)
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
