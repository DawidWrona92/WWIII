"""What cover is worth, how large its pieces are and how they sit on the ground."""
FOLIAGE = {
    "reed_tall": [0.98, 1.65], "grass_tall": [1.01, 1.37],
    "bramble": [1.46, 1.58], "fern_colony": [1.02, 0.86],
    "sapling": [1.1, 2.45],
}
# Fields: the patch of each crop (its size and rows are the forge's), and how those that hide men do.
CROPS = {f"crop_{k}": {"crop": k} for k in ("maize", "grain", "potatoes", "stubble", "plough", "hay")}
CROPS |= {f"crop_{k}_edge": {"crop": k, "size": [1.5, 0.75 if k in ("maize", "potatoes", "plough") else 1.0]} for k in ("maize", "grain", "potatoes", "stubble", "plough", "hay")}
FOLIAGE_CROPS = {"crop_maize": [3.0, 2.1], "crop_grain": [3.0, 1.0], "crop_hay": [3.0, 0.85],
                 "crop_maize_edge": [1.5, 2.1], "crop_grain_edge": [1.5, 1.0], "crop_hay_edge": [1.5, 0.85]}
# Collision remains a geometry property. Classes are affordances for inspection.
PHYSICAL = {
    "building": "physical", "rock": "physical", "stonewall": "physical", "concrete_kerb": "physical",
    "fallenwood": "partial", "logs": "partial", "barrels": "partial", "pallets": "partial",
    "hatchback": "partial", "woodpile": "partial", "fence": "partial", "picket_fence": "partial", "timber_trailer": "partial",
    "branch_pile": "partial", "spill_crate": "partial", "hay_stack": "partial",
}
BOXES = {"concrete_kerb": [3.15, 0.95, 0.64], "fallenwood": [0.58, 0.56, 6.4]}
# Footprints (local X, local Z) of the kinds Godot seats on the ground plane; keep in step with
# PROP_COLLISIONS and the collision boxes in waldpass.gd.
SEATED = {"hatchback": (1.7, 3.9), "fence": (4.0, 0.2), "logs": (2.56, 4.4), "pallets": (1.2, 0.8),
          "stonewall": (4.0, 0.52), "mesh_fence": (4.0, 0.12), "picket_fence": (4.0, 0.14), "concrete_kerb": (3.15, 0.64), "fallenwood": (0.58, 6.4),
          "fence_broken": (2.78, 0.38), "timber_trailer": (1.6, 3.2), "woodpile": (2.0, 2.0),
          "ladder": (2.0, 2.0)}
