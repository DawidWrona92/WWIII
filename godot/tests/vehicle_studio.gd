extends SceneTree
## Shared lighting, floor and fixed orthographic camera for vehicle comparisons.
var scene := Node3D.new()
var cam := Camera3D.new()


func setup_studio() -> void:
	root.add_child(scene)
	root.msaa_3d = Viewport.MSAA_4X
	scene.add_child(cam)
	cam.current = true
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	var env = Environment.new()
	cam.environment = env
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("abb7bd")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("e1ecff")
	env.ambient_light_energy = 0.53
	var floor_node = MeshInstance3D.new()
	floor_node.mesh = PlaneMesh.new()
	floor_node.mesh.size = Vector2(300, 300)
	var mat = StandardMaterial3D.new()
	mat.albedo_color = Color("454b50")
	floor_node.material_override = mat
	scene.add_child(floor_node)
	for i in 2:
		var light = DirectionalLight3D.new()
		scene.add_child(light)
		light.rotation_degrees = Vector3(-52, -42, 0) if not i else Vector3(-23, 136, 0)
		light.light_energy = 1.22 if not i else 0.50
		light.light_color = Color("ffefd6") if not i else Color("daebff")
		light.shadow_enabled = i == 0
		light.directional_shadow_max_distance = 80
		light.shadow_blur = 1.8
