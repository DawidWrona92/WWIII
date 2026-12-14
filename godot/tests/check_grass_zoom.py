"""Audit --zoom against a matching --without-grass pass and optional baseline."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "Skills/modern-pixel/tools"))
from check_shaders_godot import load, luminance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("current", type=Path)
    parser.add_argument("hidden", type=Path)
    parser.add_argument("--before", type=Path)
    parser.add_argument("--repeat", type=Path)
    args = parser.parse_args()
    runs = [p for p in vars(args).values() if p]
    cameras = json.loads((args.current / "cameras.json").read_text())
    stats = {}
    for run in runs:
        stats[run] = json.loads((run / "render.json").read_text())
        if json.loads((run / "cameras.json").read_text()) != cameras or stats[run].keys() != cameras.keys():
            sys.exit(f"{run}: inconsistent capture")
    if not {"zoom_160", "zoom_240", "zoom_319", "zoom_320", "zoom_321"} <= cameras.keys():
        sys.exit("Missing zoom samples")
    errors = []
    print("m  before_px  current_px  mean_abs_luma  extra_calls  extra_primitives")
    for key in sorted(cameras):
        distance = int(key.removeprefix("zoom_"))
        hidden = load(args.hidden, key)
        current = load(args.current, key)
        if current.shape != hidden.shape or luminance(hidden).std() < 2:
            sys.exit(f"{key}: size mismatch or empty frame")

        # Same RGB mask as the Forge fade check. Count only differences
        # against the identical camera with grass disabled, never adjacent frames.
        def affected(frame):
            return int((np.abs(frame - hidden).max(axis=2) > 12).sum())

        active, off = stats[args.current][key], stats[args.hidden][key]
        calls = active["calls"] - off["calls"]
        primitives = active["primitives"] - off["primitives"]
        pixels = affected(current)
        luma = np.abs(luminance(current) - luminance(hidden)).mean()
        before = None
        if args.before:
            old = load(args.before, key)
            before = affected(old)
            if distance <= 160 and not np.array_equal(old, current):
                errors.append(f"{key}: near view changed")
        if args.repeat and not np.array_equal(load(args.repeat, key), current):
            errors.append(f"{key}: non-repeatable frame")
        if off["grass"] or active["grass"] != (distance < 320):
            errors.append(f"{key}: unexpected visibility")
        if distance >= 320 and (calls or primitives or pixels):
            errors.append(f"{key}: grass still drawn")
        if distance <= 160 and (pixels == 0 or calls <= 0):
            errors.append(f"{key}: missing grass")
        if distance == 319 and (pixels or luma > 0.001):
            errors.append(f"{key}: residual grass before cutoff")
        print(distance, before, pixels, f"{luma:.6f}", calls, primitives)
    if errors:
        sys.exit("\n".join(errors))


if __name__ == "__main__":
    main()
