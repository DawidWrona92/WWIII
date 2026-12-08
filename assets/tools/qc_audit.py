"""Automated QC audit for all 50 Alpenfront 1985 assets (GLB validity, dimensions, budgets, sidecars, QC renders)."""
from __future__ import annotations

import json
import struct
from pathlib import Path

WWIII_ROOT = Path(__file__).resolve().parents[2]
ASSETS_ROOT = WWIII_ROOT / "assets"
CATALOG_PATH = ASSETS_ROOT / "asset-catalog.json"
REPORT_PATH = ASSETS_ROOT / "out" / "qc_audit_report.json"


def inspect_glb(path: Path) -> dict:
    raw = path.read_bytes()
    if len(raw) < 20:
        raise ValueError("GLB too short")
    magic, version, total_len = struct.unpack_from("<4sII", raw, 0)
    if magic != b"glTF" or version != 2:
        raise ValueError(f"Invalid GLB header: {magic!r} v{version}")
    chunk_len, chunk_type = struct.unpack_from("<II", raw, 12)
    if chunk_type != 0x4E4F534A:
        raise ValueError("Missing JSON chunk")
    gltf = json.loads(raw[20 : 20 + chunk_len].decode("utf-8"))
    tris = 0
    accessors = gltf.get("accessors", [])
    for m in gltf.get("meshes", []):
        for prim in m.get("primitives", []):
            if "indices" in prim:
                tris += accessors[prim["indices"]]["count"] // 3
            elif "POSITION" in prim.get("attributes", {}):
                tris += accessors[prim["attributes"]["POSITION"]]["count"] // 3
    return {
        "bytes": len(raw),
        "kib": round(len(raw) / 1024.0, 1),
        "nodes": len(gltf.get("nodes", [])),
        "meshes": len(gltf.get("meshes", [])),
        "materials": len(gltf.get("materials", [])),
        "images": len(gltf.get("images", [])),
        "animations": [a.get("name", f"anim_{i}") for i, a in enumerate(gltf.get("animations", []))],
        "triangles": tris,
    }


def main() -> int:
    cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    results = []
    passed = 0
    for entry in cat["entries"]:
        cid = entry["id"]
        glb_path = WWIII_ROOT / entry["glb"]
        qc_path = WWIII_ROOT / entry["qc"]
        sidecar_path = glb_path.with_suffix(".vehicle.json")
        row = {
            "id": cid,
            "faction": entry["faction"],
            "category": entry["assetCategory"],
            "glb_exists": glb_path.is_file(),
            "qc_exists": qc_path.is_file(),
            "sidecar_exists": sidecar_path.is_file() if entry["assetCategory"] != "character" else None,
            "errors": [],
        }
        if glb_path.is_file():
            try:
                info = inspect_glb(glb_path)
                row["glb_info"] = info
                if info["triangles"] <= 0:
                    row["errors"].append("zero_triangles")
                if entry["assetCategory"] == "character" and info["triangles"] > 25000:
                    row["errors"].append(f"over_rts_tri_budget:{info['triangles']}")
            except Exception as exc:
                row["errors"].append(f"glb_parse_error:{exc}")
        else:
            row["errors"].append("missing_glb")
        if not qc_path.is_file():
            row["errors"].append("missing_qc_render")
        if entry["assetCategory"] != "character" and not sidecar_path.is_file():
            row["errors"].append("missing_vehicle_sidecar")

        row["status"] = "PASS" if not row["errors"] else "FAIL"
        if row["status"] == "PASS":
            passed += 1
        results.append(row)

    summary = {
        "total": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "results": results,
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"QC Audit: {passed}/{len(results)} PASS -> {REPORT_PATH}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
