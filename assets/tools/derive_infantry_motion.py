"""Przepisy ruchu piechoty z karabinem wyprowadzone z biblioteki Kuźni Animacji.

Biblioteka (`Skills/modern-pixel/recipes/motion/library`) układa chód, zwroty, trafienie i śmierć bez broni: ręce
mają własne klucze `arm_l/arm_r`. Żołnierz Alpenfront zawsze trzyma broń, więc tu klucze rąk znikają, broń jest
w niskiej gotowości (`weapon_base: clip:run`), a zmiany potrzebne do przejścia bramki z karabinem są zapisane jako dane:

- trafienie: impuls o połowę łagodniejszy, wolniej narastający, klip 1 s (dłonie na cięższej broni nie przeskakują);
- śmierć: 2,6 s; lewa dłoń puszcza broń przy siadaniu i opiera się o ziemię, broń w prawej opada obok ciała.

    python assets/tools/derive_infantry_motion.py   # zapisuje assets/recipes/motion/rifle_*.json
"""
from __future__ import annotations

import copy
import json

from forge_env import ASSETS_ROOT, SKILLS_ROOT

LIBRARY = SKILLS_ROOT / "modern-pixel" / "recipes" / "motion" / "library"
OUT = ASSETS_ROOT / "recipes" / "motion"
READY = {"aim": 0.0, "offset_m": [0.0, -0.03, -0.02], "rot_deg": [0.0, 0.0, 0.0]}

HIT_IMPULSE = {"rise_s": 0.14, "scale": 0.525, "duration_s": 1.0}
DEATH_SUPPORT_HAND = {          # lewa dłoń puszcza broń: pozycja w świecie (x w lewo, z do przodu), waga kontaktu
    "sit": [0.32, 0.03, -0.05],
    "fall_back": [0.42, 0.04, -0.55],
    "lie": [0.48, 0.04, -0.75],
}
DEATH_WEAPON = {"aim": 0.0, "offset_m": [-0.15, 0.0, 0.05], "rot_deg": [0.0, 0.0, 0.0]}
DEATH_DURATION_S = 2.6       # dłuższy upadek: dłoń puszczająca dłuższą broń nie przeskakuje między klatkami


def _rifle(source: str, name: str, description: str) -> dict:
    data = copy.deepcopy(json.loads((LIBRARY / source).read_text(encoding="utf-8")))
    data.pop("library", None)
    data.update(name=name, description=description, weapon_base="clip:run", provenance=f"derived_from:library/{source}")
    for key in data["keys"]:
        key.pop("arm_l", None)
        key.pop("arm_r", None)
        key.setdefault("weapon", copy.deepcopy(READY))
    return data


def _idle() -> dict:
    """Postój w niskiej gotowości: poza startowa przejścia do klęku z oddechem klatki i drobnym ruchem głowy."""
    source = "postures/stand_to_crouch.json"
    ready = json.loads((LIBRARY.parent / source).read_text(encoding="utf-8"))["keys"][0]
    keys = []
    for phase, breath, look in ((0.0, 0.0, 0.0), (0.45, 1.0, 1.0)):   # pętla: faza 1 = klucz 0
        key = copy.deepcopy(ready)
        key.update(phase=phase, name=f"breath_{phase:g}")
        key["chest_rot"] = [key["chest_rot"][0] - 1.6 * breath, key["chest_rot"][1], key["chest_rot"][2]]
        key["spine_rot"] = [key["spine_rot"][0] - 0.6 * breath, key["spine_rot"][1], key["spine_rot"][2]]
        key["head_rot"] = [key["head_rot"][0], key["head_rot"][1] - 6.0 * look, key["head_rot"][2]]
        keys.append(key)
    return {"format": "keyframe motion, 1.0", "name": "rifle_idle", "provenance": f"derived_from:{source}#stand_ready",
            "description": "Postój z bronią w niskiej gotowości, oddech i rozglądanie się.", "weapon_base": "clip:run",
            "profile": "tactical_posture", "loop": True, "duration_s": 3.2, "speed_mps": 0.0, "hip_x_m": 0.1,
            "tension": 0.5, "cascade_s": {"chest": 0.05, "neck": 0.1, "head": 0.15}, "keys": keys}


def recipes() -> dict[str, dict]:
    out = {
        "rifle_idle": _idle(),
        "rifle_walk": _rifle("walk.json", "rifle_walk", "Chód 1,4 m/s z bronią w niskiej gotowości."),
        "rifle_turn_left": _rifle("turn_left.json", "rifle_turn_left", "Zwrot w lewo z bronią w niskiej gotowości."),
    }
    hit = _rifle("hit_react_front.json", "rifle_hit_react", "Trafienie z przodu z bronią w rękach.")
    hit["duration_s"] = HIT_IMPULSE["duration_s"]
    for impulse in hit["impulses"]:
        impulse["rise_s"] = HIT_IMPULSE["rise_s"]
        for channel, value in list(impulse.items()):
            if channel == "pelvis" or channel.endswith("_rot"):
                impulse[channel] = [round(v * HIT_IMPULSE["scale"], 3) for v in value]
    out["rifle_hit_react"] = hit
    death = _rifle("death_back.json", "rifle_death", "Śmierć z upadkiem na plecy; lewa dłoń puszcza broń przy siadaniu.")
    death["duration_s"] = DEATH_DURATION_S
    for key in death["keys"]:
        if key["name"] in DEATH_SUPPORT_HAND:
            key["hand_contact_l"] = {"pos": DEATH_SUPPORT_HAND[key["name"]], "weight": 1.0}
        if key["name"] in ("fall_back", "lie"):
            key["weapon"] = copy.deepcopy(DEATH_WEAPON)
    out["rifle_death"] = death
    turn_right = json.loads((LIBRARY / "turn_right.json").read_text(encoding="utf-8"))
    out["rifle_turn_right"] = dict(turn_right, name="rifle_turn_right", mirror_of="rifle_turn_left.json",
                                   provenance="derived_from:library/turn_right.json")
    return out


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, data in recipes().items():
        (OUT / f"{name}.json").write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(OUT / f"{name}.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
