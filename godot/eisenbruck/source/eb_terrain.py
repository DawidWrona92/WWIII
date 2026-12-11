"""Eisenbrück terrain authoring: a river valley, not site pads. Reuses the Waldpass road grading.
Coordinate convention as in Waldpass: game Y -> Godot +Z."""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT.parents[1] / "simulation/design/maps/eisenbruck.json"
LAYOUT = Path(__file__).with_name("layout.json")
sys.path.insert(0, str(ROOT.parent / "waldpass/source"))
import terrain as wp  # noqa: E402  (Waldpass route grading, reused as-is)

smoothstep = wp.smoothstep
_fbm = wp._fbm


def load_inputs():
    return json.loads(CONTRACT.read_text()), json.loads(LAYOUT.read_text())


# --- river ---------------------------------------------------------------------------------------

def river_x(z, river):
    """Centre line. Crosses x=1700 exactly at both bridge nodes, bulges east between them, and runs
    straight through the steelworks (where it is covered). North and south of the bridges it
    meanders freely."""
    z = np.asarray(z, dtype=float)
    cx = river["centerX"]
    n0, s0, mid = river["bridgeZ"]["north"], river["bridgeZ"]["south"], river["plantZ"]
    inner = np.where(z < mid,
                     river["bulgeM"] * np.sin(np.pi * np.clip((z - n0) / (mid - n0), 0, 1)),
                     river["bulgeM"] * np.sin(np.pi * np.clip((z - mid) / (s0 - mid), 0, 1)))
    inner = inner * ((z >= n0) & (z <= s0))
    north = -river["meanderM"] * np.sin((n0 - np.minimum(z, n0)) / 210.0) * (z < n0) \
        * smoothstep((n0 - z) / 120.0)
    south = river["meanderM"] * 1.3 * np.sin((np.maximum(z, s0) - s0) / 240.0) * (z > s0) \
        * smoothstep((z - s0) / 120.0)
    return cx + inner + north + south


def river_half_width(z, river):
    z = np.asarray(z, dtype=float)
    return river["halfWidthM"] * (1 + 0.22 * np.sin(z / 175.0 + 0.8) + 0.12 * np.sin(z / 61.0))


def river_level(z, river):
    return river["waterLevelM"] + river["slopePerM"] * (np.asarray(z, dtype=float) - 1100)


def culvert_mask(z, river):
    lo, hi = river["culvertZ"]
    return (np.asarray(z) > lo) & (np.asarray(z) < hi)


def river_polyline(river, size, step=20.0):
    z = np.arange(0, size["heightM"] + step, step)
    return np.column_stack((river_x(z, river), z))


# --- ground --------------------------------------------------------------------------------------

def regional_level(x, z, contract, soft=420.0):
    """Smooth inverse-distance blend of the contract elevations: the land tilts towards each
    sector's elevation without a flat pad around it."""
    num = np.zeros(np.shape(x))
    den = np.zeros(np.shape(x))
    for s in contract["sites"]:
        w = 1.0 / ((x - s["x"]) ** 2 + (z - s["y"]) ** 2 + soft ** 2)
        num += w * s["elevationM"]
        den += w
    return num / den


def make_ground(river):
    def base_ground(x, z, contract):
        level = regional_level(x, z, contract)
        rx = river_x(z, river)
        d = np.abs(x - rx)
        # Valley floor: broad flood plain a few metres under the surrounding terraces.
        floor = -6.0 * (1 - smoothstep((d - 70.0) / 260.0)) - 2.2 * (1 - smoothstep((d - 20.0) / 70.0))
        terrace = 3.0 * smoothstep((d - 420.0) / 40.0) * (1 - smoothstep((d - 460.0) / 60.0))
        # Valley walls: wooded scarp on the north, a low ridge in the south and east.
        walls = 26.0 * smoothstep((330.0 - z) / 330.0) + 14.0 * smoothstep((z - 1960.0) / 240.0)
        undulation = 3.2 * _fbm(x / 260.0, z / 260.0, 4) + 0.9 * _fbm(x / 55.0, z / 55.0, 3)
        return level + floor + terrace + walls + undulation * smoothstep(d / 90.0)
    return base_ground


def carve_river(heights, x, z, river):
    """Open channel with a graded bed and banks. Under the steelworks the channel is vaulted, so
    the ground stays continuous there."""
    dist = np.abs(x - river_x(z, river))
    half = river_half_width(z, river)
    bank = river["bankM"]
    profile = 1 - smoothstep((dist - half * 0.55) / (half * 0.45 + bank))
    bed = river_level(z, river) - river["depthM"] * (0.7 + 0.5 * np.sin(z / 133.0 + 1.1) ** 2)
    covered = culvert_mask(z, river)
    portal = smoothstep((z - river["culvertZ"][0]) / 30.0) * smoothstep((river["culvertZ"][1] - z) / 30.0)
    open_profile = profile * (1 - portal)
    carved = np.where(heights > bed, heights * (1 - open_profile) + bed * open_profile, heights)
    water = (dist < half) & ~covered
    return carved, water


def bridge_spans(routes, river, margin=10.0):
    spans = []
    for route in routes:
        pts = np.asarray(route["points"], dtype=float)
        over = (np.abs(pts[:, 0] - river_x(pts[:, 2], river)) < river_half_width(pts[:, 2], river) + margin) \
            & ~culvert_mask(pts[:, 2], river)
        idx = np.flatnonzero(over)
        if not len(idx):
            continue
        start, end = idx[0], idx[-1]
        spans.append({
            "route": f"{route['from']}->{route['to']}", "from": int(start), "to": int(end),
            "deckY": round(float(pts[start:end + 1, 1].max()) + 0.6, 2),
            "widthM": route["widthM"] + 1.2,
            "lengthM": round(float(np.linalg.norm(np.diff(pts[start:end + 1][:, [0, 2]], axis=0), axis=1).sum()), 1),
        })
    return spans
