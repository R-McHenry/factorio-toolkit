"""New drivers join a seeded carrier where the net's reach is met (S4, N3; router pass 40).

The story's fault (pass 39 (ii)): with every trunk piece seeded, a second line's drivers were
sent to the seed's nearest way in, the trunk's head where the first line already stands, and the
net failed "no way from its drivers into the seed". The ways in are now the seed's open backs
and the sides of its straight belts fed from behind, on tiles nothing stands on, and, for the
default reach, only those whose seed downstream reaches every consumer the seed serves; each
driver goes to the nearest of those. Where none exists, the reason names the seed piece that
would have to change. No game.
"""
import unittest

from fk.design.edit import seed
from fk.router import standing as st
from fk.router.search import rows
from fk.router.search.route import NetJob, _seed_ways
from tests._judgekit import asks, cat, design, judge, lay, route

GROWN = '''
box (0, 0) (10, 3)
port s1: in iron-plate @(0, 0, w) rate=5/s
MORE
port d: out iron-plate @(10, 0, e) rate=10/s
net n: s1 DRIVERS -> d
'''


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


def _trunk(n=11):
    belts = [rows.Entity(f"~n/b{x}", "transport-belt", (x, 0), 4, {"net": "n"}) for x in range(n)]
    # a hand at (6, 1) picks from the trunk at (6, 0) and drops into a chest at (6, 2)
    hand = rows.Entity("~n/h0", "inserter", (6, 1), 0, {"net": "n"})
    return belts, [hand]


class Ways(unittest.TestCase):

    def test_S4_N3_ways_in_are_upstream_of_every_consumer(self):
        belts, hands = _trunk()
        job = NetJob("n", taps=[("chest", (6, 2, 7, 3))])
        ways, span, why = _seed_ways(cat(), job, belts, hands, [], [((-1, 0), 1)], [])
        self.assertTrue(ways, why)
        entered = {int(k.split("b")[-1]) for _t, _h, k in ways}
        self.assertTrue(all(x <= 6 for x in entered), ways)
        self.assertIn(((-1, 0), 1, "~n/b0"), ways)          # the open back
        self.assertIn(((3, 1), 0, "~n/b3"), ways)           # a side, the belt fed from behind
        self.assertNotIn("~n/b0", {k for t, _h, k in ways if t != (-1, 0)})  # b0 has nothing behind
        self.assertIn("from ~n/b0 at 0,0 to ~n/b6 at 6,0", span)

    def test_N3_a_net_of_reach_any_joins_anywhere(self):
        belts, hands = _trunk()
        job = NetJob("n", taps=[("chest", (6, 2, 7, 3))], any=True)
        ways, _span, _why = _seed_ways(cat(), job, belts, hands, [], [((-1, 0), 1)], [])
        self.assertIn("~n/b9", {k for _t, _h, k in ways})

    def test_S4_a_way_something_stands_on_is_none_and_the_reason_names_the_piece(self):
        belts, hands = _trunk(3)              # b0..b2; the hand at 6 is past them: no need
        job = NetJob("n", taps=[("chest", (1, 2, 2, 3))])
        hands = [rows.Entity("~n/h0", "inserter", (1, 1), 0, {"net": "n"})]
        walls = [rows.Entity(f"w{x}{y}", "wooden-chest", (x, y), None, {})
                 for x in range(-1, 4) for y in (-1, 0, 1) if (x, y) not in
                 {(0, 0), (1, 0), (2, 0), (1, 1)}]
        ways, _span, why = _seed_ways(cat(), job, belts, hands, walls, [((-1, 0), 1)], [])
        self.assertEqual(ways, [])
        self.assertIn("would have to change", why)
        self.assertIn("~n/b", why)


class Grown(unittest.TestCase):

    def test_S4_a_second_driver_joins_a_whole_seeded_trunk_every_seed_kept(self):
        d1 = design(GROWN.replace("MORE", "").replace("DRIVERS", ""), head=False)
        first = route(d1).layout
        mine = [e for e in first.route_of("n") if e.owned_by != "player"]
        src = GROWN.replace("MORE", "port s2: in iron-plate @(5, 3, s) rate=5/s") \
                   .replace("DRIVERS", ", s2")
        d = design(src, head=False)
        rws = [f"{e.key.split('/')[-1]} {e.name} {first.xy(e)[0]},{first.xy(e)[1]} "
               f"{'NESW'[(first.dir(e) or 0) // 4]}" for e in mine]
        d = seed(d, "n", [lay(d.layout, rws).entities[r.split()[0]] for r in rws])
        t = asks(d)
        r = route(d, st.standing_layout(d, first), t)
        placed = r.layout
        for e in mine:
            self.assertTrue(any(placed.xy(x) == first.xy(e) and x.owned_by == "player"
                                for x in placed.route_of("n")), e.key)
        j = judge(d, placed, t, routed=r)
        self.assertTrue(j.verdict.complete, j.lines)


if __name__ == "__main__":
    unittest.main()
