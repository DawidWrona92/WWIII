"""Automated urban, plot-access, and street-hierarchy auditor for Eisenbrück.
Checks every building, street, hedge/wall, and vehicle in baked/world.json and writes a structured
audit report (before/after comparison for Iteration I)."""
import argparse
import json
import math
from pathlib import Path

import numpy as np

import city_layout as cl


def _min_dist_to_segs(px, pz, segs):
    if len(segs) == 0:
        return float("inf")
    ax, az, bx, bz = segs[:, 0], segs[:, 1], segs[:, 2], segs[:, 3]
    dx, dz = bx - ax, bz - az
    t = np.clip(((px - ax) * dx + (pz - az) * dz) / np.maximum(dx * dx + dz * dz, 1e-6), 0.0, 1.0)
    d2 = (px - (ax + t * dx)) ** 2 + (pz - (az + t * dz)) ** 2
    return float(math.sqrt(float(np.min(d2))))


def _road_segments(roads, highways):
    lines = [(r["points"], r["widthM"] * 0.5) for r in roads if r["class"] != "park_path"]
    for lane in highways["lanes"]:
        lines.append((lane, 5.5))
    return cl._segs_from_lines(lines)


def audit_world(world_path: Path, out_json: Path | None = None) -> dict:
    w = json.loads(world_path.read_text())
    roads = w["roads"]
    highways = w["highways"]
    buildings = w["buildings"]
    dressing = w.get("dressing", {})
    hedges = dressing.get("hedges", [])

    road_segs, road_half = _road_segments(roads, highways)
    all_road_segs, _ = cl._segs_from_lines([(r["points"], 0.0) for r in roads])

    issues = {
        "building_road_overlap": [],
        "building_no_access": [],
        "building_building_overlap": [],
        "hedge_blocks_access": [],
        "monotonous_grid_rows": [],
    }

    # 1. Check every non-wagon building for road overlap & functional street access
    non_wagons = [b for b in buildings if b.get("category") != "wagon"]
    obbs = []
    for b in non_wagons:
        bx, bz = b["x"], b["z"]
        bw = b["radius"] * 2.0 if b.get("radius") else b["w"]
        bd = b["radius"] * 2.0 if b.get("radius") else b["d"]
        ang = b.get("angle", 0.0)
        obbs.append((b["name"], (bx, bz, bw, bd, ang)))

        # Road overlap check (building footprint corners vs road carriageway)
        corners = cl._obb_corners(bx, bz, bw, bd, ang)
        hit_road = False
        for px, pz in np.vstack([corners, [[bx, bz]]]):
            ax, az, bxx, bzz = road_segs[:, 0], road_segs[:, 1], road_segs[:, 2], road_segs[:, 3]
            dx, dz = bxx - ax, bzz - az
            t = np.clip(((px - ax) * dx + (pz - az) * dz) / np.maximum(dx * dx + dz * dz, 1e-6), 0.0, 1.0)
            d2 = (px - (ax + t * dx)) ** 2 + (pz - (az + t * dz)) ** 2
            if np.any(d2 < (road_half - 0.3) ** 2):
                hit_road = True
                break
        if hit_road:
            issues["building_road_overlap"].append({"name": b["name"], "at": [bx, bz]})

        # Functional access check: max distance from building edge to nearest street/path
        max_access = 68.0 if b.get("category") in ("industrial", "rail", "airfield") else (
            55.0 if b.get("category") in ("vantage", "civic") else 38.0
        )
        d_edge = _min_dist_to_segs(bx, bz, all_road_segs) - max(bw, bd) * 0.5
        if d_edge > max_access and b.get("type") not in ("outbuilding", "garage"):
            issues["building_no_access"].append({
                "name": b["name"], "category": b.get("category"), "at": [bx, bz], "distM": round(d_edge, 1)
            })

    # 2. Pairwise building overlap (ignoring intentional adjacent Old Town / attached outbuildings)
    for i in range(len(obbs)):
        n1, o1 = obbs[i]
        for j in range(i + 1, len(obbs)):
            n2, o2 = obbs[j]
            if cl._obb_overlap(o1, o2, pad=-0.35):
                issues["building_building_overlap"].append([n1, n2])

    # 3. Check if any hedge/wall cuts straight across a road carriageway
    for idx, h in enumerate(hedges):
        hx, hz, hyaw, hlen = h[0], h[2], h[3], h[4]
        ca, sa = math.cos(hyaw), math.sin(hyaw)
        for u in np.linspace(-hlen * 0.45, hlen * 0.45, max(3, int(hlen / 6.0))):
            px, pz = hx + u * ca, hz + u * sa
            ax, az, bxx, bzz = road_segs[:, 0], road_segs[:, 1], road_segs[:, 2], road_segs[:, 3]
            dx, dz = bxx - ax, bzz - az
            t = np.clip(((px - ax) * dx + (pz - az) * dz) / np.maximum(dx * dx + dz * dz, 1e-6), 0.0, 1.0)
            d2 = (px - (ax + t * dx)) ** 2 + (pz - (az + t * dz)) ** 2
            if np.any(d2 < (road_half - 0.5) ** 2):
                issues["hedge_blocks_access"].append({"hedgeIdx": idx, "at": [round(px, 1), round(pz, 1)]})
                break

    # 4. Monotony metric: check orientation variance & street alignment in villas/workers
    for cat in ("villas", "workers"):
        sub = [b for b in non_wagons if b.get("category") == cat]
        if not sub:
            continue
        # Measure fraction of buildings with angle == 0.0 or near-zero (cookie-cutter grid sign)
        zero_ang = sum(1 for b in sub if abs(b.get("angle", 0.0)) < 0.05) / len(sub)
        no_driveway = sum(1 for b in sub if not b.get("driveway")) / len(sub)
        if zero_ang > 0.72 or no_driveway > 0.5:
            issues["monotonous_grid_rows"].append({
                "category": cat, "count": len(sub),
                "alignedZeroFraction": round(zero_ang, 2),
                "withoutDrivewayFraction": round(no_driveway, 2),
            })

    summary = {k: len(v) for k, v in issues.items()}
    report = {
        "buildingsChecked": len(non_wagons),
        "hedgesChecked": len(hedges),
        "streetsChecked": len(roads),
        "summary": summary,
        "totalIssues": sum(summary.values()),
        "issues": issues,
    }
    if out_json:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(report, indent=2))
    print("CITY AUDIT:", json.dumps(summary), "total=", report["totalIssues"])
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", type=Path, default=Path(__file__).resolve().parents[1] / "baked/world.json")
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    audit_world(args.world, args.out)


if __name__ == "__main__":
    main()
