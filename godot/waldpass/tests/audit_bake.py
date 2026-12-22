"""Independent checks on baked outputs and the canonical scenario (no generator imports)."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct
import unittest

import numpy as np
from PIL import Image

PROJECT = Path(__file__).resolve().parents[1]
CONTRACTS = PROJECT.parents[1] / "simulation/design/maps"


def polygon_overlap(a, b):
    for polygon in (a, b):
        for index in (0, 1):
            edge = polygon[index + 1] - polygon[index]
            axis = np.array([edge[1], -edge[0]])
            u, v = a @ axis, b @ axis
            if u.max() <= v.min() or v.max() <= u.min():
                return False
    return True


class BakeAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = json.loads((cls.bake / "world.json").read_text())
        cls.contract_file = CONTRACTS / f"{cls.world['map']['id']}.json"
        cls.contract = json.loads(cls.contract_file.read_text())
        cls.heights = np.fromfile(cls.bake / "heights.f32", "<f4").reshape(cls.world["rows"], cls.world["columns"])

    def test_exact_contract(self):
        self.assertEqual(self.world["map"], self.contract)
        self.assertEqual(hashlib.sha256(self.contract_file.read_bytes().replace(b"\r\n", b"\n")).hexdigest(), self.world["contractSha256"])
        scale = self.world["cell"]
        self.assertEqual((self.heights.shape[1] - 1) * scale, self.contract["dimensions"]["widthM"])
        self.assertEqual((self.heights.shape[0] - 1) * scale, self.contract["dimensions"]["heightM"])
        self.assertTrue(np.all(np.isfinite(self.heights)))
        for site in self.contract["sites"]:
            x, z = np.floor([site["x"] / scale, site["y"] / scale]).astype(int)
            np.testing.assert_allclose(self.heights[z:z+2, x:x+2], site["elevationM"], atol=0.009)

    def test_measured_contract(self):
        """Cover, concealment and route lengths in the simulation contract come from this bake."""
        import sys
        sys.path.insert(0, str(PROJECT / "source"))
        from contract_sync import apply, measure
        _, changes = apply(self.contract, *measure(self.world))
        self.assertEqual(changes, [], "run source/contract_sync.py --write after the bake")

    def test_heightmap_round_trip(self):
        with Image.open(self.bake / "maps/height.png") as image:
            samples = np.asarray(image)
        self.assertEqual(samples.shape, self.heights.shape)
        low, high = self.world["heightEncodingM"]
        decoded = low + (high - low) * samples.astype(float) / 65535
        np.testing.assert_allclose(decoded, self.heights, atol=0.00009, rtol=0)

    def test_route_connectors(self):
        sites = {s["id"]: s for s in self.contract["sites"]}
        for canon, route in zip(self.contract["routes"], self.world["routes"], strict=True):
            self.assertEqual(canon, {key: route[key] for key in canon})
            a, b = [sites[canon[key]] for key in ("from", "to")]
            self.assertEqual(route["points"][0], [a["x"], a["elevationM"], a["y"]])
            self.assertEqual(route["points"][-1], [b["x"], b["elevationM"], b["y"]])
            distinct = np.linalg.norm(np.diff(np.asarray(route["points"]), axis=0), axis=1)
            self.assertGreater(distinct.min(), 0)
            self.assertLess(distinct.max(), 12)

    def test_buildings_do_not_overlap(self):
        for a, b in itertools.combinations(self.world["buildings"], 2):
            self.assertFalse(polygon_overlap(np.array(a["footprint"]), np.array(b["footprint"])),
                             (a["name"], b["name"]))

    def test_models_and_licenses(self):
        for asset in self.world["assets"].values():
            for filename in asset.values():
                path = self.bake / "models" / filename
                with path.open("rb") as model:
                    magic, version, byte_length = struct.unpack("<4sII", model.read(12))
                self.assertEqual((magic, version, byte_length), (b"glTF", 2, path.stat().st_size), filename)
        required = {building["asset"] for building in self.world["buildings"]} | {prop[0] for prop in self.world["props"]}
        required.update(row[0] for row in self.world.get("tactical", {}).get("props", []))
        self.assertEqual(set(self.world["assets"]), required)
        library = PROJECT / "materials"
        for record in json.loads((library / "sources.json").read_text()).values():
            self.assertEqual(record["license"], "CC0-1.0")
            for texture in record["textures"].values():
                self.assertEqual(hashlib.sha256((library / texture["file"]).read_bytes()).hexdigest(), texture["sha256"])

    def test_surface_index_and_approaches(self):
        with Image.open(self.bake / "surface-index.png") as image:
            ids = np.asarray(image)
        dimensions = self.contract["dimensions"]
        self.assertEqual(ids.shape, (dimensions["heightM"] + 1, dimensions["widthM"] + 1))
        self.assertEqual(len(np.unique(ids)), len(self.world["surfaceCatalog"]))
        for building in self.world["buildings"]:
            approach = building["access"]
            points = np.asarray(approach["points"])
            self.assertGreaterEqual(len(points), 1)
            self.assertTrue(np.all(np.isfinite(points)))
            delta = np.diff(points, axis=0)
            grades = abs(delta[:, 1]) / np.linalg.norm(delta[:, [0, 2]], axis=1)
            limit = 0.30 if approach["kind"] == "vehicle" else 0.48
            self.assertTrue(np.all(grades <= limit + 0.001), building["name"])

    def test_painted_roads_lie_under_the_roads(self):
        """Texel i of the ground maps is metre i, as terrain.gdshader reads them: asphalt centred on its road everywhere."""
        with Image.open(self.bake / "terrain-mask.png") as image:
            red = np.asarray(image)[:, :, 0].astype(float)
        world, off, found = json.loads((self.bake / "world.json").read_text()), np.arange(-6, 6.01, 0.1), []
        for route in world["routes"]:
            P = np.array([(p[0], p[2]) for p in route["points"]]) if route["surface"] == "road" else np.zeros((0, 2))
            for a, b in zip(P[5:-5], P[6:-4]):
                t = (b - a) / max(float(np.hypot(*(b - a))), 1e-9)
                n = np.array([-t[1], t[0]])
                x, z = (a + n * off[:, None]).T
                if min(x.min(), z.min()) < 0 or x.max() >= red.shape[1] - 1 or z.max() >= red.shape[0] - 1:
                    continue
                i, j = x.astype(int), z.astype(int)
                u, v = x - i, z - j
                r = (red[j, i] * (1 - u) + red[j, i + 1] * u) * (1 - v) + (red[j + 1, i] * (1 - u) + red[j + 1, i + 1] * u) * v
                if r[60] > 200 and r[0] < 20 and r[-1] < 20:
                    found.append((a[0], *n, (off * r).sum() / r.sum()))
        found = np.array(found)
        for part in np.array_split(found[found[:, 0].argsort()], 4):          # a wrong scale grows across the map
            self.assertLess(np.abs(np.linalg.lstsq(part[:, 1:3], part[:, 3], rcond=None)[0]).max(), 0.2)

    def test_ways_lie_on_the_ground(self):
        """The sheet of the ways: every kind is there, faces up, lies just over the ground's own triangles, nothing wider than its way."""
        rows = np.fromfile(self.bake / self.world["carriageways"]["file"], "<f4").reshape(-1, 3, 6)
        self.assertEqual(len(rows), self.world["carriageways"]["triangles"])
        self.assertEqual(set(rows[:, 0, 5].astype(int)), {1, 2, 3, 4, 5})
        self.assertTrue((rows[:, :, 5] == rows[:, :1, 5]).all())
        P = rows[:, :, :3].astype(float)
        self.assertLess(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])[:, 1].max(), 1e-3)       # clockwise from above, as Godot draws
        middle, cell = P.mean(1), self.world["cell"]
        x, z = middle[:, 0] / cell, middle[:, 2] / cell
        i, j = np.clip(x.astype(int), 0, self.world["columns"] - 2), np.clip(z.astype(int), 0, self.world["rows"] - 2)
        u, v, H = x - i, z - j, self.heights
        a, b, c, d = H[j, i], H[j, i + 1], H[j + 1, i], H[j + 1, i + 1]
        ground = np.where(u + v < 1, a + (b - a) * u + (c - a) * v, d + (c - d) * (1 - u) + (b - d) * (1 - v))
        over = middle[:, 1] - ground
        self.assertGreater(over.min(), -0.15)         # only the edge slopes into the ground
        self.assertLess(over.max(), 0.06)
        corner = rows[:, :, 4] == 0
        self.assertLessEqual((np.abs(rows[:, :, 3]) - rows[:, :, 4])[~corner].max(), 0.5)

    def test_hydrology_and_wetland_layers(self):
        features = self.world["water"]
        for feature in features:
            vertices = np.asarray(feature["mesh"])
            self.assertEqual(vertices.shape[1], 3)
            self.assertEqual(vertices.shape[0] % 3, 0)
            self.assertTrue(np.all(np.isfinite(vertices)))
            if feature["kind"] != "stream":
                self.assertLess(float(np.ptp(vertices[:, 1])), 0.001)
        with Image.open(self.bake / "hydrology.png") as image:
            mask = np.asarray(image)
        self.assertIn(mask.shape[:2], (self.heights.shape, tuple(self.world["map"]["dimensions"][k] + 1 for k in ("heightM", "widthM"))))
        self.assertGreater((mask[:, :, 0] > 45).sum(), 500)
        self.assertGreater((mask[:, :, 1] > 12).sum(), 100)
        self.assertGreater(sum(item[0] == "tuft" for item in self.world["props"]), 100)

    def test_streams_run_down(self):
        streams = [f for f in self.world["water"] if f["kind"] == "stream"]
        self.assertGreaterEqual(len(streams), 3)
        for feature in streams:
            self.assertTrue((np.diff(feature["waterline"]) <= 0.0001).all(), feature["name"])

    def test_sides_are_even(self):
        """Neither side reaches the middle of the map much sooner."""
        length = {frozenset((r["from"], r["to"])): r["distanceM"] for r in self.contract["routes"]}
        for middle in ("wp-pass-village",):
            us, vdv = (length[frozenset((home, middle))] for home in ("US:HOME", "VDV:HOME"))
            self.assertLess(abs(us - vdv) / max(us, vdv), 0.1, middle)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bake", type=Path, default=PROJECT / "baked")
    BakeAudit.bake = parser.parse_args().bake
    unittest.main(argv=[__file__], verbosity=2)
