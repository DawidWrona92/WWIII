extends RefCounted
## Physical centerlines are derived from the canonical routes. The simulation owns
## traversal permissions and cost in meters; no free-space shortcut changes them.

var sites: Dictionary = {}
var edges: Dictionary = {}

func _init(world: Dictionary) -> void:
	for site: Dictionary in world.map.sites:
		sites[site.id] = site
		edges[site.id] = []
	for route: Dictionary in world.routes:
		edges[route.from].append({"to": route.to, "forward": true, "route": route})
		edges[route.to].append({"to": route.from, "forward": false, "route": route})


func path(from: String, to: String, vehicle: bool) -> Dictionary:
	if not sites.has(from) or not sites.has(to):
		return {}
	if vehicle and (not sites[from].vehiclePassable or not sites[to].vehiclePassable):
		return {}
	var cost := {from: 0}
	var frontier: Array[String] = [from]
	var previous := {}
	while not frontier.is_empty():
		frontier.sort_custom(func(a, b): return cost[a] < cost[b])
		var id: String = frontier.pop_front()
		if id == to:
			var segments: Array = []
			while id != from:
				var entry: Dictionary = previous[id]
				var points: Array = entry.route.points.duplicate()
				if not entry.forward:
					points.reverse()
				segments.push_front(points)
				id = entry.parent
			return {"distanceM": cost[to], "centerlines": segments}
		for entry: Dictionary in edges[id]:
			var next: String = entry.to
			var route: Dictionary = entry.route
			if vehicle and (not route.vehiclePassable or not sites[next].vehiclePassable):
				continue
			if not vehicle and not route.infantryPassable:
				continue
			var candidate: int = cost[id] + int(route.distanceM)
			if not cost.has(next) or candidate < cost[next]:
				cost[next] = candidate
				previous[next] = {"parent": id, "route": route, "forward": entry.forward}
				if not frontier.has(next):
					frontier.append(next)
	return {}
