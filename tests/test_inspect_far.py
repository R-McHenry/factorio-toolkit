"""fk inspect on an empty area far out hints that a design's cells are offset by its paste (the
planned run's world plot, pasted @-1000,-1000, until its origin moves to map 0,0)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from fkcore import probe  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402

CAT = Catalog.load()


class FarAreaTest(unittest.TestCase):
    def test_world_cells_get_a_hint(self):
        self.assertIn("did you mean 2,33,7,40?", probe.far_hint((1002, 1033, 1007, 1040)))
        self.assertIsNone(probe.far_hint((2, 33, 7, 40)))
        lines = probe.lines({"rows": [], "tick": 5}, (1002, 1033, 1007, 1040), cat=CAT)
        self.assertIn("did you mean", lines[0])


if __name__ == "__main__":
    unittest.main()
