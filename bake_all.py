#!/usr/bin/env python3
"""Prepare a fresh checkout of WWIII for playing in Godot: one command, no manual baking.

    python3 bake_all.py            # everything that is missing
    python3 bake_all.py --verify   # ... and play one match headless to check the game runs
    python3 bake_all.py --force    # bake the map again even if it is up to date

Steps:
  1. tools: Python 3.11+, Node 22+ (the game runs the simulation in Node), Godot 4.6, git;
  2. the asset forge (Skills repository) at the commit the map bake is pinned to, cloned into .cache/skills;
  3. a private Python environment in .cache/venv with the pinned numpy and pillow, on a Python 3.11-3.14 found
     next to the one running this script (py -3.13 etc. on Windows) when that one is newer;
  4. the Waldpass map bake (terrain, roads, buildings, vegetation, props) into godot/waldpass/baked;
  5. checks that the bake matches the simulation's map contract and visibility grid (committed in simulation/);
  6. Godot's import of the project (.godot/), so the first start does not stall;
  7. with --verify: a headless match through the Node bridge, its replay hash compared with Simulation Lab.

Unit models, animations, squad scenes and icons are committed (assets/out, godot/scenes/squads), so they need
no baking. Then: godot --path .
"""
import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / ".cache"
WALDPASS = ROOT / "godot" / "waldpass"
MAPS = (WALDPASS, ROOT / "godot" / "waldpass_next")   # each with source/ and baked/; the second bakes with the kits of the first

SKILLS_URL = "https://github.com/DawidWrona92/Skills.git"
SKILLS_PIN = "17b15dd518a80a3c0cf96f65dec915f9db6b3f56"  # the forge the map bake is pinned to (godot/waldpass/README.md)
PY_REQUIREMENTS = ["numpy==2.3.5", "pillow==11.3.0"]  # Skills: asset-forge/tests/requirements.txt at the pin
GODOT_SERIES = "4.6"
NODE_MAJOR = 22
# The map sources are UTF-8; Windows would read them as cp1250 without Python's UTF-8 mode.
PY_ENV = {"PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
VENV_MIN, VENV_MAX = (3, 11), (3, 14)  # Pythons the pinned numpy and pillow ship ready wheels for


def say(msg):
    print(f"[bake_all] {msg}", flush=True)


def fail(msg):
    print(f"[bake_all] BŁĄD: {msg}", file=sys.stderr, flush=True)
    sys.exit(1)


def run(cmd, **kw):
    say("$ " + " ".join(str(c) for c in cmd))
    result = subprocess.run([str(c) for c in cmd], **kw)
    if result.returncode != 0:
        fail(f"polecenie zakończyło się kodem {result.returncode}: {cmd[0]}")
    return result


# ---------------------------------------------------------------------------------------------------------- tools
def find_godot(explicit):
    candidates = [explicit, os.environ.get("GODOT"), shutil.which("godot"), shutil.which("godot4")]
    if platform.system() == "Darwin":
        candidates.append("/Applications/Godot.app/Contents/MacOS/Godot")
    for c in candidates:
        if c and Path(c).is_dir():
            # A folder from the Windows/Linux zip: prefer the console build (it prints to the terminal).
            exes = sorted(Path(c).glob("Godot*"), key=lambda p: ("console" not in p.name, p.name))
            exes = [p for p in exes if p.is_file() and (p.suffix == ".exe" or os.access(p, os.X_OK))]
            if exes:
                return str(exes[0])
        if c and Path(c).is_file():
            return c
        if c and shutil.which(c):
            return shutil.which(c)
    fail("nie znaleziono Godota 4.6. Podaj ścieżkę: --godot /ścieżka/do/godot albo zmienną GODOT.")


def check_tools(args):
    if sys.version_info < (3, 8):
        fail(f"skrypt potrzebuje Pythona 3.8+, jest {platform.python_version()}")
    if not shutil.which("git") and not args.skills:
        fail("potrzebny git (do pobrania Kuźni) albo --skills z gotowym repozytorium Skills")
    node = os.environ.get("ALPENFRONT_NODE") or shutil.which("node")
    if not node:
        fail(f"potrzebny Node {NODE_MAJOR}+ w PATH albo w ALPENFRONT_NODE (gra liczy mecz w Node)")
    out = subprocess.run([node, "--version"], capture_output=True, text=True).stdout.strip()
    major = int(re.sub(r"^v", "", out).split(".")[0] or 0)
    if major < NODE_MAJOR:
        fail(f"potrzebny Node {NODE_MAJOR}+, jest {out}")
    need_godot = (not args.skip_import) or args.verify
    godot = None
    gv = "pominięty"
    if need_godot:
        godot = find_godot(args.godot)
        gv = subprocess.run([godot, "--version"], capture_output=True, text=True).stdout.strip()
        if not gv.startswith(GODOT_SERIES):
            fail(f"potrzebny Godot {GODOT_SERIES}.x, jest {gv or 'nieznana wersja'} ({godot})")
    say(f"Python {platform.python_version()}, Node {out}, Godot {gv}")
    return godot


# --------------------------------------------------------------------------------------------------------- forge
def prepare_skills(args):
    if args.skills:
        skills = Path(args.skills).resolve()
        if not (skills / "asset-forge").is_dir():
            fail(f"{skills} nie wygląda na repozytorium Skills (brak asset-forge/)")
        head = subprocess.run(["git", "-C", skills, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        if head and head != SKILLS_PIN:
            say(f"UWAGA: Skills w {skills} jest na {head[:8]}, wypiek mapy jest przypięty do {SKILLS_PIN[:8]}")
        return skills
    skills = CACHE / "skills"
    if not (skills / ".git").exists():
        CACHE.mkdir(exist_ok=True)
        run(["git", "clone", "--filter=blob:none", "--no-checkout", SKILLS_URL, skills])
    head = subprocess.run(["git", "-C", skills, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    if head != SKILLS_PIN:
        if subprocess.run(["git", "-C", skills, "cat-file", "-e", SKILLS_PIN + "^{commit}"], capture_output=True).returncode:
            run(["git", "-C", skills, "fetch", "origin", SKILLS_PIN])
        run(["git", "-C", skills, "-c", "advice.detachedHead=false", "checkout", "--force", SKILLS_PIN])
    return skills


def py_version(cmd):
    r = subprocess.run([*cmd, "-c", "import sys; print('%d.%d' % sys.version_info[:2])"], capture_output=True, text=True)
    if r.returncode != 0:
        return None
    try:
        return tuple(int(x) for x in r.stdout.strip().split("."))
    except ValueError:
        return None


def find_bake_python(explicit):
    """A Python the pinned numpy/pillow have ready wheels for (3.11-3.14); the one running this script may be newer."""
    if explicit:
        v = py_version([explicit])
        if not v or not (VENV_MIN <= v <= VENV_MAX):
            fail(f"--python {explicit}: potrzebny Python {VENV_MIN[0]}.{VENV_MIN[1]}-{VENV_MAX[0]}.{VENV_MAX[1]}, jest {v}")
        return [explicit]
    candidates = [[sys.executable]]
    for minor in range(VENV_MAX[1], VENV_MIN[1] - 1, -1):
        if os.name == "nt":
            candidates.append(["py", f"-3.{minor}"])
        elif shutil.which(f"python3.{minor}"):
            candidates.append([shutil.which(f"python3.{minor}")])
    for cmd in candidates:
        v = py_version(cmd)
        if v and VENV_MIN <= v <= VENV_MAX:
            return cmd
    have = ".".join(map(str, sys.version_info[:2]))
    fail(f"wypiek potrzebuje Pythona {VENV_MIN[0]}.{VENV_MIN[1]}-{VENV_MAX[0]}.{VENV_MAX[1]} "
         f"(numpy i pillow nie mają jeszcze gotowych paczek dla {have}). Zainstaluj np. Pythona 3.13 z python.org "
         "obok obecnego, skrypt sam go znajdzie (albo podaj --python ŚCIEŻKA).")


def prepare_venv(args):
    venv = CACHE / "venv"
    py = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    marker = venv / ".requirements"
    want = "\n".join(PY_REQUIREMENTS)
    if py.exists():
        v = py_version([str(py)])
        if not v or not (VENV_MIN <= v <= VENV_MAX):
            say(f"środowisko w {venv} ma Pythona {v}; zakładam je od nowa")
            shutil.rmtree(venv, ignore_errors=True)
    if not py.exists():
        CACHE.mkdir(exist_ok=True)
        base = find_bake_python(args.python)
        run([*base, "-m", "venv", venv])
    if not marker.exists() or marker.read_text() != want:
        run([py, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "--only-binary", ":all:", *PY_REQUIREMENTS])
        marker.write_text(want)
    return py


# ---------------------------------------------------------------------------------------------------------- map
def source_digest(place):
    """What a map's bake depends on in this repository: its sources and the shared kits."""
    h = hashlib.sha256(SKILLS_PIN.encode())
    for source in dict.fromkeys((WALDPASS / "source", place / "source")):
        for p in sorted(source.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                h.update(str(p.relative_to(source)).encode())
                h.update(p.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def bake_map(py, skills, args, place):
    digest, baked = source_digest(place), place / "baked"
    stamp = baked / ".bake-stamp.json"
    if not args.force and (baked / "world.json").exists() and stamp.exists():
        if json.loads(stamp.read_text()).get("source") == digest:
            say(f"mapa {place.name} jest aktualna (pomijam wypiek; --force wymusza)")
            return
    jobs = args.jobs or max(1, min(8, (os.cpu_count() or 2) - 1))
    say(f"wypiek mapy {place.name} ({jobs} procesów, kilka do kilkunastu minut)...")
    started = time.time()
    env = {**os.environ, **PY_ENV, "OPENBLAS_NUM_THREADS": "1"}
    run([py, place / "source" / "bake.py", "--skills", skills, "--jobs", jobs], env=env, cwd=ROOT)
    stamp.write_text(json.dumps({"source": digest, "skills": SKILLS_PIN, "seconds": round(time.time() - started)}, indent=2))
    say(f"wypiek gotowy w {round(time.time() - started)} s")


def check_contract(py, place):
    # The simulation's map contract and visibility grid are committed; the fresh bake must agree with them.
    for script in ("contract_sync.py", "visibility.py"):
        r = subprocess.run([str(py), str(WALDPASS / "source" / script), "--check", "--bake", str(place / "baked")], cwd=ROOT,
                           capture_output=True, text=True, env={**os.environ, **PY_ENV}, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            print(r.stdout + r.stderr, file=sys.stderr)
            fail(f"{script}: wypiek {place.name} różni się od kontraktu symulacji (simulation/design/maps). "
                 "Jeśli zmieniono mapę celowo: uruchom go z --write i zatwierdź zmianę.")
    say(f"wypiek {place.name} zgodny z kontraktem mapy i siatką widoczności symulacji")


# -------------------------------------------------------------------------------------------------------- godot
def godot_import(godot):
    say("import projektu w Godocie (pierwszy raz kilka minut)...")
    started = time.time()
    r = subprocess.run([godot, "--headless", "--path", str(ROOT), "--import"], capture_output=True, text=True)
    errors = [l for l in (r.stdout + r.stderr).splitlines() if l.startswith(("ERROR", "SCRIPT ERROR"))]
    if r.returncode != 0:
        print("\n".join(errors[-20:]), file=sys.stderr)
        fail(f"import Godota zakończył się kodem {r.returncode}")
    say(f"import gotowy w {round(time.time() - started)} s" + (f" ({len(errors)} ostrzeżeń ERROR w logu)" if errors else ""))


def verify(godot):
    say("kontrola: mecz w Godocie bez okna przez pomost Node, hash powtórki porównany z Simulation Lab...")
    for name in ("waldpass", "waldpass-next"):
        r = subprocess.run([godot, "--headless", "--path", str(ROOT), "-s", "res://godot/tests/bridge_replay_test.gd", "--", "--map", name],
                           capture_output=True, text=True)
        line = next((l for l in r.stdout.splitlines() if l.startswith("{") and '"equal"' in l), None)
        if not line or not json.loads(line).get("equal"):
            print(r.stdout[-2000:] + r.stderr[-2000:], file=sys.stderr)
            fail(f"mecz z Godota na mapie {name} nie zgadza się z Simulation Lab")
    say("mecz z Godota zgodny z Simulation Lab")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--godot", help="ścieżka do Godota 4.6 (domyślnie GODOT, potem godot w PATH)")
    ap.add_argument("--skills", help="gotowe repozytorium Skills zamiast klonu w .cache/skills")
    ap.add_argument("--python", help="Python 3.11-3.14 do środowiska wypieku (domyślnie znaleziony sam)")
    ap.add_argument("--jobs", type=int, help="procesy wypieku budynków (domyślnie liczba rdzeni - 1, maks. 8)")
    ap.add_argument("--force", action="store_true", help="wypiecz mapę od nowa")
    ap.add_argument("--skip-import", action="store_true", help="bez importu Godota")
    ap.add_argument("--verify", action="store_true", help="na koniec rozegraj mecz bez okna i porównaj z Simulation Lab")
    args = ap.parse_args()

    godot = check_tools(args)
    skills = prepare_skills(args)
    py = prepare_venv(args)
    for place in MAPS:
        bake_map(py, skills, args, place)
        check_contract(py, place)
    if not args.skip_import:
        godot_import(godot)
    if args.verify:
        verify(godot)
    say("gotowe. Gra: godot --path .")


if __name__ == "__main__":
    main()
