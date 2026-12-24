#!/usr/bin/env python3
"""Żołnierz i broń z Kuźni Replik jako jednostka gry: odchudzone siatki, 13 klipów piechoty, jeden atlas.

    python assets/tools/bake_replica_soldier.py vdv_rifle --forge ../skills-replik --out assets/out/characters
    python assets/tools/bake_replica_soldier.py vdv_rifle --forge ... --clips idle --out out/proba      # szybka próba

Przepisy: `assets/recipes/replicas/<id>.json`. Kuźnia Replik: repozytorium Skills, commit cdbc006e; replika broni musi być wcześniej
zbudowana (`replica.py`/`build.py` jej przykładu). Każdy klip przechodzi `validate_clip`; odrzucony nie trafia do GLB.
"""
from __future__ import annotations

import argparse
import os
import copy
import json
from multiprocessing import get_context
from pathlib import Path
import sys
import time

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")        # klipy liczą się w procesach obok siebie
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
LOCAL, REPLICAS = ROOT / "assets/recipes/motion", ROOT / "assets/recipes/replicas"
CLIPS = {
    "idle": "rifle_idle", "walk": "rifle_walk", "run": "locomotion/assault_run_keys", "turn_left": "rifle_turn_left", "turn_right": "rifle_turn_right",
    "stand_to_crouch": "postures/stand_to_crouch", "crouch_shoot": "postures/crouch_shoot", "crouch_to_prone": "postures/crouch_to_prone",
    "prone_shoot": "prone_shoot", "prone_to_stand": "postures/prone_to_stand", "reload": "reload/aks74u_reload", "hit_react": "rifle_hit_react",
    "death": "rifle_death_drop",
}
WORK = {}


def load(name):
    """Przepis; {"like": inny, ...} to tamten przepis z podmienionymi kluczami (`edits` łączą się z jego `edits`)."""
    own = json.loads((REPLICAS / f"{name}.json").read_text(encoding="utf-8"))
    if "like" not in own:
        return own
    base = load(own.pop("like"))
    return {**base, **own, "edits": {**base.get("edits", {}), **own.get("edits", {})}}


def clip_path(name, forge):
    own = LOCAL / f"{CLIPS[name]}.json"
    return own if own.is_file() else forge / "asset-forge/recipes/motion" / f"{CLIPS[name]}.json"


def plain_mesh(glb, node):
    """Siatka części repliki w układzie jej węzła, bez materiałów: Kuźnia liczy z niej tylko tor rekwizytu."""
    from forge.mesh import Mesh
    from replica_pack import moved, pieces_of, under
    top = glb.index[node]
    rows = [moved(p, np.linalg.inv(glb.world(top)) @ glb.world(i)) for i in under(glb, top) for p in pieces_of(glb, i, False)]
    start, tris = 0, []
    for p in rows:
        tris.append(p["T"] + start)
        start += len(p["P"])
    tris = np.vstack(tris)
    zero = np.zeros(len(tris), np.int32)
    return Mesh(np.vstack([p["P"] for p in rows]), tris, zero, zero.copy(), ["steel"], [node])


def prepare(recipe, forge):
    from forge.gen.equipment import equip
    from forge.gen.humanoid import build_humanoid
    import in_hands
    import outfit
    from replica_pack import Glb
    outfit.register()
    who = outfit.load(forge / recipe["character"])
    who = {**who, "character": {**who["character"], **recipe.get("edits", {}), **recipe["light"]}}
    body = build_humanoid(who["character"], who["seed"])[1]
    gun = recipe["weapon"]
    hands = json.loads((forge / gun["hands"]).read_text(encoding="utf-8"))
    # Klipy gry prowadzą broń prawą dłonią na chwycie, więc układ dłoni zostaje z przepisu bazowego.
    hands = {**hands, "edits": gun.get("edits", {}), "sockets": {**hands["sockets"], **gun.get("sockets", {})}, "solids": [s for s in hands["solids"] if s not in gun["moving"].values()]}
    parts = equip(body, main=in_hands.hold_recipe(forge / gun["glb"], hands))
    glb = Glb(forge / gun["glb"])
    props = [(name, plain_mesh(glb, node), glb.world(glb.index[node]), {}) for name, node in gun["moving"].items()]
    WORK.update(parts=parts, props=props, forge=forge, accepted=recipe.get("accepted", []))


def light(spec):
    """Odchudzenie każdej warstwy osobno: `layers` = {fragment nazwy: {ratio, max_error_m}}; reszta wg `lod` przepisu."""
    from forge.gen import mh_lod
    usual = mh_lod.reduction

    def reduction(body, name, reference, token, **kw):
        own = next((v for k, v in spec.items() if k in name), None)
        if own is None:
            return usual(body, name, reference, token, **kw)
        before = body.recipe["lod"]
        body.recipe["lod"] = {**before, **own}
        try:
            return usual(body, name, reference, token, **kw)
        finally:
            body.recipe["lod"] = before
    mh_lod.reduction = reduction


def solve(name):
    from forge.motion.clip_validator import validate_clip
    from forge.motion.keyframe_clip import build_keyframe_clip, load_keyframe_recipe
    data, body = load_keyframe_recipe(clip_path(name, WORK["forge"])), WORK["parts"].meta["makehuman"]
    clip, meta = build_keyframe_clip(body, data, WORK["parts"], rate_hz=30.)
    gate = validate_clip(body, clip, parts=WORK["parts"], profile=data["profile"])
    allowed = {(a["check"], a["what"]): a["limit"] for a in WORK["accepted"] if a["clip"] == name}      # jawne odstępstwa przepisu, każde z powodem
    failures = [f for f in gate["failures"] if f["value"] > allowed.get((f["check"], f["what"]), f["limit"])]
    return name, clip, meta, not failures, [f"{f['check']} {f['what']} {f['value']:.4f}>{f['limit']}" for f in failures]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("id")
    ap.add_argument("--forge", type=Path, required=True, help="repozytorium Skills na commicie Kuźni Replik")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--clips", default="", help="klipy po przecinku (domyślnie wszystkie)")
    ap.add_argument("--repack", action="store_true", help="tylko atlas i siatka z zachowanego <id>.raw.glb (po --keep)")
    ap.add_argument("--keep", action="store_true", help="także klipy odrzucone przez bramkę i surowy eksport <id>.raw.glb (do prób)")
    args = ap.parse_args()
    forge, start = args.forge.resolve(), time.time()
    sys.path[:0] = [str(forge / "replica-forge"), str(forge / "asset-forge"), str(ROOT / "assets/tools")]
    from forge.motion.export import export_motion_glb
    import cloth
    from replica_pack import pack
    recipe = load(args.id)
    raw, kept = args.out / f"{args.id}.raw.glb", {}
    if not args.repack:
        light(recipe.get("layers", {}))
        prepare(recipe, forge)
        print(f"postać i broń gotowe {time.time() - start:.0f} s", flush=True)
        names = [n for n in args.clips.split(",") if n] or list(CLIPS)
        with get_context("fork").Pool(min(4, len(names))) as pool:
            for name, clip, meta, ok, why in pool.imap(solve, names):
                print(f"  {name:16s} {'OK' if ok else 'ODRZUCONY: ' + '; '.join(why[:4])}", flush=True)
                if ok or args.keep:
                    kept[name] = (clip, meta)
        args.out.mkdir(parents=True, exist_ok=True)
        export_motion_glb(WORK["parts"], kept, raw, props=WORK["props"], correction_samples=0, budget={"character": {"glb": {"texel_scale": 1.}}})
        print(f"eksport {time.time() - start:.0f} s", flush=True)
        cloth.TEXEL_M = .0018
        cloth.finish(raw, json.loads((forge / recipe["look"]).read_text(encoding="utf-8"))["look"], raw)
        print(f"tkaniny {time.time() - start:.0f} s", flush=True)
    report = pack(raw, forge / recipe["weapon"]["glb"], args.out / f"{args.id}.glb", moving={f"item_prop_{k}": v for k, v in recipe["weapon"]["moving"].items()},
                  looks=recipe.get("looks"), share=recipe.get("share"), cut=recipe.get("cut"), drop=recipe.get("drop"))
    if not args.keep and not args.repack:
        raw.unlink()
    print(json.dumps({"id": args.id, "clips": sorted(kept), "seconds": round(time.time() - start), **report}, ensure_ascii=False))


if __name__ == "__main__":
    main()
