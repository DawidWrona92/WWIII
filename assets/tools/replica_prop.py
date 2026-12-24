#!/usr/bin/env python3
"""Rekwizyt mapy z Kuźni Replik: statyczne GLB (bliski i "-far") w godot/waldpass/replicas; mapa bierze je zamiast modeli z wypieku.

    python assets/tools/replica_prop.py cars --forge ../skills-replik [--only vehicle__golf1] [--out KATALOG]

Moduł `assets/recipes/replicas/props/<nazwa>.py` daje `PROPS` = {nazwa pliku: funkcja(far) -> obiekt z `parts()` i MATERIALS}.
"""
import argparse
import importlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("module")
    ap.add_argument("--forge", type=Path, required=True)
    ap.add_argument("--only")
    ap.add_argument("--out", type=Path, default=ROOT/"godot/waldpass/replicas")
    args = ap.parse_args()
    forge = args.forge.resolve()
    here = ROOT/"assets/recipes/replicas"
    sys.path[:0] = [str(forge/"replica-forge"), str(forge/"asset-forge"), str(ROOT/"assets/tools"), str(here/"vehicles"), str(here/"props")]
    from replica_vehicle import export_static
    for name, make in importlib.import_module(args.module).PROPS.items():
        if args.only and not name.startswith(args.only):
            continue
        for far in (False, True):
            model = make(far)
            if model is None:                                                         # drobiazgi znikają z daleka, bez drugiej wersji
                continue
            print(json.dumps(export_static(model, args.out/f"{name}{'-far' if far else ''}.glb"), ensure_ascii=False))


if __name__ == "__main__":
    main()
