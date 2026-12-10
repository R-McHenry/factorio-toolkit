"""The 5.1 readings (ISOTROPY-AUDIT migration step 4), each a pure turn of the thing's own
frame, and ``fk migrate-frames``, which keeps a map still across them: one small test per promise.

- A single machine turns about its origin, the top-left corner of its footprint facing north.
- A Stack grows from its origin along its cells' FAR normal: n never moves cell 0.
- A Bus's port letters are its own: the same stub, turned with the bus, at every rot.
- ``migrate-frames`` rewrites an old design so it lays what it laid, and refuses a second run.
"""
import os
import shutil
import tempfile
import unittest

from fkcore import expand, fkp, frames, lang, migrate_frames
from fkcore.catalog import Catalog
from fkcore.elaborate import ElabError, elaborate

CAT = Catalog.load()


def laid(src):
    f = lang.parse(src, "<t>")
    flat = elaborate(f, dict(f.modules), CAT)
    lay, notes = expand.expand_factory(flat, CAT)
    return flat, lay, notes


def tiles(lay, key):
    return sorted(fkp.tiles_of(CAT, lay.entities[key]))


class SingleMachineTest(unittest.TestCase):
    def test_a_pump_turns_about_its_origin(self):
        _flat, lay, _notes = laid("p = Pump<fluid=water> @(4, 0, rot 1)")
        self.assertEqual(tiles(lay, "p/m0"), [(2, 0), (3, 0)])

    def test_a_single_machine_lands_where_its_frame_says(self):
        for rot in range(4):
            flat, lay, _notes = laid(f"c = Chest<provider> @(3, 2, rot {rot})")
            b = frames.Box(0, 0, 1, 1, flat.frames.find("c")).in_(flat.frames)
            self.assertEqual(tiles(lay, "c/c0"), [(int(b.x0), int(b.y0))], rot)


STACK = """
module Cell size 3x2 {
  port a : in iron-plate @s1
  port b : out iron-plate @n1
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
            got[rot] = {k: frames.Point(lay.entities[f"bus/{k}"].x, lay.entities[f"bus/{k}"].y,
                                        flat.frames).in_(me)
                        for k in ("load1", "tap1")}
            got[rot] = {k: (p.x, p.y) for k, p in got[rot].items()}
        for rot in (1, 2, 3):
            self.assertEqual(got[rot], got[0], rot)

    def test_a_side_along_the_bus_is_refused(self):
        with self.assertRaisesRegex(ElabError, "two sides, n and s"):
            laid("bus = Bus<belts=2, length=12, item=iron-plate, load=e1> @(4, 0)")


OLD = """
module Cell size 3x2 {
  port a : in iron-plate @s1
  port b : out iron-plate @n1
  stack a -> b
  c = Chest<provider> @(1, 0)
  net p: a -> c, b
}
s   = Stack<cell=Cell, n=4> @(10, 20)
p   = Pump<fluid=water> @(30, 3, rot 1)
bus = Bus<belts=2, length=12, item=iron-plate, load=s1, tap=n9> @(40, 40, rot 2)
src = Chest<requester, item=iron-plate, rate=1/s> @(0, 0)
box = Chest<provider, limit=2> @(0, 2)
net a: src -> bus.load1
net b: bus.tap1 -> box
"""


class MigrateFramesTest(unittest.TestCase):
    def test_an_old_design_lays_what_it_laid_and_once_only(self):
        d = tempfile.mkdtemp()
        try:
            path = os.path.join(d, "old.fk")
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(OLD)
            texts, notes = migrate_frames.migrate(path, CAT)
            self.assertTrue(notes[-1].endswith("lie where they lay"), notes)
            text = texts[os.path.abspath(path)]
            self.assertIn("Stack<cell=Cell, n=4> @(10, 26)", text)
            self.assertIn("@(32, 3, rot 1)", text)     # its tiles 30 and 31, about (32, 3)
            self.assertIn("load=n1, tap=s9", text)
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
            with self.assertRaises(ValueError):
                migrate_frames.migrate(path, CAT)
        finally:
            shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
