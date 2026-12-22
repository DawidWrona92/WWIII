"""Independent checks on the baked new Waldpass (no generator imports): what every map must hold, and its own layout."""
import argparse
from pathlib import Path
import sys
import unittest

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "waldpass/tests"))
from audit_bake import MapAudit  # noqa: E402


class NextAudit(MapAudit, unittest.TestCase):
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
    parser.add_argument("--bake", type=Path, default=HERE.parents[1] / "baked")
    NextAudit.bake = parser.parse_args().bake
    unittest.main(argv=[__file__], verbosity=2)
