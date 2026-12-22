"""What cover is worth, how large its pieces are and how they sit on the ground."""
import numpy as np

from dressing import VEHICLE_BOXES

FOLIAGE = {
    "reed_tall": [0.98, 1.65], "grass_tall": [1.01, 1.37],
    "bramble": [1.46, 1.58], "fern_colony": [1.02, 0.86],
    "sapling": [1.1, 2.45],
}
# Collision remains a geometry property. Classes are affordances for inspection.
PHYSICAL = {
    "building": "physical", "rock": "physical", "stonewall": "physical", "concrete_kerb": "physical",
    "fallenwood": "partial", "logs": "partial", "barrels": "partial", "pallets": "partial",
    "hatchback": "partial", "woodpile": "partial", "fence": "partial", "timber_trailer": "partial",
    "branch_pile": "partial", "spill_crate": "partial", "hay_stack": "partial",
}
BOXES = {"concrete_kerb": [3.15, 0.95, 0.64], "fallenwood": [0.58, 0.56, 6.4]}
# Footprints (local X, local Z) of the kinds Godot seats on the ground plane; keep in step with
# PROP_COLLISIONS and the collision boxes in waldpass.gd.
SEATED = {"hatchback": (1.7, 3.9), "fence": (4.0, 0.2), "logs": (2.56, 4.4), "pallets": (1.2, 0.8),
          "stonewall": (4.0, 0.52), "concrete_kerb": (3.15, 0.64), "fallenwood": (0.58, 6.4),
          "fence_broken": (2.78, 0.38), "timber_trailer": (1.6, 3.2), "woodpile": (2.0, 2.0),
          "ladder": (2.0, 2.0)}
MAX_SEAT_GRADE = {"vehicle": 0.25, "other": 0.45}  # wheels hold to 25%; walls, logs and stacks to 45%


def seat_gap(kind, x, z, yaw, sampled_height):
    """Seating error of a footprint as Godot seats it: the corner gap of the least-squares ground
    plane, plus any grade beyond what the object could rest on (a car does not park on a cliff)."""
    if kind.startswith("vehicle__"):
        sx, _, sz = VEHICLE_BOXES[kind.split("__")[1]]
    elif kind in SEATED:
        sx, sz = SEATED[kind]
    else:
        return 0.0
    a = np.radians(yaw)
    ux, uz = np.cos(a), -np.sin(a)      # local X in world XZ
    vx, vz = np.sin(a), np.cos(a)       # local Z in world XZ
    h = [float(sampled_height(x + i * sx / 2 * ux + j * sz / 2 * vx, z + i * sx / 2 * uz + j * sz / 2 * vz))
         for i in (-1, 1) for j in (-1, 1)]
    grade = np.hypot((h[2] + h[3] - h[0] - h[1]) / (2 * sx), (h[1] + h[3] - h[0] - h[2]) / (2 * sz))
    limit = MAX_SEAT_GRADE["vehicle" if kind.startswith("vehicle__") or kind == "hatchback" else "other"]
    return abs(h[0] + h[3] - h[1] - h[2]) / 4 + max(0.0, grade - limit)


def hull(points):
    """The convex hull of points (x, z)."""
    points = sorted(map(tuple, points))

    def turn(o, a, b):                   # z of the 2D cross (a - o) x (b - o); NumPy 2.5 no longer crosses 2D vectors
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    def half(seq):
        out = []
        for p in seq:
            while len(out) >= 2 and turn(out[-2], out[-1], p) <= 0:
                out.pop()
            out.append(p)
        return out
    lower, upper = half(points), half(points[::-1])
    return np.asarray(lower[:-1] + upper[:-1])
