"""Siatka na zdjęciu wzorcowym, do odczytania punktów dla Kuźni Ruchu (docs/KUZNIA-RUCHU.md).
python godot/tools/photo_grid.py zdjecie.jpg siatka.png [wzor.json]   współrzędne są w pikselach zdjęcia"""
import json
import sys
from PIL import Image, ImageDraw

photo = Image.open(sys.argv[1]).convert("RGB")
k = max(1, round(1400 / max(photo.size)))
big = photo.resize((photo.width * k, photo.height * k), Image.LANCZOS)
draw = ImageDraw.Draw(big)
for x in range(0, photo.width, 20):
    draw.line([(x * k, 0), (x * k, big.height)], fill=(255, 255, 0) if x % 100 == 0 else (90, 90, 90), width=1)
    if x % 100 == 0:
        draw.text((x * k + 3, 2), str(x), fill=(255, 0, 0))
for y in range(0, photo.height, 20):
    draw.line([(0, y * k), (big.width, y * k)], fill=(255, 255, 0) if y % 100 == 0 else (90, 90, 90), width=1)
    if y % 100 == 0:
        draw.text((3, y * k + 2), str(y), fill=(255, 0, 0))
if len(sys.argv) > 3:
    for name, at in json.load(open(sys.argv[3]))["points"].items():
        x, y = at[0] * k, at[1] * k
        draw.ellipse([x - 6, y - 6, x + 6, y + 6], outline=(0, 255, 255), width=3)
        draw.text((x + 8, y - 6), name, fill=(0, 255, 255))
big.save(sys.argv[2])
