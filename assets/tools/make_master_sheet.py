"""Build a master visual consistency contact sheet combining QC renders across factions/categories."""
from __future__ import annotations

import json
from pathlib import Path
from PIL import Image, ImageDraw

WWIII_ROOT = Path(__file__).resolve().parents[2]
ASSETS_ROOT = WWIII_ROOT / "assets"
CATALOG_PATH = ASSETS_ROOT / "asset-catalog.json"


def build_group_sheet(title: str, entries: list[dict], out_path: Path, thumb_size=(340, 260), cols=4, char_col: int = 4) -> None:
    tiles = []
    for e in entries:
        qc = WWIII_ROOT / e["qc"]
        if not qc.is_file():
            continue
        im = Image.open(qc).convert("RGB")
        # Extract the ISO RTS tile (bottom-middle or column 4/5 depending on layout)
        if e["assetCategory"] == "character":
            ncols = 6 if im.width >= 1800 else 5
            tw = im.width // ncols
            cidx = min(char_col, ncols - 1)
            crop = im.crop((tw * cidx, 0, tw * (cidx + 1), im.height))
        else:
            # 3 columns x 2 rows -> bottom-middle is ISO RTS (45)
            tw, th = im.width // 3, im.height // 2
            crop = im.crop((tw, th, tw * 2, im.height))
        crop = crop.resize(thumb_size, Image.Resampling.LANCZOS)
        d = ImageDraw.Draw(crop)
        lbl = f"{e['id']} ({e['faction']})"
        d.rectangle([4, crop.height - 22, 10 + 7 * len(lbl), crop.height - 4], fill=(16, 18, 22))
        d.text((8, crop.height - 19), lbl, fill=(245, 245, 240))
        tiles.append(crop)

    if not tiles:
        return
    w, h = thumb_size
    rows = -(-len(tiles) // cols)
    out = Image.new("RGB", (w * cols, h * rows + 36), (24, 28, 32))
    ImageDraw.Draw(out).text((12, 10), f"ALPENFRONT 1985 — {title} ({len(tiles)} assets)", fill=(245, 245, 238))
    for i, t in enumerate(tiles):
        out.paste(t, ((i % cols) * w, 36 + (i // cols) * h))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out.save(out_path)
    print(f"Saved {out_path} ({len(tiles)} tiles)")


def main() -> int:
    cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    entries = cat["entries"]
    build_group_sheet("VEHICLES & ARTILLERY", [e for e in entries if e["assetCategory"] == "vehicle"], ASSETS_ROOT / "out" / "master_vehicles_sheet.png", cols=4)
    build_group_sheet("HELICOPTERS (AIR)", [e for e in entries if e["assetCategory"] == "air"], ASSETS_ROOT / "out" / "master_air_sheet.png", cols=3)
    chars = [e for e in entries if e["assetCategory"] == "character"]
    build_group_sheet("INFANTRY & TEAMS (PBR)", chars, ASSETS_ROOT / "out" / "master_characters_sheet.png", thumb_size=(220, 300), cols=6, char_col=4)
    build_group_sheet("INFANTRY & TEAMS (CLAY)", chars, ASSETS_ROOT / "out" / "master_characters_clay_sheet.png", thumb_size=(220, 300), cols=6, char_col=5)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
