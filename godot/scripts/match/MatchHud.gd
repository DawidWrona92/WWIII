extends CanvasLayer
## Match interface (stage I3): top bar (time, score, RP, speed), bottom bar with the units on the field, the panel of
## the selected units with their actions, and the reinforcements window (B) with costs and unlock times.
## It only shows and asks: every order goes to Match, which sends it to the simulation.

signal unit_pressed(id: String, additive: bool)
signal unit_focus(id: String)
signal reserve_called(id: String)
signal order_requested(order: Dictionary)
signal speed_chosen(index: int)
signal ability_pressed(code: String)
signal map_looked(point: Vector2)
signal map_ordered(point: Vector2, queued: bool)

const ICONS := "res://assets/out/icons/"
const SYMBOL := preload("res://godot/scripts/match/MilSymbol.gd")
const STYLE := preload("res://godot/scripts/match/UiStyle.gd")
const MINIMAP := preload("res://godot/scripts/match/Minimap.gd")
const SIDE_COLOR := {"US": Color("#5b9bff"), "VDV": Color("#ff6a5a")}
const INK := STYLE.INK
const DIM := STYLE.DIM
const ACCENT := STYLE.ACCENT
const TOP_H := 44.0
const MAP_W := 334.0               # the minimap's panel, at the right edge under the top bar
const MESSAGES := 6
const MESSAGE_S := 9.0
const PHASES := {"stationary": "na pozycji", "moving": "w marszu", "flying": "w locie", "aboard": "na pokładzie"}
const TIERS := {"green": "zieloni", "trained": "wyszkoleni", "regular": "regularni", "veteran": "weterani", "elite": "elita"}

var labels: Dictionary
var icons: Dictionary
var session: Dictionary
var speeds: Array

var time_label: Label
var score_label: RichTextLabel
var rp_label: Label
var speed_buttons: Array = []
var reinforce_button: Button
var reserve_open := false
var reserve_tween: Tween
var ability_panel: PanelContainer
var ability_columns: Dictionary = {}
var minimap: Control
var map_panel: PanelContainer
var messages: VBoxContainer
var ability_cache := ""
var shortcuts: Label
var bar: HBoxContainer
var selection_panel: PanelContainer
var selection_box: VBoxContainer
var reserve_window: PanelContainer
var reserve_grid: GridContainer
var reserve_title: Label
var toast: Label
var toast_left := 0.0
var hint: Label
var box_rect: ReferenceRect
var result_panel: PanelContainer
var bar_cache := ""


func setup(catalog_labels: Dictionary, match_session: Dictionary, speed_steps: Array, world: Node3D) -> void:
	labels = catalog_labels
	session = match_session
	speeds = speed_steps
	_top_bar()
	_bottom_bar()
	_selection_panel()
	_reserve_window()
	_map_panel(world)
	_message_list()
	_ability_panel()
	_shortcut_list()
	toast = _label("", 17, Color("#ffe08a"))
	toast.position = Vector2(24, 56)
	add_child(toast)
	hint = _label("", 14, INK)
	hint.add_theme_constant_override("outline_size", 5)
	hint.add_theme_color_override("font_outline_color", Color(0.02, 0.07, 0.09, 0.75))
	hint.position = Vector2(24, 82)
	add_child(hint)
	box_rect = ReferenceRect.new()
	box_rect.border_color = Color("#ffe08a")
	box_rect.border_width = 1.5
	box_rect.editor_only = false
	box_rect.visible = false
	add_child(box_rect)
	result_panel = _panel()
	result_panel.visible = false
	result_panel.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	result_panel.grow_horizontal = Control.GROW_DIRECTION_BOTH
	result_panel.grow_vertical = Control.GROW_DIRECTION_BOTH
	add_child(result_panel)


func icon(type: String) -> Texture2D:
	if icons.has(type):
		return icons[type]
	var texture: Texture2D = null
	var path := ICONS + type + ".png"
	if ResourceLoader.exists(path):
		texture = load(path)
	elif FileAccess.file_exists(path):
		texture = ImageTexture.create_from_image(Image.load_from_file(ProjectSettings.globalize_path(path)))
	icons[type] = texture
	return texture


# --- building ------------------------------------------------------------------------------------------------------

func _label(text: String, size: int, color: Color) -> Label:
	var label := Label.new()
	label.text = text
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", color)
	label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.7))
	label.add_theme_constant_override("shadow_offset_y", 1)
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	return label


func _panel() -> PanelContainer:
	return STYLE.panel()


func _top_bar() -> void:
	var panel := _panel()
	panel.anchor_right = 1.0
	panel.offset_bottom = TOP_H
	panel.add_theme_stylebox_override("panel", STYLE.box(STYLE.PANEL, STYLE.EDGE, 5))
	add_child(panel)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 22)
	panel.add_child(row)
	var mode := "Conquer" if session.mode == "conquer" else "Extraction"
	var who: String = "AI kontra AI" if session.kind == "ai_vs_ai" else "Dowodzisz: " + session.side
	row.add_child(_label("%s · %s" % [mode, who], 17, INK))
	time_label = _label("00:00", 20, INK)
	row.add_child(time_label)
	score_label = RichTextLabel.new()
	score_label.bbcode_enabled = true
	score_label.fit_content = true
	score_label.scroll_active = false
	score_label.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	score_label.custom_minimum_size = Vector2(260, 26)
	score_label.add_theme_font_size_override("normal_font_size", 19)
	row.add_child(score_label)
	rp_label = _label("", 17, ACCENT)
	rp_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(rp_label)
	for i in speeds.size():
		var button := Button.new()
		button.text = "II" if speeds[i] == 0.0 else "%d×" % int(speeds[i])
		button.toggle_mode = true
		button.focus_mode = Control.FOCUS_NONE
		button.custom_minimum_size = Vector2(40, 0)
		button.pressed.connect(func(): speed_chosen.emit(i))
		row.add_child(button)
		speed_buttons.append(button)


func _bottom_bar() -> void:
	var panel := _panel()
	panel.anchor_top = 1.0
	panel.anchor_bottom = 1.0
	panel.anchor_right = 1.0
	panel.offset_top = -96
	add_child(panel)
	var scroll := ScrollContainer.new()
	scroll.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	panel.add_child(scroll)
	bar = HBoxContainer.new()
	bar.add_theme_constant_override("separation", 6)
	scroll.add_child(bar)


func _selection_panel() -> void:
	selection_panel = _panel()
	selection_panel.anchor_top = 1.0
	selection_panel.anchor_bottom = 1.0
	selection_panel.offset_left = 6
	selection_panel.offset_right = 386
	selection_panel.offset_bottom = -104
	selection_panel.grow_vertical = Control.GROW_DIRECTION_BEGIN
	selection_panel.visible = false
	add_child(selection_panel)
	selection_box = VBoxContainer.new()
	selection_box.add_theme_constant_override("separation", 6)
	selection_panel.add_child(selection_box)


## Reinforcements: a tab at the top right; the window slides out from the right edge under it.
func _reserve_window() -> void:
	reserve_window = _panel()
	reserve_window.anchor_left = 1.0
	reserve_window.anchor_right = 1.0
	reserve_window.offset_left = RESERVE_HIDDEN
	reserve_window.offset_right = RESERVE_HIDDEN + RESERVE_W
	reserve_window.offset_top = TOP_H + 6
	reserve_window.visible = false
	add_child(reserve_window)
	var column := VBoxContainer.new()
	reserve_window.add_child(column)
	reserve_title = _label("Posiłki", 19, INK)
	column.add_child(reserve_title)
	column.add_child(_label("Kliknij kartę, by wezwać. Jednostka przybywa do bazy.", 13, DIM))
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(596, 452)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	column.add_child(scroll)
	reserve_grid = GridContainer.new()
	reserve_grid.columns = 4
	reserve_grid.add_theme_constant_override("h_separation", 6)
	reserve_grid.add_theme_constant_override("v_separation", 6)
	scroll.add_child(reserve_grid)


## Top right: the minimap, under it the way to the reinforcements.
func _map_panel(world: Node3D) -> void:
	map_panel = STYLE.panel(6)
	map_panel.anchor_left = 1.0
	map_panel.anchor_right = 1.0
	map_panel.offset_left = -MAP_W - 6
	map_panel.offset_right = -6
	map_panel.offset_top = TOP_H + 6
	add_child(map_panel)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 6)
	map_panel.add_child(column)
	minimap = MINIMAP.new()
	minimap.setup(world)
	minimap.looked.connect(func(point): map_looked.emit(point))
	minimap.ordered.connect(func(point, queued): map_ordered.emit(point, queued))
	column.add_child(minimap)
	if session.kind != "single":
		return
	reinforce_button = Button.new()
	reinforce_button.text = "◂  Posiłki (B)"
	reinforce_button.focus_mode = Control.FOCUS_NONE
	reinforce_button.custom_minimum_size = Vector2(0, 30)
	reinforce_button.add_theme_font_size_override("font_size", 15)
	reinforce_button.pressed.connect(toggle_reserve)
	column.add_child(reinforce_button)


## Left of the minimap: what happened, the newest at the bottom, each line fading out.
func _message_list() -> void:
	messages = VBoxContainer.new()
	messages.anchor_left = 1.0
	messages.anchor_right = 1.0
	messages.offset_left = -MAP_W - 330
	messages.offset_right = -MAP_W - 16
	messages.offset_top = TOP_H + 10
	messages.add_theme_constant_override("separation", 2)
	messages.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(messages)


func report(text: String, color: Color) -> void:
	# The same thing again: one line with a count
	var times := 1
	for old: Node in messages.get_children():
		if old.get_meta("text", "") == text:
			times += int(old.get_meta("times", 1))
			messages.remove_child(old)
			old.queue_free()
	var line := _label(text if times == 1 else "%s ×%d" % [text, times], 14, color)
	line.set_meta("text", text)
	line.set_meta("times", times)
	line.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	line.add_theme_constant_override("outline_size", 4)
	line.add_theme_color_override("font_outline_color", Color(0.02, 0.07, 0.09, 0.8))
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	messages.add_child(line)
	while messages.get_child_count() > MESSAGES:
		var oldest := messages.get_child(0)
		messages.remove_child(oldest)
		oldest.queue_free()
	var fade := line.create_tween()
	fade.tween_interval(MESSAGE_S)
	fade.tween_property(line, "modulate:a", 0.0, 1.0)
	fade.tween_callback(line.queue_free)


const RESERVE_W := 620.0
const RESERVE_SHOWN := -(620.0 + 334.0 + 18.0)
const RESERVE_HIDDEN := 12.0


func toggle_reserve() -> void:
	if session.kind != "single":
		return
	reserve_open = not reserve_open
	reinforce_button.text = ("▸  Posiłki (B)" if reserve_open else "◂  Posiłki (B)")
	if reserve_tween != null:
		reserve_tween.kill()
	reserve_window.visible = true
	var target := RESERVE_SHOWN if reserve_open else RESERVE_HIDDEN
	reserve_tween = create_tween().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	reserve_tween.tween_property(reserve_window, "offset_left", target, 0.22)
	reserve_tween.parallel().tween_property(reserve_window, "offset_right", target + RESERVE_W, 0.22)
	if not reserve_open:
		reserve_tween.tween_callback(func(): reserve_window.visible = false)


const ORDER_COLUMNS := [["move", "Ruch"], ["fight", "Walka"], ["special", "Na miejscu"]]


## Bottom right: the orders of the selected units in columns (movement, combat, what the place allows).
## Match fills them; a press goes back as `ability_pressed`.
func _ability_panel() -> void:
	ability_panel = STYLE.panel(8)
	ability_panel.anchor_left = 1.0
	ability_panel.anchor_right = 1.0
	ability_panel.anchor_top = 1.0
	ability_panel.anchor_bottom = 1.0
	ability_panel.offset_right = -6
	ability_panel.offset_bottom = -104
	ability_panel.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	ability_panel.grow_vertical = Control.GROW_DIRECTION_BEGIN
	ability_panel.visible = false
	add_child(ability_panel)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 6)
	ability_panel.add_child(row)
	for entry: Array in ORDER_COLUMNS:
		var column := VBoxContainer.new()
		column.add_theme_constant_override("separation", 4)
		row.add_child(column)
		var title := _label(String(entry[1]).to_upper(), 11, DIM)
		title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		column.add_child(title)
		ability_columns[entry[0]] = column


## slots: {code, group, caption, key, enabled, active, tip}; an empty array hides the panel.
func show_abilities(slots: Array) -> void:
	var key := str(slots)
	if key == ability_cache:
		return
	ability_cache = key
	ability_panel.visible = not slots.is_empty() and not result_panel.visible
	for group: String in ability_columns:
		var column: VBoxContainer = ability_columns[group]
		for old: Node in column.get_children().slice(1):
			column.remove_child(old)
			old.queue_free()
		var own: Array = slots.filter(func(slot): return slot.get("group", "special") == group)
		column.visible = not own.is_empty()
		for slot: Dictionary in own:
			column.add_child(_order_button(slot))
	# Back to the smallest size, growing from the lower right corner
	ability_panel.offset_left = ability_panel.offset_right
	ability_panel.offset_top = ability_panel.offset_bottom


func _order_button(slot: Dictionary) -> Button:
	var button := Button.new()
	button.custom_minimum_size = Vector2(112, 38)
	button.focus_mode = Control.FOCUS_NONE
	button.toggle_mode = true
	button.button_pressed = slot.get("active", false)
	button.disabled = not slot.get("enabled", true)
	button.tooltip_text = slot.get("tip", "")
	button.text = slot.get("caption", "")
	button.alignment = HORIZONTAL_ALIGNMENT_LEFT
	button.add_theme_font_size_override("font_size", 12)
	button.add_theme_constant_override("line_spacing", -3)
	if not String(slot.get("key", "")).is_empty():
		var hotkey := _label(slot.key, 11, Color(ACCENT, 0.35 if button.disabled else 0.95))
		hotkey.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
		hotkey.offset_left = -34
		hotkey.offset_right = -5
		hotkey.offset_top = 2
		hotkey.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		hotkey.mouse_filter = Control.MOUSE_FILTER_IGNORE
		button.add_child(hotkey)
	var code: String = slot.get("code", "")
	button.pressed.connect(func(): ability_pressed.emit(code))
	return button


## Left: every key of the match, unfolded with F1.
func _shortcut_list() -> void:
	if session.kind != "single":
		return
	shortcuts = _label(SHORTCUTS_CLOSED, 12, Color(1, 1, 1, 0.6))
	shortcuts.position = Vector2(14, 112)
	shortcuts.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(shortcuts)


const SHORTCUTS_CLOSED := "F1 — skróty klawiszy"
const SHORTCUTS := [
	"LPM · ramka · dwuklik — zaznacz, ten sam typ",
	"PPM — ruch za osłonę pod kursorem",
	"przeciągnij PPM — front",
	"Shift + PPM — kolejka",
	"F + PPM — najszybciej drogami",
	"PPM na transporcie — wsiądź · U — wysadź",
	"R — odwrót",
	"G — tryb ognia · X — postawa",
	"H — marsz / polowanie · J — w ruchu strzela / staje",
	"C — dym własny",
	"Shift + C — zasłona artylerii",
	"V — strefy widoczności (przytrzymaj)",
	"Shift + V — strefy z miejsca kursora",
	"B — posiłki",
	"Ctrl + 1–9 — zapisz grupę · 1–9 — wybierz",
	"Spacja — pauza",
	"WASD, krawędzie — kamera",
	"Q / E, ŚPM — obrót · kółko — zoom",
	"Minimapa: LPM — kamera · PPM — ruch",
	"T — stop · Z — wstecz · M — atak w ruchu",
	"Esc — anuluj · F9 — wydajność · F10 — menu",
]


func toggle_shortcuts() -> void:
	if shortcuts != null:
		shortcuts.text = "\n".join(PackedStringArray(SHORTCUTS)) if shortcuts.text == SHORTCUTS_CLOSED else SHORTCUTS_CLOSED


# --- refreshing ----------------------------------------------------------------------------------------------------

func show_speed(index: int) -> void:
	for i in speed_buttons.size():
		speed_buttons[i].button_pressed = i == index


func say(text: String) -> void:
	toast.text = text
	toast_left = 4.0


func set_hint(text: String) -> void:
	hint.text = text


func _process(delta: float) -> void:
	if toast_left > 0.0:
		toast_left -= delta
		if toast_left <= 0.0:
			toast.text = ""


func show_box(rect: Rect2) -> void:
	box_rect.visible = rect.size.length() > 4.0
	box_rect.position = rect.position
	box_rect.size = rect.size


func over_interface(point: Vector2) -> bool:
	for control: Control in [selection_panel, reserve_window, result_panel, ability_panel, map_panel]:
		if control == null:
			continue
		if control.visible and control.get_global_rect().has_point(point):
			return true
	return point.y < TOP_H + 2 or point.y > get_viewport().get_visible_rect().size.y - 98


func refresh(view: Dictionary, units: Array, selected: Array) -> void:
	var frame: Dictionary = view.frame if view.frame != null else {}
	var second := int(frame.get("second", 0))
	time_label.text = "%02d:%02d" % [second / 60, second % 60]
	var score: Dictionary = frame.get("score", {"US": 0, "VDV": 0})
	score_label.text = "[color=#%s]US %d[/color]  :  [color=#%s]%d VDV[/color]" % [SIDE_COLOR.US.to_html(false),
		int(score.get("US", 0)), SIDE_COLOR.VDV.to_html(false), int(score.get("VDV", 0))]
	if session.kind == "single":
		rp_label.text = "RP %d / %d" % [int(view.observe.rp), int(view.observe.rpCap)]
	else:
		rp_label.text = "RP  US %d · VDV %d" % [int(frame.get("rp", {}).get("US", 0)), int(frame.get("rp", {}).get("VDV", 0))]
	_fill_bar(units, selected)
	_fill_selection(view, units, selected)
	if reserve_open:
		_fill_reserve(view)
	if view.finished and view.result != null:
		_show_result(view.result)


func _fill_bar(units: Array, selected: Array) -> void:
	var key := ""
	for unit: Dictionary in units:
		key += "%s|%s|%d|%d|%s;" % [unit.id, unit.phase, int(unit.get("assigned", 0)), int(unit.get("hullHp", 0)), selected.has(unit.id)]
	if key == bar_cache:
		return
	bar_cache = key
	for child in bar.get_children():
		bar.remove_child(child)
		child.queue_free()
	for unit: Dictionary in units:
		bar.add_child(_card(unit, selected.has(unit.id)))


func _symbol(type: String, pixels: float, side := "", hostile := false) -> TextureRect:
	var symbol := TextureRect.new()
	symbol.texture = SYMBOL.texture(type, side if not side.is_empty() else session.side, hostile)
	symbol.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	symbol.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	symbol.custom_minimum_size = Vector2(pixels, pixels)
	symbol.size = Vector2(pixels, pixels)
	symbol.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return symbol


func _card(unit: Dictionary, chosen: bool) -> Control:
	var button := Button.new()
	button.custom_minimum_size = Vector2(76, 76)
	button.focus_mode = Control.FOCUS_NONE
	button.toggle_mode = true
	button.button_pressed = chosen
	button.tooltip_text = "%s\n%s" % [labels.get(unit.type, unit.type), PHASES.get(unit.phase, unit.phase)]
	var texture := icon(unit.type)
	if texture != null:
		var picture := TextureRect.new()
		picture.texture = texture
		picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		picture.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		picture.offset_bottom = -8
		picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
		button.add_child(picture)
	var strip := ColorRect.new()
	strip.color = SIDE_COLOR.get(unit.side, Color.GRAY)
	strip.anchor_right = 1.0
	strip.offset_bottom = 3
	strip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	button.add_child(strip)
	var symbol := _symbol(unit.type, 28, unit.side)
	symbol.position = Vector2(46, 1)
	button.add_child(symbol)
	var health := _health(unit)
	var bar_back := ColorRect.new()
	bar_back.color = Color(0, 0, 0, 0.6)
	bar_back.anchor_top = 1.0
	bar_back.anchor_bottom = 1.0
	bar_back.anchor_right = 1.0
	bar_back.offset_top = -7
	bar_back.offset_left = 4
	bar_back.offset_right = -4
	bar_back.offset_bottom = -3
	bar_back.mouse_filter = Control.MOUSE_FILTER_IGNORE
	button.add_child(bar_back)
	var bar_fill := ColorRect.new()
	bar_fill.color = Color("#7fbf5a").lerp(Color("#d24a3c"), 1.0 - health)
	bar_fill.anchor_bottom = 1.0
	bar_fill.anchor_right = health
	bar_fill.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bar_back.add_child(bar_fill)
	if unit.phase == "moving" or unit.phase == "flying":
		var moving := _label("➜", 14, INK)
		moving.position = Vector2(4, 2)
		moving.mouse_filter = Control.MOUSE_FILTER_IGNORE
		button.add_child(moving)
	var id: String = unit.id
	button.gui_input.connect(func(event: InputEvent):
		if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
			if event.double_click:
				unit_focus.emit(id)
			else:
				unit_pressed.emit(id, event.shift_pressed)
			button.accept_event())
	return button


const FIRE_MODES := {"free": "Swobodny", "return": "Odpowiedź", "hold": "Wstrzymaj"}
const POSTURES := {"stand": "stoi", "crouch": "klęczy", "prone": "leży", "moving": "w ruchu"}
const FIRE_HELP := {
	"free": "Strzela do każdego wroga, którego widzi w zasięgu broni",
	"return": "Strzela dopiero, gdy wróg ją wykryje albo do niej strzela: zasadzka, oszczędzanie amunicji",
	"hold": "Nie strzela wcale: ukrycie, przejście niezauważonym"
}


func _health(unit: Dictionary) -> float:
	if int(unit.get("maxHullHp", 0)) > 0:
		return clampf(float(unit.hullHp) / float(unit.maxHullHp), 0.0, 1.0)
	if int(unit.get("billets", 0)) > 0:
		return clampf(float(unit.assigned) / float(unit.billets), 0.0, 1.0)
	return 1.0


func _fill_selection(view: Dictionary, units: Array, selected: Array) -> void:
	for child in selection_box.get_children():
		selection_box.remove_child(child)
		child.queue_free()
	var chosen: Array = units.filter(func(u): return selected.has(u.id))
	selection_panel.visible = not chosen.is_empty()
	if chosen.is_empty():
		return
	if chosen.size() > 1:
		selection_box.add_child(_label("Wybrane: %d" % chosen.size(), 18, INK))
		var kinds: Dictionary = {}
		for one: Dictionary in chosen:
			kinds[one.type] = int(kinds.get(one.type, 0)) + 1
		var grid := GridContainer.new()
		grid.columns = 2
		grid.add_theme_constant_override("h_separation", 14)
		selection_box.add_child(grid)
		for type: String in kinds:
			var line := HBoxContainer.new()
			line.add_child(_symbol(type, 26))
			var caption := _label("%d × %s" % [kinds[type], labels.get(type, type)], 13, INK)
			caption.custom_minimum_size = Vector2(134, 0)
			caption.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
			caption.clip_text = true
			line.add_child(caption)
			grid.add_child(line)
		return
	var unit: Dictionary = chosen[0]
	var head := HBoxContainer.new()
	selection_box.add_child(head)
	var texture := icon(unit.type)
	if texture != null:
		var picture := TextureRect.new()
		picture.texture = texture
		picture.custom_minimum_size = Vector2(72, 72)
		picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		head.add_child(picture)
	var text := VBoxContainer.new()
	head.add_child(text)
	var name_label := _label(labels.get(unit.type, unit.type), 18, INK)
	name_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	name_label.custom_minimum_size = Vector2(270, 0)
	text.add_child(name_label)
	var place: String = String(unit.site).trim_prefix("wp-").replace("-", " ") if unit.site != null else "w drodze"
	text.add_child(_label("%s · %s" % [PHASES.get(unit.phase, unit.phase), place], 14, DIM))
	var stats := "ludzie %d/%d · %s" % [int(unit.get("assigned", 0)), int(unit.get("billets", 0)), TIERS.get(unit.get("tier", ""), unit.get("tier", ""))]
	if int(unit.get("maxHullHp", 0)) > 0:
		stats += " · kadłub %d/%d" % [int(unit.hullHp), int(unit.maxHullHp)]
	if unit.get("fireMode", "free") != "free":
		stats += " · ogień: " + String(FIRE_MODES[unit.fireMode]).to_lower()
	text.add_child(_label(stats, 14, DIM))
	# I5: the cover where it is, its posture, and the pressure on it (pinned soldiers neither fire nor walk upright).
	var combat := "osłona %d · %s" % [int(unit.get("coverPct", 0)), POSTURES.get(unit.get("posture", "stand"), "")]
	if unit.get("halted", false):
		combat += " · stoi w drodze"
	var pressure := int(unit.get("suppression", 0))
	if unit.get("pinned", false):
		combat += " · PRZYGWOŻDŻONA"
	elif pressure >= 10:
		combat += " · pod ostrzałem %d" % pressure
	text.add_child(_label(combat, 14, Color("#ff8a6a") if unit.get("pinned", false) else (Color("#f0c070") if pressure >= 30 else DIM)))
	var tug := _tug_line(view.observe, unit)
	if not tug.is_empty():
		text.add_child(_label(tug, 14, Color("#9fd0ff")))


## I5b: the tug of war where the unit stands: a sector being taken, or a crate being loaded.
func _tug_line(obs: Dictionary, shown: Dictionary) -> String:
	var unit: Dictionary = {}
	for own: Dictionary in obs.get("ownUnits", []):
		if own.id == shown.get("id"):
			unit = own
	if unit.is_empty() or unit.get("phase") != "stationary" or unit.get("site") == null:
		return ""
	if session.mode == "conquer" and unit.get("profile", {}).get("canCapture", false):
		for sector: Dictionary in obs.conquer.sectors:
			if sector.site == unit.site and sector.owner != session.side:
				return "zajmowanie sektora %d%%%s" % [_our_pct(sector), " · spór" if sector.get("contested", false) else ""]
	elif session.mode == "extraction" and unit.get("profile", {}).get("canExtract", false):
		for objective: Dictionary in obs.extraction.objectives:
			if objective.site == unit.site and objective.get("status") == "on_ground":
				return "załadunek celu %d%%" % _our_pct(objective)
	return ""
## How far a sector's or crate's tug-of-war bar is on our side (simulation: +100 US .. -100 VDV), 0..100.
func _our_pct(item: Dictionary) -> int:
	var p := int(item.get("progress", 0))
	return clampi(p if session.side == "US" else -p, 0, 100)


## What the selected unit can do where it stands (the simulation still decides if it is legal).
func _actions(obs: Dictionary, unit: Dictionary) -> Array:
	var out: Array = []
	if unit.kind == "air":
		if unit.phase == "stationary":
			out.append({"caption": "Start (zawis)", "type": "air_takeoff", "unitId": unit.id})
		elif unit.phase == "flying":
			out.append({"caption": "Lądowanie", "type": "air_land", "unitId": unit.id})
	if unit.phase in ["moving", "stationary"] and not (unit.phase == "stationary" and unit.site == session.side + ":HOME"):
		out.append({"caption": "Odwrót (R)", "type": "retreat", "unitId": unit.id})
	if unit.phase != "stationary" or unit.site == null:
		return out
	if session.mode == "conquer":
		for sector: Dictionary in obs.conquer.sectors:
			if sector.site == unit.site and sector.owner != session.side:
				# I5b: squads standing in the sector pull its bar over time (more men pull faster).
				out.append({"caption": "Zajmowanie sektora %d%%" % _our_pct(sector), "type": "capture", "unitId": unit.id, "sectorId": sector.id})
	else:
		for objective: Dictionary in obs.extraction.objectives:
			if objective.get("carrier") == unit.id:
				out.append({"caption": "Dostarcz cel", "type": "extract_deliver", "carrierId": unit.id, "objectiveId": objective.id})
			elif objective.site == unit.site and objective.get("carrier") == null:
				var loaded := _our_pct(objective)
				var caption := "Podejmij cel" if loaded >= 100 else "Załadunek celu %d%%" % loaded
				out.append({"caption": caption, "type": "extract_pickup", "carrierId": unit.id, "objectiveId": objective.id})
	for other: Dictionary in obs.ownUnits:
		if other.id != unit.id and other.site == unit.site and other.phase == "stationary" \
				and unit.kind in ["infantry", "team"] and other.kind in ["vehicle", "air"]:
			out.append({"caption": "Wsiądź: " + labels.get(other.type, other.type), "type": "board", "carrierId": other.id, "passengerId": unit.id})
	for passenger: String in unit.get("passengers", []):
		out.append({"caption": "Wysadź desant", "type": "leave", "carrierId": unit.id, "passengerId": passenger})
	return out


func _fill_reserve(view: Dictionary) -> void:
	var obs: Dictionary = view.observe
	reserve_title.text = "Posiłki · RP %d / %d" % [int(obs.rp), int(obs.rpCap)]
	for child in reserve_grid.get_children():
		reserve_grid.remove_child(child)
		child.queue_free()
	for unit: Dictionary in obs.ownReserve:
		var locked := int(unit.unlock) > int(obs.second)
		var affordable := int(unit.cost) <= int(obs.rp)
		var card := Button.new()
		card.custom_minimum_size = Vector2(142, 150)
		card.focus_mode = Control.FOCUS_NONE
		card.disabled = locked or not affordable
		card.tooltip_text = labels.get(unit.type, unit.type)
		var column := VBoxContainer.new()
		column.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		column.mouse_filter = Control.MOUSE_FILTER_IGNORE
		card.add_child(column)
		var picture := TextureRect.new()
		picture.texture = icon(unit.type)
		picture.custom_minimum_size = Vector2(0, 86)
		picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		picture.modulate = Color(1, 1, 1, 0.45 if card.disabled else 1.0)
		picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
		column.add_child(picture)
		var symbol := _symbol(unit.type, 40)
		symbol.position = Vector2(4, 2)
		symbol.modulate.a = 0.5 if card.disabled else 1.0
		card.add_child(symbol)
		var title := _label(labels.get(unit.type, unit.type), 12, INK)
		title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		title.mouse_filter = Control.MOUSE_FILTER_IGNORE
		column.add_child(title)
		var price := "%d RP" % int(unit.cost)
		if locked:
			var wait := int(unit.unlock) - int(obs.second)
			price += " · za %d:%02d" % [wait / 60, wait % 60]
		var cost := _label(price, 13, ACCENT if affordable and not locked else DIM)
		cost.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		cost.mouse_filter = Control.MOUSE_FILTER_IGNORE
		column.add_child(cost)
		var id: String = unit.id
		card.pressed.connect(func(): reserve_called.emit(id))
		reserve_grid.add_child(card)


func _show_result(result: Dictionary) -> void:
	ability_panel.visible = false
	for child in result_panel.get_children():
		child.queue_free()
	var box := VBoxContainer.new()
	result_panel.add_child(box)
	var outcome := "Remis" if result.winner == "DRAW" else "Zwycięża " + str(result.winner)
	box.add_child(_label("Koniec meczu: " + outcome, 24, INK))
	var score: Dictionary = result.score
	box.add_child(_label("US %d : %d VDV · %d:%02d" % [int(score.get("US", 0)), int(score.get("VDV", 0)),
		int(result.durationS) / 60, int(result.durationS) % 60], 17, DIM))
	var back := Button.new()
	back.text = "Menu (F10)"
	back.pressed.connect(func(): get_tree().change_scene_to_file(GameShell.MENU_SCENE))
	box.add_child(back)
	result_panel.visible = true


func show_error(text: String) -> void:
	for child in result_panel.get_children():
		child.queue_free()
	var box := VBoxContainer.new()
	result_panel.add_child(box)
	box.add_child(_label("Symulacja nie działa", 22, INK))
	var label := _label(text, 15, DIM)
	label.autowrap_mode = TextServer.AUTOWRAP_WORD
	label.custom_minimum_size = Vector2(520, 0)
	box.add_child(label)
	var back := Button.new()
	back.text = "Menu (F10)"
	back.pressed.connect(func(): get_tree().change_scene_to_file(GameShell.MENU_SCENE))
	box.add_child(back)
	result_panel.visible = true
