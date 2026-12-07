"""Build genuine BEFORE vs AFTER visual comparison sheets and clay overview for Iteration I."""
from __future__ import annotations

import json
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
BEFORE = ROOT / "reports" / "iter1_before"
OUT = ROOT / "out"
REPORTS = ROOT / "reports"


def _side_by_side(before_path: Path, after_path: Path, out_path: Path, title: str) -> None:
    im_b = Image.open(before_path).convert("RGB")
    im_a = Image.open(after_path).convert("RGB")
    target_h = 900
    b_w = int(im_b.width * target_h / im_b.height)
    a_w = int(im_a.width * target_h / im_a.height)
    im_b = im_b.resize((b_w, target_h), Image.Resampling.LANCZOS)
    im_a = im_a.resize((a_w, target_h), Image.Resampling.LANCZOS)
    pad = 16
    hdr = 42
    canvas = Image.new("RGB", (b_w + a_w + pad * 3, target_h + hdr + pad * 2), (24, 28, 32))
    draw = ImageDraw.Draw(canvas)
    draw.text((pad, 12), f"{title}   |   LEFT: BEFORE (commit 4ded442)   |   RIGHT: AFTER (Iteration I Geometry Rebuild)", fill=(240, 242, 236))
    canvas.paste(im_b, (pad, hdr + pad))
    canvas.paste(im_a, (b_w + pad * 2, hdr + pad))
    canvas.save(out_path)
    print(f"Saved {out_path} ({canvas.size[0]}x{canvas.size[1]})")


def _clay_overview(out_path: Path) -> None:
    """Extract the CLAY ISO panel from representative rebuilt vehicles, helicopters, and characters."""
    samples = [
        ("us_m151", OUT / "vehicles" / "us_m151_qc_views.png", (3, 2, 2, 1)),
        ("us_m35", OUT / "vehicles" / "us_m35_qc_views.png", (3, 2, 2, 1)),
        ("su_uaz_med", OUT / "vehicles" / "su_uaz_med_qc_views.png", (3, 2, 2, 1)),
        ("su_gaz", OUT / "vehicles" / "su_gaz_qc_views.png", (3, 2, 2, 1)),
        ("su_bmd1", OUT / "vehicles" / "su_bmd1_qc_views.png", (3, 2, 2, 1)),
        ("vdv_d30", OUT / "vehicles" / "vdv_d30_qc_views.png", (3, 2, 2, 1)),
        ("us_uh60", OUT / "air" / "us_uh60_qc_views.png", (3, 2, 2, 1)),
        ("us_ch47c", OUT / "air" / "us_ch47c_qc_views.png", (3, 2, 2, 1)),
        ("us_ah1s", OUT / "air" / "us_ah1s_qc_views.png", (3, 2, 2, 1)),
        ("su_mi8", OUT / "air" / "su_mi8_qc_views.png", (3, 2, 2, 1)),
        ("su_mi24", OUT / "air" / "su_mi24_qc_views.png", (3, 2, 2, 1)),
        ("us_mg", OUT / "characters" / "us_mg_qc_views.png", (6, 1, 5, 0)),
        ("us_dragon", OUT / "characters" / "us_dragon_qc_views.png", (6, 1, 5, 0)),
        ("vdv_rifle", OUT / "characters" / "vdv_rifle_qc_views.png", (6, 1, 5, 0)),
        ("vdv_aa", OUT / "characters" / "vdv_aa_qc_views.png", (6, 1, 5, 0)),
    ]
    tw, th = 360, 280
    cols = 5
    rows = -(-len(samples) // cols)
    canvas = Image.new("RGB", (tw * cols, th * rows + 36), (24, 28, 32))
    draw = ImageDraw.Draw(canvas)
    draw.text((12, 10), "ALPENFRONT 1985 — ITERATION I CLAY (UNTEXTURED) GEOMETRY OVERVIEW", fill=(240, 242, 236))
    for i, (label, path, (gc, gr, cx, cy)) in enumerate(samples):
        im = Image.open(path).convert("RGB")
        cw, ch = im.width // gc, im.height // gr
        crop = im.crop((cx * cw, cy * ch, (cx + 1) * cw, (cy + 1) * ch))
        crop.thumbnail((tw, th), Image.Resampling.LANCZOS)
        ox, oy = (i % cols) * tw, (i // cols) * th + 36
        tile = Image.new("RGB", (tw, th), (138, 165, 200))
        tile.paste(crop, ((tw - crop.width) // 2, (th - crop.height) // 2))
        canvas.paste(tile, (ox, oy))
        draw.rectangle([ox + 4, oy + th - 22, ox + 12 + 7 * len(label), oy + th - 4], fill=(16, 18, 22))
        draw.text((ox + 8, oy + th - 19), label, fill=(245, 245, 240))
    canvas.save(out_path)
    print(f"Saved {out_path} ({canvas.size[0]}x{canvas.size[1]})")


def main() -> int:
    _side_by_side(BEFORE / "master_vehicles_sheet.png", OUT / "master_vehicles_sheet.png",
                  REPORTS / "iter1_before_after_vehicles.png", "GROUND VEHICLES & ARTILLERY (18)")
    _side_by_side(BEFORE / "master_air_sheet.png", OUT / "master_air_sheet.png",
                  REPORTS / "iter1_before_after_air.png", "HELICOPTERS (9)")
    _side_by_side(BEFORE / "master_characters_sheet.png", OUT / "master_characters_sheet.png",
                  REPORTS / "iter1_before_after_characters.png", "INFANTRY & WEAPON TEAMS (23)")
    _clay_overview(REPORTS / "iter1_clay_overview.png")

    b_rep = {r["id"]: r for r in json.loads((BEFORE / "qc_audit_report.json").read_text())["results"]}
    a_rep = {r["id"]: r for r in json.loads((OUT / "qc_audit_report.json").read_text())["results"]}
    for cat in ("vehicle", "air", "character"):
        b_tris = sum(b_rep[k]["glb_info"]["triangles"] for k in b_rep if b_rep[k]["category"] == cat)
        a_tris = sum(a_rep[k]["glb_info"]["triangles"] for k in a_rep if a_rep[k]["category"] == cat)
        print(f"{cat:10s}: BEFORE total_tris={b_tris:7d} -> AFTER total_tris={a_tris:7d} ({a_tris/b_tris:.2f}x)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
