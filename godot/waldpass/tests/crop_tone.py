"""Porównuje barwę łanu z bliska (siatka GLB) z barwą malowaną z daleka (canopy.png). Bez światła i renderu.

python godot/waldpass/tests/crop_tone.py

Blisko: średnia barw wierzchołków × baseColorFactor, ważona polem trójkątów, liniowo. Daleko: mediana pikseli canopy.png
z działek danej uprawy, z sRGB na liniowe. Stosunek > 1 oznacza, że roślina jest jaśniejsza od swojego obrazu z daleka.
"""
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image

BAKED = Path(__file__).resolve().parents[1] / "baked"
LUMA = np.array([0.2126, 0.7152, 0.0722])
TYPES = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def near_colour(path):
    data = path.read_bytes()
    size = struct.unpack("<I", data[12:16])[0]
    gltf, body = json.loads(data[20:20 + size]), data[28 + size:]

    def read(index):
        accessor = gltf["accessors"][index]
        view = gltf["bufferViews"][accessor["bufferView"]]
        kind, wide = np.dtype(TYPES[accessor["componentType"]]), WIDTH[accessor["type"]]
        start, step = view.get("byteOffset", 0) + accessor.get("byteOffset", 0), view.get("byteStride", kind.itemsize * wide)
        rows = np.ndarray((accessor["count"], wide), kind, body, start, (step, kind.itemsize)).astype(float)
        return rows / np.iinfo(kind).max if accessor.get("normalized") else rows

    total, area = np.zeros(3), 0.0
    for primitive in (p for mesh in gltf["meshes"] for p in mesh["primitives"]):
        at = primitive["attributes"]
        corners = read(primitive["indices"]).astype(int).reshape(-1, 3)
        place = read(at["POSITION"])[corners]
        weight = np.linalg.norm(np.cross(place[:, 1] - place[:, 0], place[:, 2] - place[:, 0]), axis=1)
        factor = gltf["materials"][primitive["material"]].get("pbrMetallicRoughness", {}).get("baseColorFactor", [1, 1, 1, 1])[:3]
        colour = read(at["COLOR_0"])[:, :3][corners].mean(axis=1) if "COLOR_0" in at else np.ones((len(corners), 3))
        total += (colour * factor * weight[:, None]).sum(axis=0)
        area += weight.sum()
    return total / area


def main():
    world = json.loads((BAKED / "world.json").read_text())
    canopy = np.asarray(Image.open(BAKED / "canopy.png").convert("RGBA")).astype(float) / 255
    print(f"{'uprawa':<16}{'blisko':>8}{'daleko':>8}{'stosunek':>10}")
    for key in sorted(k for k in world["assets"] if k.startswith("crop_") and not k.endswith("_edge")):
        pixels = np.array([canopy[min(round(r[3]), canopy.shape[0] - 1), min(round(r[1]), canopy.shape[1] - 1)]
                           for r in world["props"] + world["tactical"]["props"] if r[0] == key])
        pixels = pixels[pixels[:, 3] > 0.5] if len(pixels) else pixels
        near = near_colour(BAKED / "models" / world["assets"][key]["filename"]) @ LUMA
        if len(pixels) == 0:
            print(f"{key:<16}{near:>8.3f}       -         -")
            continue
        srgb = np.median(pixels[:, :3], axis=0)
        far = np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4) @ LUMA
        print(f"{key:<16}{near:>8.3f}{far:>8.3f}{near / far:>10.2f}")


if __name__ == "__main__":
    main()
