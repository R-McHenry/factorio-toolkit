"""4.0.17 ``route --cost``: the router's prices (belt a tile, turn, underground pair, splitter) set
per route, and the open-ground tunnels a belt price above an underground's per-tile price opens."""
import types
import os
import unittest
from unittest import mock

from fkcore import routestep
from fkcore import centres, connect, expand, fkp, lang, lanesearch, route, steiner
from fkcore import fkb as fkbmod
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate
from fkcore.steiner import Grid

CAT = Catalog.load()

BASE = """
ore   = MinerRow<n=2, resource=iron-ore>  @(16, 6, rot 2)
coal  = MinerRow<n=1, resource=coal>      @(26, 3, rot 2)
smelt = SmelterRow<n=2, recipe=iron-plate, fuel=coal> @(6, 12)
pipes = AsmRow<n=1, recipe=pipe>           @(6, 24)
net ore_: ore -> smelt
net fuel: coal -> smelt
net plate: smelt -> pipes
"""


def build(text):
    f = lang.parse(text, "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    lay, _notes = expand.expand_factory(flat, CAT)
    return flat, centres.enter(lay, CAT)


def count(r, name):
    return sum(1 for k, e in r.layout.entities.items() if k.startswith("~") and e.name == name)


def straight(mode, costs):
    """A belt 16 tiles east over open ground by the lane search, at ``costs`` laid over its
    prices. (The finish, W16: this was ``steiner.grow``'s tree until the tile-state tree went.)"""
    k = dict(lanesearch.COSTS, **costs)
    job = lanesearch.LaneJob(["a"], starts={1: [((0, 0), 1, (1, 1))]},
                             goals=[lanesearch.Fixed("g", (16, 0), 1,
                                                     (lanesearch.ANY, lanesearch.ANY), nets={1})])
    with mock.patch.dict(os.environ, {"FK_NATIVE": mode}):
        res = lanesearch.route(Grid(set(), ug_open=bool(k.get("ug_open"))), job, costs=k)
    tree = res.trees[1]
    return tree.counts(), res.problems, sorted(tree.succ.items())


class Prices(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(route.parse_costs("belt=2,ug=8,split=5"),
                         {"belt": 2.0, "ug": 8.0, "split": 5.0})
        self.assertEqual(route.parse_costs(""), {})
        for bad in ("tile=2", "belt", "belt=x", "belt=0", "ug=-1", "max_ug=9"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                route.parse_costs(bad)

    def test_open_ground_only_when_a_pair_pays(self):
        k = dict(steiner.COSTS)
        self.assertFalse(route.ug_open(k))                       # 6 against 5 belts: never
        self.assertTrue(route.ug_open(dict(k, belt=2)))          # 6 against 10
        self.assertFalse(route.ug_open(dict(k, belt=2, ug=10)))  # 10 against 10: a tie, no
        self.assertEqual(route.price_part(ctx=route.RouteCtx()), ())   # the defaults: the old keys

    def test_lines(self):
        self.assertEqual(route.price_lines({}), [])
        lines = route.price_lines({"belt": 2})
        self.assertIn("over open ground too", lines[0])
        self.assertEqual(len(lines), 1)
        self.assertIn("only under what stands", route.price_lines({"split": 6})[0])
        self.assertTrue(route.price_lines({"ug": 3})[1].startswith("COST_BELOW_GUESS"))


class OpenGround(unittest.TestCase):
    def test_defaults_lay_belts(self):
        counts, problems, _succ = straight("0", {})
        self.assertEqual(problems, [])
        self.assertEqual(counts["undergrounds"], 0)

    def test_dear_belts_tunnel(self):
        counts, _problems, _succ = straight("0", {"belt": 2.0, "ug_open": True})
        self.assertGreaterEqual(counts["undergrounds"], 4, counts)  # two pairs or more
        self.assertLess(counts["belts"], 10, counts)

    def test_flag_off_no_tunnel(self):
        """A dear belt alone, without ug_open, still tunnels only under what stands."""
        counts, _problems, _succ = straight("0", {"belt": 2.0})
        self.assertEqual(counts["undergrounds"], 0)

    @unittest.skipUnless(steiner._native is not None, "fkroute not installed")
    def test_native_same(self):
        for costs in ({}, {"belt": 2.0, "ug_open": True}, {"belt": 3.0, "ug": 7.0, "ug_open": True}):
            with self.subTest(costs=costs):
                self.assertEqual(straight("1", costs), straight("0", costs))


class RouteLayout(unittest.TestCase):
    def test_dear_belts_more_tunnels(self):
        flat, lay = build(BASE)
        before = dict(steiner.COSTS), dict(lanesearch.COSTS)
        r0 = route.route_layout(flat, lay, CAT)
        # (5.2.1: at belt=2 a long hand's hop is cheaper than belts on open ground too; this
        # test is about tunnels, so the hands as carriers are off)
        r2 = route.route_layout(flat, lay, CAT, costs={"belt": 2, "carry": None, "long_carry": None})
        self.assertEqual((dict(steiner.COSTS), dict(lanesearch.COSTS)), before)   # never written
        self.assertEqual(r2.failed, {}, r2.lines)
        rep = connect.connect(r2.layout, CAT, connect.endpoints(flat))
        self.assertEqual({x.status for x in rep.nets.values()}, {"connected"}, rep.lines())
        self.assertEqual(fkp.invariants(centres.leave(r2.layout, CAT), CAT, nets=flat.nets), [])
        self.assertGreater(count(r2, "underground-belt"), count(r0, "underground-belt"))
        self.assertLess(count(r2, "transport-belt"), count(r0, "transport-belt"))

    def test_dear_splitters(self):
        """split=20: the price reaches the search (a dearer tree; the route still connects)."""
        flat, lay = build(BASE.replace("net plate: smelt -> pipes",
                                       "sticks = AsmRow<n=1, recipe=iron-stick> @(16, 24)\n"
                                       "net plate: smelt -> pipes, sticks"))
        r = route.route_layout(flat, lay, CAT, costs={"split": 20})
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
        self.assertEqual({x.status for x in rep.nets.values()}, {"connected"}, rep.lines())

    @unittest.skipUnless(steiner._native is not None, "fkroute not installed")
    def test_check_mode(self):
        """FK_NATIVE=check: every kernel call (the lane leg, the walks) agrees with Python at
        belt=2 with open-ground tunnels."""
        flat, lay = build(BASE)
        with mock.patch.dict(os.environ, {"FK_NATIVE": "check"}):
            r = route.route_layout(flat, lay, CAT, costs={"belt": 2})
        self.assertEqual(r.failed, {}, r.lines)

    def test_redgreen_dear_belts(self):
        """games/redgreen at belt=2: every net routes and connects with fewer placements. Its
        iron (one start, four ports in a row) is one search like any net: a trunk of open-ground
        tunnels, split to every port as at the default prices (4.0.17 laid it a second time with
        tunnels under what stands only; that second search is gone)."""
        import re
        from fkcore.elaborate import elaborate_file
        flat = elaborate_file(os.path.join(os.path.dirname(__file__), "..", "games", "redgreen",
                                           "main.fk"), CAT)
        lay = centres.enter(expand.expand_factory(flat, CAT)[0], CAT)
        r0 = route.route_layout(flat, lay, CAT)
        # (5.2.1: the hands as carriers off: this test is about tunnels)
        r2 = route.route_layout(flat, lay, CAT, costs={"belt": 2, "carry": None, "long_carry": None})
        self.assertEqual(r2.failed, {}, r2.lines)
        rep = connect.connect(r2.layout, CAT, connect.endpoints(flat))
        self.assertEqual({x.status for x in rep.nets.values()}, {"connected"}, rep.lines())
        placed = [sum(count(r, n) for n in ("transport-belt", "underground-belt", "splitter"))
                  for r in (r0, r2)]
        self.assertLess(placed[1], placed[0] * 0.8, placed)
        self.assertFalse(any("under what stands only" in ln for ln in r2.lines), r2.lines)

        def iron(r):
            for ln in r.lines:
                m = re.search(r"routed\s+iron: 1 -> 4, (\d+) belts, (\d+) underground ends, "
                              r"(\d+) splitters", ln)
                if m:
                    return tuple(int(v) for v in m.groups())
            self.fail(r.lines)
        (b0, u0, s0), (b2, u2, s2) = iron(r0), iron(r2)
        self.assertGreater(u2, u0)              # the trunk is tunnels over open ground
        self.assertLess(b2 + u2, b0 + u0)       # and iron itself is fewer placements
        self.assertEqual(s2, s0)                # branched to the same ports off that trunk
        self.assertGreater(s2, 0)

    def test_other_prices_are_a_copy(self):
        # 5.0 step 7 (was ``_prices``, a with-block that set and restored the two COSTS dicts):
        # ``RouteCtx.priced`` gives a context at other prices for both searches and leaves the
        # caller's and the modules' defaults as they were
        before = dict(steiner.COSTS), dict(lanesearch.COSTS)
        ctx = route.RouteCtx()
        dear = ctx.priced(belt=5.0, ug_open=True, tap=3.0)
        self.assertEqual((dear.costs["belt"], dear.lane_costs["ug_open"]), (5.0, True))
        self.assertEqual(dear.lane_costs["hand"], 3.0)           # a driver's hand is a tap
        self.assertEqual((ctx.costs, ctx.lane_costs), before)
        self.assertEqual((dict(steiner.COSTS), dict(lanesearch.COSTS)), before)

    def test_memo_key_has_prices(self):
        job = route.NetJob("n")
        ctx = route.RouteCtx()
        a = route._ground_key(CAT, job, [], (0, 0, 10, 10), set(), set(), (), whole=True, ctx=ctx)
        b = route._ground_key(CAT, job, [], (0, 0, 10, 10), set(), set(), (), whole=True,
                              ctx=ctx.priced(belt=2.0))
        self.assertNotEqual(a, b)

    def test_step_option(self):
        with self.assertRaises(fkbmod.FkbError):
            routestep.settings(types.SimpleNamespace(plan_steps=[], fresh=False, layouts={}, previous={}, cat=CAT), ["--cost", "tile=2"])
        with self.assertRaises(fkbmod.FkbError):
            routestep.settings(types.SimpleNamespace(plan_steps=[], fresh=False, layouts={}, previous={}, cat=CAT), ["--cost"])


if __name__ == "__main__":
    unittest.main()
