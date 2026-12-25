class_name Anatomy
extends RefCounted
## Zakresy ruchu człowieka i miary stawów, wspólne dla układania póz (SoldierPose) i dla audytu (tests/pose_audit.gd).
## Obroty liczone są od pozy wzorcowej T: ręce w bok, wnętrze dłoni w dół, kciuk do przodu, łokieć zgina się do przodu.
## Strona: 0 lewa, 1 prawa. Kąty w radianach.

## Przedramię, gdy łokieć jest zgięty przy boku: 0 kciuk w górę, +PI/2 dłoń w górę (odwrócona), -PI/2 dłoń w dół (nawrócona).
const SUPINE := [-1.50, 1.60]
const SUPINE_REST := -0.25               # luźno opuszczona ręka: wnętrze dłoni do uda, lekko w tył
## Nadgarstek: zgięcie ku wnętrzu dłoni i grzbietowe, odchylenie ku kciukowi i ku małemu palcowi.
const FLEX := 1.25
const EXTEND := 1.20
const RADIAL := 0.45
const ULNAR := 0.95                      # tyle ma prawa dłoń na chwycie pistoletowym w klipach z Kuźni
## Ramię wokół własnej osi: do wewnątrz i na zewnątrz.
const ARM_IN := 1.75
const ARM_OUT := 2.20
const NECK_YAW := 1.40
const NECK_DOWN := 1.05
const NECK_UP := 1.10
const KNEE := 2.75
const ANKLE_UP := 0.95                   # palce ku goleni
const ANKLE_DOWN := 0.95


## Rozkłada obrót względem osi x na skręt wokół niej i odchylenie: r = skręt * odchylenie. Zwraca [skręt, wektor odchylenia].
static func split(r: Quaternion) -> Array:
	if r.w < 0.0:
		r = -r
	var twist := Quaternion(1, 0, 0, 0) if absf(r.x) + absf(r.w) < 0.0001 else Quaternion(r.x, 0, 0, r.w).normalized()
	var swing := (twist.inverse() * r).normalized()
	if swing.w < 0.0:
		swing = -swing
	var axis := Vector3(swing.x, swing.y, swing.z)
	var long := axis.length()
	return [2.0 * atan2(twist.x, twist.w), axis * (2.0 * atan2(long, swing.w) / long) if long > 0.00001 else Vector3.ZERO]


## Miary dłoni względem przedramienia: [odwrócenie, zgięcie (+ ku wnętrzu), odchylenie (+ ku kciukowi)].
static func wrist(lower: Quaternion, hand: Quaternion, side: int) -> Vector3:
	var parts := split(lower.inverse() * hand)
	var out := 1.0 if side == 0 else -1.0
	var supine := -float(parts[0])
	return Vector3(supine, -parts[1].z * out, -parts[1].y * out)


static func hand_from(lower: Quaternion, measures: Vector3, side: int) -> Quaternion:
	var out := 1.0 if side == 0 else -1.0
	var bend := Vector3(0, -measures.z * out, -measures.y * out)
	var swing := Quaternion(bend.normalized(), bend.length()) if bend.length() > 0.00001 else Quaternion.IDENTITY
	return lower * Quaternion(Vector3.RIGHT, -measures.x) * swing


static func within(m: Vector3) -> Vector3:
	return Vector3(clampf(m.x, SUPINE[0], SUPINE[1]), clampf(m.y, -EXTEND, FLEX), clampf(m.z, -ULNAR, RADIAL))


## O ile radianów nadgarstek jest poza zakresem.
static func wrist_excess(m: Vector3) -> float:
	return (m - within(m)).length()


## Skręt ramienia wokół osi: + do wewnątrz. `trunk` = obrót tułowia od pozy wzorcowej.
static func arm_turn(trunk: Quaternion, upper: Quaternion) -> float:
	return split(trunk.inverse() * upper)[0]


static func arm_excess(turn: float) -> float:
	return maxf(maxf(turn - ARM_IN, -turn - ARM_OUT), 0.0)


## Obrót dłoni, w którym jej wnętrze patrzy w `palm`, a palce w `fingers`.
static func hand_facing(palm: Vector3, fingers: Vector3, side: int) -> Quaternion:
	var along := (fingers - palm * fingers.dot(palm)).normalized()
	var out := 1.0 if side == 0 else -1.0
	# Poza T: palce ±x, wnętrze -y.
	return Basis(along * out, -palm, (along * out).cross(-palm)).orthonormalized().get_rotation_quaternion()
