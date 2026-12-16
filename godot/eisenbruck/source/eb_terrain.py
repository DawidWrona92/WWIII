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
        floor = -5.0 * (1 - smoothstep((d - 70.0) / 260.0)) - 2.0 * (1 - smoothstep((d - 20.0) / 70.0))
        terrace = 2.6 * smoothstep((d - 420.0) / 40.0) * (1 - smoothstep((d - 460.0) / 60.0))
        # Valley walls: wooded scarp on the north, low ridge in the south.
        walls = 24.0 * smoothstep((310.0 - z) / 310.0) + 12.0 * smoothstep((z - 1960.0) / 240.0)
        undulation = 3.0 * _fbm(x / 260.0, z / 260.0, 4) + 0.8 * _fbm(x / 55.0, z / 55.0, 3)
        h = level + floor + terrace + walls + undulation * smoothstep(d / 90.0)
        # Wide, natural slope correction toward each contract site elevation (no flat pads, no 14m rings).
        for s in contract["sites"]:
            sx, sz = float(s["x"]), float(s["y"])
            h_at = float(
                regional_level(np.array([sx]), np.array([sz]), contract)[0]
                + (-5.0 * (1 - smoothstep((abs(sx - float(river_x(sz, river))) - 70.0) / 260.0))
                   - 2.0 * (1 - smoothstep((abs(sx - float(river_x(sz, river))) - 20.0) / 70.0)))
                + 2.6 * smoothstep((abs(sx - float(river_x(sz, river))) - 420.0) / 40.0)
                      * (1 - smoothstep((abs(sx - float(river_x(sz, river))) - 460.0) / 60.0))
                + 24.0 * smoothstep((310.0 - sz) / 310.0) + 12.0 * smoothstep((sz - 1960.0) / 240.0)
                + (3.0 * float(_fbm(np.array([sx / 260.0]), np.array([sz / 260.0]), 4)[0])
                   + 0.8 * float(_fbm(np.array([sx / 55.0]), np.array([sz / 55.0]), 3)[0]))
                  * float(smoothstep(abs(sx - float(river_x(sz, river))) / 90.0))
            )
            delta = float(s["elevationM"]) - h_at
            dist = np.hypot(x - sx, z - sz)
            h += delta * np.exp(-(dist / 175.0) ** 2)
        return h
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
    """Build the two canonical road bridges (north and south) spanning the open river from west to
    east abutment, and flag any unexpected crossing outside the two bridge zones."""
    n_z, s_z = river["bridgeZ"]["north"], river["bridgeZ"]["south"]
    spans = []
    for name, bz in (("eb-north-bridge", n_z), ("eb-south-bridge", s_z)):
        rx = float(river_x(bz, river))
        hw = float(river_half_width(bz, river))
        span_half = hw + river["bankM"] * 0.45 + margin
        # Sample deck height from the crossing routes near bz.
        ys = []
        for r in routes:
            pts = np.asarray(r["points"], dtype=float)
            near = (np.abs(pts[:, 2] - bz) < 40.0) & (np.abs(pts[:, 0] - rx) < span_half + 12.0)
            if np.any(near):
                ys.append(float(pts[near, 1].max()))
        deck_y = round((max(ys) if ys else 300.0) + 0.8, 2)
        spans.append({
            "id": name,
            "center": [round(rx, 2), round(float(bz), 2)],
            "westAbutment": [round(rx - span_half, 2), round(float(bz), 2)],
            "eastAbutment": [round(rx + span_half, 2), round(float(bz), 2)],
            "deckY": deck_y,
            "widthM": 9.8,
            "lengthM": round(span_half * 2.0, 1),
        })
    # Verify no route crosses the open river outside the two bridge corridors.
    for r in routes:
        pts = np.asarray(r["points"], dtype=float)
        over = (np.abs(pts[:, 0] - river_x(pts[:, 2], river)) < river_half_width(pts[:, 2], river)) \
            & ~culvert_mask(pts[:, 2], river) \
            & (np.abs(pts[:, 2] - n_z) > 60.0) & (np.abs(pts[:, 2] - s_z) > 60.0)
        if np.any(over):
            spans.append({"id": f"UNEXPECTED:{r['from']}->{r['to']}", "unexpected": True})
    return spans

