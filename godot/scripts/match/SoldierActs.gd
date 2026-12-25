extends RefCounted
## Biblioteka ruchów dla SoldierPose. Pozy w układzie ciała człowieka 1,80 m; opis pól w SoldierPose.P.

const HELMET_L := Vector3(0.12, 0.20, 0.02)      # dłoń na hełmie z góry
const THROW_S := 0.72
## Karabin na plecach lufą w dół, w drodze na plecy i z powrotem omija bok, a nie tułów.
const SLUNG := {"butt": 0.0, "bl": 0.0, "br": 0.0, "gl": 0.0, "gr": 0.0, "on_chest": 1.0, "gun": Vector3(0.13, -0.10, -0.50), "aim": Vector3(0.40, -1, 0), "top": Vector3(0, 0, -1)}
const PAST_SIDE := {"butt": 0.0, "bl": 0.0, "br": 0.0, "gl": 0.0, "gr": 1.0, "firm": 0.0, "on_chest": 1.0, "gun": Vector3(-0.53, -0.13, -0.40), "aim": Vector3(-0.12, -1, 0.05), "top": Vector3(-1, 0, 0)}
const SLING_S := 1.0
const STRAP_R := Vector3(-0.15, 1.27, 0.15)     # prawa dłoń na pasie karabinu
const NAPE_L := Vector3(0.08, 0.10, -0.13)       # dłonie splecione z tyłu głowy
const NAPE_R := Vector3(-0.08, 0.08, -0.13)


static func _leaning(hidden: SoldierPose.P, out: SoldierPose.P) -> Dictionary:
	return {"keys": [[0.0, hidden], [1.6, hidden], [2.1, out], [3.2, _p({"head": Vector3(0, 0.25, 0)}, out)], [4.6, out], [5.0, hidden], [6.6, hidden]], "loop": 0.0}


static func _p(values: Dictionary, base: SoldierPose.P = null) -> SoldierPose.P:
	return SoldierPose.P.new(values, base)


static func fill(acts: Dictionary) -> void:
	# --- strach ---
	var duck := _p({"hips": Vector3(0, 0.50, -0.12), "pelvis": Vector3(0.45, 0, 0), "chest": Vector3(0.95, 0.12, 0), "head": Vector3(1.05, 0, 0),
		"fl": Vector3(0.16, 0.11, 0.24), "fr": Vector3(-0.14, 0.15, -0.26), "tr": Vector3(0.7, 0, 0),
		"hl": HELMET_L, "sl": 1.0, "el": Vector3(1.0, -0.7, 0.5), "open": 1.0,
		"gun": Vector3(0.02, -0.14, -0.06), "aim": Vector3(0.75, -0.35, 0.55)})
	acts["duck"] = {"keys": [[0.0, duck], [0.55, duck], [0.95, _p({"hips": Vector3(0, 0.56, -0.10), "chest": Vector3(0.70, -0.25, 0), "head": Vector3(0.25, -0.35, 0)}, duck)], [1.4, duck]], "loop": 0.55}

	var flat := _p({"hips": Vector3(0, 0.15, -0.18), "pelvis": Vector3(1.50, 0, 0), "chest": Vector3(1.55, 0, 0), "head": Vector3(1.50, 0, 0),
		"fl": Vector3(0.18, 0.10, -1.04), "fr": Vector3(-0.36, 0.10, -0.86), "tl": Vector3(1.75, 0.5, 0), "tr": Vector3(1.75, -0.5, 0),
		"kl": Vector3(0.4, -1, 0), "kr": Vector3(-1, -0.6, 0.2),
		"hl": NAPE_L, "hr": NAPE_R, "sl": 1.0, "sr": 1.0, "gr": 0.0, "el": Vector3(1, -0.1, 0.35), "er": Vector3(-1, -0.1, 0.35), "open": 1.0,
		"on_chest": 0.0, "gun": Vector3(-0.42, 0.06, 0.55), "aim": Vector3(0.12, 0, 1), "top": Vector3(-1, 0.12, 0)})
	var flat2 := _p({"chest": Vector3(1.50, 0.05, 0), "head": Vector3(1.42, 0.12, 0), "hl": NAPE_L + Vector3(0.02, 0.03, 0)}, flat)
	acts["cower"] = {"keys": [[0.0, flat], [0.7, flat2], [1.5, flat], [2.1, _p({"head": Vector3(1.50, -0.12, 0)}, flat)], [3.0, flat]], "loop": 0.0}

	var lying := _p({"hips": Vector3(0, 0.17, -0.18), "pelvis": Vector3(1.45, 0, 0), "chest": Vector3(1.32, 0, 0), "head": Vector3(0.95, 0, 0), "gl": 1.0, "gr": 1.0, "sl": 0.0, "sr": 0.0, "el": Vector3(1, -0.5, 0.1), "er": Vector3(-1, -0.5, 0.1),
		"on_chest": 0.0, "gun": Vector3(-0.06, 0.20, 0.62), "aim": Vector3(0.05, 0, 1), "top": Vector3(0, 1, 0)}, flat)
	var peek := _p({"chest": Vector3(1.05, 0, 0), "head": Vector3(0.10, 0.25, 0), "gun": Vector3(-0.06, 0.24, 0.60)}, lying)
	acts["prone_nervous"] = {"keys": [[0.0, lying], [1.6, lying], [1.95, peek], [2.4, _p({"head": Vector3(0.08, -0.35, 0)}, peek)], [2.9, _p({"head": Vector3(0.10, 0.1, 0)}, peek)],
		[3.15, lying], [4.6, _p({"head": Vector3(1.05, 0.1, 0)}, lying)]], "loop": 0.0}

	var curl := _p({"hips": Vector3(0.18, 0.17, -0.10), "pelvis": Vector3(0, 0.25, 1.52), "chest": Vector3(0, 0.85, 1.50), "head": Vector3(0, 1.45, 1.42),
		"fl": Vector3(0.36, 0.23, 0.16), "fr": Vector3(0.34, 0.09, 0.05), "tl": Vector3(0, 0.6, 1.5), "tr": Vector3(0, 0.6, 1.5),
		"kl": Vector3(-1, 0.1, 0.8), "kr": Vector3(-1, -0.1, 0.8),
		"hl": Vector3(0.09, 0.12, -0.02), "hr": Vector3(-0.09, 0.10, 0.02), "sl": 1.0, "sr": 1.0, "gr": 0.0, "el": Vector3(0.5, 0.35, 1), "er": Vector3(0.5, -0.2, 1), "open": 1.0,
		"on_chest": 0.0, "gun": Vector3(-0.30, 0.06, 0.95), "aim": Vector3(0.8, 0, 0.5), "top": Vector3(0.5, 0.1, -0.8)})
	var rock := _p({"pelvis": Vector3(0, 0.33, 1.38), "chest": Vector3(0, 0.98, 1.36), "head": Vector3(0, 1.58, 1.30), "hips": Vector3(0.18, 0.18, -0.07)}, curl)
	acts["panic"] = {"keys": [[0.0, curl], [0.55, rock], [1.1, curl], [1.6, rock], [2.3, curl], [3.4, _p({"chest": Vector3(0, 0.80, 1.52)}, curl)], [3.9, curl]], "loop": 0.0}

	# Ranny: ugięcie, na bok, dłonie na brzuchu, zwijanie z bólu, coraz spokojniej.
	var hurt := _p({"sl": 0.0, "sr": 0.0, "head": Vector3(0, 0.95, 1.45), "hl": Vector3(0.0, 0.28, 0.22), "hr": Vector3(-0.02, 0.14, 0.22), "er": Vector3(-0.2, -0.3, 1), "chest": Vector3(0, 0.50, 1.50)}, curl)
	var writhe := _p({"head": Vector3(0, 0.45, 1.55), "chest": Vector3(0, 0.25, 1.45), "pelvis": Vector3(0, 0.10, 1.50), "fl": Vector3(0.58, 0.22, -0.02), "hl": Vector3(0.0, 0.29, 0.21)}, hurt)
	var knees := _p({"hips": Vector3(0, 0.50, 0), "pelvis": Vector3(0.2, 0, 0.1), "chest": Vector3(0.8, 0, 0.15), "head": Vector3(0.9, 0, 0), "fl": Vector3(0.15, 0.13, -0.42), "fr": Vector3(-0.15, 0.13, -0.42), "tl": Vector3(0.95, 0, 0), "tr": Vector3(0.95, 0, 0),
		"kl": Vector3(0.1, -1.0, 0.7), "kr": Vector3(-0.1, -1.0, 0.7), "gr": 0.0, "hl": Vector3(0.06, 0.72, 0.22), "hr": Vector3(-0.06, 0.76, 0.22), "on_chest": 0.0, "gun": Vector3(-0.30, 0.30, 0.60), "aim": Vector3(0.8, -0.3, 0.5), "top": Vector3(0.5, 0.1, -0.8)})
	var tip := _p({"hips": Vector3(0.10, 0.42, -0.04), "pelvis": Vector3(0.1, 0.12, 0.75), "chest": Vector3(0.45, 0.25, 0.8), "head": Vector3(0.5, 0.45, 0.8), "fl": Vector3(0.44, 0.20, -0.20), "fr": Vector3(0.30, 0.10, -0.34), "kl": Vector3(-0.2, 0.9, 1), "kr": Vector3(-0.2, 0.7, 1), "hl": Vector3(0.10, 0.50, 0.24), "hr": Vector3(0.0, 0.46, 0.24)}, hurt)
	acts["hurt"] = {"keys": [[0.0, knees], [0.45, knees], [0.75, tip], [1.05, hurt], [1.8, writhe], [2.6, hurt], [3.7, writhe], [4.6, hurt], [6.2, _p({"head": Vector3(0, 1.1, 1.45)}, hurt)], [7.5, hurt]]}

	# Ciągnięty na plecach: barki w górze, nogi bezwładnie za nim.
	var limp := _p({"hips": Vector3(0, 0.15, 0.10), "pelvis": Vector3(-1.45, 0, 0), "chest": Vector3(-1.05, 0, 0), "head": Vector3(-0.75, 0.25, 0), "fl": Vector3(0.16, 0.08, 0.95), "fr": Vector3(-0.12, 0.08, 0.92), "kl": Vector3(0.2, 1, 0), "kr": Vector3(-0.2, 1, 0), "tl": Vector3(-0.9, 0, 0), "tr": Vector3(-0.9, 0, 0),
		"sl": 0.0, "sr": 0.0, "hl": Vector3(0.06, 0.34, 0.06), "hr": Vector3(-0.42, 0.10, 0.10), "on_chest": 0.0, "gun": Vector3(0.05, 0.34, 0.20), "aim": Vector3(0.15, -0.10, 1), "top": Vector3(1, 0.2, 0)}, knees)
	acts["dragged"] = {"keys": [[0.0, limp], [0.7, _p({"head": Vector3(-0.70, -0.25, 0), "fr": Vector3(-0.14, 0.12, 0.88)}, limp)], [1.4, limp]], "loop": 0.0}

	# Rzut na ziemię: z biegu wyciągnięte ręce, uderzenie, szybkie skulenie głowy.
	var stoop := _p({"hips": Vector3(0, 0.72, 0.10), "pelvis": Vector3(0.7, 0, 0), "chest": Vector3(1.1, 0, 0), "head": Vector3(0.5, 0, 0),
		"fl": Vector3(0.14, 0.11, 0.30), "fr": Vector3(-0.14, 0.18, -0.50), "tr": Vector3(0.8, 0, 0), "hl": Vector3(0.25, 0.42, 0.75), "open": 1.0,
		"on_chest": 0.0, "gun": Vector3(-0.18, 0.55, 0.58), "aim": Vector3(0.10, -0.05, 1), "top": Vector3(0, 1, 0)})
	var fly := _p({"hips": Vector3(0, 0.38, 0.0), "pelvis": Vector3(1.35, 0, 0), "chest": Vector3(1.25, 0, 0), "head": Vector3(0.6, 0, 0),
		"fl": Vector3(0.18, 0.26, -0.80), "fr": Vector3(-0.18, 0.34, -0.85), "tl": Vector3(1.7, 0, 0), "tr": Vector3(1.7, 0, 0),
		"hl": Vector3(0.28, 0.12, 0.72), "gun": Vector3(-0.22, 0.24, 0.72)}, stoop)
	acts["dive"] = {"keys": [[0.0, stoop], [0.28, fly], [0.46, _p({"head": Vector3(1.2, 0, 0)}, lying)], [0.9, lying]]}

	acts["lying"] = {"keys": [[0.0, lying], [1.0, lying]], "loop": 0.0}
	# Zmiana magazynka na leżąco: przechył na bok, lewa dłoń do ładownicy i z powrotem.
	var side := _p({"pelvis": Vector3(1.42, 0, 0.30), "chest": Vector3(1.20, 0, 0.35), "head": Vector3(0.95, 0.2, 0.1), "gun": Vector3(-0.05, 0.24, 0.50), "aim": Vector3(0.3, 0.15, 1), "top": Vector3(-0.7, 0.7, 0)}, lying)
	acts["prone_reload"] = {"keys": [[0.0, lying], [0.45, side], [0.9, _p({"gl": 0.0, "hl": Vector3(0.24, 0.12, 0.05), "el": Vector3(1, 0.4, 0)}, side)], [1.35, _p({"gl": 0.0, "hl": Vector3(0.24, 0.12, 0.05), "el": Vector3(1, 0.4, 0)}, side)],
		[1.8, _p({"gl": 0.0, "hl": Vector3(0.06, 0.13, 0.52), "el": Vector3(1, 0.2, 0)}, side)], [2.05, _p({"gl": 0.0, "hl": Vector3(0.05, 0.17, 0.53), "el": Vector3(1, 0.2, 0)}, side)], [2.5, lying]]}

	# Czołganie: noga podciągnięta bokiem, łokcie na zmianę, broń w dłoniach przed twarzą.
	var c1 := _p({"hips": Vector3(0.02, 0.22, -0.18), "pelvis": Vector3(1.42, 0.18, 0), "chest": Vector3(1.18, -0.16, 0.10), "head": Vector3(0.45, -0.05, 0),
		"fr": Vector3(-0.42, 0.10, -0.52), "fl": Vector3(0.16, 0.10, -1.02), "kr": Vector3(-1, -0.2, 0.5), "gl": 1.0,
		"gun": Vector3(-0.13, 0.22, 0.60), "aim": Vector3(1, 0.05, 0.25), "top": Vector3(0, 0.75, -0.6),
		"el": Vector3(1, -0.8, 0.1), "er": Vector3(-0.9, -0.9, -0.3)}, lying)
	var c2 := _p({"hips": Vector3(-0.02, 0.22, -0.18), "pelvis": Vector3(1.42, -0.18, 0), "chest": Vector3(1.18, 0.16, -0.10), "head": Vector3(0.45, 0.05, 0),
		"fl": Vector3(0.42, 0.10, -0.52), "fr": Vector3(-0.16, 0.10, -1.02), "kl": Vector3(1, -0.2, 0.5), "kr": Vector3(-0.8, -1, 0),
		"aim": Vector3(1, 0.05, -0.05), "gun": Vector3(-0.13, 0.22, 0.66)}, c1)
	acts["crawl"] = {"keys": [[0.0, c1], [0.75, c2], [1.5, c1]], "loop": 0.0}

	# Trafiony na leżąco albo skulony: zwiotczenie, bez wstawania.
	acts["dead_prone"] = {"keys": [[0.0, lying], [0.18, _p({"chest": Vector3(1.40, 0.15, 0.1), "head": Vector3(1.25, 0.2, 0)}, lying)], [0.36, _p({"chest": Vector3(1.44, 0.12, 0.05), "head": Vector3(1.35, 0.30, 0), "gr": 0.0, "hr": Vector3(-0.42, 0.22, 0.30), "er": Vector3(-1, 1.2, 0.2)}, lying)],
		[0.6, _p({"hips": Vector3(0.03, 0.13, -0.18), "pelvis": Vector3(1.50, 0.12, 0), "chest": Vector3(1.57, 0.10, 0), "head": Vector3(1.50, 0.75, 0), "hl": Vector3(0.56, 0.07, 0.30), "hr": Vector3(-0.50, 0.15, 0.16),
			"sl": 0.0, "sr": 0.0, "gl": 0.0, "gr": 0.0, "el": Vector3(1, 0, -0.3), "er": Vector3(-1, 0.9, 0.3), "fl": Vector3(0.30, 0.09, -0.98), "gun": Vector3(-0.38, 0.05, 0.62), "aim": Vector3(0.5, 0, 1), "top": Vector3(-1, 0.1, 0.5)}, lying)]]}
	acts["dead_curled"] = {"keys": [[0.0, curl], [0.2, rock], [0.8, _p({"chest": Vector3(0, 0.55, 1.62), "head": Vector3(0, 0.9, 1.75), "hips": Vector3(0.18, 0.15, -0.10), "sl": 0.0, "sr": 0.0,
		"hl": Vector3(-0.30, 0.10, 0.52), "hr": Vector3(-0.52, 0.06, 0.48), "el": Vector3(0, 0.5, 1), "er": Vector3(0.5, 0.35, 1), "fl": Vector3(0.42, 0.16, 0.05), "fr": Vector3(0.48, 0.08, -0.05)}, curl)]]}

	# Skulony bieg pod ogniem, broń nisko w obu dłoniach.
	var scurry := _p({"legs": false, "drop": 0.17, "chest": Vector3(0.72, 0, 0), "head": Vector3(0.20, 0, 0), "gl": 1.0,
		"gun": Vector3(0, -0.20, -0.12), "aim": Vector3(0.85, -0.15, 0.45), "top": Vector3(0, 0.9, 0.3)})
	acts["scurry"] = {"keys": [[0.0, scurry], [1.0, scurry]], "loop": 0.0}

	# --- osłona ---
	var lean_back := _p({"hips": Vector3(0, 0.90, 0.02), "pelvis": Vector3(-0.10, 0, 0), "chest": Vector3(-0.04, 0, 0), "head": Vector3(0, 0, 0), "gl": 1.0,
		"fl": Vector3(0.14, 0.11, 0.30), "fr": Vector3(-0.13, 0.11, 0.16), "gun": Vector3(0.02, -0.12, -0.12), "aim": Vector3(0.55, 0.8, 0.25), "top": Vector3(-0.4, 0.3, -0.9)})
	acts["wall_back"] = {"keys": [[0.0, lean_back], [1.3, _p({"head": Vector3(0, 1.0, 0), "chest": Vector3(-0.04, 0.12, 0)}, lean_back)], [2.6, _p({"head": Vector3(0, 0.9, 0)}, lean_back)],
		[3.3, _p({"head": Vector3(0.2, 0, 0)}, lean_back)], [4.6, _p({"head": Vector3(0, -0.9, 0), "chest": Vector3(-0.04, -0.12, 0)}, lean_back)], [6.0, lean_back]], "loop": 0.0}
	# Skulony tyłem do muru, broń pionowo między kolanami; głowa odwraca się ku osłonie.
	var sit := _p({"hips": Vector3(0, 0.15, -0.05), "pelvis": Vector3(-0.22, 0, 0), "chest": Vector3(-0.08, 0, 0), "head": Vector3(0.12, 0, 0),
		"fl": Vector3(0.17, 0.11, 0.48), "fr": Vector3(-0.15, 0.11, 0.40), "kl": Vector3(0.25, 1, 0.3), "kr": Vector3(-0.25, 1, 0.3), "gl": 1.0,
		"on_chest": 0.0, "gun": Vector3(-0.03, 0.40, 0.33), "aim": Vector3(0.06, 1, -0.05), "top": Vector3(0, 0.1, -1), "open": 0.1, "butt": 1.0})
	SoldierPose.on_barrel(sit, 1, 0.30, Vector3(-1, 0, -0.4))
	SoldierPose.on_barrel(sit, 0, 0.42, Vector3(1, 0, -0.4))
	acts["cover_sit"] = {"keys": [[0.0, sit], [1.4, _p({"head": Vector3(0.05, 0.7, 0), "chest": Vector3(-0.06, 0.12, 0)}, sit)], [2.3, _p({"head": Vector3(0.1, 0.6, 0)}, sit)],
		[3.0, _p({"head": Vector3(0.35, 0, 0)}, sit)], [4.2, _p({"head": Vector3(0.05, -0.75, 0), "chest": Vector3(-0.06, -0.10, 0)}, sit)], [5.4, sit]], "loop": 0.0}
	acts["cover_sit_low"] = {"keys": [[0.0, _p({"chest": Vector3(0.55, 0, 0), "head": Vector3(0.95, 0, 0), "hl": HELMET_L, "sl": 1.0, "bl": 0.0, "pl": Vector3.ZERO, "dl": Vector3.ZERO, "el": Vector3(1, -0.7, 0.5), "open": 0.5}, sit)],
		[0.8, _p({"chest": Vector3(0.60, 0, 0), "head": Vector3(1.02, 0.1, 0), "hl": HELMET_L, "sl": 1.0, "bl": 0.0, "pl": Vector3.ZERO, "dl": Vector3.ZERO, "el": Vector3(1, -0.7, 0.5), "open": 0.5}, sit)],
		[1.6, _p({"chest": Vector3(0.55, 0, 0), "head": Vector3(0.95, 0, 0), "hl": HELMET_L, "sl": 1.0, "bl": 0.0, "pl": Vector3.ZERO, "dl": Vector3.ZERO, "el": Vector3(1, -0.7, 0.5), "open": 0.5}, sit)]], "loop": 0.0}

	# Na kolanach za niską osłoną: skulony, wychyla się, celuje i znów się chowa.
	var tuck := _p({"hips": Vector3(0, 0.42, -0.14), "pelvis": Vector3(0.30, 0, 0), "chest": Vector3(0.75, -0.15, 0), "head": Vector3(0.55, 0, 0), "gl": 1.0,
		"fl": Vector3(0.17, 0.11, 0.22), "fr": Vector3(-0.15, 0.13, -0.34), "tr": Vector3(0.9, 0, 0), "kr": Vector3(-0.25, -0.6, 1),
		"gun": Vector3(-0.02, -0.16, -0.10), "aim": Vector3(0.55, 0.55, 0.60), "top": Vector3(-0.2, 0.6, -0.5)})
	var rise := _p({"hips": Vector3(0, 0.66, -0.05), "pelvis": Vector3(0.12, 0, 0), "chest": Vector3(0.22, -0.25, 0), "head": Vector3(0.05, 0, 0),
		"gun": Vector3(0, -0.02, 0), "aim": Vector3(0.10, -0.12, 1), "top": Vector3(0, 1, 0.1)}, tuck)
	acts["cover_peek"] = {"keys": [[0.0, tuck], [1.5, _p({"head": Vector3(0.45, 0.25, 0)}, tuck)], [2.4, tuck], [2.75, rise], [3.4, _p({"head": Vector3(0.05, 0.3, 0)}, rise)],
		[4.2, _p({"head": Vector3(0.05, -0.3, 0)}, rise)], [4.9, rise], [5.15, tuck], [6.0, tuck]], "loop": 0.0}

	# Przy końcu ściany: schowany bokiem, wychyla się na `hand` (+1 = lewo), celuje, wraca.
	for hand: float in [1.0, -1.0]:
		var hidden := _p({"hips": Vector3(-0.10 * hand, 0.90, -0.05), "fl": Vector3(0.17, 0.11, 0.10), "fr": Vector3(-0.17, 0.11, -0.14), "chest": Vector3(0.20, 0, 0), "head": Vector3(0.05, 0.3 * hand, 0), "gl": 1.0,
			"gun": Vector3(0.04, -0.26, -0.08), "aim": Vector3(0.18, -0.80, 0.44), "top": Vector3(-0.02, 0.8, 0.5), "er": Vector3(-0.5, -1, -0.5)})
		var out := _p({"hips": Vector3(0.16 * hand, 0.86, 0.02), "fl": Vector3(0.36 if hand > 0.0 else 0.10, 0.11, 0.12), "fr": Vector3(-0.10 if hand > 0.0 else -0.36, 0.11, -0.10), "chest": Vector3(0.15, -0.25, -0.38 * hand), "head": Vector3(0, 0, 0.2 * hand),
			"gun": Vector3(0, -0.02, 0), "aim": Vector3(0, -0.02, 1), "top": Vector3(0.3 * hand, 1, 0)}, hidden)
		var name := "l" if hand > 0.0 else "r"
		acts["lean_" + name] = _leaning(hidden, out)
		var low := _p({"hips": Vector3(-0.08 * hand, 0.50, -0.08), "pelvis": Vector3(0.10, 0, 0), "chest": Vector3(0.35, 0, 0)}, _p({"gun": Vector3(0, -0.20, -0.08), "aim": Vector3(0.45, 0.6, 0.5)}, tuck))
		acts["lean_low_" + name] = _leaning(low, _p({"hips": Vector3(0.12 * hand, 0.52, -0.02), "chest": Vector3(0.20, -0.25, -0.42 * hand), "head": Vector3(0, 0, 0.2 * hand), "gun": Vector3(0, -0.02, 0), "aim": Vector3(0, -0.02, 1), "top": Vector3(0.3 * hand, 1, 0)}, low))

	# --- postój: drobne czynności, po których człowiek wraca do klipu ---
	var ease := _p({"legs": false, "chest": Vector3(0.05, 0, 0), "head": Vector3(0.05, 0, 0), "gl": 1.0, "gun": Vector3(0.04, -0.26, -0.08), "aim": Vector3(0.18, -0.80, 0.44), "top": Vector3(-0.02, 0.8, 0.5), "er": Vector3(-0.5, -1, -0.5)})
	ease = _p(PhotoPoses.POSES.get("stoi_z_bronia", {}), ease)              # godot/wzory/stoi_z_bronia.json
	acts["scan"] = {"keys": [[0.0, ease], [0.9, _p({"head": Vector3(0, 0.85, 0), "chest": Vector3(0.04, 0.25, 0)}, ease)], [2.4, _p({"head": Vector3(-0.05, 0.6, 0), "chest": Vector3(0.04, 0.2, 0)}, ease)],
		[3.4, _p({"head": Vector3(0, -0.8, 0), "chest": Vector3(0.04, -0.22, 0)}, ease)], [5.0, _p({"head": Vector3(0.05, -0.5, 0), "chest": Vector3(0.04, -0.15, 0)}, ease)], [6.0, ease]]}
	# Broń na plecach: postój z dłonią na pasie, kolejka do pojazdu, marsz i bieg z wymachem rąk.
	var easy := _p({"hr": STRAP_R, "er": Vector3(-0.8, -1, 0), "pr": Vector3(0.35, 0, -1), "dr": Vector3(0.6, 0.8, 0), "hl": Vector3(0.27, 0.84, 0.08), "open": 0.8}, _p(SLUNG, ease))
	acts["wait"] = _slinging(ease, [[0.0, easy], [1.5, _p({"head": Vector3(0.1, 0.25, 0)}, easy)], [3.0, easy]])
	acts["slung_stand"] = _slinging(ease, [[0.0, easy], [2.2, _p({"head": Vector3(0.05, 0.6, 0), "chest": Vector3(0.04, 0.12, 0)}, easy)], [4.6, _p({"head": Vector3(0.12, 0.1, 0)}, easy)],
		[6.8, _p({"head": Vector3(0.02, -0.6, 0), "chest": Vector3(0.04, -0.12, 0)}, easy)], [9.0, easy]])
	var march := _p({"chest": Vector3(0.09, 0, 0), "head": Vector3(0.04, 0, 0), "swing": 0.55, "hr": Vector3(-0.27, 0.86, 0.08)}, easy)
	acts["slung_walk"] = _slinging(ease, [[0.0, march], [1.0, march]])
	var jog := _p({"chest": Vector3(0.26, 0, 0), "head": Vector3(0.02, 0, 0), "swing": 0.60, "hl": Vector3(0.24, 1.08, 0.22), "hr": Vector3(-0.24, 1.08, 0.22), "el": Vector3(0.6, -0.5, -1), "er": Vector3(-0.6, -0.5, -1), "open": 0.3}, easy)
	acts["slung_run"] = _slinging(ease, [[0.0, jog], [1.0, jog]])
	acts["unsling"] = {"keys": [[0.0, easy], [0.52, _p(PAST_SIDE, ease)], [SLING_S, ease]]}
	var one := _p({"gl": 0.0, "gun": Vector3(0.02, -0.25, -0.05), "aim": Vector3(0.45, -0.85, 0.35), "open": 1.0}, ease)
	acts["helmet"] = {"keys": [[0.0, ease], [0.7, _p({"hl": HELMET_L, "sl": 1.0, "el": Vector3(1, -0.7, 0.5), "head": Vector3(0.18, 0, 0)}, one)], [1.0, _p({"hl": HELMET_L + Vector3(0.02, -0.02, 0.02), "sl": 1.0, "el": Vector3(1, -0.7, 0.5), "head": Vector3(0.12, 0.05, 0.10)}, one)],
		[1.35, _p({"hl": HELMET_L, "sl": 1.0, "el": Vector3(1, -0.7, 0.5), "head": Vector3(0.12, -0.05, -0.08)}, one)], [2.2, ease]]}
	acts["wipe"] = {"keys": [[0.0, ease], [0.7, _p({"hl": Vector3(0.10, 0.02, 0.17), "sl": 1.0, "el": Vector3(1, -0.9, 0.6), "head": Vector3(0.22, 0.1, 0)}, one)], [1.2, _p({"hl": Vector3(-0.02, 0.05, 0.19), "sl": 1.0, "el": Vector3(1, -0.7, 0.6), "head": Vector3(0.18, -0.15, 0)}, one)],
		[2.0, ease]]}
	# Lornetka: przy dowódcach i zwiadzie, przedmiot pokazuje SquadLife.
	var glass := _p({"on_chest": 1.0, "legs": false, "chest": Vector3(-0.02, 0, 0), "head": Vector3(0, 0, 0), "gr": 0.0, "hl": Vector3(0.105, -0.045, 0.125), "hr": Vector3(-0.105, -0.045, 0.125), "sl": 1.0, "sr": 1.0, "pl": Vector3(-1, 0, 0), "pr": Vector3(1, 0, 0), "dl": Vector3(-0.35, 0.9, 0.3), "dr": Vector3(0.35, 0.9, 0.3),
		"el": Vector3(0.7, -1, 0.3), "er": Vector3(-0.7, -1, 0.3), "open": 0.4}, _p(SLUNG))
	acts["binoculars"] = {"slung": true, "keys": [[0.0, ease], [0.48, _p(PAST_SIDE, ease)], [1.0, easy], [1.5, glass], [2.8, _p({"head": Vector3(0, 0.35, 0), "chest": Vector3(-0.02, 0.2, 0)}, glass)], [4.8, _p({"head": Vector3(0, -0.4, 0), "chest": Vector3(-0.02, -0.2, 0)}, glass)],
		[6.4, glass], [7.0, easy]], "prop": [1.4, 6.5]}
	var kneel := _p({"hips": Vector3(0, 0.50, -0.06), "pelvis": Vector3(0.08, 0, 0), "chest": Vector3(0.22, 0, 0), "head": Vector3(0.05, 0, 0), "fl": Vector3(0.15, 0.11, 0.30), "fr": Vector3(-0.14, 0.17, -0.33), "tr": Vector3(1.0, 0, 0),
		"kr": Vector3(-0.2, -1, 0.7), "gl": 1.0, "gun": Vector3(0, -0.20, 0.02), "aim": Vector3(0.85, 0.05, 0.4), "top": Vector3(0, 1, 0.2)})
	# Łyk z manierki na kolanie, karabin na plecach.
	var kneel_slung := _p({"hr": Vector3(-0.16, 0.63, 0.20), "er": Vector3(-1, -0.3, -0.2), "pr": Vector3(0, -1, 0), "dr": Vector3(0.1, -0.2, 1), "open": 0.6}, _p(SLUNG, kneel))
	var sip := _p({"gl": 0.0, "hl": Vector3(0.05, -0.06, 0.20), "sl": 1.0, "el": Vector3(1, -0.4, 0.5), "head": Vector3(-0.32, 0, 0), "pl": Vector3(-1, 0, -0.2), "dl": Vector3(-0.3, 0.8, 0.2)}, kneel_slung)
	preload("res://godot/scripts/match/IdleActs.gd").fill(acts, ease, easy, kneel, kneel_slung, sip)
	# Dowódca wskazuje kierunek i daje znak „naprzód”.
	var point_at := _p({"hl": Vector3(0.22, 1.50, 0.62), "el": Vector3(0.6, -0.8, 0), "head": Vector3(0, 0.05, 0), "chest": Vector3(0.05, -0.25, 0)}, one)
	acts["signal"] = {"keys": [[0.0, ease], [0.55, _p({"hl": Vector3(0.34, 1.95, 0.05), "el": Vector3(1, -0.2, 0)}, point_at)], [1.0, _p({"hl": Vector3(0.36, 1.97, 0.02), "el": Vector3(1, -0.2, 0)}, point_at)], [1.4, point_at], [2.3, point_at],
		[2.6, _p({"hl": Vector3(0.38, 1.92, 0.10), "el": Vector3(1, -0.2, 0)}, point_at)], [2.9, point_at], [3.6, ease]]}
	# Rzut granatem lewą ręką spod broni: zamach, wyrzut, odprowadzenie.
	acts["throw"] = {"keys": [[0.0, ease], [0.45, _p({"legs": true, "hips": Vector3(0, 0.90, -0.10), "fl": Vector3(0.16, 0.11, -0.28), "fr": Vector3(-0.14, 0.11, 0.30), "chest": Vector3(-0.18, 0.75, 0), "head": Vector3(0, -0.1, 0), "hl": Vector3(0.48, 1.42, -0.52), "el": Vector3(1, -0.2, -0.2)}, one)],
		[0.72, _p({"legs": true, "hips": Vector3(0, 0.90, 0.08), "fl": Vector3(0.16, 0.13, -0.24), "fr": Vector3(-0.14, 0.11, 0.34), "chest": Vector3(0.25, -0.35, 0), "head": Vector3(0, 0, 0), "hl": Vector3(0.22, 1.85, 0.42), "el": Vector3(1, 0.2, 0)}, one)],
		[1.0, _p({"legs": true, "hips": Vector3(0, 0.86, 0.12), "fl": Vector3(0.16, 0.15, -0.22), "fr": Vector3(-0.14, 0.11, 0.34), "chest": Vector3(0.45, -0.55, 0), "head": Vector3(0, 0, 0), "hl": Vector3(-0.05, 1.05, 0.52), "el": Vector3(1, -0.4, 0)}, one)], [1.7, ease]], "prop": [0.0, THROW_S]}
	# Opatrywanie rannego: na kolanach, karabin na plecach, dłonie na ciele leżącego przed nim.
	var tend := _p({"hips": Vector3(0, 0.46, -0.08), "pelvis": Vector3(0.25, 0, 0), "chest": Vector3(0.85, 0, 0), "head": Vector3(1.0, 0, 0), "fl": Vector3(0.20, 0.13, -0.38), "fr": Vector3(-0.13, 0.13, -0.50), "tl": Vector3(0.95, 0, 0), "tr": Vector3(0.95, 0, 0),
		"kl": Vector3(0.1, -1.0, 0.7), "kr": Vector3(-0.1, -1.0, 0.7), "gl": 0.0, "gr": 0.0, "hl": Vector3(0.12, 0.30, 0.52), "hr": Vector3(-0.10, 0.30, 0.50), "open": 0.8, "pl": Vector3(0, -1, 0), "pr": Vector3(0, -1, 0), "dl": Vector3(-0.2, 0, 1), "dr": Vector3(0.2, 0, 1), "el": Vector3(1, 0, -0.3), "er": Vector3(-1, 0, -0.3),
		"gun": Vector3(0.13, -0.10, -0.50), "aim": Vector3(0.40, -1, 0), "top": Vector3(0, 0, -1)})
	# Wyciąganie rannego: tyłem, zgięty wpół, dłonie na jego szelkach; krok co pół sekundy.
	var haul := _p({"hips": Vector3(0, 0.74, -0.16), "pelvis": Vector3(0.25, 0, 0), "chest": Vector3(0.85, 0, 0), "head": Vector3(0.35, 0, 0), "fl": Vector3(0.15, 0.11, 0.14), "fr": Vector3(-0.15, 0.11, -0.40), "kl": Vector3(0.2, 0.5, 1), "kr": Vector3(-0.2, 0.5, 1), "tl": Vector3.ZERO, "tr": Vector3.ZERO,
		"hl": Vector3(0.17, 0.42, 0.42), "hr": Vector3(-0.17, 0.42, 0.42), "open": 0.0, "pl": Vector3.ZERO, "pr": Vector3.ZERO, "dl": Vector3.ZERO, "dr": Vector3.ZERO}, tend)
	var haul_mid := _p({"hips": Vector3(0, 0.76, -0.16), "fl": Vector3(0.15, 0.22, -0.13), "fr": Vector3(-0.15, 0.11, -0.13)}, haul)
	var haul_other := _p({"fl": Vector3(0.15, 0.11, -0.40), "fr": Vector3(-0.15, 0.11, 0.14), "head": Vector3(0.30, 0.45, 0)}, haul)
	acts["drag"] = {"slung": true, "keys": [[0.0, haul], [0.35, haul_mid], [0.7, haul_other], [1.05, _p({"fl": Vector3(0.15, 0.11, -0.13), "fr": Vector3(-0.15, 0.22, -0.13)}, haul_mid)], [1.4, haul]], "loop": 0.0}
	var press := _p({"hips": Vector3(0, 0.50, -0.02), "chest": Vector3(0.98, 0, 0), "hl": Vector3(0.03, 0.25, 0.54), "hr": Vector3(-0.03, 0.27, 0.54)}, tend)
	var reach_bag := _p({"hr": Vector3(-0.30, 0.42, 0.02), "chest": Vector3(0.70, -0.30, 0), "head": Vector3(0.75, -0.45, 0)}, tend)
	acts["tend"] = {"slung": true, "keys": [[0.0, tend], [0.6, press], [1.0, tend], [1.5, press], [2.0, tend], [2.8, reach_bag], [3.4, reach_bag], [4.1, _p({"hr": Vector3(-0.02, 0.33, 0.42), "hl": Vector3(0.10, 0.30, 0.56)}, tend)], [4.7, _p({"hr": Vector3(-0.16, 0.36, 0.60)}, tend)],
		[5.3, _p({"hr": Vector3(0.02, 0.33, 0.44)}, tend)], [6.0, _p({"head": Vector3(0.05, 0.6, 0), "chest": Vector3(0.6, 0.2, 0)}, tend)], [6.8, tend]], "loop": 0.0}

	# --- transport ---
	var bent := _p({"drop": 0.10, "chest": Vector3(0.55, 0, 0), "head": Vector3(0.10, 0, 0), "hl": HELMET_L, "sl": 1.0, "el": Vector3(1, -0.7, 0.5), "open": 1.0, "hr": Vector3(-0.27, 0.86, 0.32)}, jog)
	acts["rotor_run"] = _slinging(ease, [[0.0, bent], [1.0, bent]])
	acts["ramp_run"] = {"slung": true, "keys": [[0.0, bent], [1.0, bent]], "loop": 0.0}

	var bench := _p({"hips": Vector3(0, 0.45, 0), "pelvis": Vector3(-0.05, 0, 0), "chest": Vector3(0.12, 0, 0), "head": Vector3(0.10, 0, 0), "gl": 1.0,
		"fl": Vector3(0.18, 0.11, 0.48), "fr": Vector3(-0.14, 0.11, 0.32), "kl": Vector3(0.15, 1, 0.5), "kr": Vector3(-0.15, 1, 0.5),
		"on_chest": 0.0, "gun": Vector3(-0.02, 0.48, 0.42), "aim": Vector3(0.03, 1, -0.02), "top": Vector3(0, 0, -1), "open": 0.1, "butt": 1.0})
	_both_on_barrel(bench)
	acts["bench"] = {"keys": [[0.0, bench], [1.7, _p({"head": Vector3(0.12, 0.45, 0), "chest": Vector3(0.14, 0.05, 0)}, bench)], [3.6, _p({"head": Vector3(0.35, 0.1, 0)}, bench)],
		[5.6, _p({"head": Vector3(0.05, -0.5, 0), "chest": Vector3(0.10, -0.06, 0)}, bench)], [7.4, bench]], "loop": 0.0}
	# Przejście pod plandeką: zgięty wpół nad nogami z klipu marszu.
	var stoop_walk := _p({"legs": false, "drop": 0.26, "chest": Vector3(1.15, 0, 0), "head": Vector3(0.50, 0, 0), "hl": Vector3(0.25, 0.62, 0.42), "hr": Vector3(-0.25, 0.62, 0.42), "open": 0.8}, _p(SLUNG))
	acts["stoop"] = {"slung": true, "keys": [[0.0, stoop_walk], [1.0, stoop_walk]], "loop": 0.0}
	# Rura granatnika na plecach zgiętego przebiłaby plandekę: pod nią człowiek niesie ją nisko w prawej ręce.
	var low := {"butt": 0.0, "bl": 0.0, "br": 0.0, "gl": 0.0, "gr": 1.0, "on_chest": 0.0, "gun": Vector3(-0.29, 0.64, 0.30), "aim": Vector3(0, 0, 1), "top": Vector3(0, 1, 0)}
	var stoop_low := _p(low, stoop_walk)
	# Pocisk na plecach amunicyjnego musi leżeć poziomo, żeby zmieścić się pod plandeką.
	var stoop_deep := _p({"drop": 0.34, "chest": Vector3(1.50, 0, 0), "head": Vector3(0.45, 0, 0), "hl": Vector3(0.25, 0.45, 0.48), "hr": Vector3(-0.25, 0.45, 0.48)}, stoop_walk)
	acts["stoop" + Boarding.MISSILE] = {"slung": true, "keys": [[0.0, stoop_deep], [1.0, stoop_deep]], "loop": 0.0}
	acts["stoop" + Boarding.LONG] = {"slung": true, "keys": [[0.0, stoop_low], [1.0, stoop_low]], "loop": 0.0}
	for truck: Array in [["us_m35", 0.28], ["su_gaz", 0.40]]:
		for tube: String in ["", Boarding.LONG, Boarding.MISSILE]:
			var seated: Dictionary = _seated(bench, truck[1], tube == Boarding.LONG)
			acts["bench:" + truck[0] + tube] = seated
			# Siadając, człowiek zdejmuje karabin z pleców i stawia go między kolanami.
			var turning := _p({"hips": Vector3(0, truck[1] + 0.22, 0.14), "chest": Vector3(0.55, 0, 0)}, _p(low if tube == Boarding.LONG else PAST_SIDE, seated.keys[0][1]))
			if tube == Boarding.LONG:                              # odkłada rurę, dłonie idą nad kolanami
				turning.hl = Vector3(0.22, truck[1] + 0.47, 0.46)
				turning.hr = Vector3(-0.20, truck[1] + 0.60, 0.44)
			acts["sit:" + truck[0] + tube] = {"keys": [[0.0, _p({"legs": true, "hips": Vector3(0, 0.62, 0.24), "hl": Vector3(0.30, 0.62, 0.62), "hr": Vector3(-0.34, 0.80, 0.60), "bl": 0.0, "br": 0.0, "pl": Vector3.ZERO, "pr": Vector3.ZERO, "dl": Vector3.ZERO, "dr": Vector3.ZERO, "chest": Vector3(1.30 if tube == Boarding.MISSILE else 0.90, 0, 0)}, _p(low if tube == Boarding.LONG else SLUNG, seated.keys[0][1]))], [0.30, turning], [0.62, seated.keys[0][1]]]}
			if tube == Boarding.LONG:                              # dłoń opada na udo z góry
				acts["sit:" + truck[0] + tube].keys.insert(2, [0.48, _p({"hr": Vector3(-0.20, truck[1] + 0.52, 0.40)}, seated.keys[0][1])])
			acts["rise:" + truck[0] + tube] = _backwards(acts["sit:" + truck[0] + tube])
	for id: String in Boarding.SPECS:
		var spec: Dictionary = Boarding.SPECS[id]
		match String(spec.way):
			"bed": _over_the_gate(acts, id, spec.floor, spec.gate, stoop_walk)
			"hatch": _over_the_gate(acts, id, spec.floor, spec.floor, stoop_walk)
			"door": _through_the_door(acts, id, spec.floor, 0.72 if spec.has("hole") else 0.0)
	var enter := _p({"gun": Vector3(0, -0.25, -0.15), "aim": Vector3(0.3, 0.9, 0.2), "top": Vector3(0, 0.1, -1), "open": 1.0})
	acts["get_in"] = {"keys": [[0.0, _p({"hl": Vector3(0.20, 1.35, 0.50)}, enter)], [0.5, _p({"hips": Vector3(0, 0.92, 0.15), "fl": Vector3(0.12, 0.45, 0.45), "chest": Vector3(0.6, 0, 0), "head": Vector3(0.4, 0, 0), "hl": Vector3(0.22, 1.40, 0.62)}, enter)],
		[1.0, _p({"hips": Vector3(0, 0.80, 0.62), "fl": Vector3(0.12, 0.45, 0.95), "fr": Vector3(-0.12, 0.30, 0.25), "chest": Vector3(0.7, 0, 0), "head": Vector3(0.4, 0, 0), "hl": Vector3(0.22, 1.30, 0.95)}, enter)]]}
	acts["get_out"] = _backwards(acts["get_in"])


## Ruch z bronią na plecach: najpierw przełożenie karabinu bokiem, potem pętla `keys`. `ready` = sekunda, od której już wisi.
static func _slinging(ease: SoldierPose.P, keys: Array) -> Dictionary:
	var all: Array = [[0.0, ease], [0.48, _p(PAST_SIDE, ease)]]
	for key: Array in keys:
		all.append([SLING_S + key[0], key[1]])
	return {"slung": true, "keys": all, "loop": SLING_S, "ready": SLING_S}


static func _both_on_barrel(p: SoldierPose.P) -> void:
	SoldierPose.on_barrel(p, 1, 0.28, Vector3(-1, 0, -0.4))
	SoldierPose.on_barrel(p, 0, 0.39, Vector3(1, 0, -0.4))


static func _seated(bench: SoldierPose.P, seat: float, tube: bool) -> Dictionary:
	# Miednica nad ławką, plecy przy burcie, stopy na podłodze skrzyni.
	var sit := _p({"hips": Vector3(0, seat + 0.11, 0.0), "fl": Vector3(0.17, 0.11, 0.56), "fr": Vector3(-0.13, 0.11, 0.38), "gun": Vector3(-0.02, seat + 0.08, 0.40), "aim": Vector3(0.05, 1, 0.12)}, bench)
	_both_on_barrel(sit)
	if tube:
		# Rura granatnika sięgałaby ponad plandekę: leży na podłodze wzdłuż skrzyni, dłonie na kolanach.
		sit = _p({"gun": Vector3(0, 0.17, 0.74), "aim": Vector3(1, 0, 0), "top": Vector3(0, 1, 0), "butt": 0.0, "gl": 0.0, "gr": 0.0, "bl": 0.0, "br": 0.0, "open": 0.8, "pl": Vector3(0, -1, 0), "pr": Vector3(0, -1, 0), "dl": Vector3(0, -0.2, 1), "dr": Vector3(0, -0.2, 1),
			"hl": Vector3(0.20, seat + 0.29, 0.34), "hr": Vector3(-0.13, seat + 0.37, 0.36)}, sit)
	return {"keys": [[0.0, sit], [1.7, _p({"head": Vector3(0.12, 0.45, 0), "chest": Vector3(0.14, 0.05, 0)}, sit)], [3.6, _p({"head": Vector3(0.45, 0.1, 0), "chest": Vector3(0.22, 0, 0)}, sit)],
		[5.6, _p({"head": Vector3(0.05, -0.5, 0), "chest": Vector3(0.10, -0.06, 0)}, sit)], [7.4, sit]], "loop": 0.0}


static func _backwards(clip: Dictionary) -> Dictionary:
	var keys: Array = []
	var last: float = clip.keys[-1][0]
	for k in range(clip.keys.size() - 1, -1, -1):
		keys.append([last - clip.keys[k][0], clip.keys[k][1]])
	return {"keys": keys}


## Przez burtę: dłonie na krawędzi, noga na zaczepie, podciągnięcie, przerzut nogi, przysiad na podłodze. Burta 0,62 m przed
## człowiekiem, `floor` podłoga, `gate` górna krawędź. Karabin na plecach.
static func _over_the_gate(acts: Dictionary, id: String, floor: float, gate: float, inside: SoldierPose.P) -> void:
	var up := _p({"open": 0.5, "el": Vector3(0.9, -0.8, -0.2), "er": Vector3(-0.9, -0.8, -0.2), "pl": Vector3(0, -1, 0), "pr": Vector3(0, -1, 0), "dl": Vector3(0, 0, 1), "dr": Vector3(0, 0, 1)}, _p(SLUNG))
	var edge := gate + 0.03
	var reach := _p({"hl": Vector3(0.24, edge, 0.56), "hr": Vector3(-0.24, edge, 0.56), "head": Vector3(-0.35, 0, 0), "chest": Vector3(0.05, 0, 0)}, up)
	var foot_up := _p({"hips": Vector3(0, 0.98, 0.12), "fr": Vector3(-0.14, 0.72, 0.40), "kr": Vector3(-0.5, 0.6, 1)}, reach)
	var hang := _p({"hips": Vector3(0.0, maxf(gate - 0.22, 1.35), 0.30), "chest": Vector3(0.45, 0, 0), "head": Vector3(0.1, 0, 0), "fl": Vector3(0.14, 0.98, 0.28), "fr": Vector3(-0.14, 0.76, 0.42), "pelvis": Vector3(0.2, 0, 0)}, reach)
	var over := _p({"hips": Vector3(0.0, gate + 0.30, 0.60), "chest": Vector3(1.30, 0, 0), "head": Vector3(0.75, 0, 0), "pelvis": Vector3(0.8, 0, 0), "fl": Vector3(0.24, gate + 0.14, 0.72), "fr": Vector3(-0.14, gate - 0.45, 0.30), "kl": Vector3(1, 0.6, 0.6),
		"hr": Vector3(-0.24, edge, 0.64), "hl": Vector3(0.26, edge, 0.86)}, reach)
	var landed := _p({"hips": Vector3(0, floor + 0.68, 1.12), "chest": Vector3(1.20, 0, 0), "head": Vector3(0.55, 0, 0), "pelvis": Vector3(0.4, 0, 0), "fl": Vector3(0.14, floor + 0.11, 1.28), "fr": Vector3(-0.14, floor + 0.11, 0.95), "hl": Vector3(0.28, floor + 0.62, 1.45), "hr": Vector3(-0.28, floor + 0.62, 1.40)}, up)
	acts["climb:" + id] = {"keys": [[0.0, reach], [0.40, foot_up], [0.85, hang], [1.30, over], [1.75, landed], [2.0, landed]]}
	# Z rurą: przekłada ją przez burtę w prawej ręce i wsuwa przed siebie, pod plandekę.
	var carry := {"gl": 0.0, "gr": 1.0, "firm": 0.0, "on_chest": 0.0, "aim": Vector3(0, 0, 1), "top": Vector3(0, 1, 0)}
	var tube_over := _p(carry, over)
	tube_over.gun = Vector3(-0.30, gate + 0.10, 0.92)
	var tube_in := _p(carry, landed)
	tube_in.gun = Vector3(-0.28, floor + 0.62, 1.40)
	acts["climb:" + id + Boarding.LONG] = {"keys": [[0.0, reach], [0.40, foot_up], [0.85, hang], [1.30, tube_over], [1.75, tube_in], [2.0, tube_in]], "slung": true}
	# Zeskok: człowiek stoi tyłem do wozu, burta 0,97 m za plecami.
	var ready := _p({"hips": Vector3(0, floor + 0.68, -1.50), "chest": Vector3(1.15, 0, 0), "head": Vector3(0.4, 0, 0), "pelvis": Vector3(0.4, 0, 0), "fl": Vector3(0.14, floor + 0.11, -1.36), "fr": Vector3(-0.14, floor + 0.11, -1.64), "hl": Vector3(0.26, edge, -1.05), "hr": Vector3(-0.26, edge, -1.05), "open": 0.6}, _p(SLUNG))
	var perch := _p({"hips": Vector3(0, gate + 0.45, -1.02), "fl": Vector3(0.14, gate + 0.12, -0.96), "fr": Vector3(-0.14, gate + 0.12, -1.06), "chest": Vector3(0.75, 0, 0), "hl": Vector3(0.38, edge, -1.00), "hr": Vector3(-0.38, edge, -1.00)}, ready)
	var air := _p({"hips": Vector3(0, lerpf(1.0, gate, 0.55), -0.35), "fl": Vector3(0.15, lerpf(0.2, gate, 0.35), -0.22), "fr": Vector3(-0.15, lerpf(0.2, gate, 0.25), -0.30), "chest": Vector3(0.35, 0, 0), "head": Vector3(0.45, 0, 0), "pelvis": Vector3(0.1, 0, 0), "hl": Vector3(0.62, gate - 0.1, -0.2), "el": Vector3(0.6, -0.4, -1), "hr": Vector3(-0.55, gate - 0.15, -0.15), "er": Vector3(-0.6, -0.4, -1)}, ready)
	var ground := _p({"hips": Vector3(0, 0.56, -0.02), "fl": Vector3(0.18, 0.11, 0.16), "fr": Vector3(-0.17, 0.11, -0.04), "chest": Vector3(0.80, 0, 0), "head": Vector3(0.3, 0, 0), "pelvis": Vector3(0.4, 0, 0), "hl": Vector3(0.42, 0.45, 0.35), "hr": Vector3(-0.38, 0.50, 0.34)}, ready)
	acts["jump:" + id] = {"keys": [[0.0, ready], [0.42, perch], [0.60, perch], [0.86, air], [1.06, ground], [1.22, ground], [1.65, _p({"legs": false, "chest": Vector3(0.15, 0, 0), "hr": STRAP_R, "er": Vector3(-0.8, -1, 0)}, _p(SLUNG))]]}
	for name: String in ["climb:", "jump:"]:
		acts[name + id]["slung"] = true


## Próg w boku śmigłowca: dłoń na framudze, noga na podłogę, wejście w pochyleniu i z powrotem zeskok.
## `short` = o ile bliżej progu kończy się ruch, gdy za drzwiami nie ma wnętrza.
static func _through_the_door(acts: Dictionary, id: String, floor: float, short := 0.0) -> void:
	var hold := _p({"open": 0.5, "hr": Vector3(-0.28, 0.95, 0.30), "chest": Vector3(0.45, 0, 0), "head": Vector3(0.1, 0, 0)}, _p(SLUNG))
	var reach := _p({"hl": Vector3(0.34, floor + 0.75, 0.58)}, hold)
	var step := _p({"hips": Vector3(0, 1.02, 0.20), "fr": Vector3(-0.12, floor + 0.11, 0.80), "kr": Vector3(-0.3, 0.8, 1), "hl": Vector3(0.36, floor + 0.80, 0.64), "chest": Vector3(0.75, 0, 0)}, hold)
	var rise := _p({"hips": Vector3(0, floor + 0.70, 0.72), "fr": Vector3(-0.12, floor + 0.11, 0.86), "fl": Vector3(0.14, floor + 0.05, 0.45), "hl": Vector3(0.38, floor + 0.85, 0.72), "chest": Vector3(0.95, 0, 0), "head": Vector3(0.4, 0, 0)}, hold)
	var inside := _p({"hips": Vector3(0, floor + 0.72, 1.35 - short), "fr": Vector3(-0.12, floor + 0.11, 1.15 - short * 0.6), "fl": Vector3(0.14, floor + 0.11, 1.55 - short * 1.2), "hl": Vector3(0.28, floor + 0.62, 1.45 - short), "hr": Vector3(-0.28, floor + 0.62, 1.40 - short), "chest": Vector3(0.95, 0, 0), "head": Vector3(0.4, 0, 0)}, hold)
	acts["step_in:" + id] = {"keys": [[0.0, reach], [0.38, step], [0.80, rise], [1.20, inside]]}
	var ready := _p({"hips": Vector3(0, floor + 0.72, -1.50 + short), "fl": Vector3(0.14, floor + 0.11, -1.35 + short * 0.6), "fr": Vector3(-0.12, floor + 0.11, -1.70 + short * 1.2), "hl": Vector3(0.30, floor + 0.70, -1.05 + short), "hr": Vector3(-0.28, floor + 0.62, -1.10 + short), "chest": Vector3(0.85, 0, 0), "head": Vector3(0.4, 0, 0)}, hold)
	var sill := _p({"hips": Vector3(0, floor + 0.66, -0.92 + short * 0.4), "fl": Vector3(0.14, floor + 0.11, -0.98 + short * 0.3), "fr": Vector3(-0.12, floor * 0.55 + 0.11, -0.62)}, ready)
	var ground := _p({"hips": Vector3(0, 0.64, -0.02), "fl": Vector3(0.16, 0.11, -0.14), "fr": Vector3(-0.15, 0.11, 0.20), "hl": Vector3(0.38, 0.62, 0.30), "hr": Vector3(-0.38, 0.62, 0.30), "chest": Vector3(0.75, 0, 0), "head": Vector3(0.2, 0, 0)}, ready)
	acts["step_out:" + id] = {"keys": [[0.0, ready], [0.35, sill], [0.70, ground], [0.85, ground], [1.25, _p({"legs": false, "drop": 0.10, "chest": Vector3(0.5, 0, 0), "head": Vector3(0.1, 0, 0), "hl": Vector3(0.27, 0.86, 0.32), "hr": Vector3(-0.27, 0.86, 0.32)}, _p(SLUNG))]]}
	for name: String in ["step_in:", "step_out:"]:
		acts[name + id]["slung"] = true
