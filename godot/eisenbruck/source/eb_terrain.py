"""Eisenbrück terrain authoring. Reuses the road-grading machinery of Waldpass and swaps the ground
and river models. Coordinate convention as in Waldpass: game Y -> Godot +Z."""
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


def river_x(z, river):
    """River centre line: straight N-S reach, pushed east around the steelworks, light meander."""
    bend = river["bendX"] * np.exp(-((z - river["bendZ"]) / river["bendSpanZ"]) ** 2)
    meander = river["meanderM"] * np.sin(z / 310.0 + 0.6) * (1 - np.exp(-((z - 460) / 140) ** 2)) \
        * (1 - np.exp(-((z - 1740) / 140) ** 2))
    return river["centerX"] + bend + meander


def river_level(z, river):
    return river["waterLevelM"] + river["slopePerM"] * (z - 1100)


def river_polyline(river, size, step=20.0):
    z = np.arange(0, size["heightM"] + step, step)
    return np.column_stack((river_x(z, river), z))


def relief(x, z, river):
    rx = river_x(z, river)
    dist = np.abs(x - rx)
    floor = 300.0 + 0.0275 * np.minimum(dist, 900.0) + 0.004 * np.maximum(dist - 900.0, 0.0)
    north = 24.0 * smoothstep((700.0 - z) / 480.0) * smoothstep(dist / 500.0)
    south = 10.0 * smoothstep((z - 1900.0) / 250.0)
    undulation = 4.5 * _fbm(x / 190.0, z / 190.0, 4) + 1.2 * _fbm(x / 47.0, z / 47.0, 3)
    return floor + north + south + undulation * smoothstep(dist / 120.0)


def make_ground(river):
    def base_ground(x, z, contract):
        heights = relief(x, z, river)
        for site in contract["sites"]:
            d = np.hypot(x - site["x"], z - site["y"])
            level_radius = 28 if site["landingEligible"] else 14
            if site["terrain"] in ("industrial", "urban"):
                level_radius = max(level_radius, site["radiusM"] * 0.8)
            blend_span = max(site["radiusM"] * 1.45, 95.0)
            heights += (site["elevationM"] - heights) * (1 - smoothstep((d - level_radius) / blend_span))
        return heights
    return base_ground


def carve_river(heights, x, z, river):
    """Cut the channel after road grading; bridge decks are separate geometry, not fill."""
    dist = np.abs(x - river_x(z, river))
    inner, bank = river["bottomHalfWidthM"], river["bankM"]
    profile = 1 - smoothstep((dist - inner) / bank)
    bed = river_level(z, river) - river["depthM"]
    carved = np.where(heights > bed, heights * (1 - profile) + bed * profile, heights)
    water_mask = dist < inner + bank * 0.45
    return carved, water_mask


def bridge_spans(routes, river, margin=14.0):
    """Route stretches over the river: where the axis lies within bank reach of the channel."""
    reach = river["bottomHalfWidthM"] + river["bankM"] * 0.6 + margin
    spans = []
    for route in routes:
        pts = np.asarray(route["points"], dtype=float)
        over = np.abs(pts[:, 0] - river_x(pts[:, 2], river)) < reach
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
