"""District plan generation via Kuźnia Map (Skills/modern-pixel/mpx).
Generates, audits (0 findings required), caches, and transforms district plans into Eisenbrück's
global coordinate frame (3400 x 2200 m). Each district keeps its native mapplan JSON."""
import json
import math
import sys
from pathlib import Path

# District specs: (id, label, mapforge_kind, seed, world_center_xz, rot_deg, category_tag)
# Coordinates placed cleanly outside the open river channel, steelworks fence, and rail tracks.
DISTRICTS = [
    ("west_town_w", "West-Town West", "estate", 2, (940.0, 1730.0), 6.0, "einfamilien"),
    ("west_town_e", "West-Town East", "estate", 7, (1155.0, 1715.0), -82.0, "einfamilien"),
    ("west_town_n", "West-Town North", "estate", 3, (1245.0, 1555.0), -28.0, "einfamilien"),
    ("altstadt", "Altstadt South", "estate", 2, (1475.0, 1735.0), 4.0, "altstadt"),
    ("altstadt_core", "Altstadt Marktplatz", "village_green", 3, (1470.0, 1625.0), 8.0, "altstadt"),
    ("arbeiter", "Arbeiterviertel", "estate", 4, (1485.0, 1455.0), 6.0, "arbeiter"),
    ("muehlendorf", "Mühlendorf", "village_street", 1, (1265.0, 485.0), 88.0, "dorf"),
    ("ostsiedlung", "Ostsiedlung", "estate", 7, (2095.0, 1745.0), 90.0, "dorf"),
    ("brueckenwirt", "Brückenwirt", "village_street", 1, (1865.0, 485.0), 86.0, "dorf"),
]


def _ensure_skills(skills_dir: Path):
    mp = str(skills_dir / "modern-pixel")
    if mp not in sys.path:
        sys.path.insert(0, mp)


def _rot_pt(pt, cx, cz, cos_a, sin_a):
    x, z = float(pt[0]), float(pt[1])
    return [round(cx + x * cos_a - z * sin_a, 2), round(cz + x * sin_a + z * cos_a, 2)]


def _transform_plan(plan, cx, cz, rot_deg, district_id, category):
    ang = math.radians(rot_deg)
    ca, sa = math.cos(ang), math.sin(ang)

    def xform(pt):
        return _rot_pt(pt, cx, cz, ca, sa)

    parcels = []
    for p in plan.get("parcels", []):
        parcels.append({
            "id": f"{district_id}:{p['id']}",
            "district": district_id,
            "use": p["use"],
            "owner": p.get("owner"),
            "polygon": [xform(pt) for pt in p["polygon"]],
        })

    roads = []
    for r in plan.get("roads", []):
        roads.append({
            "id": f"{district_id}:{r['id']}",
            "district": district_id,
            "class": r["class"],
            "width": float(r.get("width", 5.0)),
            "points": [xform(pt) for pt in r["points"]],
        })

    boundaries = []
    for b in plan.get("boundaries", []):
        boundaries.append({
            "id": f"{district_id}:{b['id']}",
            "district": district_id,
            "kind": b.get("kit") or b.get("kind") or "fence",
            "points": [xform(pt) for pt in b["points"]],
            "gates": [xform(g["at"]) for g in b.get("gates", []) if isinstance(g, dict) and "at" in g],
        })

    buildings = []
    for g in plan.get("goals", []):
        if g.get("kind") != "building":
            continue
        wx, wz = xform(g["at"])
        rect = g.get("rect")
        if rect and len(rect) == 4:
            w, d = abs(float(rect[2]) - float(rect[0])), abs(float(rect[3]) - float(rect[1]))
        else:
            sz = g.get("size_m") or [10.0, 8.0]
            w, d = float(sz[0]), float(sz[1])
        yaw = math.radians(float(g.get("yaw", 0.0))) + ang
        h = 11.5 if category == "altstadt" else (13.0 if category == "arbeiter" else 7.6)
        door = xform(g["door"]) if g.get("door") else None
        buildings.append({
            "name": f"{district_id}:{g['id']}",
            "district": district_id,
            "category": category,
            "type": g.get("kit") or category,
            "x": wx,
            "z": wz,
            "w": round(w, 2),
            "d": round(d, 2),
            "h": h,
            "angle": round(yaw, 4),
            "door": door,
            "source": "kuznia-map",
        })

    return {
        "id": district_id,
        "center": [cx, cz],
        "rotDeg": rot_deg,
        "parcels": parcels,
        "roads": roads,
        "boundaries": boundaries,
        "buildings": buildings,
    }


def generate_districts(skills_dir: Path, cache_dir: Path, rebuild: bool = False):
    """Generate (or load cached) Kuźnia Map plans for all Eisenbrück districts, verifying 0 audit findings."""
    _ensure_skills(skills_dir)
    from mpx.gen.settlement import build_world, seed_plan
    from mpx.map_audit import audit_map, render
    from mpx.mapplan import save_plan

    cache_dir.mkdir(parents=True, exist_ok=True)
    out = []
    audit_summary = {}

    for did, label, kind, seed, (cx, cz), rot_deg, category in DISTRICTS:
        plan_file = cache_dir / f"{did}.plan.json"
        meta_file = cache_dir / f"{did}.audit.json"
        if not rebuild and plan_file.exists() and meta_file.exists():
            plan = json.loads(plan_file.read_text())
            meta = json.loads(meta_file.read_text())
        else:
            raw = seed_plan(kind, seed)
            raw["waterways"] = []  # Eisenbrück's main river valley handles hydrology globally
            plan, terrain = build_world(raw)
            findings = audit_map(plan, None, terrain)
            if findings:
                raise RuntimeError(f"Kuźnia Map audit failed for {did} ({kind} seed={seed}): {render(findings)}")
            save_plan(plan, plan_file)
            meta = {
                "id": did, "label": label, "kind": kind, "seed": seed,
                "findings": len(findings),
                "parcels": len(plan.get("parcels", [])),
                "roads": len(plan.get("roads", [])),
                "boundaries": len(plan.get("boundaries", [])),
                "buildings": sum(1 for g in plan.get("goals", []) if g.get("kind") == "building"),
            }
            meta_file.write_text(json.dumps(meta, indent=2))
        audit_summary[did] = meta
        out.append(_transform_plan(plan, cx, cz, rot_deg, did, category))

    return out, audit_summary
