extends RefCounted
## Postój bez wroga: papieros, rozmowa, prowiant, mapa, buty, przeciąganie się. Pozy jak w SoldierActs; ruch zaczyna się i kończy
## na stojąco, więc klęknięcie, siad i wstawanie też są zagrane, a nie przeskoczone.
## "prop" = kiedy rzecz jest w dłoni, "lips" = kiedy papieros wisi w ustach, "puff" = wydech dymu, "glow" = zaciągnięcie.

const THUMB_R := Vector3(-0.235, 1.00, 0.075)
const ACTS := preload("res://godot/scripts/match/SoldierActs.gd")


static func _p(values: Dictionary, base: SoldierPose.P = null) -> SoldierPose.P:
	return SoldierPose.P.new(values, base)


## Klucze względem poprzedniego: [ile sekund po nim, poza].
static func _run(steps: Array) -> Array:
	var keys: Array = []
	var t := 0.0
	for step: Array in steps:
		t += step[0]
		keys.append([t, step[1]])
	return keys


## Czynność z karabinem na plecach: najpierw go zarzuca.
static func _slung(ease: SoldierPose.P, steps: Array, extra := {}) -> Dictionary:
	var keys: Array = [[0.0, ease], [0.48, _p(ACTS.PAST_SIDE, ease)]]
	for key: Array in _run(steps):
		keys.append([ACTS.SLING_S + key[0], key[1]])
	var out := {"slung": true, "keys": keys, "ready": ACTS.SLING_S}
	for name: String in extra:
		out[name] = extra[name].map(func(part): return [part[0] + ACTS.SLING_S, part[1] + ACTS.SLING_S] if part is Array else part + ACTS.SLING_S)
	return out


static func fill(acts: Dictionary, ease: SoldierPose.P, easy: SoldierPose.P, kneel: SoldierPose.P, kneel_slung: SoldierPose.P, sip: SoldierPose.P) -> void:
	_smoke(acts, ease, easy)
	_talk(acts, ease, easy)
	_small(acts, ease, easy)
	_low(acts, ease, easy, kneel, kneel_slung, sip)


# --- papieros ---

static func _smoke(acts: Dictionary, ease: SoldierPose.P, easy: SoldierPose.P) -> void:
	# Prawy kciuk za pasem, łokieć luźno za sobą.
	var thumb := _p({"head": Vector3(0.10, 0.05, 0), "chest": Vector3(0.03, 0, 0), "hr": THUMB_R, "er": Vector3(-1, -0.2, -0.9), "pr": Vector3(0.6, 0, -0.8), "dr": Vector3(0.6, -0.8, 0.1), "open": 0.7}, easy)
	var pocket := _p({"hl": Vector3(0.13, 1.20, 0.17), "el": Vector3(1, -0.5, -0.1), "head": Vector3(0.42, 0.12, 0), "chest": Vector3(0.08, 0.05, 0), "open": 0.3}, thumb)
	var to_lips := _p({"hl": Vector3(0.075, -0.125, 0.155), "sl": 0.0, "el": Vector3(0.75, -1, 0.1), "head": Vector3(0.10, 0.03, 0), "pl": Vector3(-0.3, 0, -1), "dl": Vector3(-0.35, 0.9, -0.1), "open": 0.75}, thumb)
	_near_face(to_lips)
	var lighter := _p({"hl": Vector3(0.26, 0.90, 0.10), "head": Vector3(0.16, 0.25, 0), "el": Vector3(0.8, -0.5, -0.7)}, thumb)
	# Dłonie złożone w daszek, głowa schodzi do ognia.
	var cup := _p({"hl": Vector3(0.085, 1.49, 0.225), "hr": Vector3(-0.085, 1.48, 0.225), "el": Vector3(0.9, -1, 0.1), "er": Vector3(-0.9, -1, 0.1), "pl": Vector3(-0.8, 0, -0.6), "dl": Vector3(-0.3, 0.9, 0.1), "pr": Vector3(0.8, 0, -0.6), "dr": Vector3(0.3, 0.9, 0.1), "head": Vector3(0.34, 0, 0), "chest": Vector3(0.13, 0, 0), "open": 0.2}, thumb)
	var lit := _p({"head": Vector3(0.24, 0, 0), "hl": Vector3(0.10, 1.44, 0.25), "hr": Vector3(-0.11, 1.42, 0.24)}, cup)
	var low := _p({"hl": Vector3(0.25, 0.95, 0.20), "el": Vector3(0.8, -0.7, -0.6), "open": 0.7}, thumb)
	var mid := _p({"hl": Vector3(0.20, 1.13, 0.28), "el": Vector3(0.8, -1, -0.2), "open": 0.75}, thumb)
	var drag := _p(PhotoPoses.POSES.get("papieros", {}), to_lips)              # godot/wzory/papieros.json
	var out := _p({"head": Vector3(-0.16, 0.32, 0), "chest": Vector3(0.05, 0.03, 0)}, mid)
	var gaze := _p({"head": Vector3(0.04, -0.40, 0), "chest": Vector3(0.04, -0.10, 0)}, low)
	var ash := _p({"hl": Vector3(0.29, 0.93, 0.24), "head": Vector3(0.34, 0.30, 0)}, low)
	var ash2 := _p({"hl": Vector3(0.29, 0.965, 0.25)}, ash)
	var drop := _p({"hl": Vector3(0.26, 0.90, 0.20), "head": Vector3(0.50, 0.22, 0), "chest": Vector3(0.12, 0, 0)}, low)
	# Przydeptuje: ciężar na prawej nodze, lewa stopa kręci na niedopałku.
	var step := _p({"legs": true, "hips": Vector3(-0.05, 0.965, 0.01), "fl": Vector3(0.14, 0.13, 0.24), "fr": Vector3(-0.11, 0.11, -0.03), "hl": Vector3(0.28, 0.87, 0.06), "open": 0.6}, drop)
	var grind := _p({"tl": Vector3(0, 0.45, 0), "fl": Vector3(0.14, 0.11, 0.24)}, step)
	var grind2 := _p({"tl": Vector3(0, -0.25, 0)}, grind)
	var steps := [[0.0, easy], [0.8, pocket], [0.7, _p({"hl": Vector3(0.12, 1.17, 0.18)}, pocket)], [0.8, to_lips], [0.35, to_lips], [0.8, lighter], [0.5, lighter], [0.8, cup], [1.1, cup], [0.5, lit],
		[0.8, mid], [1.3, _p({"head": Vector3(-0.06, 0.15, 0)}, mid)], [0.7, low], [2.4, gaze], [0.9, mid], [0.6, drag], [1.5, drag], [0.6, mid], [0.5, out], [1.9, _p({"head": Vector3(-0.08, 0.36, 0)}, out)],
		[1.0, ash], [0.16, ash2], [0.16, ash], [0.16, ash2], [0.6, low], [3.0, _p({"head": Vector3(0.10, 0.45, 0), "chest": Vector3(0.05, 0.10, 0)}, low)], [0.9, mid], [0.6, drag], [1.7, drag], [0.6, _p({"head": Vector3(0.05, -0.2, 0)}, mid)],
		[0.6, _p({"head": Vector3(-0.22, -0.25, 0)}, low)], [2.0, _p({"head": Vector3(-0.10, -0.30, 0)}, low)], [2.6, gaze], [1.0, mid], [0.6, drag], [1.3, drag], [0.8, out], [1.8, low], [0.9, drop], [0.45, step], [0.35, grind], [0.3, grind2], [0.3, grind], [0.7, thumb], [0.8, easy]]
	var at := _times(steps)
	acts["smoke"] = _slung(ease, steps, {"prop": [at[2], at[38] + 0.15], "lips": [[at[4] - 0.2, at[9] + 0.2]], "puff": [at[11] - 0.6, at[18], at[30] - 0.1, at[36]], "glow": [[at[8], at[9]], [at[15], at[16]], [at[27], at[28]], [at[34], at[35]]]})

	# W kucki, karabin postawiony kolbą na ziemi między kolanami.
	var half := _p({"legs": true, "hips": Vector3(0, 0.72, -0.10), "pelvis": Vector3(0.25, 0, 0), "chest": Vector3(0.45, 0, 0), "head": Vector3(0.25, 0, 0), "fl": Vector3(0.18, 0.11, 0.06), "fr": Vector3(-0.18, 0.11, 0.04), "kl": Vector3(0.5, 0.35, 1), "kr": Vector3(-0.5, 0.35, 1),
		"gun": Vector3(-0.06, -0.18, 0.05), "aim": Vector3(0.25, 0.7, 0.5), "top": Vector3(0, 0.4, -0.9)}, ease)
	# Ułożenie ze zdjęcia (godot/wzory/kucki.json): karabin oparty o udo, przedramiona na kolanach.
	var squat := _p(PhotoPoses.POSES.get("kucki", {}), half)
	_watch_low(acts, ease, half)
	var s_lips := _near_face(_p({"hl": Vector3(0.075, -0.125, 0.155), "el": Vector3(0.9, -0.8, 0.3), "head": Vector3(0.12, 0.05, 0), "pl": Vector3(-0.3, 0, -1), "dl": Vector3(-0.35, 0.9, -0.1), "open": 0.75}, squat))
	var s_pocket := _p({"hl": Vector3(0.11, 0.68, 0.16), "el": Vector3(1, 0.4, -0.3), "pl": Vector3(-0.3, 0, -1), "dl": Vector3(-1, 0.2, 0), "head": Vector3(0.35, 0.15, 0), "open": 0.3}, squat)
	var s_cup := _p({"hl": Vector3(0.09, -0.10, 0.20), "head": Vector3(0.30, 0.10, 0), "pl": Vector3(-0.8, 0, -0.6), "dl": Vector3(-0.3, 0.9, 0.1), "open": 0.2}, s_lips)
	var s_out := _p({"head": Vector3(-0.18, 0.25, 0)}, squat)
	var s_look := _p({"head": Vector3(0.05, -0.55, 0), "chest": Vector3(0.40, -0.10, 0)}, squat)
	var s_ash := _p({"hl": Vector3(0.26, 0.60, 0.44), "head": Vector3(0.35, 0.25, 0)}, squat)
	steps = [[0.0, ease], [0.55, half], [0.6, squat], [0.6, squat], [0.7, s_pocket], [0.8, s_pocket], [0.7, s_lips], [0.4, s_lips], [0.7, s_pocket], [0.7, s_cup], [1.1, s_cup], [0.7, squat], [0.9, s_out], [1.5, squat], [2.6, s_look], [1.6, squat], [0.7, s_lips], [1.6, s_lips], [0.7, squat], [0.5, s_out], [1.8, _p({"head": Vector3(-0.05, 0.4, 0)}, squat)],
		[0.8, s_ash], [0.16, _p({"hl": Vector3(0.26, 0.635, 0.45)}, s_ash)], [0.16, s_ash], [0.8, squat], [3.2, s_look], [2.2, _p({"head": Vector3(0.45, 0.05, 0)}, squat)], [1.5, squat], [0.7, s_lips], [1.6, s_lips], [0.8, s_out], [1.9, squat], [2.4, _p({"head": Vector3(0.0, 0.6, 0), "chest": Vector3(0.38, 0.12, 0)}, squat)], [1.0, squat], [0.7, s_lips], [1.3, s_lips], [0.8, s_out], [1.4, squat],
		[0.7, _p({"hl": Vector3(0.24, 0.24, 0.40), "chest": Vector3(0.62, 0.05, 0), "head": Vector3(0.55, 0.15, 0)}, squat)], [0.35, _p({"hl": Vector3(0.25, 0.20, 0.41), "chest": Vector3(0.64, 0.05, 0), "head": Vector3(0.55, 0.15, 0)}, squat)], [0.7, squat], [0.7, _p({"gr": 1.0, "br": 0.0, "butt": 0.0, "pr": Vector3.ZERO, "dr": Vector3.ZERO}, half)], [0.7, ease]]
	at = _times(steps)
	acts["smoke_low"] = {"keys": _run(steps), "prop": [at[5], at[39]], "lips": [[at[7] - 0.2, at[10] + 0.2]], "puff": [at[12], at[19], at[30], at[36]], "glow": [[at[9], at[10]], [at[16], at[17]], [at[28], at[29]], [at[34], at[35]]]}


## W kuckach z karabinem w dłoni, wzrok po okolicy (godot/wzory/kucki_z_bronia.json).
static func _watch_low(acts: Dictionary, ease: SoldierPose.P, half: SoldierPose.P) -> void:
	var low := SoldierPose.on_barrel(_p(PhotoPoses.POSES.get("kucki_z_bronia", {}), half), 1, 0.17, Vector3(-1, 0, 0.15))
	var gaze: Vector3 = low.head
	acts["squat_watch"] = {"keys": _run([[0.0, ease], [0.6, half], [0.7, low], [1.8, low], [0.9, _p({"head": gaze + Vector3(-0.10, 0.45, 0)}, low)], [2.0, _p({"head": gaze + Vector3(-0.05, 0.6, 0)}, low)], [0.9, low], [1.4, low],
		[0.8, _p({"head": gaze + Vector3(-0.22, 0.1, 0)}, low)], [1.8, _p({"head": gaze + Vector3(-0.18, 0.05, 0)}, low)], [0.9, _p({"head": gaze + Vector3(-0.05, -0.35, 0)}, low)], [2.2, _p({"head": gaze + Vector3(-0.05, -0.25, 0)}, low)], [0.9, low], [0.8, half], [0.7, ease]])}


## Lewa dłoń liczona względem głowy.
static func _near_face(p: SoldierPose.P) -> SoldierPose.P:
	p.sl = 0.0
	p.hl = SoldierPose.near_head(p, p.hl)
	return p


static func _times(steps: Array) -> Array:
	return _run(steps).map(func(key): return key[0])


# --- rozmowa: "talk" mówi i gestykuluje, "listen" słucha ---

static func _talk(acts: Dictionary, ease: SoldierPose.P, easy: SoldierPose.P) -> void:
	for kind: Array in [["", _p({"hr": Vector3(-0.27, 0.85, 0.07), "er": Vector3(-0.6, -1, -0.5), "pr": Vector3.ZERO, "dr": Vector3.ZERO}, easy), true], ["_armed", _p({"gl": 0.0, "gun": Vector3(0.04, -0.28, -0.07), "aim": Vector3(0.18, -0.82, 0.42), "hl": Vector3(0.26, 0.88, 0.08), "open": 0.8}, ease), false]]:
		var base: SoldierPose.P = kind[1]
		var palm := _p({"hl": Vector3(0.24, 1.12, 0.34), "el": Vector3(0.8, -1, -0.3), "pl": Vector3(-0.2, 1, -0.1), "open": 1.0, "head": Vector3(0.04, 0.10, 0.06), "chest": Vector3(0.07, -0.05, 0)}, base)
		if kind[2]:                                                # wolna prawa ręka gestykuluje razem z lewą, trochę za nią
			palm = _p({"hr": Vector3(-0.23, 1.02, 0.28), "er": Vector3(-0.8, -1, -0.3), "pr": Vector3(0.2, 1, -0.1)}, palm)
		var wide := _p({"hl": Vector3(0.42, 1.14, 0.28), "head": Vector3(-0.03, -0.05, -0.08), "chest": Vector3(0.02, 0.06, 0)}, palm)
		var away := _p({"hl": Vector3(0.48, 1.30, 0.30), "el": Vector3(1, -0.7, -0.3), "pl": Vector3.ZERO, "head": Vector3(0.0, 0.75, 0), "chest": Vector3(0.04, 0.22, 0)}, palm)
		var shrug := _p({"hl": Vector3(0.36, 1.08, 0.24), "pl": Vector3(0.1, 1, 0.1), "hr": Vector3(-0.36, 1.07, 0.24) if kind[2] else palm.hr, "pr": Vector3(-0.1, 1, 0.1) if kind[2] else palm.pr, "head": Vector3(0.10, 0.0, 0.18), "chest": Vector3(-0.03, 0, 0)}, palm)
		var nod := _p({"head": Vector3(0.24, 0.02, 0)}, base)
		var laugh := _p({"head": Vector3(-0.20, 0.05, 0.05), "chest": Vector3(-0.05, 0, 0)}, base)
		var laugh2 := _p({"head": Vector3(-0.06, 0.02, 0.03), "chest": Vector3(0.09, 0, 0)}, base)
		var talk := [[0.0, base], [0.7, palm], [0.5, _p({"hl": Vector3(0.26, 1.06, 0.36)}, palm)], [0.45, palm], [0.7, wide], [0.9, _p({"head": Vector3(0.05, 0.08, 0)}, wide)], [0.9, base], [1.2, nod], [0.5, base], [1.6, _p({"head": Vector3(0.02, -0.12, 0.05)}, base)],
			[0.7, away], [1.4, away], [0.8, palm], [0.8, base], [1.8, nod], [0.6, shrug], [0.8, shrug], [0.9, base], [1.2, base]]
		if kind[2]:                                                # słucha z dłońmi złożonymi przed brzuchem (godot/wzory/rozmowa.json)
			base = _p(PhotoPoses.POSES.get("rozmowa", {}), base)
			nod = _p({"head": base.head + Vector3(0.18, 0.0, 0)}, base)
			laugh = _p({"head": base.head + Vector3(-0.24, 0.05, 0.05), "chest": Vector3(-0.05, 0, 0)}, base)
			laugh2 = _p({"head": base.head + Vector3(-0.10, 0.02, 0.03), "chest": Vector3(0.09, 0, 0)}, base)
		var listen := [[0.0, base], [1.4, _p({"head": Vector3(0.05, 0.05, 0.12)}, base)], [1.3, nod], [0.35, base], [0.35, nod], [0.6, base], [2.0, _p({"head": Vector3(0.12, -0.15, -0.06), "chest": Vector3(0.05, -0.06, 0)}, base)], [1.8, base],
			[0.7, _p({"head": Vector3(0.0, 0.7, 0), "chest": Vector3(0.05, 0.15, 0)}, base)], [1.5, _p({"head": Vector3(0.02, 0.6, 0), "chest": Vector3(0.05, 0.15, 0)}, base)], [0.9, base], [1.4, laugh], [0.28, laugh2], [0.26, laugh], [0.26, laugh2], [0.28, laugh], [0.9, nod], [0.8, base], [1.0, base]]
		for one: Array in [["talk", talk], ["listen", listen]]:
			acts[one[0] + kind[0]] = _slung(ease, one[1]) if kind[2] else {"keys": _run([[0.0, ease]] + [[0.5, base]] + one[1].slice(1) + [[0.7, ease]])}


# --- drobiazgi na stojąco ---

static func _small(acts: Dictionary, ease: SoldierPose.P, easy: SoldierPose.P) -> void:
	# Przeciąga się: ręce w górę, wygięcie, opuszcza barki.
	var up := _p({"hl": Vector3(0.24, 1.98, 0.02), "hr": Vector3(-0.22, 1.99, -0.02), "el": Vector3(1, 0.1, 0.3), "er": Vector3(-1, 0.1, 0.3), "pr": Vector3.ZERO, "dr": Vector3.ZERO, "open": 1.0, "chest": Vector3(-0.17, 0, 0), "head": Vector3(-0.30, 0, 0)}, easy)
	var fists := _p({"hl": Vector3(0.30, 1.42, 0.14), "hr": Vector3(-0.30, 1.42, 0.14), "el": Vector3(1, -0.3, -0.2), "er": Vector3(-1, -0.3, -0.2), "pr": Vector3.ZERO, "dr": Vector3.ZERO, "open": 0.2, "chest": Vector3(-0.06, 0, 0), "head": Vector3(-0.08, 0, 0)}, easy)
	var hang := _p({"hl": Vector3(0.29, 0.84, 0.06), "hr": Vector3(-0.29, 0.84, 0.06), "er": Vector3(-0.6, -1, -0.4), "pr": Vector3.ZERO, "dr": Vector3.ZERO, "chest": Vector3(0.10, 0, 0), "head": Vector3(0.18, 0, 0)}, easy)
	acts["stretch"] = _slung(ease, [[0.0, easy], [0.8, fists], [0.8, up], [0.8, _p({"chest": Vector3(-0.17, 0.05, 0.10), "head": Vector3(-0.28, 0, 0.08)}, up)], [0.8, _p({"chest": Vector3(-0.15, -0.05, -0.10), "head": Vector3(-0.26, 0, -0.08)}, up)], [0.8, fists], [0.7, hang],
		[0.6, _p({"head": Vector3(0.12, 0.25, 0.30)}, hang)], [0.7, _p({"head": Vector3(0.12, -0.25, -0.30)}, hang)], [0.8, easy]])
	# Zaciera dłonie i chucha w nie.
	var rub := _p({"hl": Vector3(0.055, 1.17, 0.33), "hr": Vector3(-0.055, 1.13, 0.33), "el": Vector3(1, -0.7, -0.1), "er": Vector3(-1, -0.7, -0.1), "pl": Vector3(-1, 0, 0), "pr": Vector3(1, 0, 0), "dl": Vector3(0, 0.4, 1), "dr": Vector3(0, 0.4, 1), "open": 0.95, "head": Vector3(0.24, 0, 0), "chest": Vector3(0.10, 0, 0)}, easy)
	var rub2 := _p({"hl": Vector3(0.055, 1.13, 0.33), "hr": Vector3(-0.055, 1.17, 0.33), "chest": Vector3(0.11, 0.03, 0)}, rub)
	var blow := _p({"hl": Vector3(0.075, 1.45, 0.235), "hr": Vector3(-0.075, 1.45, 0.235), "pl": Vector3(-0.8, 0, -0.6), "dl": Vector3(-0.3, 0.9, 0.1), "pr": Vector3(0.8, 0, -0.6), "dr": Vector3(0.3, 0.9, 0.1), "open": 0.4, "head": Vector3(0.30, 0, 0), "chest": Vector3(0.14, 0, 0)}, rub)
	var rubs: Array = [[0.0, easy], [0.8, rub]]
	for k in 3:
		rubs += [[0.2, rub2], [0.2, rub]]
	rubs += [[0.6, blow], [1.3, blow], [0.6, rub]]
	for k in 4:
		rubs += [[0.19, rub2], [0.19, rub]]
	acts["warm_hands"] = _slung(ease, rubs + [[0.9, easy], [0.4, easy]], {"puff": [3.0]})
	# Zegarek na lewym przegubie.
	var watch := _p({"gl": 0.0, "hl": Vector3(-0.02, 1.20, 0.30), "el": Vector3(1, -0.15, 0.1), "pl": Vector3(0, -1, 0.5), "open": 0.2, "head": Vector3(0.44, 0.02, 0), "chest": Vector3(0.09, 0, 0), "gun": Vector3(0.05, -0.30, -0.08), "aim": Vector3(0.18, -0.85, 0.40)}, ease)
	acts["watch"] = {"keys": _run([[0.0, ease], [0.75, watch], [1.4, watch], [0.5, _p({"head": Vector3(0.0, 0.15, 0)}, watch)], [0.8, ease]])}
	# Drapie się po karku, poprawia pas.
	var one := _p({"gl": 0.0, "gun": Vector3(0.04, -0.28, -0.07), "aim": Vector3(0.18, -0.85, 0.42), "open": 0.7}, ease)
	var nape := _p({"hl": Vector3(0.10, -0.03, -0.09), "sl": 1.0, "el": Vector3(1, 0.1, 0.5), "head": Vector3(0.22, -0.18, 0.08)}, one)
	acts["scratch"] = {"keys": _run([[0.0, ease], [0.8, nape], [0.22, _p({"hl": Vector3(0.10, -0.055, -0.085)}, nape)], [0.2, nape], [0.2, _p({"hl": Vector3(0.10, -0.06, -0.08)}, nape)], [0.22, nape], [1.0, ease]])}
	var belt := _p({"hl": Vector3(0.17, 1.00, 0.14), "el": Vector3(1, -0.2, -0.3), "open": 0.1, "head": Vector3(0.36, 0.15, 0), "chest": Vector3(0.10, 0, 0)}, one)
	acts["belt"] = {"keys": _run([[0.0, ease], [0.7, belt], [0.3, _p({"hl": Vector3(0.17, 1.045, 0.14), "chest": Vector3(0.05, 0.04, 0)}, belt)], [0.3, belt], [0.3, _p({"hl": Vector3(0.18, 1.045, 0.13), "chest": Vector3(0.05, -0.04, 0)}, belt)], [0.9, ease]])}
	# Sprawdza broń: podnosi ją przed siebie, ogląda, dobija magazynek dłonią.
	var raised := _p({"gl": 0.0, "gun": Vector3(0.06, -0.06, 0.05), "aim": Vector3(0.33, 0.21, 0.75), "top": Vector3(-0.21, 1, 0.08), "er": Vector3(-0.52, -1, -0.46), "hl": Vector3(0.05, 1.10, 0.34), "el": Vector3(1, -0.9, 0), "head": Vector3(0.40, 0.18, 0), "chest": Vector3(0.10, 0.05, 0), "open": 0.8, "pl": Vector3(-0.3, 1, 0)}, ease)
	acts["check_gun"] = {"keys": _run([[0.0, ease], [0.8, _p({"gl": 1.0}, raised)], [1.3, _p({"gl": 1.0, "aim": Vector3(0.36, 0.26, 0.72), "top": Vector3(-0.45, 0.9, 0.1)}, raised)], [0.7, _p({"hl": Vector3(0.05, 0.98, 0.32)}, raised)], [0.16, raised], [0.3, _p({"hl": Vector3(0.05, 1.00, 0.32)}, raised)], [0.6, _p({"gl": 1.0}, raised)], [1.0, ease]])}
	# Patrzy w górę za maszyną, osłania oczy.
	var shade := _p({"hl": Vector3(0.07, 0.10, 0.15), "sl": 0.0, "el": Vector3(1, -0.2, 0.3), "pl": Vector3(0, -1, 0), "dl": Vector3(-1, 0.1, 0.1), "open": 1.0, "head": Vector3(-0.34, 0.25, 0), "chest": Vector3(-0.08, 0.10, 0)}, one)
	_near_face(shade)
	acts["sky"] = {"keys": _run([[0.0, ease], [0.8, shade], [1.8, _p({"head": Vector3(-0.34, -0.10, 0), "chest": Vector3(-0.08, -0.08, 0)}, shade)], [1.4, _p({"head": Vector3(-0.28, -0.35, 0), "chest": Vector3(-0.08, -0.20, 0)}, shade)], [0.9, ease]])}


# --- nisko: klęk, siad ---

static func _low(acts: Dictionary, ease: SoldierPose.P, easy: SoldierPose.P, kneel: SoldierPose.P, kneel_slung: SoldierPose.P, sip: SoldierPose.P) -> void:
	# Klękając, cofa prawą nogę i opuszcza się na nią; wstając, wypycha się z lewej.
	var half := {"hips": Vector3(0.02, 0.76, -0.02), "pelvis": Vector3(0.16, 0, 0), "chest": Vector3(0.38, 0, 0), "head": Vector3(0.18, 0, 0), "fl": Vector3(0.15, 0.11, 0.26), "fr": Vector3(-0.14, 0.17, -0.26), "tr": Vector3(0.6, 0, 0), "kr": Vector3(-0.25, -0.2, 1)}
	var down := _p(half, kneel)
	var down_slung := _p(half, kneel_slung)
	down_slung.hr = ACTS.STRAP_R - Vector3(0, 0.22, -0.10)
	kneel = _p(PhotoPoses.POSES.get("kleka", {}), kneel)                      # godot/wzory/kleka.json
	for field: String in ["gun", "aim", "top", "er"]:
		down.set(field, kneel.get(field))
	var still := _p({"head": Vector3(0.05, 0.7, 0), "chest": Vector3(0.20, 0.12, 0)}, kneel)
	acts["rest_knee"] = {"keys": _run([[0.0, ease], [0.55, down], [0.55, kneel], [1.6, still], [1.8, _p({"head": Vector3(0.12, -0.1, 0)}, kneel)], [1.6, _p({"head": Vector3(0.0, -0.75, 0), "chest": Vector3(0.2, -0.12, 0)}, kneel)], [2.4, kneel],
		[0.9, _p({"gl": 0.0, "hl": Vector3(0.20, 0.73, 0.30), "open": 0.9, "head": Vector3(0.45, 0.1, 0), "chest": Vector3(0.34, 0, 0)}, kneel)], [2.6, _p({"gl": 0.0, "hl": Vector3(0.20, 0.73, 0.30), "open": 0.9, "head": Vector3(0.50, -0.1, 0), "chest": Vector3(0.36, 0, 0)}, kneel)], [0.9, kneel], [1.5, still], [0.8, kneel], [0.6, down], [0.7, ease]])}
	sip = _p(PhotoPoses.POSES.get("picie", {}), sip)                          # godot/wzory/picie.json
	var flask := _p({"hl": Vector3(0.27, 0.55, -0.04), "head": Vector3(0.35, 0.5, 0), "chest": Vector3(0.26, 0.08, 0)}, kneel_slung)
	var steps := [[0.0, easy], [0.55, down_slung], [0.55, kneel_slung], [0.6, flask], [0.4, flask], [0.8, _p({"head": Vector3(0.0, 0, 0), "chest": Vector3(0.16, 0, 0)}, sip)], [0.4, sip], [1.6, _p({"head": Vector3(-0.38, 0, 0), "chest": Vector3(0.08, 0, 0)}, sip)], [0.5, _p({"head": Vector3(0.08, 0, 0)}, sip)], [0.7, _p({"head": Vector3(-0.05, 0.3, 0), "hl": Vector3(0.20, 0.72, 0.28), "sl": 0.0, "el": Vector3(1, -0.6, 0)}, sip)],
		[1.2, _p({"head": Vector3(0.0, 0.5, 0), "hl": Vector3(0.20, 0.72, 0.28), "sl": 0.0, "el": Vector3(1, -0.6, 0)}, sip)], [0.8, flask], [0.5, flask], [0.6, kneel_slung], [0.8, down_slung], [0.7, easy]]
	var at := _times(steps)
	acts["drink"] = _slung(ease, steps, {"prop": [at[3] + 0.2, at[12]]})
	# Sznuruje but: na prawym kolanie, obie dłonie przy lewej kostce.
	var lace := _p({"hips": Vector3(0, 0.46, -0.10), "chest": Vector3(1.02, 0.04, 0), "head": Vector3(0.95, 0.05, 0), "hl": Vector3(0.21, 0.28, 0.34), "hr": Vector3(0.09, 0.28, 0.35), "el": Vector3(1, 0.3, 0), "er": Vector3(-1, 0.3, 0.2), "open": 0.3}, kneel_slung)
	var pull := _p({"hl": Vector3(0.27, 0.36, 0.33), "hr": Vector3(0.04, 0.36, 0.34), "chest": Vector3(0.96, 0.02, 0)}, lace)
	var loop := _p({"hl": Vector3(0.17, 0.30, 0.36), "hr": Vector3(0.12, 0.31, 0.35)}, lace)
	acts["boot"] = _slung(ease, [[0.0, easy], [0.55, down_slung], [0.7, lace], [0.5, pull], [0.4, lace], [0.4, loop], [0.4, lace], [0.35, loop], [0.45, pull], [0.3, pull], [0.6, _p({"head": Vector3(0.2, 0.5, 0), "chest": Vector3(0.75, 0, 0)}, lace)], [0.6, _p({"chest": Vector3(0.85, 0, 0)}, lace)], [0.4, pull], [0.8, down_slung], [0.7, easy]])
	# Mapa: staje na jednej nodze, rozkłada kartkę przed brzuchem i porównuje ją z terenem.
	var spread := _p(PhotoPoses.POSES.get("mapa", {}), easy)                  # godot/wzory/mapa.json
	var folded := {"hl": Vector3(0.13, 1.06, 0.27), "hr": Vector3(-0.10, 1.03, 0.30), "pl": Vector3(-1, 0, 0), "pr": Vector3(1, 0, 0), "dl": Vector3(-0.3, 0.2, 1), "dr": Vector3(0.3, 0.2, 1)}
	var gaze: Vector3 = spread.head
	var terrain := _p({"head": Vector3(0.02, 0.30, 0), "chest": spread.chest + Vector3(-0.02, 0.05, 0)}, spread)
	steps = [[0.0, easy], [0.9, _p(folded, spread)], [0.5, _p(folded, spread)], [0.9, spread], [2.2, _p({"head": gaze + Vector3(0.05, -0.18, 0.03)}, spread)], [0.8, terrain], [1.8, _p({"head": Vector3(-0.02, 0.55, 0)}, terrain)], [0.8, spread], [2.4, _p({"head": gaze + Vector3(0.04, 0.10, -0.03)}, spread)],
		[0.8, _p({"head": Vector3(0.0, -0.45, 0), "chest": spread.chest + Vector3(-0.02, -0.06, 0)}, spread)], [1.7, _p({"head": Vector3(0.02, -0.30, 0), "chest": spread.chest + Vector3(-0.02, -0.06, 0)}, spread)], [0.8, spread], [1.8, spread], [0.8, _p(folded, spread)], [0.9, easy]]
	at = _times(steps)
	acts["map"] = _slung(ease, steps, {"prop": [at[3] - 0.05, at[12] + 0.05]})

	# Siad na ziemi: przysiad, lewa dłoń szuka oparcia za plecami, karabin na udach.
	var crouch := _p({"legs": true, "hips": Vector3(0, 0.62, -0.09), "pelvis": Vector3(0.18, 0, 0), "chest": Vector3(0.62, 0, 0), "head": Vector3(0.30, 0, 0), "fl": Vector3(0.17, 0.11, 0.12), "fr": Vector3(-0.17, 0.11, 0.08), "gl": 0.0, "hl": Vector3(0.36, 0.42, -0.20), "el": Vector3(0.7, 0.1, -1), "pl": Vector3(0, -1, 0), "dl": Vector3(0.6, 0, -0.7), "open": 1.0,
		"on_chest": 0.0, "firm": 0.0, "gun": Vector3(-0.17, 0.70, 0.17), "aim": Vector3(0.80, 0.12, 0.6), "top": Vector3(0, 1, -0.2)}, ease)
	var reach := _p({"hips": Vector3(0.02, 0.30, -0.21), "chest": Vector3(0.45, 0.15, -0.34), "fl": Vector3(0.17, 0.11, 0.24), "fr": Vector3(-0.17, 0.11, 0.20), "hl": Vector3(0.34, 0.07, -0.25), "gun": Vector3(-0.15, 0.62, 0.18)}, crouch)
	var sit := _p({"hips": Vector3(0, 0.165, -0.26), "pelvis": Vector3(-0.15, 0, 0), "chest": Vector3(0.18, 0, 0), "head": Vector3(0.10, 0, 0), "fl": Vector3(0.18, 0.11, 0.38), "fr": Vector3(-0.17, 0.11, 0.28), "kl": Vector3(0.45, 1, 0.3), "kr": Vector3(-0.45, 1, 0.3), "hl": Vector3(0.22, 0.56, 0.16), "el": Vector3(1, -0.4, -0.3), "dl": Vector3(-0.2, -0.2, 1), "open": 0.8,
		"pr": Vector3(0.1, -1, 0), "dr": Vector3(0.5, 0, 1), "gun": Vector3(-0.13, 0.475, 0.06), "aim": Vector3(0.88, 0.10, 0.45), "top": Vector3(0, 0.9, 0.5)}, reach)
	sit = _p(PhotoPoses.POSES.get("siedzi", {}), _p({"gun": Vector3(-0.13, 0.42, 0.13)}, sit))                         # po turecku, godot/wzory/siedzi.json
	var back := _p({"pelvis": Vector3(-0.28, 0, 0), "chest": Vector3(-0.08, 0.10, 0), "hl": Vector3(0.36, 0.09, -0.52), "dl": Vector3(0.6, 0, -0.7), "el": Vector3(0.5, 0.2, -1), "head": Vector3(-0.08, 0.2, 0), "fl": Vector3(0.20, 0.10, 0.62), "tl": Vector3.ZERO, "kl": Vector3(0.45, 1, 0.3), "open": 1.0}, sit)
	# Ciężar bierze lewa dłoń: jest na ziemi, zanim siądzie, i wraca tam, zanim się podniesie.
	var prop := _p({"chest": Vector3(0.20, 0.10, 0), "hl": Vector3(0.36, 0.10, -0.40), "el": Vector3(0.7, 0.1, -1), "dl": Vector3(0.6, 0, -0.7), "open": 1.0}, sit)
	var over := _p({"hl": Vector3(0.40, 0.44, 0.02), "open": 0.8}, sit)                  # dłoń omija udo górą
	var tuck_in := _p({"hips": Vector3(0, 0.16, -0.22), "fl": Vector3(0.17, 0.11, 0.18), "fr": Vector3(-0.17, 0.11, 0.14), "tl": Vector3.ZERO, "tr": Vector3.ZERO, "chest": Vector3(0.42, 0.12, -0.25), "hl": Vector3(0.35, 0.09, -0.32)}, prop)
	var get_down := [[0.0, ease], [0.8, crouch], [0.7, reach], [0.5, prop], [0.35, over], [0.35, sit]]
	var get_up := [[0.3, over], [0.4, prop], [0.45, tuck_in], [0.45, reach], [0.7, crouch], [0.9, ease]]
	acts["sit_rest"] = {"keys": _run(get_down + [[1.2, sit], [0.5, over], [0.7, back], [2.6, _p({"head": Vector3(-0.12, 0.5, 0)}, back)], [2.8, _p({"head": Vector3(-0.02, -0.35, 0)}, back)], [2.4, _p({"head": Vector3(-0.28, 0.0, 0)}, back)], [2.2, back], [0.7, over], [0.5, sit], [2.0, _p({"head": Vector3(0.42, 0.1, 0), "chest": Vector3(0.28, 0, 0)}, sit)], [2.4, _p({"head": Vector3(0.05, -0.5, 0)}, sit)], [1.0, sit]] + get_up)}
	# Je z puszki łyżką; puszka w prawej dłoni, karabin oparty na udach.
	var lap := _p({"gr": 0.0, "gun": Vector3(-0.02, 0.36, 0.10), "aim": Vector3(1, 0.04, 0.10), "top": Vector3(0, 0.6, 1), "firm": 1.0, "hr": Vector3(-0.15, 0.60, 0.16), "er": Vector3(-1, -0.6, -0.3), "pr": Vector3(1, 0, 0), "dr": Vector3(0.3, 0.2, 1), "chest": Vector3(0.34, 0, 0), "head": Vector3(0.38, -0.05, 0), "open": 0.25}, sit)
	var dip := _p({"hl": Vector3(0.17, 0.70, 0.22), "el": Vector3(1, -0.2, -0.1), "pl": Vector3(-0.7, -0.6, -0.2), "dl": Vector3(-0.8, -0.1, 0.3)}, lap)
	var stir := _p({"hl": Vector3(0.155, 0.675, 0.225)}, dip)
	var bite := _near_face(_p({"hl": Vector3(0.16, -0.125, 0.135), "el": Vector3(1, -0.6, 0.1), "pl": Vector3(-0.3, -0.2, -1), "dl": Vector3(-0.9, 0.4, -0.1), "head": Vector3(0.22, 0, 0), "chest": Vector3(0.36, 0, 0)}, lap))
	var chew := _p({"hl": Vector3(0.23, 0.63, 0.24), "head": Vector3(0.08, 0.25, 0)}, dip)
	var meal: Array = [[1.0, lap], [0.7, dip]]
	for k in 4:
		meal += [[0.3, stir], [0.3, dip], [0.65, bite], [0.25, bite], [0.65, _p({"head": Vector3(0.10, 0.35 - 0.25 * k, 0)}, chew)], [1.5, _p({"head": Vector3(0.05, 0.45 - 0.3 * k, 0)}, chew)], [0.6, dip]]
	steps = get_down + meal + [[0.6, lap], [0.8, sit]] + get_up
	at = _times(steps)
	acts["eat"] = {"keys": _run(steps), "prop": [at[6], at[steps.size() - 7]]}
	# Drzemka na siedząco: głowa opada, człowiek budzi się szarpnięciem i rozgląda.
	var nod := _p({"head": Vector3(0.62, 0.05, 0.10), "chest": Vector3(0.34, 0, 0)}, sit)
	acts["doze"] = {"keys": _run(get_down + [[1.4, sit], [2.6, _p({"head": Vector3(0.32, 0, 0.03)}, sit)], [0.9, _p({"head": Vector3(0.20, 0, 0)}, sit)], [2.8, nod], [4.5, _p({"head": Vector3(0.66, 0.05, 0.13), "chest": Vector3(0.36, 0, 0.02)}, nod)], [3.5, nod], [0.22, _p({"head": Vector3(-0.05, 0.2, 0), "chest": Vector3(0.10, 0, 0)}, sit)], [0.7, _p({"head": Vector3(0.05, 0.65, 0)}, sit)], [1.0, _p({"head": Vector3(0.05, -0.55, 0)}, sit)], [1.2, sit]] + get_up)}
