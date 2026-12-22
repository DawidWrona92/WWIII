extends Node
## Graphics settings (menu "Grafika"): presets and the knobs behind them, saved in user://graphics.cfg and applied to
## every scene as it loads. Scenes set their own quality-bearing properties (sun shadows, LOD ranges); this node scales
## them afterwards, remembering the scene's own values so presets can be switched without reloading.
## F9 shows the performance readout (FPS, frame time, draw calls) for testing.
## `-- --graphics PRESET` (niskie|srednie|wysokie|ultra) overrides the saved choice for one run.

const PATH := "user://graphics.cfg"
const PRESET_NAMES := ["Niskie", "Średnie", "Wysokie", "Ultra"]
const PRESET_KEYS := ["niskie", "srednie", "wysokie", "ultra"]
const PRESETS := [
	{"render_scale": 0.67, "msaa": 0, "shadows": 0, "view_distance": 0.5},
	{"render_scale": 0.85, "msaa": 0, "shadows": 1, "view_distance": 0.75},
	{"render_scale": 1.0, "msaa": 1, "shadows": 2, "view_distance": 1.0},
	{"render_scale": 1.0, "msaa": 2, "shadows": 3, "view_distance": 1.4},
]
## Shadow levels: off, low, medium, high (atlas size, reach in metres, cascades).
const SHADOW_LEVELS := [
	{"enabled": false, "size": 512, "distance": 1.0, "splits": DirectionalLight3D.SHADOW_ORTHOGONAL, "ssao": false, "ssr": false},
	{"enabled": true, "size": 2048, "distance": 220.0, "splits": DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS, "ssao": true, "ssr": false},
	{"enabled": true, "size": 4096, "distance": 320.0, "splits": DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS, "ssao": true, "ssr": true},
	{"enabled": true, "size": 4096, "distance": 460.0, "splits": DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS, "ssao": true, "ssr": true},
]
const SHADOW_NAMES := ["Wyłączone", "Średnie", "Wysokie", "Ultra"]
const MSAA_NAMES := ["Wyłączone", "2×", "4×"]
const MSAA_VALUES := [Viewport.MSAA_DISABLED, Viewport.MSAA_2X, Viewport.MSAA_4X]

signal changed

var preset := 2                 # index into PRESETS, -1 = custom
var values: Dictionary = PRESETS[2].duplicate()
var vsync := true
var fps_limit := 0              # 0 = no limit
var show_stats := false

var stats_layer: CanvasLayer
var stats_label: Label
var frame_times: PackedFloat32Array = []


func _ready() -> void:
	_load()
	var args := OS.get_cmdline_user_args()
	var at := args.find("--graphics")
	if at >= 0 and at + 1 < args.size() and PRESET_KEYS.has(args[at + 1]):
		set_preset(PRESET_KEYS.find(args[at + 1]), false)
	if args.has("--stats"):
		show_stats = true
	get_tree().node_added.connect(_on_node_added)
	_build_stats()
	apply()


func set_preset(index: int, save := true) -> void:
	preset = index
	values = PRESETS[index].duplicate()
	apply()
	if save:
		_save()


func set_value(key: String, value: Variant) -> void:
	values[key] = value
	preset = PRESETS.find(values)
	apply()
	_save()


func set_option(key: String, value: Variant) -> void:
	set(key, value)
	apply()
	_save()


## Viewport and engine settings now; lights and LOD ranges of the current scene too.
func apply() -> void:
	var viewport := get_tree().root
	viewport.scaling_3d_scale = values.render_scale
	viewport.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR2 if values.render_scale < 0.99 else Viewport.SCALING_3D_MODE_BILINEAR
	viewport.msaa_3d = MSAA_VALUES[values.msaa]
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED if vsync else DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = fps_limit
	var level: Dictionary = SHADOW_LEVELS[values.shadows]
	RenderingServer.directional_shadow_atlas_set_size(level.size, true)
	if stats_layer != null:
		stats_layer.visible = show_stats
	_walk(get_tree().root)
	changed.emit()


func _on_node_added(node: Node) -> void:
	if node is DirectionalLight3D or node is GeometryInstance3D or node is WorldEnvironment:
		_tune.call_deferred(node)


func _walk(node: Node) -> void:
	_tune(node)
	for child in node.get_children():
		_walk(child)


func _tune(node: Node) -> void:
	if not is_instance_valid(node):
		return
	if node is DirectionalLight3D:
		var light := node as DirectionalLight3D
		if not light.has_meta("gfx_base"):
			light.set_meta("gfx_base", [light.shadow_enabled, light.directional_shadow_max_distance])
		var base: Array = light.get_meta("gfx_base")
		var level: Dictionary = SHADOW_LEVELS[values.shadows]
		light.shadow_enabled = base[0] and level.enabled
		light.directional_shadow_max_distance = minf(base[1], level.distance) if base[1] > 0.0 else level.distance
		light.directional_shadow_mode = level.splits
	elif node is WorldEnvironment:
		var env := (node as WorldEnvironment).environment
		if env != null:
			if not node.has_meta("gfx_ssao"):
				node.set_meta("gfx_ssao", env.ssao_enabled)
				node.set_meta("gfx_ssr", env.ssr_enabled)
			var base_ssao: bool = node.get_meta("gfx_ssao")
			var base_ssr: bool = node.get_meta("gfx_ssr")
			var level: Dictionary = SHADOW_LEVELS[values.shadows]
			env.ssao_enabled = base_ssao and bool(level.ssao)
			env.ssr_enabled = base_ssr and bool(level.ssr)
	elif node.has_method("set_view_distance"):
		node.set_view_distance(values.view_distance)
	elif node is GeometryInstance3D:
		var geometry := node as GeometryInstance3D
		if geometry.visibility_range_end <= 0.0 and not geometry.has_meta("gfx_range"):
			return
		if not geometry.has_meta("gfx_range"):
			geometry.set_meta("gfx_range", [geometry.visibility_range_begin, geometry.visibility_range_end])
		var range: Array = geometry.get_meta("gfx_range")
		var scale: float = values.view_distance
		geometry.visibility_range_begin = range[0] * scale
		geometry.visibility_range_end = range[1] * scale


# --- performance readout -----------------------------------------------------------------------------------------

func _build_stats() -> void:
	stats_layer = CanvasLayer.new()
	stats_layer.layer = 120
	add_child(stats_layer)
	var panel := PanelContainer.new()
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.05, 0.07, 0.06, 0.78)
	style.set_content_margin_all(8)
	panel.add_theme_stylebox_override("panel", style)
	panel.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	panel.position = Vector2(-300, 58)
	panel.custom_minimum_size = Vector2(290, 0)
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	stats_layer.add_child(panel)
	stats_label = Label.new()
	stats_label.add_theme_font_size_override("font_size", 14)
	stats_label.add_theme_color_override("font_color", Color("#e8f0dc"))
	panel.add_child(stats_label)
	stats_layer.visible = show_stats


func _process(delta: float) -> void:
	frame_times.append(delta)
	if frame_times.size() > 300:
		frame_times = frame_times.slice(frame_times.size() - 300)
	if not show_stats or Engine.get_process_frames() % 10 != 0:
		return
	var total := 0.0
	var worst := 0.0
	for t in frame_times:
		total += t
		worst = maxf(worst, t)
	var average := total / maxf(frame_times.size(), 1)
	var sorted := frame_times.duplicate()
	sorted.sort()
	var low: float = sorted[int(sorted.size() * 0.99) - 1] if sorted.size() > 10 else worst
	var info := RenderingServer.get_rendering_info
	stats_label.text = "%s · %d%% · cienie %s\nFPS %d  (śr. %.0f · 1%% low %.0f)\nklatka %.1f ms  (maks. %.1f ms)\nwywołania rysowania %d · trójkąty %.1f mln\npamięć wideo %d MB · F9 ukrywa" % [
		preset_name(), int(values.render_scale * 100.0), SHADOW_NAMES[values.shadows],
		Engine.get_frames_per_second(), 1.0 / maxf(average, 0.0001), 1.0 / maxf(low, 0.0001),
		average * 1000.0, worst * 1000.0,
		info.call(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
		info.call(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1.0e6,
		info.call(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576]


func preset_name() -> String:
	return PRESET_NAMES[preset] if preset >= 0 else "Własne"


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_F9:
		set_option("show_stats", not show_stats)


# --- storage -----------------------------------------------------------------------------------------------------

func _load() -> void:
	var config := ConfigFile.new()
	if config.load(PATH) != OK:
		return
	preset = config.get_value("graphics", "preset", preset)
	for key: String in values:
		values[key] = config.get_value("graphics", key, values[key])
	vsync = config.get_value("graphics", "vsync", vsync)
	fps_limit = config.get_value("graphics", "fps_limit", fps_limit)
	show_stats = config.get_value("graphics", "show_stats", show_stats)


func _save() -> void:
	var config := ConfigFile.new()
	config.set_value("graphics", "preset", preset)
	for key: String in values:
		config.set_value("graphics", key, values[key])
	config.set_value("graphics", "vsync", vsync)
	config.set_value("graphics", "fps_limit", fps_limit)
	config.set_value("graphics", "show_stats", show_stats)
	config.save(PATH)
