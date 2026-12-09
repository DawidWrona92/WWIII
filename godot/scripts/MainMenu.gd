extends Control
## Main menu: game modes and the test grounds used for manual checks on the real models.
## F10 returns here from every scene (GameShell).

const SCENES := {
	"poligon": "res://godot/scenes/Poligon.tscn",
	"waldpass": "res://godot/waldpass/waldpass.tscn",
	"armory": "res://godot/scenes/SquadArmoryViewer.tscn",
}
const MATCH_SCENE := "res://godot/scenes/Match.tscn"
## Game modes run MatchEngine through the Node 22 bridge (stage I2).
const BRIDGE_READY := true

var side_choice: OptionButton
var single_mode: OptionButton
var single_seed: SpinBox
var ai_mode: OptionButton
var ai_seed: SpinBox


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var backdrop := ColorRect.new()
	backdrop.color = Color("#1d2420")
	backdrop.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(backdrop)
	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(center)
	var column := VBoxContainer.new()
	column.custom_minimum_size = Vector2(620, 0)
	column.add_theme_constant_override("separation", 14)
	center.add_child(column)

	column.add_child(_label("ALPENFRONT: 1985", 38, Color("#f1e6c8")))
	column.add_child(_label("Waldpass · koniec września 1985", 17, Color("#a9b3a3")))
	column.add_child(HSeparator.new())

	var single := _section(column, "Gra pojedyncza")
	side_choice = _options(single, "Strona", ["US (101. Dywizja Powietrznodesantowa)", "VDV (Wojska Powietrznodesantowe ZSRR)"])
	single_mode = _options(single, "Tryb", ["Conquer", "Extraction"])
	single_seed = _seed(single)
	_start_button(single, "Rozpocznij", _start_single)

	var watch := _section(column, "AI kontra AI")
	ai_mode = _options(watch, "Tryb", ["Conquer", "Extraction"])
	ai_seed = _seed(watch)
	_start_button(watch, "Obserwuj mecz", _start_ai)

	column.add_child(_label("Mecze rozgrywa symulacja w Node 22 (node w PATH albo zmienna ALPENFRONT_NODE).", 14, Color("#a9b3a3")))

	var tools := _section(column, "Poligon i podglądy")
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 10)
	tools.add_child(row)
	for entry: Array in [["Poligon: wszystkie jednostki", "poligon"], ["Mapa Waldpass", "waldpass"], ["Zbrojownia drużyn", "armory"]]:
		var button := Button.new()
		button.text = entry[0]
		button.name = "Open_" + entry[1]
		button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		button.pressed.connect(_open.bind(entry[1]))
		row.add_child(button)
	column.add_child(_label("F10 w każdej scenie wraca do menu.", 13, Color("#8c958a")))


func _label(text: String, size: int, color: Color) -> Label:
	var label := Label.new()
	label.text = text
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", color)
	return label


func _section(parent: Control, title: String) -> VBoxContainer:
	var panel := PanelContainer.new()
	parent.add_child(panel)
	var margin := MarginContainer.new()
	for side in ["left", "right", "top", "bottom"]:
		margin.add_theme_constant_override("margin_" + side, 12)
	panel.add_child(margin)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 8)
	margin.add_child(box)
	box.add_child(_label(title, 20, Color("#f1e6c8")))
	return box


func _row(parent: Control, caption: String) -> HBoxContainer:
	var row := HBoxContainer.new()
	parent.add_child(row)
	var label := _label(caption, 15, Color("#c9d0c2"))
	label.custom_minimum_size = Vector2(90, 0)
	row.add_child(label)
	return row


func _options(parent: Control, caption: String, items: Array) -> OptionButton:
	var options := OptionButton.new()
	options.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for item: String in items:
		options.add_item(item)
	_row(parent, caption).add_child(options)
	return options


func _seed(parent: Control) -> SpinBox:
	var spin := SpinBox.new()
	spin.min_value = 1
	spin.max_value = 999999
	spin.value = 1985
	_row(parent, "Ziarno").add_child(spin)
	return spin


func _start_button(parent: Control, text: String, action: Callable) -> void:
	var button := Button.new()
	button.text = text
	button.disabled = not BRIDGE_READY
	button.pressed.connect(action)
	parent.add_child(button)


func _start_single() -> void:
	GameShell.start_session("single", GameShell.SIDES[side_choice.selected],
		GameShell.MAP_MODES[single_mode.selected], int(single_seed.value))
	get_tree().change_scene_to_file(MATCH_SCENE)


func _start_ai() -> void:
	GameShell.start_session("ai_vs_ai", "", GameShell.MAP_MODES[ai_mode.selected], int(ai_seed.value))
	get_tree().change_scene_to_file(MATCH_SCENE)


func _open(key: String) -> void:
	get_tree().change_scene_to_file(SCENES[key])
