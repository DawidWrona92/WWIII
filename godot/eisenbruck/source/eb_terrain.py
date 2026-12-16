"""Eisenbrück 2200x1500m river-valley topography: flat central river terrace for the historic town
and downtown rail, rising smoothly into hills away from the river (western villa hills, northern
autobahn slope, eastern city park). Open river channel throughout (no culvert, no site pads)."""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT.parents[1] / "simulation/design/maps/eisenbruck.json"
sys.path.insert(0, str(ROOT.parent / "waldpass/source"))
import terrain as wp  # noqa: E402

smoothstep = wp.smoothstep
_fbm = wp._fbm

RIVER = {
    "name": "Eisen",
    "halfWidthM": 23.0,
    "bankM": 14.0,
    "waterLevelM": 298.6,
    "slopePerM": -0.0010,
    "depthM": 2.5,
    "bridges": [
        {"id": "autobahn-viaduct", "z": 145.0, "widthM": 22.0, "highway": True},
        {"id": "eb-north-bridge", "z": 420.0, "widthM": 11.0, "highway": False},
        {"id": "old-town-bridge", "z": 755.0, "widthM": 10.5, "highway": False},
        {"id": "eb-south-bridge", "z": 1080.0, "widthM": 11.0, "highway": False},
    ],
}


def load_contract():
    return json.loads(CONTRACT.read_text())


def river_x(z):
    """Gentle S-curve through the valley: passes through north-bridge (1110, 420), curves gently
    east around the historic Old Town (x~1175 at z=760), and crosses south-bridge (1150, 1080)."""
    z = np.asarray(z, dtype=float)
    # Smooth cubic/sinusoidal curve anchored at z=420 -> 1110 and z=1080 -> 1150
    t = (z - 420.0) / (1080.0 - 420.0)
    base = 1110.0 + 40.0 * t
    bow = 42.0 * np.sin(np.pi * np.clip(t, 0.0, 1.0)) * ((t >= 0.0) & (t <= 1.0))
    north_meander = -30.0 * np.sin(np.maximum(0.0, 420.0 - z) / 240.0) * smoothstep((420.0 - z) / 140.0)
    south_meander = 26.0 * np.sin(np.maximum(0.0, z - 1080.0) / 220.0) * smoothstep((z - 1080.0) / 140.0)
    return base + bow + north_meander + south_meander


def river_half_width(z):
    z = np.asarray(z, dtype=float)
    return RIVER["halfWidthM"] * (1.0 + 0.14 * np.sin(z / 160.0 + 0.5))


def river_level(z):
    return RIVER["waterLevelM"] + RIVER["slopePerM"] * (np.asarray(z, dtype=float) - 750.0)


def river_polyline(size, step=15.0):
    z = np.arange(0, size["heightM"] + step, step)
    return np.column_stack((river_x(z), z))


def build_terrain(contract, cell=4):
    """Topography-first valley heightfield: flat river terraces in the centre, smooth hills rising
    with distance from the river, carved open river channel. Zero artificial circular pads."""
    x, z = wp.grid(contract, cell)
    rx = river_x(z)
    d = np.abs(x - rx)

    # 1. Flat central river terrace (~302-305 m) up to ~280 m from the river, then smooth valley rise.
    valley_rise = 24.0 * smoothstep((d - 220.0) / 680.0) + 12.0 * smoothstep((d - 700.0) / 420.0)
    # 2. Gentle northern ridge (autobahn corridor) and slight eastern/western hills.
    north_ridge = 14.0 * smoothstep((260.0 - z) / 260.0) * smoothstep(d / 180.0)
    south_bench = -4.0 * smoothstep((z - 920.0) / 420.0) * smoothstep((x - 1250.0) / 350.0)  # flat SE rail/factory terrace
    west_hills = 6.0 * smoothstep((720.0 - x) / 520.0)
    # 3. Natural low-frequency geological undulation (subdued on the central urban terrace).
    undul = (3.8 * _fbm(x / 280.0, z / 280.0, 4) + 1.0 * _fbm(x / 70.0, z / 70.0, 3)) * smoothstep((d - 80.0) / 220.0)

    heights = 302.5 + valley_rise + north_ridge + south_bench + west_hills + undul

    # 4. Carve open river channel with realistic banks and riverbed.
    hw = river_half_width(z)
    bank = RIVER["bankM"]
    prof = 1.0 - smoothstep((d - hw * 0.65) / (hw * 0.35 + bank))
    bed = river_level(z) - RIVER["depthM"] * (0.8 + 0.3 * np.sin(z / 110.0) ** 2)
    heights = np.where(heights > bed, heights * (1.0 - prof) + bed * prof, heights)
    water = d < hw

    return x, z, heights, water


def bridge_spans():
    spans = []
    for b in RIVER["bridges"]:
        bz = b["z"]
        rx = float(river_x(bz))
        hw = float(river_half_width(bz))
        half_len = hw + RIVER["bankM"] * 0.65 + 8.0
        spans.append({
            "id": b["id"],
            "highway": b["highway"],
            "center": [round(rx, 2), bz],
            "westAbutment": [round(rx - half_len, 2), bz],
            "eastAbutment": [round(rx + half_len, 2), bz],
            "widthM": b["widthM"],
            "deckY": 312.0 if b["highway"] else 303.2,
            "lengthM": round(half_len * 2.0, 1),
        })
    return spans
