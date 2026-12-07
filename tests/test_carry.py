"""4.0.27, inserters as carriers in the search (Rory 11-23: "nets to use inserters as well as
belts, splitters, and undergrounds"; "a cost weight on any item"): with a ``carry`` price the
search lays an inserter from one belt to the next as a move of its own. With no ``carry`` price
the search is what it was.

Router 5.0, the finish (W6): a build's nets are the lane search's under carry prices too, and
its carry move is the hop: one hand off a belt of the tree onto a new belt, in a splitter's
place, offered only where one hand passes what the branch takes (``lanesearch._carry_room``).
The tile-state tree's own carry moves (``TreeTest`` below: groups as wide as the flow, a hold
tile laid as a chest, a hop in the middle of a leg) are no longer what a build lays."""
import unittest
from collections import Counter

from fkcore import avail, expand, lang, route, routed, steiner
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate

CAT = Catalog.load()

# one chest of plates out to three gear assemblers apart, their gears back to one chest
FAN = """
module L size 34x24 {
  q  = Chest<requester, item=iron-plate, rate=3> @(1, 10)
  a  = Assembler<recipe=iron-gear-wheel> @(14, 2)
  b  = Assembler<recipe=iron-gear-wheel> @(26, 10)
  c  = Assembler<recipe=iron-gear-wheel> @(14, 19)
  o  = Chest<provider> @(31, 2)
  net fe: q -> a, b, c
  net g: a, b, c -> o
}
h = L @(2, 2)
"""


def routed_fan(costs=None):
    f = lang.parse(FAN, "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    lay = expand.expand_factory(flat, CAT)[0]
    r = route.route_layout(flat, lay, CAT, costs=costs)
    names = Counter(e.name for e in r.layout.entities.values() if e.owner.startswith("~"))
    return flat, r, names


def gears(flat, r):
    """Gears a second into the chest, as the lanes and inserters laid let through."""
    rr = routed.solve(flat, r.layout, CAT)
    return sum(rr.res.flow.get(("h/o/c0", ""), {}).values())


class _Fresh(unittest.TestCase):
    def setUp(self):
        saved = avail._snapshot
        avail._snapshot = avail.Snapshot()
        self.addCleanup(setattr, avail, "_snapshot", saved)


class PricesTest(unittest.TestCase):
    def test_an_item_prices_every_key_it_is_laid_under(self):
        self.assertEqual(route.parse_costs("splitter=40"), {"split": 40.0})
        self.assertEqual(route.parse_costs("inserter=3"), {"tap": 3.0, "carry": 3.0})
        self.assertEqual(route.parse_costs("wooden-chest=1,transport-belt=9"),
                         {"chest": 1.0, "belt": 9.0})

    def test_belts_prices_every_belt_item_at_a_multiple_of_its_default(self):
        d = route._DEFAULT_COSTS
        self.assertEqual(route.parse_costs("belts=10"),
                         {"belt": d["belt"] * 10, "ug": d["ug"] * 10, "split": d["split"] * 10})

    def test_an_unknown_key_is_refused(self):
        with self.assertRaises(ValueError):
            route.parse_costs("rocket-silo=3")

    def test_the_move_is_off_at_the_default_prices(self):
        self.assertFalse(steiner.carry_on())
        self.assertEqual(steiner._carry_k(steiner.COSTS, 1.0), None)

    def test_a_group_is_as_wide_as_its_flow(self):
        k = dict(steiner.COSTS, carry=2.0, carry_rate=2.0, carry_max=6)
        self.assertEqual([steiner._carry_k(k, n) for n in (0, 1.9, 2.0, 2.1, 12.0, 12.1)],
                         [1, 1, 1, 2, 6, None])


class CarryTest(_Fresh):
    def test_no_carry_price_lays_splitters_as_before(self):
        _flat, r, names = routed_fan()
        self.assertEqual(r.failed, {})
        self.assertGreater(names["splitter"], 0)
        self.assertEqual(names["wooden-chest"], 0)

    def test_an_inserter_branch_takes_a_splitters_place(self):
        flat, r, names = routed_fan("carry=2")
        self.assertEqual(r.failed, {})
        self.assertEqual(names["splitter"], 0)
        line = next(ln for ln in r.lines if "h/fe:" in ln)
        self.assertIn("carry inserter", line)
        self.assertAlmostEqual(gears(flat, r), 1.5, places=3)     # 3 plates/s, all of them

    def test_dear_belts_branch_by_hops_and_lay_no_chest(self):
        # the finish, W6: was the tile-state tree's bucket brigade (a chest a hold tile, 20 of
        # them and half the belts). The lane search's carry move is a hop off the tree, not a
        # move in the middle of a leg, and it lays no chest: every branch is a hop, no
        # splitter, and every plate still arrives as gears
        flat, r, names = routed_fan("belts=30,carry=2,chest=1")
        self.assertEqual(r.failed, {})
        self.assertEqual((names["splitter"], names["wooden-chest"]), (0, 0))
        line = next(ln for ln in r.lines if "h/fe:" in ln)
        self.assertRegex(line, r"[2-9] carry inserters")
        self.assertAlmostEqual(gears(flat, r), 1.5, places=3)

    def test_a_hop_passes_no_more_than_one_hand_carries(self):
        # three machines at 1/s each behind a fast inserter's 2.5/s: no hop has all three
        # below it (the first try laid one, and the gears came to 1.25/s)
        from fkcore import lanesearch as ls
        flat, r, _names = routed_fan("carry=2")
        hops = [e for e in r.layout.entities.values() if e.owner.startswith("~h/fe")
                and "inserter" in e.name and e.attrs.get("net") == "h/fe"]
        self.assertTrue(hops)
        self.assertTrue(ls.carry_on({"carry": 2.0}))
        self.assertFalse(ls.carry_on(ls.COSTS))
        self.assertAlmostEqual(gears(flat, r), 1.5, places=3)

    def test_a_builds_prices_are_its_own(self):
        # 5.0 step 7: the prices are the build's ``RouteCtx``; the modules' defaults are never
        # written, so there is nothing to put back
        routed_fan("belts=30,carry=2,chest=1")
        self.assertFalse(steiner.carry_on())
        self.assertEqual(steiner.COSTS, route._DEFAULT_COSTS)
        self.assertFalse(hasattr(route, "COSTS"))


class TreeTest(unittest.TestCase):
    """The search alone, on open ground."""

    def grow(self, sinks, **costs):
        grid = steiner.Grid(set())
        return steiner.grow(grid, (2, 10, 1, 0), sinks, costs=costs)

    def sink(self, name, tile, need):
        s = steiner.FixedSink(name, tile, 1)
        s.need = need
        return s

    def test_two_inserters_side_by_side_for_twice_one_hands_flow(self):
        k = dict(carry=2.5, carry_rate=2.0, split=50.0)
        one = self.grow([self.sink("a", (20, 10), 1.0), self.sink("b", (12, 16), 2.0)], **k)
        two = self.grow([self.sink("a", (20, 10), 4.0), self.sink("b", (12, 16), 4.0)], **k)
        self.assertEqual(one["problems"], [])
        self.assertEqual(two["problems"], [])
        self.assertEqual(one["counts"]["splitters"], 0)
        self.assertEqual(one["counts"]["carries"], 1)
        self.assertEqual(two["counts"]["carries"], 2)

    def test_no_branch_below_a_group_with_no_room(self):
        # b's branch leaves by one inserter (2/s); c, 2/s more, may not hang off that branch
        k = dict(carry=2.5, carry_rate=2.0, split=50.0)
        got = self.grow([self.sink("a", (20, 10), 1.0), self.sink("b", (12, 16), 2.0),
                         self.sink("c", (12, 22), 2.0)], **k)
        self.assertEqual(got["problems"], [])
        tree = got["tree"]
        self.assertTrue(all(v >= -1e-9 for v in tree.room().values()))


if __name__ == "__main__":
    unittest.main()
