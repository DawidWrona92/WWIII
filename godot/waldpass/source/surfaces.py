"""Pictures of the ground: height, moisture and the surface classes, separate from game rules."""
import numpy as np
from PIL import Image

SURFACES = (
    ("grass", "#829465"), ("forest_floor", "#50674b"), ("rock", "#9d9a8b"),
    ("gravel", "#b2a488"), ("asphalt", "#656c75"), ("wet_meadow", "#627d67"),
    ("mud", "#88644c"), ("shallow_water", "#79aebb"), ("deeper_water", "#406c81"),
    ("cultivated_ground", "#ac945f"), ("dirt_track", "#947353"),
)


def surface_layers(out, heights, cell, ditch=None):
    with Image.open(out / "terrain-mask.png") as land, Image.open(out / "hydrology.png") as hydro:
        ground = np.asarray(land)
        water = np.asarray(hydro.resize(land.size, Image.Resampling.BILINEAR))
    dz, dx = np.gradient(heights, cell)
    slope = np.asarray(Image.fromarray(np.hypot(dz, dx).astype(np.float32)).resize(
        (ground.shape[1], ground.shape[0]), Image.Resampling.BILINEAR))
    ids = np.zeros(ground.shape[:2], dtype=np.uint8)
    ids[ground[:, :, 3] > 100] = 1
    ids[slope > 0.62] = 2
    ids[ground[:, :, 2] > 24] = 9
    ids[ground[:, :, 1] > 85] = 3
    ids[ground[:, :, 1] > 198] = 10
    ids[water[:, :, 0] > 61] = 5
    ids[water[:, :, 0] > 156] = 6
    ids[water[:, :, 1] > 14] = 7
    ids[water[:, :, 1] > 87] = 8
    ids[ground[:, :, 0] > 127] = 4
    if ditch is not None:
        # Ditch floors hold water: wet meadow where they cut through grass or fields.
        floor = np.asarray(Image.fromarray(ditch.astype(np.float32)).resize(
            (ground.shape[1], ground.shape[0]), Image.Resampling.BILINEAR))
        ids[(floor > 0.32) & np.isin(ids, [0, 9])] = 5
    Image.fromarray(ids).save(out / "surface-index.png")
    palette = np.asarray([tuple(bytes.fromhex(color[1:])) for _, color in SURFACES], dtype=np.uint8)
    Image.fromarray(palette[ids]).save(out / "maps/surfaces.png")
    return [dict(id=name, color=color) for name, color in SURFACES]


def save_masks(output, wetness, water_depth, paved):
    """Moisture, depth of water and where paving lies, one cell per metre."""
    data = np.uint8(np.clip(np.stack((wetness, water_depth / 1.2, paved), axis=-1), 0, 1) * 255)
    Image.fromarray(data).save(output)


def heightmap_png(heights, limits, target):
    low, high = limits
    scaled = (heights - low) / (high - low)
    if np.min(scaled) < 0 or np.max(scaled) > 1:
        raise ValueError(f"Terrain elevation outside PNG range: {heights.min():.2f}–{heights.max():.2f} m")
    Image.fromarray(np.rint(scaled * 65535).astype(np.uint16)).save(target)
