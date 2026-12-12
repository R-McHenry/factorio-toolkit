"""SPEC E1: the toolkit can find every end and report it (``steps.ends``).

An end (SPEC part 1) is a cell that at least one inserter takes from into a machine and that
nothing else leaves but inserters dropping into a sink; what feeds it does not matter. Each case
places a small design, lays its carriers by hand (an inserter's direction faces its pickup) and
reads the ends of the layout."""
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from fkcore import fkp, steps  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402

CAT = Catalog.load()

#: plates from a chest at (0, 0) to a gear machine
PLATES = ("src = Chest<requester, item=iron-plate, rate=4/s> @(0, 0)\n"
          "a = Assembler<recipe=iron-gear-wheel> @(%d, %d)\n"
          "net fe: src -> a\n")


class _Case(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fkends-")
        self.addCleanup(shutil.rmtree, self.dir, True)

    def laid(self, text, carriers):
        """(flat, the placed layout with ``carriers``, ``e`` lines, laid over it)."""
        path = os.path.join(self.dir, "t.fk")
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        mods = [steps.Module("t", "t", path)]
        flat = steps.elaborate(mods, CAT).flats["t"]
        lay = steps.place({"t": flat}, mods, CAT).layouts["t"]
        lines = "\n".join(l.strip() for l in carriers.strip().splitlines())
        return flat, fkp.loads(fkp.dumps(lay) + lines + "\n")

    def ends(self, text, carriers):
        flat, lay = self.laid(text, carriers)
        got = steps.ends(flat, lay, CAT)
        for r in got.rows:        # the cell is the carrier's own, read on the cell side
            self.assertIn(r.cell, set(lay.cells(CAT, lay.entities[r.key])), r)
        return got


class FindEveryEnd(_Case):
    """SPEC E1."""

    def test_a_belt_that_stops_under_an_inserter_is_an_end(self):
        got = self.ends(PLATES % (4, 3), """
            e ~fe/i0 inserter 1,0 W net=fe
            e ~fe/b0 transport-belt 2,0 E net=fe
            e ~fe/b1 transport-belt 3,0 E net=fe
            e ~fe/b2 transport-belt 4,0 E net=fe
            e ~fe/i1 inserter 4,1 N net=fe""")
        self.assertEqual(got.rows, [steps.EndRow(
            (4, 0), "~fe/b2", "transport-belt", ("R",), ("~fe/i1",), ("a/m0",), ("fe",),
            (("~fe/b1", "straight"),))])
        # the hand at the chest drops in line with the belt: the right lane alone
        self.assertEqual(got.ends, got.rows)
        self.assertTrue(got.lines[0].startswith("1 end;"), got.lines)

    def test_an_underground_exit_is_an_end(self):
        got = self.ends(PLATES % (5, 3), """
            e ~fe/i0 inserter 1,0 W net=fe
            e ~fe/b0 transport-belt 2,0 E net=fe
            e ~fe/u0 underground-belt 3,0 E net=fe ug=in
            e ~fe/u1 underground-belt 5,0 E net=fe ug=out
            e ~fe/i1 inserter 5,1 N net=fe""")
        self.assertEqual([(r.cell, r.key, r.end, r.fed, r.machines) for r in got.rows],
                         [((5, 0), "~fe/u1", True, (("~fe/u0", "tunnel"),), ("a/m0",))])

    def test_a_hold_chest_between_two_hands_is_an_end_fed_by_an_inserter(self):
        # the route's own chest between two hands (a carry): an inserter takes from it into
        # the machine and nothing else leaves, so it is an end, fed by the first hand
        got = self.ends(PLATES % (5, 1), """
            e ~fe/i0 inserter 1,0 W net=fe
            e ~fe/c0 wooden-chest 2,0 net=fe
            e ~fe/i1 inserter 3,0 W net=fe""")
        self.assertEqual(got.rows, [steps.EndRow(
            (2, 0), "~fe/c0", "wooden-chest", (), ("~fe/i1",), ("a/m0",), ("fe",),
            (("~fe/i0", "drop"),))])

    def test_a_hand_from_machine_to_machine_has_no_end(self):
        # one inserter from the chest into the machine: the cell between is the hand itself,
        # which no inserter takes from, and the chest is a connection, not an end
        got = self.ends(PLATES % (3, 1), "e ~fe/i0 inserter 1,0 W net=fe")
        self.assertEqual(got.rows, [])

    def test_a_through_belt_with_a_taking_inserter_is_not_an_end(self):
        got = self.ends(PLATES % (3, 3), """
            e ~fe/i0 inserter 1,0 W net=fe
            e ~fe/b0 transport-belt 2,0 E net=fe
            e ~fe/b1 transport-belt 3,0 E net=fe
            e ~fe/b2 transport-belt 4,0 E net=fe
            e ~fe/i1 inserter 3,1 N net=fe""")
        self.assertEqual([(r.cell, r.key, r.end, r.leaves) for r in got.rows],
                         [((3, 0), "~fe/b1", False, (("~fe/b2", "straight"),))])
        self.assertEqual(got.ends, [])
        # the belt runs on to (4, 0), which no inserter takes from: no row
        self.assertEqual(steps.search(got, area=(4, 0, 4, 0)), [])

    def test_a_two_lane_end_where_one_lane_is_taken(self):
        # plates on the right lane (a hand in line), copper on the left (a hand across from
        # the south); the hand at the end is filtered to plates and takes the plates' lane
        text = ("src = Chest<requester, item=iron-plate, rate=4/s> @(0, 2)\n"
                "cu = Chest<requester, item=copper-plate, rate=4/s> @(3, 4)\n"
                "a = Assembler<recipe=iron-gear-wheel> @(7, 2)\n"
                "box = Chest<provider> @(10, 6)\n"
                "net fe: src -> a\nnet cu: cu -> box\n")
        got = self.ends(text, """
            e ~fe/i0 inserter 1,2 W net=fe
            e ~fe/b0 transport-belt 2,2 E net=cu|fe
            e ~fe/b1 transport-belt 3,2 E net=cu|fe
            e ~fe/b2 transport-belt 4,2 E net=cu|fe
            e ~cu/i0 inserter 3,3 S net=cu
            e ~fe/i1 inserter 5,2 W net=fe filter=iron-plate""")
        (r,) = got.rows
        self.assertEqual((r.cell, r.end, r.lanes, r.nets, r.machines),
                         ((4, 2), True, ("R",), ("cu", "fe"), ("a/m0",)))
        # unfiltered, it takes both lanes
        got = self.ends(text, """
            e ~fe/i0 inserter 1,2 W net=fe
            e ~fe/b0 transport-belt 2,2 E net=cu|fe
            e ~fe/b1 transport-belt 3,2 E net=cu|fe
            e ~fe/b2 transport-belt 4,2 E net=cu|fe
            e ~cu/i0 inserter 3,3 S net=cu
            e ~fe/i1 inserter 5,2 W net=fe""")
        self.assertEqual(got.rows[0].lanes, ("L", "R"))
        self.assertEqual([r.key for r in steps.search(got, net="cu")], ["~fe/b2"])

    def test_a_turned_even_sided_machine(self):
        # a 2x2 furnace turned a quarter: its cells are its north-facing ones turned about its
        # origin (SPEC G11, G12), and (7, 5) is one of them only turned. The hand that drops
        # there feeds the furnace; with the furnace unturned it drops into nothing and the belt
        # under it is no end
        text = ("ore = Chest<requester, item=iron-ore, rate=4/s> @(0, 3)\n"
                "f = Furnace<recipe=iron-plate> @(6, 6, rot %d)\n"
                "net fo: ore -> f\n")
        belt = """
            e ~fo/i0 inserter 1,3 W net=fo
            """ + "\n".join(f"e ~fo/b{x} transport-belt {x},3 E net=fo" for x in range(2, 8)) + """
            e ~fo/i1 inserter 7,4 N net=fo"""
        flat, lay = self.laid(text % 1, belt)
        self.assertIn((7, 5), set(lay.cells(CAT, lay.entities["f/m0"])))
        got = self.ends(text % 1, belt)
        self.assertEqual([(r.cell, r.takers, r.machines, r.nets) for r in got.rows],
                         [((7, 3), ("~fo/i1",), ("f/m0",), ("fo",))])
        flat, lay = self.laid(text % 0, belt)
        self.assertNotIn((7, 5), set(lay.cells(CAT, lay.entities["f/m0"])))
        self.assertEqual(self.ends(text % 0, belt).rows, [])


class AsAStep(_Case):
    """SPEC E1 in a build: the ``ends`` step reports every end of each routed factory."""

    def test_a_build_reports_its_ends(self):
        from fkcore import script
        from fkcore import script as scriptmod
        d = os.path.join(self.dir, "game")
        os.makedirs(d)
        with open(os.path.join(d, "t.fk"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("src = Chest<requester, item=iron-plate, rate=9/s> @(0, 0)\n"
                     "g = AsmRow<n=2, recipe=iron-gear-wheel> @(8, 0)\n"
                     "out = Chest<provider, rate=2/s> @(18, 4)\n"
                     "net fe: src -> g\nnet gw: g -> out\n")
        with open(os.path.join(d, "nauvis.surface"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("surface nauvis\nterrain none\nplace t = t origin 0,0 rot 0 box 0,0 29,19\n")
        fkb = os.path.join(d, "nauvis.build.fkb")
        with open(fkb, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("unread hand=fast-inserter pole=medium-electric-pole\n"
                     "read_surface nauvis\nread_terrain none\nelaborate\nsize\nplace\n"
                     "route --store none --ug yellow\nends\n")
        code, ctx = scriptmod.run_fkb(fkb, CAT, echo=lambda _s: None, resume=False)
        self.assertEqual(code, 0)
        got = ctx.ends_found["t"]
        self.assertEqual(got.rows, steps.ends(ctx.flats["t"], ctx.layouts["t"], CAT).rows)
        with open(os.path.join(d, "out", "ends.txt"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn(f"t: {got.lines[0]}", text)
        with open(fkb, encoding="utf-8") as fh:
            self.assertIn("b.ends(", script.to_python(fh.read(), fkb))


if __name__ == "__main__":
    unittest.main()
