"""5.5.3 (exp11): ``fk layout FILE MODULE`` names a child whose hint covers a port's tile, and
with ``--all`` places it afresh (a row on an in-port's tile left the net nowhere to start from at
the next build)."""
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from fkcore import layout  # noqa: E402
from fkcore.elaborate import elaborate_file  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402

CAT = Catalog.load()
SRC = """module Parts box (0,0) (19,9) {
  port fe : in iron-plate @(0, 4, w)
  g = Assembler<recipe=iron-gear-wheel> @(1, 4)
  b = Assembler<recipe=transport-belt>  @(15, 3)
  net fe: fe -> g, b
  net gear: g -> b
}

parts = Parts @(0, 0)
"""


class PortTileTest(unittest.TestCase):
    def run_layout(self, all_):
        d = tempfile.mkdtemp(prefix="fklayport-")
        self.addCleanup(shutil.rmtree, d, True)
        path = os.path.join(d, "m.fk")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(SRC)
        lines, _code = layout.layout_file(path, elaborate_file(path, CAT), CAT, "Parts", all_)
        return lines

    def test_a_child_on_a_port_tile_is_said_and_moved_with_all(self):
        lines = self.run_layout(True)
        self.assertTrue(any(l.strip().startswith("on-port parts/g:") and "placed afresh" in l
                            for l in lines), lines)
        moved = [l for l in lines if l.strip().startswith("g = Assembler")]
        self.assertEqual(len(moved), 1, lines)
        self.assertNotIn("@(1, 4)", moved[0])
        fixed = self.run_layout(False)
        self.assertTrue(any("on-port parts/g:" in l and "--all moves it" in l for l in fixed),
                        fixed)


if __name__ == "__main__":
    unittest.main()
