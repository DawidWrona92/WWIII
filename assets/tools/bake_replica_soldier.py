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


def dressed(garments, recipe, forge):
    """Rzeczy na sobie: `without` zdejmuje warstwy i przedmioty po nazwie (slot/part), `add` dokłada zestawy z pliku `extras`,
    `change` = {nazwa: {klucz: wartość}} przerabia rzecz (inny kolor, krój, nogawka na but)."""
    drop = set(recipe.get("without", []))
    left = [{**g, **({"items": [i for i in g["items"] if i.get("part") not in drop]} if "items" in g else {})} for g in garments if not drop & {g.get("slot"), g.get("part")}]
    change = recipe.get("change", {})
    left = [{**g, **{k: v for name in (g.get("part"), g.get("slot")) if name in change for k, v in change[name].items()}} for g in left]
    left = [{**g, "items": [{**i, **change.get(i.get("part"), {})} for i in g["items"]]} if "items" in g else g for g in left]
    if not recipe.get("add"):
        return left
    kit = json.loads(file_of(recipe["extras"], forge).read_text(encoding="utf-8"))
    return left + [copy.deepcopy(g) for name in recipe["add"] for g in kit[name]]


def file_of(name, forge):
    """Plik z repozytorium gry albo, gdy go tu nie ma, z Kuźni."""
    return ROOT / name if (ROOT / name).is_file() else forge / name


def printed(bake):
    """Dodaje do tkanin Kuźni regułę `print`: obraz wzoru {image, size_m = szerokość w metrach, tint, band = pas [od, do] wysokości warstwy}.
    Wzór leży na panelach kroju: przód i tył od przodu, boki z boku, więc zmienia się skokiem na szwie, jak w szytym mundurze."""
    from PIL import Image
    from cloth import raster, spread
    cache = {}

    def run(P, N, uv, tris, joints, rule, own, old, seed, other=None):
        spec = rule.get("print")
        pictures, texel = bake(P, N, uv, tris, joints, {k: v for k, v in rule.items() if k != "print"}, own, old, seed, other)
        if not spec:
            return pictures, texel
        if spec["image"] not in cache:
            cache[spec["image"]] = np.asarray(Image.open(ROOT / spec["image"]).convert("RGB"), np.float32)
        cloth_, (wide, tall) = cache[spec["image"]], pictures[0].size
        inside, (at, up) = raster(uv, tris, wide, tall, P, N)
        p, n = at[inside], np.abs(up[inside])
        axis = np.argmax(n*[1., 1.25, 1.15], axis=1)
        u = np.where(axis == 0, p[:, 2] + .31, p[:, 0])
        v = np.where(axis == 1, p[:, 2], p[:, 1])
        # Rękaw i nogawka: wzór nawinięty na oś kończyny, szew po stronie wewnętrznej.
        for sign in (1, -1):
            for own_, axis_, wide_ in (((p[:, 0]*sign > .205) & (p[:, 1] > 1.0), None, .055), ((p[:, 0]*sign > 0) & (p[:, 1] < .84), np.array([0., 1., 0.]), .085)):
                if own_.sum() < 50 or spec.get("flat"):
                    continue
                q = p[own_]
                mid = q.mean(0)
                along = np.linalg.svd((q - mid)[::max(len(q)//4000, 1)], full_matrices=False)[2][0] if axis_ is None else axis_
                along = along*(1 if along[1] >= 0 else -1)
                front = np.array([0., 0., 1.]) - along[2]*along
                front /= np.linalg.norm(front)
                out = np.cross(along, front)
                out *= np.sign(out[0]*sign)
                d = q - mid
                u[own_] = np.arctan2(d @ front, d @ out)*wide_ + .37*sign
                v[own_] = d @ along + mid[1]
        px = cloth_.shape[1]/spec["size_m"]
        look = cloth_[(-v*px).astype(int) % cloth_.shape[0], (u*px).astype(int) % cloth_.shape[1]]*np.asarray(spec.get("tint", [1, 1, 1]), np.float32)
        if "band" in spec:
            low, high = P[:, 1].min(), P[:, 1].max()
            t = (high - p[:, 1])/(high - low)
            look = np.where(((t > spec["band"][0]) & (t < spec["band"][1]))[:, None], np.asarray(spec["band_color"], np.float32), look)
        page = np.asarray(pictures[0], np.float32).copy()
        page[inside] *= look/128.
        pictures[0] = Image.fromarray(np.clip(spread(page, inside), 0, 255).round().astype(np.uint8))
        return pictures, texel
    return run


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
    who = outfit.load(file_of(recipe["character"], forge))
    who = {**who, "character": {**who["character"], **recipe.get("edits", {}), **recipe["light"]}}
    if "replica" in (who["character"].get("headwear") or {}):                          # własne bryły zamiast gotowych kształtów Kuźni
        import replica_headgear
        spec = dict(who["character"]["headwear"])
        replica_headgear.install({"kind": spec.pop("replica"), **spec})
        who["character"]["headwear"] = {"kind": "hat"}
    if "replica" in (who["character"].get("footwear") or {}):
        import replica_footwear
        spec = dict(who["character"]["footwear"])
        who["character"]["footwear"] = replica_footwear.install({"kind": spec.pop("replica"), **spec})
    who["character"]["garments"] = dressed(who["character"]["garments"], recipe, forge)
    body = build_humanoid(who["character"], who["seed"])[1]
    gun = recipe["weapon"]
    hands = json.loads((forge / gun["hands"]).read_text(encoding="utf-8"))
    # Klipy gry prowadzą broń prawą dłonią na chwycie, więc układ dłoni zostaje z przepisu bazowego.
    hands = {**hands, "edits": gun.get("edits", {}), "sockets": {**hands["sockets"], **gun.get("sockets", {})}, "solids": [s for s in hands["solids"] if s not in gun["moving"].values()]}
    nodes = Glb(forge / gun["glb"]).index
    hands["solids"] = [s for s in hands["solids"] if s in nodes]                        # broń bez magazynka albo kolby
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
    CLIPS.update(recipe.get("clips", {}))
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
        cloth.TEXEL_M, cloth.bake = .0018, printed(cloth.bake)
        cloth.finish(raw, json.loads(file_of(recipe["look"], forge).read_text(encoding="utf-8"))["look"], raw)
        print(f"tkaniny {time.time() - start:.0f} s", flush=True)
    report = pack(raw, forge / recipe["weapon"]["glb"], args.out / f"{args.id}.glb", moving={f"item_prop_{k}": v for k, v in recipe["weapon"]["moving"].items()},
                  looks=recipe.get("looks"), share=recipe.get("share"), cut=recipe.get("cut"), drop=recipe.get("drop"))
    if not args.keep and not args.repack:
        raw.unlink()
    print(json.dumps({"id": args.id, "clips": sorted(kept), "seconds": round(time.time() - start), **report}, ensure_ascii=False))


if __name__ == "__main__":
    main()
