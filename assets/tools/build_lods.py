"""Generate LOD1 (~50% tris) and LOD2 (~22% tris) GLB meshes for all 27 vehicles and helicopters."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import forge_env  # noqa: E402
from alpen_geometry import export_vehicle_lods  # noqa: E402


def main() -> int:
    lod_dir = forge_env.ASSETS_ROOT / "out" / "lod"
    report = {}
    for p in sorted(forge_env.VEHICLES_DIR.glob("*.json")):
        vid = p.stem
        v = forge_env.build_vehicle(vid)
        lod0_tris = sum(len(n.mesh.triangles) for n in v.nodes if n.mesh is not None)
        lods = export_vehicle_lods(v, lod_dir, vid)
        report[vid] = {"lod0_triangles": lod0_tris, **lods}
        print(f"[LOD] {vid:16s} LOD0={lod0_tris:5d} -> LOD1={lods['lod1']['triangles']:5d} -> LOD2={lods['lod2']['triangles']:5d}")
    out_json = lod_dir / "lod_report.json"
    out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Done: {len(report)}/27 LOD1+LOD2 sets written -> {out_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
