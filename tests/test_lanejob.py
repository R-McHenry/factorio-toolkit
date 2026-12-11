"""The one builder of lane jobs (router 5.0, the finish, W4): ``fkcore.lanejob.build`` makes the
LaneJob variants of every kind of belt net (plain, a lane pair, a pair that comes in paired, a
wide net, a pin) and ``lanejob.run`` searches them. A pair's, a wide net's and a pin's machine
ends carry hand options like a plain net's; a plain net the lane search finds no route for is
laid by no other engine."""
import unittest
from unittest import mock

from fkcore import centres, expand, lanejob, lang, pairs, route
from fkcore import lanesearch as ls
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate
from tests.test_lanes_pairs import SMELT
from tests.test_pair_ports import PAIR as PAIRED
from tests.test_width2 import LanePinTest

CAT = Catalog.load()

#: three chests of 5/s onto both lanes of one belt
WIDE = """
s1  = Chest<requester, item=iron-plate, rate=5/s> @(0, 0)
s2  = Chest<requester, item=iron-plate, rate=5/s> @(0, 6)
s3  = Chest<requester, item=iron-plate, rate=5/s> @(0, 12)
dst = Chest<provider> @(16, 6)
net a width 2: s1, s2, s3 -> dst
"""
PLAIN = WIDE.replace("rate=5/s", "rate=1/s").replace(" width 2", "")
PIN = LanePinTest.TEXT.format(pin=" lane L")


def laid_out(text):
    """(flat, the expanded layout as the router's side holds it)."""
    f = lang.parse(text, "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    lay, _notes = expand.expand_factory(flat, CAT)
    return flat, centres.enter(lay, CAT)


def jobs_of(text):
    """(flat, lay, the build's context with its sizing, {net: NetJob})."""
    flat, lay = laid_out(text)
    ctx = route.route_ctx(CAT)
    need, hand = route._sizing(flat, CAT, ctx=ctx)
    ctx = ctx.sized(need, hand, None)
    return flat, lay, ctx, route.jobs(flat, lay, CAT, ctx=ctx)


def routed(text, **kw):
    flat, lay = laid_out(text)
    return flat, route.route_layout(flat, lay, CAT, **kw)


def line(r, net):
    return next(x for x in r.lines if x.split()[1] == f"{net}:")


class KindTest(unittest.TestCase):
    def test_every_kind(self):
        self.assertEqual(lanejob.kind(jobs_of(PLAIN)[3]["a"]), "plain")
        self.assertEqual(lanejob.kind(jobs_of(SMELT)[3]["ore_|fuel"]), "pair")
        self.assertEqual(lanejob.kind(jobs_of(WIDE)[3]["a"]), "wide")
        self.assertEqual(lanejob.kind(jobs_of(PIN)[3]["plates"]), "pin")

    def test_a_pair_that_comes_in_on_one_belt_is_paired(self):
        from tests.test_stacks import flat_of
        flat = flat_of(PAIRED)
        lay = centres.enter(expand.expand_factory(flat, CAT)[0], CAT)
        js = route.jobs(flat, lay, CAT)
        kinds = {n: lanejob.kind(j) for n, j in js.items() if j.parts}
        self.assertIn("paired", kinds.values(), kinds)
        one = lanejob.flat(next(j for n, j in js.items() if kinds.get(n) == "paired"))
        self.assertEqual((len(one.starts), one.parts), (1, ()))

    def test_a_wide_net_is_no_pair_of_itself(self):
        """``_widen`` made a wide net's job a pair of two halves of itself; its ends ask
        both lanes now (``NetJob.wide``), and its drivers' rates say what each puts on."""
        job = jobs_of(WIDE)[3]["a"]
        self.assertEqual((job.parts, job.wide, job.pin), ((), True, None))
        self.assertEqual(sorted(job.rates.values()), [5.0, 5.0, 5.0])
        pin = jobs_of(PIN)[3]["plates"]
        self.assertEqual((pin.parts, pin.wide, pin.pin, pin.rates), ((), False, "L", {}))

    def test_the_bridges_are_gone(self):
        for mod, names in ((route, ("_widen", "_paired", "_link_job")),
                           (pairs, ("route", "route_lanes", "lane_job", "_direct", "_cost"))):
            for name in names:
                self.assertFalse(hasattr(mod, name), f"{mod.__name__}.{name} still stands")


class BuildTest(unittest.TestCase):
    def test_a_plain_net(self):
        _flat, _lay, ctx, js = jobs_of(PLAIN)
        (v,) = lanejob.build(CAT, js["a"], ctx)
        lj = v.job
        self.assertEqual((lj.nets, lj.ids(), lj.direct, lj.no_stub), (["a"], [1], True, True))
        (tap,) = lj.goals
        self.assertIsInstance(tap, ls.Tap)
        self.assertIsNotNone(tap.options)
        self.assertIsNone(tap.need)
        self.assertEqual(sorted(lj.puts), ["s1/c0", "s2/c0", "s3/c0"])
        self.assertEqual(lj.sources[1], [(k, r) for k, r in js["a"].sources])

    def test_a_pair_is_two_ids_in_both_orders_with_meets(self):
        flat, lay, ctx, js = jobs_of(SMELT)
        job = js["ore_|fuel"]
        grid = route._Bounded(set(), (0, 0, 60, 60), ctx=ctx)
        vs = lanejob.build(CAT, job, ctx, grid=grid)
        self.assertEqual({tuple(v.orders[0]) for v in vs}, {(1, 2), (2, 1)})
        self.assertTrue(any(v.meet is not None for v in vs))
        self.assertTrue(any(v.meet is None for v in vs))
        lj = vs[0].job
        self.assertEqual(lj.nets, ["ore_", "fuel"])
        for g in lj.goals:
            if isinstance(g, (ls.Fixed, ls.Tap)):
                self.assertEqual(g.need, (1, 2))
        # no grid: no meet point is offered, the two orders still are
        self.assertEqual([v.meet for v in lanejob.build(CAT, job, ctx)], [None, None])

    def test_a_pairs_tap_has_its_hand_options(self):
        """Step 2.3's options reach a pair's machines: a tap is sized by what both nets
        bring the machine (one inserter picks both lanes), not by a count."""
        cu = (4, 4, 5, 5)
        left = route.NetJob("x", starts=[((0, 0), 1)])
        right = route.NetJob("y", starts=[((0, 9), 1)])
        both = route.NetJob("x|y", taps=[("m", cu)])
        job = route.NetJob("x|y", starts=left.starts + right.starts, taps=list(both.taps),
                           parts=(left, right, both))
        ctx = route.RouteCtx()
        rate = max(route._hand_rates(CAT, ctx=ctx).values())
        ctx.need = {("x", "m", "in"): rate, ("y", "m", "in"): rate}
        (tap,) = [g for g in lanejob.build(CAT, job, ctx)[0].job.goals if isinstance(g, ls.Tap)]
        self.assertEqual(tap.need, (1, 2))
        self.assertIsNotNone(tap.options)
        self.assertAlmostEqual(tap.flow, 2 * rate)
        self.assertEqual(min(o.count for o in tap.options), 2)
        # and its end is in the unit's key: a pair's ends were not, under the pair's name
        self.assertIsNotNone(route._options_part(CAT, "x|y", "m", "in", cu, ctx=ctx))

    def test_a_machine_driving_one_net_of_a_pair_is_a_put(self):
        _flat, _lay, ctx, js = jobs_of(SMELT.replace("MinerRow<n=2, resource=iron-ore>   @(16, 6, rot 2)",
                                                     "Chest<requester, item=iron-ore, rate=2/s> @(18, 0)")
                                       .replace("MinerRow<n=1, resource=coal>       @(26, 3, rot 2)",
                                                "Chest<requester, item=coal, rate=0.5/s> @(18, 2)"))
        ctx.need = {("ore_", "ore/c0", "out"): 2.0, ("fuel", "coal/c0", "out"): 0.5}
        lj = lanejob.build(CAT, js["ore_|fuel"], ctx)[0].job
        self.assertEqual(sorted(lj.puts), ["coal/c0", "ore/c0"])
        self.assertEqual({i: [k for k, _r in rows] for i, rows in lj.sources.items()},
                         {1: ["ore/c0"], 2: ["coal/c0"]})
        # coal's 0.5/s is no more than a long hand carries: it may use one at once
        self.assertIn("coal/c0", lj.hands_of)
        self.assertNotIn("ore/c0", lj.hands_of)

    def test_a_wide_net_asks_both_lanes_then_any(self):
        _flat, _lay, ctx, js = jobs_of(WIDE)
        vs = lanejob.build(CAT, js["a"], ctx)
        # (the finish, W6: the any-lane tier is a plain job, so it comes twice: as it is, and
        # with its 5/s chests' first hands on a tunnel under them, ``LaneJob.under``)
        self.assertEqual([v.tier for v in vs], [0, 1, 1])
        wide, any_lane, under = vs
        self.assertEqual((sorted(any_lane.job.under), bool(under.job.under)), ([], True))
        self.assertEqual({g.need for g in wide.job.goals}, {(1, 1)})
        self.assertEqual(sorted(wide.job.rates.values()), [5.0, 5.0, 5.0])
        self.assertIsNotNone(wide.job.cap)
        self.assertTrue(all(g.options is not None for g in wide.job.goals))
        self.assertEqual(lanejob.kind(any_lane.sub), "plain")
        self.assertIn("one lane: no join for both lanes routes", any_lane.note)
        # a box the caller will widen: its lanes only
        self.assertEqual([v.tier for v in lanejob.build(CAT, js["a"], ctx, relax=False)], [0])

    def test_a_pin_asks_its_lane_and_the_other_empty(self):
        _flat, _lay, ctx, js = jobs_of(PIN)
        vs = lanejob.build(CAT, js["plates"], ctx)
        self.assertEqual({g.need for g in vs[0].job.goals}, {(1, ls.EMPTY)})
        self.assertIsNone(vs[0].job.cap)
        self.assertIn("lane L", vs[-1].note)

    def test_drills_on_a_pair_are_a_lane_job(self):
        # the finish, W6: was "no lane job, and says so" (the drills went to the old engine):
        # a drill is a start on its drop tile in the pair's job like in any other
        left = route.NetJob("x", sources=[("d", (0, 0, 3, 3))],
                            drops={"d": route._Drop((1, 3))})
        right = route.NetJob("y", starts=[((0, 9), 1)])
        both = route.NetJob("x|y", taps=[("m", (6, 4, 7, 5))])
        job = route.NetJob("x|y", parts=(left, right, both), drops=dict(left.drops))
        vs = lanejob.build(CAT, job, route.RouteCtx())
        self.assertTrue(vs)
        self.assertEqual(vs.why, "")
        for v in vs:
            self.assertEqual(v.job.mines, {"d": ((1, 3), 2, False)})   # it drops south
            self.assertNotIn("d", v.job.puts)                           # and has no hand
            self.assertEqual(v.job.sources[1], [("d", (0, 0, 3, 3))])

    def test_a_delta_forces_an_option_and_takes_the_kept_tiles(self):
        _flat, _lay, ctx, js = jobs_of(PLAIN)
        job = js["a"]
        (v,) = lanejob.build(CAT, job, ctx)
        tap = v.job.goals[0]
        only = tap.options_all[-1]
        (v2,) = lanejob.build(CAT, job, ctx, delta=lanejob.Delta(forced={tap.name: only},
                                                                 far_last=False))
        self.assertEqual(v2.job.goals[0].options, [only])
        self.assertEqual(v2.options[tap.name], tap.options_all)
        self.assertFalse(v2.job.far_last)
        self.assertTrue(v.job.far_last)


class _Tree:
    short = {}

    def met(self):
        return {0}


class _Res:
    def __init__(self, cost, problems=()):
        self.cost, self.problems, self.trees = cost, list(problems), {1: _Tree()}


class RunTest(unittest.TestCase):
    """``run`` over variants whose searches are stubbed: the tiers and the judge."""

    def variants(self, costs):
        _flat, _lay, ctx, js = jobs_of(PLAIN)
        (v,) = lanejob.build(CAT, js["a"], ctx)
        vs = lanejob.Variants()
        for tier, cost in costs:
            w = lanejob.Variant(v.job, None, tier, js["a"])
            w.cost = cost
            vs.append(w)
        return ctx, vs

    def run_(self, costs, accept=None, problems=()):
        ctx, vs = self.variants(costs)
        seq = iter(vs)

        def fake(grid, job, hosts=(), costs=None, limit=60000, orders=None):
            w = next(seq)
            return _Res(w.cost, ["no way"] if w.cost in problems else ())
        with mock.patch.object(ls, "route", fake):
            return lanejob.run(route._Bounded(set(), (0, 0, 9, 9), ctx=ctx), vs, ctx,
                               accept=accept)

    def test_the_cheapest_of_the_first_tier_that_routes(self):
        v, res, _got = self.run_([(0, 7.0), (0, 5.0), (1, 1.0)])
        self.assertEqual((v.tier, res.cost), (0, 5.0))

    def test_the_next_tier_only_when_none_routes(self):
        v, res, _got = self.run_([(0, 7.0), (0, 5.0), (1, 1.0)], problems=(7.0, 5.0))
        self.assertEqual((v.tier, res.cost, v.before), (1, 1.0, "no way"))

    def test_the_judge_refusing_the_cheapest_gets_the_next(self):
        seen = []

        def accept(v, res):
            seen.append(res.cost)
            return ("laid", "") if res.cost != 5.0 else (None, "lanes: mixed")
        v, res, got = self.run_([(0, 7.0), (0, 5.0)], accept=accept)
        self.assertEqual((seen, res.cost, got), ([5.0, 7.0], 7.0, "laid"))

    def test_nothing_routes_says_why(self):
        v, res, why = self.run_([(0, 7.0)], problems=(7.0,))
        self.assertEqual((v, res, why), (None, None, "no way"))
        v, res, why = self.run_([(0, 7.0)], accept=lambda v, r: (None, "lanes: mixed"))
        self.assertEqual(why, "lanes: mixed")


class RouteTest(unittest.TestCase):
    """Each kind through ``route_layout``: laid by the lane job, written as before."""

    def test_a_pair(self):
        _flat, r = routed(SMELT.replace("MinerRow<n=2, resource=iron-ore>   @(16, 6, rot 2)",
                                        "Chest<requester, item=iron-ore, rate=2/s> @(17, 7)")
                          .replace("MinerRow<n=1, resource=coal>       @(26, 3, rot 2)",
                                   "Chest<requester, item=coal, rate=0.5/s> @(27, 4)"))
        self.assertEqual(r.failed, {})
        text = line(r, "ore_|fuel")
        self.assertIn("(ore_ on the left lane, fuel on the right)", text)
        keys = {k.rsplit("/", 1)[1][0] for k in r.layout.entities if k.startswith("~ore_|fuel/")}
        self.assertEqual(keys, {"b", "l", "r"})      # the trunk, and each net's own

    def test_a_wide_net_on_both_lanes(self):
        _flat, r = routed(WIDE)
        self.assertEqual(r.failed, {})
        self.assertIn("(every driver onto both lanes)", line(r, "a"))
        nets = {e.net for k, e in r.layout.entities.items()
                if k.startswith("~a/") and e.name == "transport-belt"}
        self.assertIn("a|a", nets)

    def test_a_pin_on_its_lane(self):
        _flat, r = routed(PIN)
        self.assertEqual(r.failed, {})
        self.assertIn("lane L)", line(r, "plates"))

    def test_a_wide_net_with_no_join_goes_on_any_lane_and_says_so(self):
        """What ``_route_one``'s one-lane retry did, as the builder's last tier."""
        real = pairs.write
        with mock.patch.object(pairs, "write", lambda *a, **k: (None, "lanes: refused")):
            _flat, r = routed(WIDE)
        self.assertEqual(r.failed, {})
        text = line(r, "a")
        self.assertIn("lane search (3 drivers on one tree", text)
        self.assertIn("one lane: no join for both lanes routes (lanes: refused)", text)
        self.assertTrue(real)

    def test_a_paired_pair(self):
        from tests.test_stacks import flat_of, routed as routed_flat
        r = routed_flat(flat_of(PAIRED))
        self.assertEqual(r.failed, {})
        self.assertIn("both lanes on one belt from its paired port",
                      next(ln for ln in r.lines if ln.startswith("routed    ta|tb")))


class NoFallbackTest(unittest.TestCase):
    def job(self):
        """A chest walled in on every side but its hand tiles' far side: no belt reaches."""
        src, dst = (0, 0, 1, 1), (8, 0, 9, 1)
        job = route.NetJob("n", sources=[("s", src)], taps=[("d", dst)])
        wall = {(x, y) for x in range(6, 12) for y in range(-3, 4)} - {(8, 0)}
        return job, wall | {(0, 0)}

    def test_a_net_the_lane_search_cannot_route_fails_with_its_reason(self):
        job, held = self.job()
        plan, why = route._lane_job(CAT, job, held, {0: set(), 1: set()}, (-4, -4, 14, 6),
                                    60000, ctx=route.RouteCtx())
        self.assertIsNone(plan)
        self.assertIn("n:", why)

    def test_no_net_is_the_old_engines_any_more(self):
        # the finish, W6: was "the old engine still lays what is no lane job yet" (drills,
        # carry prices: ``route._lane_na``, which is gone). W16: the old engines themselves and
        # the door that chose between them and the lane search (``_lanes_first``) are gone too
        for name in ("_lane_na", "_paired_old", "_lanes_first", "_tree_job", "_hub_job",
                     "_hub_search", "_grow", "_straight_belt", "_direct_rest", "LANE_HUB",
                     "TAPS_MAX"):
            self.assertFalse(hasattr(route, name), name)
        for drops, costs in (({"s": route._Drop((0, 1))}, {}), ({}, {"carry": 3.0})):
            job, held = self.job()
            job.drops = drops
            ctx = route.RouteCtx()
            ctx.costs.update(costs)
            ctx.lane_costs.update(costs)
            plan, why = route._lane_job(CAT, job, held, {0: set(), 1: set()}, (-4, -4, 14, 6),
                                        60000, ctx=ctx)
            self.assertIsNone(plan)
            self.assertIn("n:", why)


class StandingHandTest(unittest.TestCase):
    def test_a_standing_hand_the_options_left_out_carries_its_own_rate(self):
        """5.0.26 (exp10 route.txt:153, "gets 0.00/s of 0.02/s by 1 inserter; 1 fast-inserter
        would meet it"): the options keep only the hand types no other beats, and a plain hand
        that stood was credited 0/s. It carries its own type's rate, and meets a small flow."""
        job = route.NetJob("x", starts=[((0, 0), 1)], taps=[("m", (4, 4, 5, 5))])
        ctx = route.RouteCtx()
        ctx.need = {("x", "m", "in"): 0.02}
        (tap,) = [g for g in lanejob.build(CAT, job, ctx)[0].job.goals if isinstance(g, ls.Tap)]
        self.assertNotIn("inserter", tap.rates)        # beaten by the fast one: not an option
        self.assertGreater(tap.carried({"inserter": 1}), 0.5)
        self.assertTrue(tap.done({"inserter": 1}))


if __name__ == "__main__":
    unittest.main()
