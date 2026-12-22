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


class MapAudit:
    """What holds for every map of the game."""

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
        for group in self.world.get("dressing", {}).values():
            required.update(row[0] for row in group["props"])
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


class BakeAudit(MapAudit, unittest.TestCase):
    def test_six_waters(self):
        self.assertEqual(len(self.world["water"]), 6)
        for feature in self.world["water"]:
            if feature["kind"] == "stream":
                self.assertTrue((np.diff(feature["waterline"]) <= 0.0001).all(), feature["name"])

    def test_village_bench_and_asphalt(self):
        village = next(site for site in self.contract["sites"] if site["id"] == "wp-pass-village")
        z, x = np.indices(self.heights.shape) * self.world["cell"]
        bench = ((x - village["x"]) / 160) ** 2 + ((z - village["y"]) / 120) ** 2 <= 1
        self.assertLess(float(np.ptp(np.percentile(self.heights[bench], [5, 95]))), 3)
        with Image.open(self.bake / "terrain-mask.png") as mask:
            for route in self.world["routes"]:
                x, _, z = route["points"][len(route["points"]) // 2]
                asphalt, gravel, *_ = mask.getpixel((round(x), round(z)))
                self.assertEqual(asphalt > gravel, route["surface"] == "road", (route["from"], route["to"]))


    def test_road_cuts_and_fills_have_a_graded_verge(self):
        def height(xz):
            location = xz / self.world["cell"]
            location = np.clip(location, (0, 0), (self.heights.shape[1] - 1, self.heights.shape[0] - 1))
            ix, iz = np.minimum(location.astype(int), (self.heights.shape[1] - 2, self.heights.shape[0] - 2)).T
            u, v = (location - np.column_stack((ix, iz))).T
            a, b = self.heights[iz, ix], self.heights[iz, ix + 1]
            c, d = self.heights[iz + 1, ix], self.heights[iz + 1, ix + 1]
            return np.where(u + v <= 1, a + u * (b - a) + v * (c - a), d + (1 - u) * (c - d) + (1 - v) * (b - d))

        offsets = {True: [], False: []}
        for route in self.world["routes"]:
            axis = np.asarray(route["points"])[3:-3, :][:, [0, 2]]
            direction = np.gradient(axis, axis=0)
            normal = direction[:, [1, 0]] * [-1, 1] / np.linalg.norm(direction, axis=1)[:, None]
            centre = height(axis)
            for side in (-1, 1):
                offsets[route["vehiclePassable"]].extend(abs(height(axis + 18 * side * normal) - centre))
        self.assertLess(float(np.percentile(offsets[True], 95)), 4.5)
        self.assertLess(float(np.percentile(offsets[False], 95)), 12)

    def test_review_layers(self):
        for name in ("height", "topography", "roads", "sectors", "buildings", "vegetation", "collision-navigation"):
            with Image.open(self.bake / "maps" / (name + ".png")) as image:
                self.assertEqual(image.size, self.heights.shape[::-1], name)
                self.assertGreater(np.asarray(image).std(), 0, name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bake", type=Path, default=PROJECT / "baked")
    BakeAudit.bake = parser.parse_args().bake
    unittest.main(argv=[__file__], verbosity=2)
