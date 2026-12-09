extends RefCounted
## The shape of the simulation's routes on the map (integration stage I3).
## MatchEngine moves a unit along a straight line between two sites (x, y = a lerp of the site positions);
## the bake gives every contract route its 3D axis (world.routes[].points, [x, height, z]). A simulated position is
## read back as (route, fraction travelled) and drawn at the same fraction of the axis: the picture follows the road,
## the rules stay the simulation's. Distances in the contract are measured from these same axes.

var sites: Dictionary          # id -> Vector2 (contract x, y)
var axes: Dictionary           # "from|to" -> {"points": PackedVector3Array, "cumulative": PackedFloat32Array}
var edges: Array               # [from, to] pairs, as in the contract


func _init(manifest: Dictionary) -> void:
	for site: Dictionary in manifest.map.sites:
		sites[site.id] = Vector2(site.x, site.y)
	for route: Dictionary in manifest.routes:
		var points := PackedVector3Array()
		for p: Array in route.points:
			points.append(Vector3(p[0], p[1], p[2]))
		var cumulative := PackedFloat32Array([0.0])
		for i in range(1, points.size()):
			cumulative.append(cumulative[i - 1] + points[i].distance_to(points[i - 1]))
		axes[route.from + "|" + route.to] = {"points": points, "cumulative": cumulative}
		edges.append([route.from, route.to])


func has_edge(from: String, to: String) -> bool:
	return axes.has(from + "|" + to) or axes.has(to + "|" + from)


## Point and travel direction at `fraction` (0 at `from`, 1 at `to`) of the axis between two sites.
func sample(from: String, to: String, fraction: float) -> Dictionary:
	var axis: Dictionary = axes.get(from + "|" + to, {})
	var reverse := false
	if axis.is_empty():
		axis = axes.get(to + "|" + from, {})
		reverse = true
	if axis.is_empty():
		return {}
	var points: PackedVector3Array = axis.points
	var cumulative: PackedFloat32Array = axis.cumulative
	var total: float = cumulative[cumulative.size() - 1]
	var along := clampf(fraction, 0.0, 1.0)
	if reverse:
		along = 1.0 - along
	var at := along * total
	var i := cumulative.bsearch(at)
	i = clampi(i, 1, points.size() - 1)
	var span: float = maxf(cumulative[i] - cumulative[i - 1], 0.001)
	var t := clampf((at - cumulative[i - 1]) / span, 0.0, 1.0)
	var point := points[i - 1].lerp(points[i], t)
	var direction := (points[i] - points[i - 1]).normalized()
	if reverse:
		direction = -direction
	return {"point": point, "direction": direction}


## The route a simulated position lies on: {"from", "to", "fraction"}, or {} at a site or off every route.
## `hint` (from, to) is tried first: the player's own units report their current edge in observe.route.
func locate(x: float, y: float, hint: Array = []) -> Dictionary:
	var p := Vector2(x, y)
	var candidates := edges
	if hint.size() == 2 and has_edge(hint[0], hint[1]):
		candidates = [hint] + edges
	var best := {}
	var best_off := 3.0
	for edge: Array in candidates:
		var a: Vector2 = sites[edge[0]]
		var b: Vector2 = sites[edge[1]]
		var ab := b - a
		var length_sq := ab.length_squared()
		if length_sq < 1.0:
			continue
		var fraction := clampf((p - a).dot(ab) / length_sq, 0.0, 1.0)
		var off := p.distance_to(a + ab * fraction)
		if off < best_off - 0.01:
			best_off = off
			best = {"from": edge[0], "to": edge[1], "fraction": fraction}
			if edge == hint:
				break
	return best


## The axis points of a path of sites (for the dashed route line), from the given fraction of its first edge.
func path_points(path: Array, first_fraction := 0.0) -> PackedVector3Array:
	var out := PackedVector3Array()
	for i in range(path.size() - 1):
		var start := first_fraction if i == 0 else 0.0
		var steps := maxi(8, int(length(path[i], path[i + 1]) / 6.0))
		for s in range(steps + 1):
			var sample_at := sample(path[i], path[i + 1], lerpf(start, 1.0, float(s) / steps))
			if not sample_at.is_empty():
				out.append(sample_at.point)
	return out


func length(from: String, to: String) -> float:
	var axis: Dictionary = axes.get(from + "|" + to, axes.get(to + "|" + from, {}))
	return axis.cumulative[axis.cumulative.size() - 1] if not axis.is_empty() else 0.0
