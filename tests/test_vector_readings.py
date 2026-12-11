"""Each thing turns as a pure turn of its own frame: one small test per promise.

- A single machine turns about its origin cell.
- A Stack grows from its origin along its cells' FAR normal: n never moves cell 0.
- A Bus's port letters are its own: the same stub, turned with the bus, at every rot.
"""
import unittest

from fkcore import expand, frames, lang
from fkcore.catalog import Catalog
from fkcore.elaborate import ElabError, elaborate

CAT = Catalog.load()


def laid(src):
    f = lang.parse(src, "<t>")
    flat = elaborate(f, dict(f.modules), CAT)
    lay, notes = expand.expand_factory(flat, CAT)
    return flat, lay, notes


def tiles(lay, key):
    return sorted(lay.cells(CAT, lay.entities[key]))


class SingleMachineTest(unittest.TestCase):
    def test_a_pump_turns_about_its_origin(self):
        _flat, lay, _notes = laid("p = Pump<fluid=water> @(2, 0, rot 1)")
        self.assertEqual(tiles(lay, "p/m0"), [(2, 0), (3, 0)])

    def test_a_single_machine_lands_where_its_frame_says(self):
        for rot in range(4):
            flat, lay, _notes = laid(f"c = Chest<provider> @(3, 2, rot {rot})")
            b = frames.Box(0, 0, 1, 1, flat.frames.find("c")).in_(flat.frames)
            self.assertEqual(tiles(lay, "c/c0"), [(int(b.x0), int(b.y0))], rot)


STACK = """
module Cell size 3x2 {
  port a : in iron-plate @(1, 1, s)
  port b : out iron-plate @(1, 0, n)
  stack a -> b
  c = Chest<provider> @(1, 0)
  net p: a -> c, b
}
s = Stack<cell=Cell, n=N> @(10, 20)
"""


class StackGrowthTest(unittest.TestCase):
    def test_cell_0_stays_at_the_origin_whatever_n(self):
        for n in (1, 2, 5):
            flat, lay, _notes = laid(STACK.replace("N", str(n)))
            self.assertEqual(expand.placed_box(flat, lay, "s/0", CAT), (10, 20, 13, 22), n)
            if n > 1:      # growing north: cell 1 above cell 0
                self.assertEqual(expand.placed_box(flat, lay, "s/1", CAT), (10, 18, 13, 20))


class BusLettersTest(unittest.TestCase):
    SRC = """
bus = Bus<belts=2, length=12, item=iron-plate, load=s1, tap=n9> @(40, 40, rot ROT)
src = Chest<requester, item=iron-plate, rate=1/s> @(0, 0)
box = Chest<provider, limit=2> @(0, 2)
net a: src -> bus.load1
net b: bus.tap1 -> box
"""

    def test_the_letters_turn_with_the_bus(self):
        got = {}
        for rot in range(4):
            flat, lay, notes = laid(self.SRC.replace("ROT", str(rot)))
            self.assertEqual(notes, [], rot)
            me = flat.frames.find("bus")
            # each port's belt (one tile) by its cell, read in the bus's own frame
            got[rot] = {k: frames.Tile(*lay.xy(lay.entities[f"bus/{k}"]), flat.frames).in_(me)
                        for k in ("load1", "tap1")}
            got[rot] = {k: (p.x, p.y) for k, p in got[rot].items()}
        for rot in (1, 2, 3):
            self.assertEqual(got[rot], got[0], rot)

    def test_a_side_along_the_bus_is_refused(self):
        with self.assertRaisesRegex(ElabError, "two sides, n and s"):
            laid("bus = Bus<belts=2, length=12, item=iron-plate, load=e1> @(4, 0)")


if __name__ == "__main__":
    unittest.main()
