"""Bake the visibility grid that the simulation and the game screen share.

One cell per CELL_M metres over the whole map. Each cell stores:

- ``ground``: terrain height (decimetres) at the cell centre, from ``heights.f32``;
- ``top``: how high above the ground the cell's obstacle reaches (metres): a building's roof,
  the forest canopy, 0 for open ground and low foliage;
- ``courses``: every route as the graded road the game draws, so a moving unit is where it is shown;
- ``kind``: what a unit standing there can hide in:
  0 open (no chance to hide), 1 foliage (tall grass, brush), 2 forest, 3 building (opaque core),
  4 building edge (a squad tucked against walls: always uncertain).

The simulation (``engine/visibility_grid.js``) traces sight lines through these cells and
reads the target cell's kind for concealment; the game screen draws the same answers.

``python visibility.py --write`` writes simulation/design/maps/waldpass.visibility.json;
``--check`` fails when the file differs from what the bake gives.
"""
import argparse
import base64
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from contract_sync import layers, GRID_M

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT.parents[1] / "simulation/design/maps/waldpass.visibility.json"
CELL_M = 8
COURSE_STEP_M = 16
CANOPY_M = 16           # a mature stand's canopy blocks sight up to this height
BUILDING_CORE = 0.3     # share of a cell under a roof that makes it an opaque building cell
OPEN, FOLIAGE, FOREST, BUILDING, BUILDING_EDGE = range(5)


def _cells(grid, cols, rows, reduce):
    """A 2 m layer folded into CELL_M cells (mean or max of the 2 m samples inside)."""
    k = int(CELL_M / GRID_M)
    padded = np.zeros((rows * k, cols * k), dtype=float)
    h, w = min(grid.shape[0], rows * k), min(grid.shape[1], cols * k)
    padded[:h, :w] = grid[:h, :w]
    blocks = padded.reshape(rows, k, cols, k)
    return blocks.mean(axis=(1, 3)) if reduce == "mean" else blocks.max(axis=(1, 3))


def bake(world, heights):
    dims = world["map"]["dimensions"]
    width, height = dims["widthM"], dims["heightM"]
    cols, rows = int(np.ceil(width / CELL_M)), int(np.ceil(height / CELL_M))
    grids = layers(world)
    # Roofs, undilated: a cell is a building core when a good part of it is under a roof.
    roof = Image.new("F", (int(width / GRID_M) + 1, int(height / GRID_M) + 1))
    pen = ImageDraw.Draw(roof)
    for building in sorted(world["buildings"], key=lambda b: b["wallHeight"]):
        outline = [(x / GRID_M, z / GRID_M) for x, z in building["footprint"]]
        # Ridge above the walls: a pitched roof adds about 40% of the wall height.
        pen.polygon(outline, fill=round(building["wallHeight"] * 1.4 + 0.5, 1))
    roof = np.asarray(roof)
    under_roof = _cells(roof > 0, cols, rows, "mean")
    roof_top = _cells(roof, cols, rows, "max")
    forest = _cells(grids["forest"], cols, rows, "mean")
    foliage = _cells(grids["foliage"], cols, rows, "mean")
    built = _cells(grids["built"], cols, rows, "mean")

    kind = np.full((rows, cols), OPEN, dtype=np.uint8)
    kind[foliage >= 0.5] = FOLIAGE
    kind[forest >= 0.5] = FOREST
    kind[built >= 0.25] = BUILDING_EDGE
    kind[under_roof >= BUILDING_CORE] = BUILDING
    top = np.zeros((rows, cols), dtype=np.uint8)
    top[kind == FOREST] = CANOPY_M
    core = kind == BUILDING
    top[core] = np.clip(np.round(roof_top[core]), 3, 40).astype(np.uint8)

    # Ground at each cell centre, bilinear from the 4 m height field.
    cell = world["cell"]
    xs = (np.arange(cols) + 0.5) * CELL_M / cell
    zs = (np.arange(rows) + 0.5) * CELL_M / cell
    x0 = np.clip(np.floor(xs).astype(int), 0, heights.shape[1] - 2)
    z0 = np.clip(np.floor(zs).astype(int), 0, heights.shape[0] - 2)
    fx = np.clip(xs - x0, 0, 1)[None, :]
    fz = np.clip(zs - z0, 0, 1)[:, None]
    h00 = heights[np.ix_(z0, x0)]
    h01 = heights[np.ix_(z0, x0 + 1)]
    h10 = heights[np.ix_(z0 + 1, x0)]
    h11 = heights[np.ix_(z0 + 1, x0 + 1)]
    ground = (h00 * (1 - fx) * (1 - fz) + h01 * fx * (1 - fz) + h10 * (1 - fx) * fz + h11 * fx * fz)
    ground_dm = np.round(ground * 10).astype("<u2")

    def pack(array):
        return base64.b64encode(np.ascontiguousarray(array).tobytes()).decode("ascii")

    # Where a unit really is on each route: the graded road the game draws, every <= COURSE_STEP_M.
    courses = []
    for route in world["routes"]:
        pts = np.asarray([[x, z, y] for x, y, z in route["points"]], dtype=float)
        seg = np.linalg.norm(np.diff(pts[:, :2], axis=0), axis=1)
        chain = np.concatenate([[0.0], np.cumsum(seg)])
        steps = max(1, int(np.ceil(chain[-1] / COURSE_STEP_M)))
        at = np.linspace(0.0, chain[-1], steps + 1)
        sampled = np.stack([np.interp(at, chain, pts[:, axis]) for axis in range(3)], axis=1)
        courses.append({"from": route["from"], "to": route["to"],
                        "points": [[int(round(v)) for v in p] for p in sampled]})

    counts = {name: int((kind == value).sum()) for value, name in
              enumerate(("open", "foliage", "forest", "building", "buildingEdge"))}
    return {
        "schema": 1,
        "map": world["map"]["id"],
        "contractSha256": world.get("contractSha256"),
        "cellM": CELL_M,
        "columns": cols,
        "rows": rows,
        "kinds": ["open", "foliage", "forest", "building", "buildingEdge"],
        "counts": counts,
        "groundDm": pack(ground_dm),
        "topM": pack(top),
        "kind": pack(kind),
        "courses": courses,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--bake", type=Path, default=ROOT / "baked")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true")
    action.add_argument("--write", action="store_true")
    args = parser.parse_args()
    world = json.loads((args.bake / "world.json").read_text())
    heights = np.fromfile(args.bake / "heights.f32", "<f4").reshape(world["rows"], world["columns"])
    grid = bake(world, heights)
    text = json.dumps(grid, indent=1) + "\n"
    print(f"Siatka widoczności {grid['columns']}×{grid['rows']} po {CELL_M} m: {grid['counts']}")
    if args.write:
        OUTPUT.write_text(text)
    elif not OUTPUT.exists() or OUTPUT.read_text() != text:
        raise SystemExit("waldpass.visibility.json differs from the bake; run visibility.py --write")


if __name__ == "__main__":
    main()
