"""5.2.1, inserters as moves of the lane search, on by default (kernel 0.5.14).

An inserter is a carrier like a belt: a hand off a belt of the tree onto a new belt (a branch in
a splitter's place, ``carry``), a long hand the same two tiles out (``long_carry``), and a long
hand's hop in the middle of a leg, over what lies between (``lanesearch.HOP``: a crossing in an
underground pair's place). Each is priced as the inserter item it lays, and offered only where
one hand passes what the goals below it take. One test a promise."""
import math
import unittest

from fkcore import arms, avail, centres, connect, expand, lang, lanesearch as ls, route, routed
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate
from fkcore.steiner import DX, DY, Grid

CAT = Catalog.load()
A, F = 1, ls.FOREIGN
#: the lane search's prices with the kinds a carry may be (a build's come from its allowed
#: hands, ``route.route_ctx``; the search's own defaults name none)
KINDS = dict(ls.COSTS, carry_kinds=(("inserter", 0.83), ("fast-inserter", 2.31)),
             long_carry_name="long-handed-inserter", long_carry_rate=1.15)
SIZE = 16


def _rot(p, r):
    """Tile ``p`` turned ``r`` quarter turns clockwise about the square map's centre."""
    x, y = p
    for _ in range(r):
        x, y = SIZE - 1 - y, x
    return x, y


def _rect(rc, r):
    a, b = _rot((rc[0], rc[1]), r), _rot((rc[2] - 1, rc[3] - 1), r)
    return (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]) + 1, max(a[1], b[1]) + 1)


def _grid(occ):
    occ = set(occ)
    occ |= {(x, y) for x in range(-1, SIZE + 1) for y in (-1, SIZE)}
    occ |= {(x, y) for x in (-1, SIZE) for y in range(-1, SIZE + 1)}
    return Grid(occ, (), {0: set(), 1: set()})


def _long_hands(tree):
    """[(hand tile, the tile it picks from, the tile it drops on)] the long carry hands."""
    return [(q, key[1], tile) for q, name, _g, key, tile in tree.drops
            if isinstance(key, tuple) and name == "long-handed-inserter"]


def wall_job(r=0, lanes=(A, A), flow=0.5):
    """A belt end on one side of a wall (another net's belt: every tile of row 6 taken), a
    machine taking ``flow``/s on the other, all turned ``r`` quarter turns."""
    occ = {_rot((x, 6), r) for x in range(SIZE)}
    goal = ls.Tap("m", _rect((7, 11, 9, 13), r), {A}, k=1, flow=flow)
    job = ls.LaneJob(["a"], starts={A: [(_rot((8, 0), r), (2 + r) % 4, lanes)]}, goals=[goal])
    return _grid(occ), job


class CrossTest(unittest.TestCase):
    def test_a_long_hand_carries_a_net_over_a_belt_in_every_rotation(self):
        for r in range(4):
            with self.subTest(rot=r):
                grid, job = wall_job(r)
                res = ls.route(grid, job, costs=KINDS)
                self.assertEqual(res.problems, [])
                tree = res.trees[A]
                self.assertEqual(tree.counts()["undergrounds"], 0)
                hops = _long_hands(tree)
                self.assertEqual(len(hops), 1)
                q, pick, drop = hops[0]
                wall = _rot((0, 6), r)
                axis = 1 if r % 2 == 0 else 0
                # the hand two tiles from each belt, the wall between the belt it picks from
                # and the hand or between the hand and the belt it drops on
                self.assertEqual(abs(q[0] - pick[0]) + abs(q[1] - pick[1]), 2)
                self.assertEqual(abs(q[0] - drop[0]) + abs(q[1] - drop[1]), 2)
                lo, hi = sorted((pick[axis], drop[axis]))
                self.assertTrue(lo < wall[axis] < hi)
                # the belt it picks from ends there, and the new belt holds the net alone
                end = next(s for s in tree.own() if (s[0], s[1]) == pick)
                self.assertNotIn(end, tree.succ)
                root = next(s for s in tree.roots if (s[0], s[1]) == drop)
                self.assertEqual(set(tree.lanes[root]) - {ls.EMPTY}, {A})

    def test_a_flow_past_one_long_hand_tunnels(self):
        grid, job = wall_job(flow=3.0)
        tree = ls.route(grid, job, costs=KINDS).trees[A]
        self.assertEqual(_long_hands(tree), [])
        self.assertGreater(tree.counts()["undergrounds"], 0)


class SplitTest(unittest.TestCase):
    def test_a_long_hand_branches_off_a_belt_that_runs_on(self):
        # a belt from the west edge to an end on the east one; a machine north of a wall
        # beside it: the branch to it is a long hand over the wall off the belt, which runs on
        occ = {(x, 7) for x in range(SIZE)}
        goals = [ls.Fixed("end", (15, 8), 1, (ls.ANY, ls.ANY), nets={A}),
                 ls.Tap("m", (7, 1, 9, 3), {A}, k=1, flow=0.5)]
        job = ls.LaneJob(["a"], starts={A: [((0, 8), 1, (A, A))]}, goals=goals, flow=0.5)
        res = ls.route(_grid(occ), job, costs=KINDS)
        self.assertEqual(res.problems, [])
        tree = res.trees[A]
        self.assertEqual(tree.counts()["splitters"], 0)
        hands = _long_hands(tree)
        self.assertEqual(len(hands), 1)
        _q, pick, _drop = hands[0]
        trunk = next(s for s in tree.own() if (s[0], s[1]) == pick)
        self.assertIn(trunk, tree.succ)                 # the belt it picks from runs on


class MixTest(unittest.TestCase):
    def test_no_hand_carries_off_a_belt_another_net_is_on(self):
        # the crossing above, the belt holding another design's items on its right lane: a
        # hand would take them too, so the net goes over the wall by a tunnel
        grid, job = wall_job(lanes=(A, F))
        res = ls.route(grid, job, costs=KINDS)
        tree = res.trees[A]
        self.assertEqual([d for d in tree.drops if isinstance(d[3], tuple)], [])
        self.assertGreater(tree.counts()["undergrounds"], 0)


BURNERS = """
ore   = MinerRow<n=4, resource=iron-ore, drill=burner-mining-drill, fuel=coal> @(4, 2)
coal  = Chest<requester, item=coal, rate=0.5/s> @(0, 2)
smelt = SmelterRow<n=2, recipe=iron-plate, fuel=coal> @(4, 12)
box   = Chest<provider, limit=4> @(14, 18)
net ore_: ore -> smelt
net fuel: coal -> ore, smelt
net plates: smelt -> box
"""


def carry_hands(layout, net):
    """The inserters of ``net`` that pick off one of its belts and drop onto another."""
    belts = {(math.floor(e.x), math.floor(e.y)) for e in layout.entities.values()
             if e.name == "transport-belt" and e.attrs.get("net") == net}
    out = []
    for e in layout.entities.values():
        if "inserter" in e.name and e.attrs.get("net") == net:
            pd = arms.tiles(e.name, e.dir, e.attrs, (math.floor(e.x), math.floor(e.y)))
            if pd is not None and pd[0] in belts and pd[1] in belts:
                out.append(e)
    return out


class CoalTest(unittest.TestCase):
    """SPEC J1: a route with hands as carriers is graded like any other."""

    def setUp(self):
        saved = avail._snapshot
        avail._snapshot = avail.Snapshot()
        self.addCleanup(setattr, avail, "_snapshot", saved)

    def test_a_coal_line_feeds_a_row_of_burners_by_hand(self):
        # four burner drills and two stone furnaces on one coal net: a hand carries the coal
        # on from the belt (no splitter), and every burner gets the coal it asks for
        f = lang.parse(BURNERS, "t.fk")
        flat = elaborate(f, dict(f.modules), CAT, "t")
        lay = centres.enter(expand.expand_factory(flat, CAT)[0], CAT)     # the router's side
        r = route.route_layout(flat, lay, CAT)
        self.assertEqual(r.failed, {})
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
        self.assertEqual({n: x.status for n, x in rep.nets.items()},
                         {"fuel": "connected", "ore_": "connected", "plates": "connected"})
        self.assertFalse([c for c in rep.lines() if "SPILL" in str(c)])
        self.assertTrue(carry_hands(r.layout, "fuel"))  # a hand from belt to belt
        self.assertFalse([e for e in r.layout.entities.values()
                          if e.name == "splitter" and e.attrs.get("net") == "fuel"])
        rr = routed.solve(flat, r.layout, CAT)
        rows = {ln.split()[0]: ln for ln in routed.report(rr)[0] if "coal " in ln}
        asked, got = (float(v) for v in rows["fuel"].split()[2:4])
        self.assertAlmostEqual(got, asked, places=3)



class KindTest(unittest.TestCase):
    """5.2.1: a carry hand is a kind the build allows: the cheapest allowed short kind that
    passes its flow, and a long one only where the long hand is allowed."""

    def setUp(self):
        saved = avail._snapshot
        avail._snapshot = avail.Snapshot()
        self.addCleanup(setattr, avail, "_snapshot", saved)

    def routed(self, **kw):
        f = lang.parse(STEAM, "t.fk")
        flat = elaborate(f, dict(f.modules), CAT, "t")
        lay = centres.enter(expand.expand_factory(flat, CAT)[0], CAT)     # the router's side
        r = route.route_layout(flat, lay, CAT, **kw)
        self.assertEqual(r.failed, {})
        return r

    def test_the_cheapest_allowed_kind_and_long_hands_only_where_allowed(self):
        from fkcore.handopts import Choice
        from fkcore.routesettings import NetSettings
        for allow in (["inserter", "fast-inserter"], ["fast-inserter"]):
            with self.subTest(allow=allow):
                kinds = {e.name for e in carry_hands(self.routed(hands_allow=allow).layout, "fuel")}
                # the coal's carry hands, short ones of the cheapest allowed kind
                self.assertEqual(kinds - {"long-handed-inserter"}, {allow[0]})
        # the far row off: no long hand carries
        hands = NetSettings().hands
        hands.far = Choice("off")
        r = self.routed(net_settings={"": NetSettings(hands=hands)})
        self.assertNotIn("long-handed-inserter",
                         {e.name for e in carry_hands(r.layout, "fuel")})


STEAM = open(__file__.replace("tests" + __import__("os").sep + "test_inserter_moves.py",
                              "agent/docs/examples/steam.fk".replace("/", __import__("os").sep)),
             encoding="utf-8").read()


if __name__ == "__main__":
    unittest.main()
