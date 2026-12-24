#!/usr/bin/env python3
"""Alpenfront 1985 — animacje piechoty z Kuźni Animacji (`mpx.motion`) dla wszystkich modeli z drużyn.

Każdy model z `assets/squad-compositions.json` jest budowany z przepisu postaci (z rekwizytami roli dla wariantów)
z bronią, a potem dostaje zestaw klipów z przepisów ruchu. Każdy klip przechodzi bramkę Kuźni (`validate_clip`)
na tej konkretnej sylwetce i broni; klip, który nie przejdzie, nie trafia do GLB i jest wpisany do raportu.

Zestaw klipów (nazwa w GLB → przepis):
- `idle`, `walk`, `turn_left`, `turn_right`, `hit_react`, `death` — `assets/recipes/motion/rifle_*.json`
  (wyprowadzone z biblioteki Kuźni przez `derive_infantry_motion.py`);
- `run`, `stand_to_crouch`, `crouch_shoot`, `crouch_to_prone`, `prone_shoot`, `prone_to_stand`, `reload` — gotowe
  przepisy Kuźni.

    python assets/tools/bake_infantry_animations.py --workers 4            # wszystkie modele, GLB + raport
    python assets/tools/bake_infantry_animations.py --ids us_rifle --check  # tylko bramka, bez zapisu GLB
"""
from __future__ import annotations

import argparse
import concurrent.futures
import copy
import json
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets" / "tools"))

from forge_env import ASSETS_ROOT, CHARACTERS_DIR, SKILLS_ROOT, WWIII_ROOT, bootstrap  # noqa: E402

LOCAL = ASSETS_ROOT / "recipes" / "motion"
FORGE = SKILLS_ROOT / "asset-forge" / "recipes" / "motion"
CLIPS = {
    "idle": LOCAL / "rifle_idle.json",
    "walk": LOCAL / "rifle_walk.json",
    "run": FORGE / "locomotion" / "assault_run_keys.json",
    "turn_left": LOCAL / "rifle_turn_left.json",
    "turn_right": LOCAL / "rifle_turn_right.json",
    "stand_to_crouch": FORGE / "postures" / "stand_to_crouch.json",
    "crouch_shoot": FORGE / "postures" / "crouch_shoot.json",
    "crouch_to_prone": FORGE / "postures" / "crouch_to_prone.json",
    "prone_shoot": FORGE / "postures" / "prone_shoot.json",
    "prone_to_stand": FORGE / "postures" / "prone_to_stand.json",
    "reload": FORGE / "reload" / "aks74u_reload.json",
    "hit_react": LOCAL / "rifle_hit_react.json",
    "death": LOCAL / "rifle_death.json",
}
MANIFEST = ASSETS_ROOT / "squad-compositions.json"
REPORT = ASSETS_ROOT / "reports" / "infantry-animations.json"
## Clothing corrective morphs per clip (forge `correction_samples`). The `rts` budget default (12) makes 12 clips about 15 MB
## per model, over the budget's own 12 MB; at RTS distance 0, 4 and 12 look the same (comparison of 9 December 2026), so 0 as
## in the forge's `crowd` budget: 2.6 MB per model.
CORRECTIONS = 0
RATE_HZ = 30.0


def models() -> dict[str, dict]:
    """{model id: {glb, recipe, variant}} dla każdego modelu użytego w drużynach."""
    squads = json.loads(MANIFEST.read_text(encoding="utf-8"))["squads"]
    out = {}
    for squad in squads.values():
        for member in squad["members"]:
            glb = member["model_glb"]
            mid = Path(glb).stem
            if (ASSETS_ROOT / "recipes" / "replicas" / f"{mid}.json").is_file():
                continue                       # żołnierz z Kuźni Replik: wypieka go bake_replica_soldier.py
            variant = "/variants/" in glb
            recipe = (CHARACTERS_DIR / "variants" if variant else CHARACTERS_DIR) / f"{mid}.json"
            out[mid] = {"glb": glb, "recipe": str(recipe), "variant": variant}
    return dict(sorted(out.items()))


def _soldier(entry: dict, wanted_props: dict):
    """Postać z bronią i rekwizytami broni potrzebnymi klipom; (parts, props, broń)."""
    from mpx.gen.equipment import equip, item_recipe
    from mpx.gen.humanoid import build_humanoid
    from mpx.motion.props import weapon_props

    rec = json.loads(Path(entry["recipe"]).read_text(encoding="utf-8"))
    char = copy.deepcopy(rec["character"])
    char["detail"] = 1 if entry["variant"] else 2
    sk, parts = build_humanoid(char, seed=rec["seed"])
    if entry["variant"]:
        from build_squad_variants import _attach_role_props
        _attach_role_props(sk, parts, rec.get("props", []))
    weapon, props = item_recipe(rec["weapon"]), []
    try:
        weapon, props = weapon_props(weapon, wanted_props)
    except (KeyError, ValueError) as exc:      # broń bez odłączanego magazynka lub zamka: bez klipu przeładowania
        props = None
        print(f"  {Path(entry['recipe']).stem}: {rec['weapon']} bez rekwizytów przeładowania ({exc})", flush=True)
    return equip(parts, main=weapon), props, rec["weapon"]


def bake_one(mid: str, entry: dict, clip_names: list[str], check_only: bool, corrections: int | None = None,
             out_dir: Path | None = None) -> dict:
    bootstrap()
    from mpx.motion.clip_validator import validate_clip
    from mpx.motion.export import export_motion_glb
    from mpx.motion.keyframe_clip import build_keyframe_clip, load_keyframe_recipe

    t0 = time.time()
    recipes = {name: load_keyframe_recipe(CLIPS[name]) for name in clip_names}
    wanted = {}
    for data in recipes.values():
        wanted.update(data.get("props", {}))
    parts, props, weapon = _soldier(entry, wanted)
    body = parts.meta["makehuman"]
    kept, results = {}, {}
    for name, data in recipes.items():
        if data.get("props") and props is None:
            results[name] = {"ok": False, "reason": "broń bez rekwizytów przeładowania"}
            continue
        try:
            clip, meta = build_keyframe_clip(body, data, parts, rate_hz=RATE_HZ)
            gate = validate_clip(body, clip, parts=parts, profile=data["profile"])
        except Exception as exc:  # noqa: BLE001 - raport, nie przerwanie całego wypieku
            results[name] = {"ok": False, "reason": f"{type(exc).__name__}: {exc}"}
            continue
        failures = [{k: f[k] for k in ("check", "what", "value", "limit")} for f in gate["failures"]]
        results[name] = {"ok": gate["ok"], "duration_s": round(float(clip.duration), 3), "failures": failures,
                         "events": [e["name"] for e in meta.get("events", [])] if isinstance(meta, dict) else []}
        if gate["ok"]:
            kept[name] = (clip, meta)
    out = {"model": mid, "weapon": weapon, "clips": results, "kept": sorted(kept), "glb": entry["glb"]}
    if not check_only and kept:
        path = (out_dir / Path(entry["glb"]).name) if out_dir else WWIII_ROOT / entry["glb"]
        used = {p for _c, meta in kept.values() for p in meta.get("props", {})}
        extra = {} if corrections is None else {"correction_samples": corrections}
        rep = export_motion_glb(parts, kept, path, props=[p for p in (props or []) if p[0] in used], **extra)
        out["corrections"] = corrections
        out["triangles"] = rep.get("triangles")
        out["kib"] = path.stat().st_size // 1024
    out["seconds"] = round(time.time() - t0, 1)
    print(f"[ANIM] {mid:20s} {weapon:14s} {len(kept):2d}/{len(results)} klipów  {out['seconds']:6.1f}s  "
          f"odrzucone: {[n for n, r in results.items() if not r['ok']]}", flush=True)
    for name, r in results.items():
        if not r["ok"]:
            why = r.get("reason") or "; ".join(f"{f['check']} {f['what']} {f['value']:.3f}>{f['limit']}" for f in r["failures"][:4])
            print(f"       {mid}/{name}: {why}", flush=True)
    return out


def _safe(args):
    try:
        return bake_one(*args)
    except Exception:  # noqa: BLE001
        return {"model": args[0], "error": traceback.format_exc()}


def _report(results: list[dict], corrections: int) -> None:
    old = json.loads(REPORT.read_text(encoding="utf-8")) if REPORT.is_file() else {"models": {}}
    old["models"].update({r["model"]: r for r in results})
    old.update(schema="alpenfront.infantry_animations.v1", clips=list(CLIPS), rate_hz=RATE_HZ, corrections=corrections)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(old, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ids", default="", help="modele po przecinku (domyślnie wszystkie z drużyn)")
    ap.add_argument("--clips", default="", help="klipy po przecinku (domyślnie wszystkie)")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--check", action="store_true", help="tylko bramka, bez zapisu GLB i raportu")
    ap.add_argument("--corrections", type=int, default=CORRECTIONS,
                    help="klatki korekcyjne odzieży na klip (0: samo LBS; domyślnie %(default)s)")
    ap.add_argument("--out-dir", default="", help="zapis GLB do katalogu próbnego zamiast assets/out (bez raportu)")
    args = ap.parse_args()
    catalog = models()
    ids = [x for x in args.ids.split(",") if x] or list(catalog)
    clips = [x for x in args.clips.split(",") if x] or list(CLIPS)
    unknown = sorted(set(ids) - set(catalog)) + sorted(set(clips) - set(CLIPS))
    if unknown:
        ap.error(f"nieznane: {unknown}")
    bootstrap()
    from mpx.motion.keyframe_clip import load_keyframe_recipe
    for name in clips:                         # błędy formy przepisu przed uruchomieniem procesów
        load_keyframe_recipe(CLIPS[name])
    out_dir = Path(args.out_dir) if args.out_dir else None
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)
    jobs = [(mid, catalog[mid], clips, args.check, args.corrections, out_dir) for mid in ids]
    write_report = not args.check and not out_dir
    results = []
    with concurrent.futures.ProcessPoolExecutor(max_workers=args.workers) as ex:
        # Each model goes into the report as soon as it is baked: a long bake cut short keeps what it finished.
        for r in ex.map(_safe, jobs):
            results.append(r)
            if write_report and "error" not in r:
                _report([r], args.corrections)
    errors = [r for r in results if "error" in r]
    for r in errors:
        print(f"[BŁĄD] {r['model']}\n{r['error']}", flush=True)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
