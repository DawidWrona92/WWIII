"""Local repairs drawn onto the existing roads using their measured tangents."""
import numpy as np
from PIL import Image, ImageDraw


def paving_repairs(out, contract, routes, character):
    size = (contract["dimensions"]["widthM"] + 1, contract["dimensions"]["heightM"] + 1)
    image = Image.new("L", size)
    draw = ImageDraw.Draw(image)
    segments = np.concatenate([
        np.stack((p[:-1], p[1:]), axis=1)
        for route in routes if route["surface"] == "road"
        for p in (np.asarray(route["points"])[:, [0, 2]],)
    ])
    for patch in character["pavingRepairs"]:
        direction = segments[:, 1] - segments[:, 0]
        offset = np.asarray(patch["at"]) - segments[:, 0]
        f = np.clip(np.sum(offset * direction, axis=1) / np.sum(direction ** 2, axis=1), 0, 1)
        projected = segments[:, 0] + f[:, None] * direction
        nearest = np.argmin(np.sum((projected - patch["at"]) ** 2, axis=1))
        center = projected[nearest]
        tangent = direction[nearest] / np.linalg.norm(direction[nearest])
        normal = np.array([tangent[1], -tangent[0]])
        offsets = ((-0.58, -0.37), (-0.10, -0.49), (0.50, -0.43),
                   (0.54, 0.11), (0.28, 0.48), (-0.43, 0.39))
        draw.polygon([tuple(center + a * patch["length"] * tangent + b * patch["width"] * normal)
                      for a, b in offsets], fill=patch["tone"])
    image.save(out / "paving-repairs.png")
