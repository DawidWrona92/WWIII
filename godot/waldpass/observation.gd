extends Node3D
## Observation structures and eye-height markers for the standalone scene.

var points: Array[Marker3D] = []
var timber: StandardMaterial3D
var planks: StandardMaterial3D
var metal: StandardMaterial3D


func build(terrain: RefCounted, lookouts: Array) -> void:
	timber = _material("#695746", 0.94)
	planks = _material("#8b7760", 0.88)
	metal = _material("#595f57", 0.76)
	for spec: Dictionary in lookouts:
		_build_tower(spec, terrain)


func _material(color: String, roughness: float) -> StandardMaterial3D:
	var finish := StandardMaterial3D.new()
	finish.albedo_color = Color(color)
	finish.roughness = roughness
	return finish


func _build_tower(spec: Dictionary, terrain: RefCounted) -> void:
	var tower := StaticBody3D.new()
	tower.name = spec.id
	tower.collision_layer = 2
	add_child(tower)
	var site := Vector2(spec.site[0], spec.site[1])
	var base: float = terrain.height_at(site.x, site.y)
	tower.position = Vector3(site.x, base, site.y)
	var half := float(spec.width) / 2.0
	var deck := float(spec.height)
	for x in [-half, half]:
		for z in [-half, half]:
			var foot: float = terrain.height_at(site.x + x, site.y + z) - base
			_box(tower, Vector3(x, foot + 0.12, z), Vector3(0.7, 0.56, 0.7), metal, true)
			_beam(tower, Vector3(x, foot - 0.08, z), Vector3(x, deck + 2.35, z), 0.24, timber, true)
	for y in range(1, ceili(deck) - 2, 3):
		var top := minf(y + 2.85, deck - 0.1)
		for edge in [-half, half]:
			_beam(tower, Vector3(-half, y, edge), Vector3(half, top, edge), 0.14, timber)
			_beam(tower, Vector3(-half, top, edge), Vector3(half, y, edge), 0.14, timber)
			_beam(tower, Vector3(edge, y, -half), Vector3(edge, top, half), 0.14, timber)
			_beam(tower, Vector3(edge, top, -half), Vector3(edge, y, half), 0.14, timber)
	_box(tower, Vector3(0, deck - 0.16, 0), Vector3(half * 2 + 0.48, 0.32, half * 2 + 0.48), planks, true)
	for edge in [-half, half]:
		_beam(tower, Vector3(-half, deck + 1.04, edge), Vector3(half, deck + 1.04, edge), 0.14, timber, true)
		_beam(tower, Vector3(edge, deck + 1.04, -half), Vector3(edge, deck + 1.04, half), 0.14, timber, true)
		_box(tower, Vector3(edge, deck + 0.46, 0), Vector3(0.13, 0.92, half * 2), planks, true)
	for side in [-1, 1]:
		var roof := _box(tower, Vector3(side * (half + 0.12) / 2.0, deck + 2.58, 0),
			Vector3(half + 0.68, 0.12, half * 2 + 0.94), metal, true)
		roof.rotation.z = deg_to_rad(-side * 19.0)
		roof.get_meta("collider").rotation = roof.rotation
	var ladder_z := half + 0.35
	var start: float = terrain.height_at(site.x, site.y + ladder_z) - base
	for x in [-0.29, 0.29]:
		_beam(tower, Vector3(x, start, ladder_z), Vector3(x, deck + 0.9, ladder_z), 0.096, metal)
	var rung_y := start + 0.26
	while rung_y < deck:
		_box(tower, Vector3(0, rung_y, ladder_z), Vector3(0.6, 0.046, 0.06), metal, false)
		rung_y += 0.30
	var marker := Marker3D.new()
	marker.name = "ObservationEye"
	var target := Vector2(spec.view[0], spec.view[1])
	var overlook := (target - site).normalized() * (half - 0.62)
	marker.position = Vector3(overlook.x, deck + 1.68, overlook.y)
	marker.set_meta("title", spec.title)
	marker.set_meta("target", target)
	marker.set_meta("access", "ladder")
	tower.add_child(marker)
	points.append(marker)


func _box(body: Node3D, at: Vector3, size: Vector3, material: Material, collision: bool) -> Node3D:
	var part := Node3D.new()
	part.position = at
	body.add_child(part)
	var instance := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = size
	instance.mesh = box
	instance.material_override = material
	part.add_child(instance)
	if collision:
		# CollisionShape3D must be a direct child of the owning body.
		var collider := CollisionShape3D.new()
		var shape := BoxShape3D.new()
		shape.size = size
		collider.shape = shape
		collider.set_meta("environment_class", "observation_structure")
		body.add_child(collider)
		collider.position = at
		part.set_meta("collider", collider)
	return part


func _beam(body: Node3D, a: Vector3, b: Vector3, width: float, material: Material, collision := false) -> void:
	var direction := b - a
	var part := _box(body, (a + b) * 0.5, Vector3(width, width, direction.length()), material, collision)
	var up := Vector3.RIGHT if absf(direction.normalized().dot(Vector3.UP)) > 0.98 else Vector3.UP
	part.basis = Basis.looking_at(direction.normalized(), up)
	if collision:
		part.get_meta("collider").basis = part.basis
