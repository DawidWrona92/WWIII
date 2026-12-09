extends RefCounted
## Physical rays and route reachability against the native Godot scene.

static func run(scene: Node3D, report_path: String) -> void:
	await scene.get_tree().physics_frame
	await scene.get_tree().physics_frame
	var space := scene.get_world_3d().direct_space_state
	var checks := {"errors": [], "sites": 0, "routeProbes": 0, "buildings": 0, "connections": 0,
		"vehicleWidthProbes": 0, "approaches": 0, "approachProbes": 0, "maxElevationErrorM": 0.0, "maxRouteGrade": {"road": 0.0, "dirt": 0.0, "mountain_trail": 0.0, "offroad": 0.0}}
	var contract: Dictionary = scene.manifest.map
	for site: Dictionary in contract.sites:
		var point := Vector3(site.x, site.elevationM, site.y)
		var ray := _vertical_ray(space, point, 1)
		var error_m := absf(ray.position.y - point.y) if ray.has("position") else 999.0
		checks.maxElevationErrorM = maxf(checks.maxElevationErrorM, error_m)
		checks.sites += 1
		if error_m > 0.025:
			checks.errors.append("Height mismatch at " + site.id)
		if site.landingEligible:
			for dx in [-18.0, 0.0, 18.0]:
				for dz in [-18.0, 0.0, 18.0]:
					var offset := point + Vector3(dx, 0, dz)
					var hit := _vertical_ray(space, offset, 1)
					if hit.is_empty() or absf(hit.position.y - point.y) > 2.2:
						checks.errors.append("Poor landing grade at " + site.id)
					if not _vertical_ray(space, offset, 2).is_empty():
						checks.errors.append("Landing zone obstructed at " + site.id)
		for spawn in contract.spawns.values():
			if site.has("sector"):
				checks.connections += 1
				if scene.route_network.path(spawn.homeSite, site.id, false).is_empty():
					checks.errors.append("Unreachable Conquer sector " + site.id)
			if site.has("extractionObjectiveId"):
				checks.connections += 1
				if scene.route_network.path(spawn.homeSite, site.id, true).is_empty():
					checks.errors.append("Unreachable Extraction objective " + site.id)
	if not scene.route_network.path(contract.spawns.US.homeSite, "wp-north-ridge", true).is_empty():
		checks.errors.append("Vehicle reached infantry-only ridge")
	for route: Dictionary in scene.manifest.routes:
		var last_height := NAN
		for i in route.points.size():
			var p: Array = route.points[i]
			var point := Vector3(p[0], p[1], p[2])
			var ray := _vertical_ray(space, point, 1)
			checks.routeProbes += 1
			if ray.is_empty():
				checks.errors.append("Missing terrain on " + route.from + " to " + route.to)
				continue
			if not _vertical_ray(space, point, 2).is_empty():
				checks.errors.append("Occluded centerline on " + route.from + " to " + route.to)
			if route.vehiclePassable and i > 0 and i < route.points.size() - 1:
				var previous: Array = route.points[i - 1]
				var next: Array = route.points[i + 1]
				var tangent := Vector3(next[0] - previous[0], 0, next[2] - previous[2]).normalized()
				for side in [-1, 1]:
					var edge: Vector3 = point + tangent.cross(Vector3.UP) * route.widthM * 0.42 * side
					checks.vehicleWidthProbes += 1
					if _vertical_ray(space, edge, 1).is_empty() or not _vertical_ray(space, edge, 2).is_empty():
						checks.errors.append("Vehicle corridor edge obstructed on " + route.from + " to " + route.to)
			if not is_nan(last_height):
				var last: Array = route.points[i - 1]
				var horizontal := Vector2(p[0] - last[0], p[2] - last[2]).length()
				var grade := absf(ray.position.y - last_height) / horizontal
				checks.maxRouteGrade[route.surface] = maxf(grade, checks.maxRouteGrade[route.surface])
			last_height = ray.position.y
	for building: Dictionary in scene.manifest.buildings:
		checks.buildings += 1
		var point := Vector3(building.at[0], building.at[1], building.at[2])
		var hit := _vertical_ray(space, point, 2)
		if hit.is_empty():
			checks.errors.append("Missing collision at " + building.name)
		if absf(scene.terrain.height_at(point.x, point.z) - point.y) > 0.75:
			checks.errors.append("Foundation offset at " + building.name)
		if building.has("access"):
			checks.approaches += 1
			for position: Array in building.access.points:
				var access_point := Vector3(position[0], position[1], position[2])
				checks.approachProbes += 1
				var contact := _vertical_ray(space, access_point, 1)
				if contact.is_empty() or absf(contact.position.y - access_point.y) > 0.10:
					checks.errors.append("Approach grade differs at " + building.name)
				if not _vertical_ray(space, access_point, 2).is_empty():
					checks.errors.append("Approach blocked at " + building.name)

	var area := Vector3(1016, scene.terrain.height_at(1016, 622) + 2.0, 620)
	var obstacle_ray := space.intersect_ray(PhysicsRayQueryParameters3D.create(
		area + Vector3(-23, 0, 0), area + Vector3(24, 0, 0), 2))
	checks["villageBuildingBlocksRay"] = not obstacle_ray.is_empty()
	if not checks.villageBuildingBlocksRay:
		checks.errors.append("Expected village obstruction missing from physical LOS")
	for surface in checks.maxRouteGrade:
		var limit := 0.65 if surface in ["mountain_trail", "offroad"] else 0.26
		if checks.maxRouteGrade[surface] > limit:
			checks.errors.append("Grade limit exceeded on " + surface)
	if not scene.manifest.get("surfaceCatalog", []).is_empty():
		var land: RefCounted = scene.environment_query
		var road: Dictionary = contract.routes[0]
		var mesh_route: Dictionary = scene.manifest.routes[0]
		var mid: Array = mesh_route.points[mesh_route.points.size() / 2]
		var road_sample: Dictionary = land.ground_at(mid[0], mid[2])
		var pond: Dictionary = land.ground_at(840.0, 1200.0)
		var physical: Dictionary = land.obstruction(space, area + Vector3(-23, 0, 0), area + Vector3(24, 0, 0))
		var soft := false
		for row: Array in scene.manifest.props:
			if row[0] != "tuft":
				continue
			var foliage := Vector3(row[1], row[2] + 0.1, row[3])
			if not land.vegetation_at(foliage).is_empty() and _vertical_ray(space, foliage, 2).is_empty():
				soft = true
				break
		checks["environment"] = {"road": road_sample, "pond": pond,
			"buildingRay": physical.get("class", ""), "softCoverWithoutCollider": soft}
		if road.surface == "road" and road_sample.get("surface") != "asphalt":
			checks.errors.append("Surface map did not classify the reference asphalt")
		if pond.get("surface") not in ["shallow_water", "deeper_water"] or pond.get("waterDepthSampleM", 0) <= 0.1:
			checks.errors.append("Surface map did not classify the reference pool")
		if physical.get("class") != "building" or not soft:
			checks.errors.append("Environmental query conflated visible concealment with physical geometry")

	# Exercise the same capsule used by the human-height inspection.
	var church: Dictionary = scene.manifest.buildings[1]
	var outside: Array = church.access.points[0]
	var observer := Vector3(outside[0], float(church.at[1]) + 1.52, outside[2])
	var inside := Vector3(church.at[0], observer.y, church.at[2])
	var blocked := KinematicCollision3D.new()
	var supported := KinematicCollision3D.new()
	var capsule: CharacterBody3D = scene.inspector
	var basis := Transform3D(Basis.IDENTITY, observer)
	var has_support := capsule.test_move(basis, Vector3.DOWN * 3.0, supported)
	var hit_wall := capsule.test_move(basis, inside - observer, blocked)
	var collider: Object = blocked.get_collider() if hit_wall else null
	var wall_blocks: bool = collider is StaticBody3D and collider.collision_layer == 2
	checks["inspectionCapsule"] = {"supportedByGround": has_support, "blockedByWall": wall_blocks}
	if not has_support or not wall_blocks:
		checks.errors.append("Inspection capsule did not make expected contacts")

	# Local lanes are scenery connectors, separate from the AW-17 graph.
	var lane_grades := {}
	for lane: Dictionary in scene.manifest.get("propertyLanes", []):
		var maximum := 0.0
		for i in range(1, lane.points.size()):
			var from := Vector2(lane.points[i - 1][0], lane.points[i - 1][1])
			var to := Vector2(lane.points[i][0], lane.points[i][1])
			var distance := from.distance_to(to)
			if distance < 0.01:
				continue
			var grade := absf(scene.terrain.height_at(to.x, to.y) - scene.terrain.height_at(from.x, from.y)) / distance
			maximum = maxf(maximum, grade)
		lane_grades[lane.name] = maximum
	checks["localLaneMaxChordGrades"] = lane_grades

	# Check the actual deck collision and the intended outlook from eye level.
	var lookouts := {}
	for eye: Marker3D in scene.observation.points:
		var point := eye.global_position
		var tower := eye.get_parent()
		var deck := space.intersect_ray(PhysicsRayQueryParameters3D.create(point, point + Vector3.DOWN * 2.2, 2))
		var target: Vector2 = eye.get_meta("target")
		var forward := Vector3(target.x - point.x, 0, target.y - point.z).normalized()
		var clear_views := 0
		for angle in [-0.38, 0.0, 0.38]:
			var end := point + forward.rotated(Vector3.UP, angle) * 55.0
			if space.intersect_ray(PhysicsRayQueryParameters3D.create(point, end, 3)).is_empty():
				clear_views += 1
		var deck_support: bool = deck.get("collider") == tower and absf(point.y - deck.position.y - 1.68) < 0.05
		lookouts[tower.name] = {"deckSupport": deck_support, "clearViews": clear_views}
		if not deck_support or clear_views == 0:
			checks.errors.append("Observation platform failed at " + tower.name)
	checks["lookouts"] = lookouts

	var bridge_checks := 0
	for group: Dictionary in scene.dressing_groups:
		for row: Array in group.props:
			if row[0] != "wood_bridge":
				continue
			var deck_pos := Vector3(row[1], row[2], row[3])
			var deck_ray := _vertical_ray(space, deck_pos, 2)
			if deck_ray.is_empty() or absf(deck_ray.position.y - deck_pos.y - 0.305) > 0.025:
				checks.errors.append("Bridge deck lacks physical support")
			bridge_checks += 1
	checks["bridgeDecks"] = bridge_checks

	if is_instance_valid(scene.surroundings):
		var surroundings: Node3D = scene.surroundings
		var exterior_colliders := 0
		var w: float = scene.terrain.width
		var l: float = scene.terrain.length
		for point in [Vector2(-12, l * 0.5), Vector2(w + 12, l * 0.5), Vector2(w * 0.5, -12), Vector2(w * 0.5, l + 12)]:
			var hit := _vertical_ray(space, Vector3(point.x,surroundings.elevation(point),point.y), 3)
			if not hit.is_empty():
				exterior_colliders += 1
		checks["surroundings"] = {
			"seamErrorM": surroundings.maximum_seam_error,
			"visualReachM": surroundings.reach_m, "visualTiles": surroundings.render_tiles,
			"visualVertices": surroundings.vertex_count, "outsideCollisionHits": exterior_colliders
		}
		if surroundings.maximum_seam_error > 0.007 or exterior_colliders > 0 or surroundings.render_tiles == 0:
			checks.errors.append("Exterior mesh broke the visual seam or added collision outside the play area")

	if scene.manifest.has("tactical") and not OS.get_cmdline_user_args().has("--no-tactical"):
		checks["tacticalEnvironment"] = _check_tactical(scene, space, checks.errors)

	var uncolored_materials := 0
	for key: String in scene.assets:
		for lod_kind in ["near", "lod"]:
			for part: Dictionary in scene.assets[key][lod_kind]:
				if part.has("material"):
					continue
				var m: Mesh = part.mesh
				for s in m.get_surface_count():
					var arr := m.surface_get_arrays(s)
					var mat := m.surface_get_material(s)
					if arr.size() > Mesh.ARRAY_COLOR and arr[Mesh.ARRAY_COLOR] != null and mat is BaseMaterial3D and mat.albedo_texture == null and not mat.vertex_color_use_as_albedo:
						uncolored_materials += 1
	checks["uncoloredVertexColorMaterials"] = uncolored_materials
	if uncolored_materials > 0:
		checks.errors.append("Vertex-color GLTF materials missing vertex_color_use_as_albedo: %d" % uncolored_materials)
	if scene.counters.multiMeshes > 800:
		checks.errors.append("MultiMesh fragmentation exceeded budget: %d > 800" % scene.counters.multiMeshes)

	checks["world"] = scene.counters
	checks["passed"] = checks.errors.is_empty()
	var report := JSON.stringify(checks, "\t")
	print(report)
	if not report_path.is_empty():
		var file := FileAccess.open(report_path, FileAccess.WRITE)
		if file == null:
			push_error("Cannot write scene audit to " + report_path)
			scene.get_tree().quit(2)
			return
		file.store_string(report + "\n")
	scene.get_tree().quit(0 if checks.passed else 1)


static func _vertical_ray(space: PhysicsDirectSpaceState3D, point: Vector3, mask: int) -> Dictionary:
	return space.intersect_ray(PhysicsRayQueryParameters3D.create(
		point + Vector3.UP * 120, point - Vector3.UP * 120, mask))


static func _check_tactical(scene: Node3D, space: PhysicsDirectSpaceState3D, errors: Array) -> Dictionary:
	var concealment_clear := 0
	var cover_found := {}
	for row: Array in scene.manifest.tactical.props:
		var key: String = row[0]
		var point := Vector3(row[1], row[2] + 0.9, row[3])
		if key in ["reed_tall", "bramble", "sapling"] and concealment_clear < 20:
			if not scene.environment_query.vegetation_at(point).is_empty() and _vertical_ray(space,point,2).is_empty():
				concealment_clear += 1
		if key in ["concrete_kerb", "fallenwood"] and not cover_found.has(key):
			var probe: Dictionary = scene.environment_query.obstruction(space, point + Vector3.UP * 1.7, point - Vector3.UP * 1.4)
			var expected := "physical" if key == "concrete_kerb" else "partial"
			if probe.get("class", "") == key and probe.get("cover", "") == expected:
				cover_found[key] = expected
	if concealment_clear < 20 or cover_found.size() != 2:
		errors.append("Tactical foliage, solid cover or partial cover did not match scene affordances")
	# Seating: every slope-following prop (vehicles, trailers, walls, logs) must touch the ground
	# at all four footprint corners; a corner more than 12 cm above terrain is a floating wheel.
	var seated := 0
	var worst_seat := 0.0
	var worst_key := ""
	for row: Array in scene.manifest.props:
		if not scene._follows_slope(row[0]):
			continue
		var gap: float = scene.seat_clearance(row[0], Vector3(row[1], row[2], row[3]), row[4])
		seated += 1
		if gap > worst_seat:
			worst_seat = gap
			worst_key = "%s at %.0f, %.0f" % [row[0], row[1], row[3]]
	if worst_seat > 0.12:
		errors.append("Floating prop corner %.2f m: %s" % [worst_seat, worst_key])
	var junction_angles := {}
	for home in ["US:HOME", "VDV:HOME"]:
		var tangents: Array[Vector2] = []
		var through := Vector2.ZERO
		for route: Dictionary in scene.manifest.routes:
			if route.has("via") or home not in [route.from,route.to]:
				continue
			var start: Array = route.points[0 if route.from == home else -1]
			var next: Array = route.points[1 if route.from == home else -2]
			var bearing := Vector2(next[0]-start[0],next[2]-start[2]).normalized()
			if "wp-pass-village" in [route.from,route.to]:
				through = bearing
			else:
				tangents.append(bearing)
		var angles := []
		for bearing in tangents:
			angles.append(rad_to_deg(acos(clampf(absf(through.dot(bearing)),0.0,1.0))))
		junction_angles[home] = angles
		if angles.size() != 2 or angles.any(func(angle): return angle < 75.0):
			errors.append("Expected transverse branches at " + home)
	return {"walkableConcealmentSamples":concealment_clear, "cover":cover_found, "junctionAnglesDeg":junction_angles,
		"seatedProps": seated, "maxSeatGapM": snappedf(worst_seat, 0.001), "worstSeat": worst_key}
