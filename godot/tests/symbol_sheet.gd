extends SceneTree
## Review: every unit type's NATO symbol, own (rectangle) and enemy (diamond), in one sheet.
## godot --headless --path . -s res://godot/tests/symbol_sheet.gd -- OUT.png

const SYMBOL := preload("res://godot/scripts/match/MilSymbol.gd")


func _init() -> void:
	var types: Array = SYMBOL.SPECS.keys()
	var cols := 8
	var cell := 160
	var rows := int(ceil(types.size() / float(cols))) * 2
	var sheet := Image.create(cols * cell, rows * cell, false, Image.FORMAT_RGBA8)
	sheet.fill(Color(0.85, 0.85, 0.82))
	for i in types.size():
		var side := "VDV" if String(types[i]).begins_with("vdv") or String(types[i]).begins_with("su_") else "US"
		for hostile in [false, true]:
			var texture: Texture2D = SYMBOL.texture(types[i], side, hostile)
			if texture == null:
				push_error("no symbol " + types[i])
				continue
			var image := texture.get_image()
			image.convert(Image.FORMAT_RGBA8)
			var row := int(i / cols) * 2 + (1 if hostile else 0)
			sheet.blend_rect(image, Rect2i(Vector2i.ZERO, image.get_size()), Vector2i((i % cols) * cell, row * cell))
	var args := OS.get_cmdline_user_args()
	sheet.save_png(args[0] if not args.is_empty() else "user://symbols.png")
	print("symbols: ", types.size())
	quit()
