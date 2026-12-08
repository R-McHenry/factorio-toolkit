"""fkcore.oracle in a real game (SPEC.md O1-O5). Needs the laptop's Factorio (FK_LAPTOP_FACTORIO,
default the Steam install); skipped without it.

    python -m unittest tests.test_oracle -v

Budget: about 30 s. One oracle is shared by the layout tests (boot is the cost, game time is
cheap); O1 and O4 start their own.
"""
import math
import os
import sys
import unittest

from fkcore import fkp, oracle
from fkcore.catalog import Catalog

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))

HAVE_GAME = os.path.isfile(oracle.EXE)
CAT = Catalog.load()


def belt_line(n=10, name="transport-belt"):
    """``n`` belts heading east on row 0, net iron: tail ``~iron/b0.in``, head ``~iron/b<n-1>.out``."""
    lay = fkp.Layout(level="factory", name=f"line-{name}", size=(n, 1))
    for i in range(n):
        lay.add(fkp.Entity(key=f"~iron/b{i}", name=name, x=i + 0.5, y=0.5, dir=4,
                           attrs={"net": "iron"}))
    return lay


def gear_cell(recipe="iron-gear-wheel", machine="assembling-machine-2", item="iron-plate",
              out_rate="4"):
    """A chest of plates -> two fast inserters -> an assembler -> two fast inserters -> a chest.
    The inserters face their pickup side (W: pick from the west, drop to the east)."""
    lay = fkp.Layout(level="factory", name=f"cell-{recipe}", size=(8, 3))
    lay.add(fkp.Entity("src/c0", "steel-chest", 0.5, 0.5, None, {"item": item}))
    lay.add(fkp.Entity("src/c1", "steel-chest", 0.5, 1.5, None, {"item": item}))
    lay.add(fkp.Entity("~in/i0", "fast-inserter", 1.5, 0.5, 12, {"net": "in"}))
    lay.add(fkp.Entity("~in/i1", "fast-inserter", 1.5, 1.5, 12, {"net": "in"}))
    lay.add(fkp.Entity("cell/m0", machine, 3.5, 1.5, 0, {"recipe": recipe}))
    lay.add(fkp.Entity("~out/i0", "fast-inserter", 5.5, 0.5, 12, {"net": "out"}))
    lay.add(fkp.Entity("~out/i1", "fast-inserter", 5.5, 1.5, 12, {"net": "out"}))
    lay.add(fkp.Entity("dst/c0", "steel-chest", 6.5, 0.5, None, {"rate": out_rate}))
    lay.add(fkp.Entity("dst/c1", "steel-chest", 6.5, 1.5, None, {"rate": out_rate}))
    return lay


@unittest.skipUnless(HAVE_GAME, "no Factorio binary")
class O1StartStop(unittest.TestCase):
    def test_teardown_leaves_nothing(self):
        """O1: the game's folder is deleted and its process has exited when the block ends."""
        with oracle.Oracle(name="o1") as o:
            folder, proc = o.dir, o.proc
            self.assertTrue(os.path.isdir(folder))
            self.assertIsNone(proc.poll())
            self.assertEqual(o.version, "2.1.26" if "2.1.26" in o.game else o.version)
            print(f"\nO1: boot {o.boot_seconds:.1f} s, {o.game}, hands {o.hands}")
        self.assertIsNotNone(proc.poll(), "the game process outlived the oracle")
        self.assertFalse(os.path.exists(folder), "the oracle's folder outlived it")

    def test_error_inside_still_tears_down(self):
        """O1: an error inside the block still kills and deletes."""
        box = {}
        with self.assertRaises(oracle.OracleError):
            with oracle.Oracle(name="o1err") as o:
                box["dir"], box["proc"] = o.dir, o.proc
                o.place(fkp.Layout(level="factory", name="empty", size=(1, 1)))
        self.assertIsNotNone(box["proc"].poll())
        self.assertFalse(os.path.exists(box["dir"]))


@unittest.skipUnless(HAVE_GAME, "no Factorio binary")
class Layouts(unittest.TestCase):
    """One shared oracle; each layout on its own spot, 64 tiles apart."""

    @classmethod
    def setUpClass(cls):
        cls.o = oracle.Oracle(name="layouts").__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.o.__exit__(None, None, None)

    def test_belt_ends_named(self):
        """B18: a belt line's ends are its tail's ``.in`` and its head's ``.out``."""
        p = self.o.place(belt_line(), at=(0, 64))
        self.assertEqual(sorted(p.ends), ["~iron/b0.in", "~iron/b9.out"])
        self.assertEqual(p.ends["~iron/b0.in"].roles, {"driver"})
        self.assertEqual(p.ends["~iron/b9.out"].roles, {"consumer"})
        self.assertTrue(all(e.open for e in p.ends.values()))

    def test_yellow_belt_carries_15(self):
        """O2/O5: a free supply into one yellow belt and a take-everything diagnostic sink at its
        head measure the belt's 15/s (2 lanes x 7.5), exactly, over 60 s."""
        o = self.o
        p = o.place(belt_line(), at=(0, 0))
        o.feed(p, items="iron-plate")
        o.sink(p, "~iron/b9.out", cap=math.inf)
        rows = o.measure(p, 3600, warm=600)
        print("\n" + rows.table())
        got = {(r.end, r.item): r.got for r in rows}
        self.assertEqual(got[("~iron/b9.out", "iron-plate")], 15.0)
        self.assertEqual(got[("~iron/b0.in", "iron-plate")], 15.0)
        self.assertEqual(rows.version, o.version)

    def test_fast_belt_carries_30(self):
        """The same on a fast belt: 30/s."""
        o = self.o
        p = o.place(belt_line(name="fast-transport-belt"), at=(0, 128))
        o.feed(p, items="iron-plate")
        o.sink(p, "~iron/b9.out", cap=math.inf)
        rows = o.measure(p, 3600, warm=600)
        got = {r.end: r.got for r in rows}
        self.assertEqual(got["~iron/b9.out"], 30.0)

    def test_no_ask_sink_is_a_connection_check(self):
        """Rory 12-07: an end with no ask takes one item a window (exempt from rate, starves
        nothing) and reports connected."""
        o = self.o
        p = o.place(belt_line(), at=(0, 192))
        modes = o.feed(p, items="iron-plate")
        self.assertEqual(modes["~iron/b9.out"], "proof")
        rows = o.measure(p, 3600, warm=600)
        head = [r for r in rows if r.end == "~iron/b9.out"][0]
        self.assertIsNone(head.asked)
        self.assertTrue(head.connected)
        self.assertAlmostEqual(head.got, 1 / 60)

    def test_capped_sink_takes_its_ask(self):
        """An ask caps the sink: a belt that carries 15/s gives a 6/s ask 6/s."""
        o = self.o
        p = o.place(belt_line(), at=(0, 256))
        o.feed(p, items="iron-plate", asks={"~iron/b9.out": 6})
        rows = o.measure(p, 3600, warm=600)
        head = [r for r in rows if r.end == "~iron/b9.out"][0]
        self.assertEqual((head.asked, head.got, head.connected), (6.0, 6.0, True))

    def test_machine_end(self):
        """A machine end: crafts finished x the recipe's amounts. An assembler 2 (speed 0.75) on
        gears (0.5 s, 2 plates -> 1 gear) makes 1.5 gears/s from 3 plates/s."""
        o = self.o
        p = o.place(gear_cell(), at=(0, 320))
        self.assertEqual(p.ends["cell/m0"].roles, {"driver", "consumer"})
        self.assertEqual(p.dark, 0)
        o.feed(p)
        rows = o.measure(p, 3600, warm=600)
        print("\n" + rows.table())
        got = {(r.end, r.item): r.got for r in rows}
        one = 1 / 60                                  # one craft over the 60 s window
        self.assertAlmostEqual(got[("cell/m0", "iron-plate")], 3.0, delta=2 * one)
        self.assertAlmostEqual(got[("cell/m0", "iron-gear-wheel")], 1.5, delta=one)
        both = got[("dst/c0", "iron-gear-wheel")] + got[("dst/c1", "iron-gear-wheel")]
        self.assertAlmostEqual(both, 1.5, delta=2 * one)

    def test_machine_end_two_products(self):
        """products_finished counts crafts, not items: copper cable (1 plate -> 2 cables) on an
        assembler 1 (speed 0.5) reads 2 cables/s from 1 plate/s."""
        o = self.o
        p = o.place(gear_cell("copper-cable", "assembling-machine-1", "copper-plate"),
                    at=(0, 384))
        o.feed(p)
        rows = o.measure(p, 3600, warm=600)
        got = {(r.end, r.item): r.got for r in rows}
        one = 1 / 60
        self.assertAlmostEqual(got[("cell/m0", "copper-plate")], 1.0, delta=one)
        self.assertAlmostEqual(got[("cell/m0", "copper-cable")], 2.0, delta=2 * one)
        both = got[("dst/c0", "copper-cable")] + got[("dst/c1", "copper-cable")]
        self.assertAlmostEqual(both, 2.0, delta=3 * one)


@unittest.skipUnless(HAVE_GAME, "no Factorio binary")
class O4Determinism(unittest.TestCase):
    def test_same_layout_twice(self):
        """O4: the hourglass 8to8, fed and measured the same way in two separate oracles, gives
        identical rows."""
        import hourglass
        m = hourglass.measure("8to8", CAT)
        runs = []
        for k in range(2):
            with oracle.Oracle(name=f"o4-{k}") as o:
                p = o.place(m["layout"], flat=m["flat"])
                o.feed(p)
                rows = o.measure(p, 120 * 60, warm=60 * 60)
                runs.append((list(rows), rows.start, rows.version))
        print("\n" + "\n".join(f"{r.end} {r.item} {r.asked} {r.got}" for r in runs[0][0]))
        self.assertEqual(runs[0], runs[1])


if __name__ == "__main__":
    unittest.main()
