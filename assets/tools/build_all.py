"""Full production builder for all 50 canonical Alpenfront 1985 cards (GLB + sidecar + QC sheets)."""
from __future__ import annotations

import argparse
import concurrent.futures
import copy
import json
import time
from pathlib import Path

from forge_env import (
    ASSETS_ROOT,
    CHARACTERS_DIR,
    WWIII_ROOT,
    bootstrap,
    build_vehicle,
    render_character_qc,
    render_vehicle_qc,
)

CATALOG_PATH = ASSETS_ROOT / "asset-catalog.json"


def _build_one_vehicle(entry: dict, skip_existing: bool) -> dict:
    bootstrap()
    from mpx.vehicle_glb import export_vehicle_glb

    cid = entry["id"]
    glb_path = WWIII_ROOT / entry["glb"]
    qc_path = WWIII_ROOT / entry["qc"]
    if skip_existing and glb_path.is_file() and qc_path.is_file():
        return {"id": cid, "status": "skipped"}
    t0 = time.time()
    glb_path.parent.mkdir(parents=True, exist_ok=True)
    v = build_vehicle(entry["recipe"])
    side = export_vehicle_glb(v, glb_path)
    qc = render_vehicle_qc(v, qc_path, size=(340, 260))
    dt = round(time.time() - t0, 1)
    kib = glb_path.stat().st_size // 1024
    print(f"[VEH ] {cid:16s} {dt:4.1f}s  {kib:4d} KiB  WxHxL={qc['width_x_m']}x{qc['height_y_m']}x{qc['length_z_m']} m", flush=True)
    return {"id": cid, "status": "ok", "seconds": dt, "kib": kib, "nodes": len(v.nodes), "clips": list(side["clips"].keys()), "qc": qc}


def _build_one_character(entry: dict, skip_existing: bool) -> dict:
    bootstrap()
    from mpx.character_export import bake_equipped, export_character_glb
    from mpx.gen.equipment import item_recipe
    from mpx.gen.humanoid import build_humanoid
    from mpx.gen.weapon_grip import equip_weapon

    cid = entry["id"]
    glb_path = WWIII_ROOT / entry["glb"]
    qc_path = WWIII_ROOT / entry["qc"]
    if skip_existing and glb_path.is_file() and qc_path.is_file():
        return {"id": cid, "status": "skipped"}
    t0 = time.time()
    glb_path.parent.mkdir(parents=True, exist_ok=True)
    rec = json.loads((CHARACTERS_DIR / f"{entry['recipe']}.json").read_text(encoding="utf-8"))
    char = copy.deepcopy(rec["character"])
    char["detail"] = 2
    sk, parts = build_humanoid(char, seed=rec["seed"])
    if rec.get("weapon"):
        parts = equip_weapon(parts, None, item_recipe(rec["weapon"]), dominant="r")

    render_character_qc(sk, parts, qc_path, ppm=200.0, size=(320, 420), include_clay=True)

    c_walk, _, s_walk = bake_equipped(parts, "walk", max_error_m=0.006)
    rep = export_character_glb(parts, {"walk": c_walk}, glb_path, sources={"walk": s_walk})
    dt = round(time.time() - t0, 1)
    kib = glb_path.stat().st_size // 1024
    print(f"[CHAR] {cid:16s} {dt:4.1f}s  {kib:4d} KiB  tris={rep.get('triangles', '?')}", flush=True)
    return {"id": cid, "status": "ok", "seconds": dt, "kib": kib, "triangles": rep.get("triangles")}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--only", choices=("all", "vehicles", "characters"), default="all")
    ap.add_argument("--ids", default="", help="comma-separated card IDs to build")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--skip-existing", action="store_true")
    args = ap.parse_args()

    cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    entries = cat["entries"]
    if args.ids:
        wanted = {x.strip() for x in args.ids.split(",") if x.strip()}
        entries = [e for e in entries if e["id"] in wanted]
    elif args.only == "vehicles":
        entries = [e for e in entries if e["assetCategory"] in ("vehicle", "air")]
    elif args.only == "characters":
        entries = [e for e in entries if e["assetCategory"] == "character"]

    print(f"Building {len(entries)} assets with {args.workers} worker(s)...", flush=True)
    results = []
    with concurrent.futures.ProcessPoolExecutor(max_workers=args.workers) as pool:
        futs = []
        for e in entries:
            fn = _build_one_character if e["assetCategory"] == "character" else _build_one_vehicle
            futs.append((e["id"], pool.submit(fn, e, args.skip_existing)))
        for cid, fut in futs:
            try:
                results.append(fut.result())
            except Exception as exc:
                print(f"[FAIL] {cid}: {exc}", flush=True)
                results.append({"id": cid, "status": "error", "error": str(exc)})

    out_rep = ASSETS_ROOT / "out" / f"build_report_{args.only}.json"
    out_rep.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    ok = sum(1 for r in results if r["status"] in ("ok", "skipped"))
    print(f"Done: {ok}/{len(results)} succeeded -> {out_rep}", flush=True)
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
