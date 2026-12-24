#!/usr/bin/env python3
"""Replika broni jako GLB z osobnymi węzłami części, budowana z odczytów ze zdjęć w milimetrach.

    python assets/tools/replica_weapon.py m16a1 --forge ../skills-replik          # -> <forge>/out/<id>/<id>-lod{0,1,2}.glb

Moduł `assets/recipes/replicas/weapons/<id>.py` daje klasę `Gun(Rifle)` z polami REAR, PIVOTS, SOCKETS, MATERIALS i metodą `parts()`.
Układ odczytów: z od stopki do wylotu, y od osi lufy, x w lewo. Eksport jak AK-74 Kuźni: metry, zero na osi lufy w punkcie REAR.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def forge_path(forge):
    sys.path[:0] = [str(forge / "replica-forge"), str(forge / "asset-forge"), str(forge / "replica-forge/examples/ak74")]
    import build as ak74
    return ak74


def rings_mesh(rings, material):
    """Zamknięta bryła z pierścieni (przekroje, punkty, 3)."""
    from surface import closed_mesh
    rings = np.asarray(rings, float)
    m, n = rings.shape[:2]
    tris = [q for i in range(m - 1) for j in range(n)
            for q in ((i*n + j, i*n + (j + 1) % n, (i + 1)*n + (j + 1) % n), (i*n + j, (i + 1)*n + (j + 1) % n, (i + 1)*n + j))]
    a, b = m*n, m*n + 1
    tris += [q for j in range(n) for q in ((a, (j + 1) % n, j), (b, (m - 1)*n + j, (m - 1)*n + (j + 1) % n))]
    return closed_mesh(np.vstack([rings.reshape(-1, 3), rings[0].mean(0), rings[-1].mean(0)]), tris, material)


def export(gun, path, tile=.16):
    """Zapis części z teksturą stali Kuźni; `MATERIALS` = {nazwa: (kolor liniowy, metaliczność, szorstkość)}."""
    import build as ak74
    from forge.gltf import GLBBuilder
    from forge.mesh import Mesh, merge
    from model import split
    g = GLBBuilder()
    g.document["materials"] = [dict(name=k, pbrMetallicRoughness=dict(baseColorFactor=[*c, 1.], metallicFactor=m, roughnessFactor=r))
                               for k, (c, m, r) in gun.MATERIALS.items()]
    index = {m["name"]: i for i, m in enumerate(g.document["materials"])}
    nodes, counts, rear = [dict(name=gun.ID, children=[])], {}, np.array([0, 0, gun.REAR])
    for name, items in gun.parts().items():
        mesh = merge(*(m for m in items if m is not None))
        pivot = np.array(gun.PIVOTS.get(name, rear), float)
        mesh = Mesh((mesh.vertices - pivot)/1000, mesh.triangles, mesh.tri_material, mesh.tri_part, mesh.materials, mesh.parts)
        mesh, uv = split(mesh, 38, tile)
        counts[name] = len(mesh.triangles)
        above = next((n for n in nodes if n["name"] == gun.PARENTS.get(name)), nodes[0])
        base = np.array(gun.PIVOTS.get(above["name"], rear), float) if above is not nodes[0] else rear
        above.setdefault("children", []).append(len(nodes))
        nodes.append(dict(name=name, mesh=g.mesh(mesh, index, texcoords=uv), translation=((pivot - base)/1000).tolist()))
    for name, at in gun.SOCKETS.items():
        nodes[0]["children"].append(len(nodes))
        nodes.append(dict(name=name, translation=((np.array(at, float) - rear)/1000).tolist()))
    g.document["nodes"], g.document["scenes"] = nodes, [dict(nodes=[0])]
    path.parent.mkdir(parents=True, exist_ok=True)
    g.save(path)
    return dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest()[:16], triangles=sum(counts.values()), parts=counts)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("id")
    ap.add_argument("--forge", type=Path, required=True)
    args = ap.parse_args()
    forge = args.forge.resolve()
    forge_path(forge)
    sys.path.insert(0, str(ROOT / "assets/tools"))
    spec = importlib.util.spec_from_file_location(args.id, ROOT / f"assets/recipes/replicas/weapons/{args.id}.py")
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(ROOT / "assets/recipes/replicas/weapons"))
    spec.loader.exec_module(module)
    for lod in range(3):
        print(json.dumps(export(module.Gun(lod), forge / f"out/{args.id}/{args.id}-lod{lod}.glb")))


if __name__ == "__main__":
    main()
