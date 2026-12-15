extends RefCounted
## Visual travel in the local coordinates of the UH-60 passenger cabin.
const SECONDS := 0.85
const TRAVEL := 2.76
var leaf: Node3D
var closed: Vector3
var progress := 0.0


func _init(node: Node3D) -> void:
	leaf = node
	closed = node.position


func seek(fraction: float) -> void:
	progress = clampf(fraction, 0.0, 1.0)
	# Lift off the seal before sliding aft. Always evaluate from the closed pose.
	var outboard := signf(closed.x) * 0.045 * smoothstep(0.0, 0.16, progress)
	leaf.position = closed + Vector3(outboard, 0, -TRAVEL * smoothstep(0.10, 1.0, progress))


func advance(opening: bool, dt: float) -> void:
	var target := 1.0 if opening else 0.0
	if dt > 0 and progress != target:
		seek(move_toward(progress, target, dt / SECONDS))
