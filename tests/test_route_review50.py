"""Defects an independent review found in the merged 5.0 router work, one test each."""
import math
import unittest

from fkcore import arms as armsmod
from fkcore import centres
from fkcore import route
from tests.test_stacks import CAT


def _in(t, r):
    return r[0] <= t[0] < r[2] and r[1] <= t[1] < r[3]


class DrillsAreNeverLinked(unittest.TestCase):
    """Review 3: a drill drops its output onto a belt and no inserter takes from it, so the
    machine-to-machine links (``_direct_rest`` then, ``m2m`` now) never use one as a driver; several drills and
    several consumers got four inserters picking from the drills and no belt."""

    def test_two_drills_two_consumers_get_a_belt(self):
        d0, d1 = (0, 0, 3, 3), (6, 0, 9, 3)
        drops = {"d0": route._Drop((1, 3)), "d1": route._Drop((7, 3))}
        job = route.NetJob("ore", sources=[("d0", d0), ("d1", d1)],
                           taps=[("c0", (4, 0, 5, 1)), ("c1", (4, 2, 5, 3))], drops=drops)
        occ = {(x, y) for r in (d0, d1, (4, 0, 5, 1), (4, 2, 5, 3))
               for x in range(r[0], r[2]) for y in range(r[1], r[3])}
        plan, how = route._lane_job(CAT, job, occ, {0: set(), 1: set()},
                                    (-10, -10, 20, 20), 60000, ctx=route.RouteCtx())
        self.assertIsNotNone(plan, how)
        for e in plan:
            if "inserter" not in e["name"]:
                continue
            pd = armsmod.tiles(e["name"], int(e["direction"]), e,
                               (math.floor(e["x"]), math.floor(e["y"])))
            self.assertFalse(_in(pd[0], d0) or _in(pd[0], d1), f"{how}: {e} picks from a drill")
        tiles = {(math.floor(e["x"]), math.floor(e["y"])) for e in plan if "belt" in e["name"]}
        self.assertLessEqual({(1, 3), (7, 3)}, tiles, how)


def _pair_job():
    """A pair that comes in paired at one start, no belt end: left net a's driver S feeds T1,
    right net b's consumer T2 takes b only; S stands one inserter from both."""
    S, T1, T2 = (5, 5, 8, 8), (9, 5, 12, 8), (5, 9, 8, 12)
    start = [((0, 2), 0)]
    left = route.NetJob("a", starts=start, sources=[("S", S)], taps=[("T1", T1)])
    right = route.NetJob("b", starts=start, taps=[("T2", T2)])
    job = route.NetJob("a|b", parts=(left, right, route.NetJob("a|b")))
    held = {(x, y) for r in (S, T1, T2) for x in range(r[0], r[2]) for y in range(r[1], r[3])}
    return job, S, T2, held


class PairedPairs(unittest.TestCase):
    def test_carry_prices_lose_no_paired_pair(self):
        """Review 2: with carry prices on, a pair that comes in paired was refused ("not a lane
        job yet"); 4.3.0 laid it by a straight belt or as a plain net, and so does this."""
        from fkcore import expand
        from tests.test_pair_ports import PAIR
        from tests.test_stacks import flat_of
        flat = flat_of(PAIR)
        lay, _ = expand.expand_factory(flat, CAT)
        lay = centres.enter(lay, CAT)
        r = route.route_layout(flat, lay, CAT, costs={"carry": 3.0})
        self.assertEqual(r.failed, {})

    def test_no_link_carries_the_wrong_net(self):
        """Review 9: the pair's two nets went to the links as one, so left driver S got a hand
        into T2, which takes the right net's item only."""
        job, S, T2, held = _pair_job()
        got, how = route._route_in(CAT, job, [], set(), {"a|b": job}, (-10, -10, 30, 30),
                                   60000, (), held, None, frozenset(), ctx=route.RouteCtx())
        self.assertIsNotNone(got, how)
        for e in got:
            if "inserter" not in e.name:
                continue
            pd = armsmod.tiles(e.name, e.dir, e.attrs, (math.floor(e.x), math.floor(e.y)))
            self.assertFalse(_in(pd[0], S) and _in(pd[1], T2), f"{how}: {e} links S into T2")

    def test_promoted_and_soft_ground_reach_the_search(self):
        """Review 8: ``_paired`` dropped ``promoted`` and ``soft`` (the finish, W4: a pair
        that comes in paired is ``_route_in``'s lane job like every other)."""
        job, _S, _T2, held = _pair_job()
        seen = []
        real = route._lane_job

        def spy(cat, j, blocked, *a, **k):
            seen.append(((20, 20) in blocked, dict(k["ctx"].soft or {})))
            return real(cat, j, blocked, *a, **k)
        route._lane_job = spy
        try:
            route._route_in(CAT, job, [], set(), {"a|b": job}, (-10, -10, 30, 30), 60000, (),
                            held | {(20, 20)}, None, frozenset(), promoted={(20, 20)},
                            soft={(21, 21): 2.0}, ctx=route.RouteCtx())
        finally:
            route._lane_job = real
        self.assertTrue(seen)
        self.assertEqual(seen[0], (False, {(21, 21): 2.0}))


class FitLadder(unittest.TestCase):
    def test_a_tight_driver_cuts_no_consumers_hands(self):
        """Review 4: one cap for every consumer and one for every driver, consumers held at 1
        on every rung that steps drivers down: a driver with room for one hand cut a consumer
        with room for three to one. The fix stepped each machine down alone; with step 2.3
        every machine end has its own hand options and there is no ladder, and the review's
        case holds the same way: the driver is laid short by one hand and says so, the
        consumer gets the three its flow asks."""
        S, T = (1, -2, 2, 0), (0, 3, 3, 6)
        job = route.NetJob("n7", starts=[((0, 1), 1)], goals=[((2, 1), 1)],
                           sources=[("s", S)], taps=[("t", T)], straight=True)
        held = {(x, y) for r in (S, T) for x in range(r[0], r[2]) for y in range(r[1], r[3])}
        ctx = route.RouteCtx()
        flow = 2.5 * max(route._hand_rates(CAT, ctx=ctx).values())      # three of the fastest hand
        ctx.need = {("n7", "s", "out"): flow, ("n7", "t", "in"): flow}
        plan, how = route._lane_job(CAT, job, held, {0: set(), 1: set()}, (-6, -6, 8, 9),
                                    60000, straight=True, ctx=ctx)
        self.assertIsNotNone(plan, how)
        into = out = 0
        for e in plan:
            if "inserter" in e["name"]:
                pd = armsmod.tiles(e["name"], int(e["direction"]), e,
                                   (math.floor(e["x"]), math.floor(e["y"])))
                into += _in(pd[1], T)
                out += _in(pd[0], S)
        self.assertEqual((into, out), (3, 1), how)
        self.assertIn("short: s puts on", how)
        self.assertNotIn("short: t gets", how)


class StraightNets(unittest.TestCase):
    """Review 5 was two tests of the paths round the lane search: a straight net with
    FK_LANE_HUB off, and ``_route_in``'s last resort straight belt. The finish, W16: the switch,
    the old engines and the last resort are gone; a straight net is the lane search's, and one
    it cannot lay straight fails with its reason."""

    def test_a_straight_net_is_the_lane_searchs(self):
        from fkcore import expand
        from tests.test_stacks import flat_of, LINE
        flat = flat_of(LINE)
        lay, _ = expand.expand_factory(flat, CAT)
        lay = centres.enter(lay, CAT)
        r = route.route_layout(flat, lay, CAT)
        self.assertEqual(r.failed, {})
        line = next(ln for ln in r.lines if ln.startswith("routed    line/0/f"))
        self.assertIn("lane search", line)
        self.assertFalse(hasattr(route, "LANE_HUB"))
        self.assertFalse(hasattr(route, "_straight_belt"))

    def test_no_last_resort_where_the_search_fails(self):
        job = route.NetJob("s", starts=[((0, 0), 1)], goals=[((6, 0), 1)])
        real = route._lane_job
        route._lane_job = lambda *a, **k: (None, "no way")
        try:
            got, how = route._route_in(CAT, job, {}, [], {"s": job}, (-5, -5, 12, 5), 60000,
                                       ctx=route.RouteCtx())
        finally:
            route._lane_job = real
        self.assertIsNone(got)
        self.assertIn("no way", how)


class RouterVersion(unittest.TestCase):
    def test_raised_past_what_step_2_2_changed(self):
        """Review 6: step 2.2 (e1ec3c2) changed what is laid and kept ROUTER at 5.0-step1c, so
        units stored by step 1c were taken as this router's; these fixes change it again."""
        from fkcore import compiled
        self.assertNotIn(compiled.ROUTER, ("5.0-step1", "5.0-step1b", "5.0-step1c"))


if __name__ == "__main__":
    unittest.main()
