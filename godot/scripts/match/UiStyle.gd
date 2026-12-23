extends RefCounted
## Wspólny wygląd interfejsu meczu: morskie, półprzezroczyste panele, jasny tekst, przyciski rozkazów.

const INK := Color("#e6f3f5")
const DIM := Color("#8fb3bb")
const ACCENT := Color("#ffc84a")
const PANEL := Color(0.035, 0.17, 0.215, 0.86)
const EDGE := Color(0.36, 0.68, 0.74, 0.55)
const SIDE := {"US": Color("#2f6fd0"), "VDV": Color("#c9352b")}

static var _theme: Theme


static func box(fill: Color, edge := Color.TRANSPARENT, margin := 6) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = fill
	style.border_color = edge
	style.set_border_width_all(1 if edge.a > 0.0 else 0)
	style.set_content_margin_all(margin)
	style.set_corner_radius_all(2)
	return style


static func theme() -> Theme:
	if _theme != null:
		return _theme
	_theme = Theme.new()
	_theme.set_stylebox("normal", "Button", box(Color(0.10, 0.31, 0.37, 0.92), Color(0.30, 0.58, 0.65, 0.6), 4))
	_theme.set_stylebox("hover", "Button", box(Color(0.15, 0.43, 0.50, 0.95), Color(0.62, 0.90, 0.95, 0.9), 4))
	_theme.set_stylebox("pressed", "Button", box(Color(0.13, 0.56, 0.68, 0.95), Color(0.78, 0.97, 1.0, 0.95), 4))
	_theme.set_stylebox("hover_pressed", "Button", box(Color(0.17, 0.63, 0.75, 0.95), Color.WHITE, 4))
	_theme.set_stylebox("disabled", "Button", box(Color(0.05, 0.19, 0.23, 0.6), Color(0.2, 0.36, 0.4, 0.35), 4))
	_theme.set_color("font_color", "Button", INK)
	_theme.set_color("font_hover_color", "Button", Color.WHITE)
	_theme.set_color("font_pressed_color", "Button", Color.WHITE)
	_theme.set_color("font_disabled_color", "Button", Color(0.55, 0.70, 0.74, 0.5))
	return _theme


static func panel(margin := 10) -> PanelContainer:
	var result := PanelContainer.new()
	result.theme = theme()
	result.add_theme_stylebox_override("panel", box(PANEL, EDGE, margin))
	return result
