"""3.0: route lays each net once, and the build script sets the order (--first) and the nets
left to the player (--skip).

Router 5.0 (the finish, W10): a failed net's group try on a budget is gone (a unit's nets
negotiate for the ground, ``tests/test_unitroute.py``), so the test of it is deleted. These
tests are about the pass in order and its memory of failures, so they run with the ground
choice off (``Ladder.ground``: each net once, in order); ``group_budget`` is the fluid pass's
budget only and is no longer handed in."""
import unittest
from unittest import mock

from fkcore import centres, expand, fluid_route, lang, route
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate
from fkcore.routesettings import Choice, NetSettings

CAT = Catalog.load()

TWO = """
sx = Chest<requester, item=iron-plate, rate=4> @(2, 4)
dx = Chest<provider, limit=8> @(20, 4)
sy = Chest<requester, item=copper-plate, rate=4> @(2, 8)
dy = Chest<provider, limit=8> @(20, 8)
net x: sx -> dx
net y: sy -> dy
"""


def two():
    f = lang.parse(TWO, "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    lay, _notes = expand.expand_factory(flat, CAT)
    return flat, centres.enter(lay, CAT)


def belt(net, x, y):
    return centres.Entity(f"~{net}/b{x}_{y}", "transport-belt", x + 0.5, y + 0.5, 4,
                          {"net": net})


class Fake:
    """A stand-in search: y always lays a belt at x's first end; x fails while any y belt
    stands. Records the order of searches."""

    def __init__(self):
        self.calls = []

    def __call__(self, cat, job, ents, *a, **k):
        self.calls.append(job.net)
        if job.net == "y":
            return [belt("y", 5, 5)], "fake"           # beside x's source chest at 2,4
        if any(e.owner == "~y" for e in ents):
            return None, "y is in the way"
        return [belt("x", 5, 4)], "fake"


class PolicyTest(unittest.TestCase):
    def run_fake(self, **policy):
        flat, lay = two()
        fake = Fake()
        with mock.patch.object(route, "_route_one", fake), \
                mock.patch.object(route, "_route_promoted", lambda *a, **k: None), \
                mock.patch.object(route, "_repair", lambda *a, **k: None), \
                mock.patch.object(route, "_guarded", lambda *a, **k: None):   # its own search
            r = route.route_layout(flat, lay, CAT, bounds=(0, 0, 30, 14),
                                   net_settings={"": NetSettings(ground=Choice("off"))}, **policy)
        return r, fake

    def test_first_sets_the_order(self):
        _r, fake = self.run_fake()
        self.assertEqual(fake.calls[:2], ["x", "y"])
        _r, fake = self.run_fake(first=["y"])
        self.assertEqual(fake.calls[:2], ["y", "x"])

    def test_each_net_once(self):
        r, fake = self.run_fake(first=["y"])
        self.assertEqual(fake.calls, ["y", "x"])          # no second pass
        self.assertIn("x", r.failed)
        self.assertEqual(r.passes, 2)                     # the promoting search ran for x

    def test_no_group_try(self):
        # the finish, W10: a net that fails is not laid again with the nets in its way
        r, fake = self.run_fake(first=["y"])
        self.assertIn("x", r.failed)
        self.assertEqual(fake.calls, ["y", "x"])
        self.assertFalse(any(l.startswith("group ") for l in r.lines), r.lines)
        for name in ("GROUP_BUDGET", "GROUP_MAX", "GROUP_MARGIN"):
            self.assertFalse(hasattr(route, name), name)

    def test_skip_leaves_a_net_to_the_player(self):
        r, fake = self.run_fake(skip=["y"])
        self.assertNotIn("y", fake.calls)
        self.assertEqual(r.failed, {})
        self.assertTrue(any(l.startswith("manual    y:") for l in r.lines), r.lines)
        self.assertFalse(any(e.owner == "~y" for e in r.layout.entities.values()))

    def test_a_net_that_failed_on_this_ground_is_not_searched_again(self):
        r, fake = self.run_fake(first=["y"])
        self.assertEqual(list(r.memo), ["x"])
        again, fake = self.run_fake(first=["y"], memo=r.memo)
        self.assertEqual(fake.calls, ["y"])                 # x: its last reason stands
        self.assertIn("not searched again", again.failed["x"])
        self.assertIn("route(again=['x'])", again.failed["x"])
        self.assertEqual(again.memo, r.memo)                # still remembered
        _r, fake = self.run_fake(first=["y"], memo=r.memo, again=["x"])
        self.assertEqual(fake.calls, ["y", "x"])
        # other ground: x waits for the end of the pass (where it failed last), then is searched
        other = {"x": dict(r.memo["x"], key="other ground")}
        moved, fake = self.run_fake(memo=other)
        self.assertEqual(fake.calls, ["y", "x"])
        self.assertNotIn("not searched again", moved.failed["x"])
        self.assertEqual(moved.memo, r.memo)

    def test_retry_failed_is_the_scripts_choice(self):
        # route --retry-failed: changed (the default, above), always, never
        r, _fake = self.run_fake(first=["y"])
        _a, fake = self.run_fake(first=["y"], memo=r.memo, retry="always")
        self.assertEqual(fake.calls, ["y", "x"])            # searched though its ground stands
        other = {"x": dict(r.memo["x"], key="other ground")}
        never, fake = self.run_fake(memo=other, retry="never")
        self.assertEqual(fake.calls, ["y"])                 # not searched though its ground moved
        self.assertIn("retry_failed=\"never\"", never.failed["x"])
        self.assertEqual(never.failed["x"].count("not searched again"), 1)
        twice, _fake = self.run_fake(memo={"x": dict(r.memo["x"],
                                                                    why=never.failed["x"])},
                                     retry="never")
        self.assertEqual(twice.failed["x"].count("not searched again"), 1)   # said once
        _n, fake = self.run_fake(memo=other, retry="never", again=["x"])
        self.assertIn("x", fake.calls)                      # --again still searches it

    def test_patterns(self):
        self.assertTrue(route._named("mall/fe", ["mall/*"]))
        self.assertFalse(route._named("mall2/fe", ["mall/*"]))
        self.assertTrue(route._named("coal", ["x", "coal"]))


class FluidBudgetTest(unittest.TestCase):
    """3.0: the fluid nets get one pass, and passes in another order only while they fit in
    the build script's budget. SPEC U4, U5: the budget is counted in net searches
    (``fluid_route.SEARCHES_A_SECOND`` a unit), so a clock that runs fast or slow changes
    nothing."""

    def run_fluid(self, budget, pass_s):
        flat, lay = two()
        clock = [0.0]
        calls = []

        class W:
            occ, box = set(), None

            def snapshot(self):              # 3.1.4: the pass keeps the world between tries
                return ({}, {0: set(), 1: set()}, {0: set(), 1: set()})

            def restore(self, snap):
                pass

        def route_net(w, owners, g, flat, cat, net, ends, base, extra, *a):
            calls.append(net)
            clock[0] += pass_s / 2
            if net == "b" and extra:                       # b fails once a is laid
                return None, "a is in the way"
            return [net], "fake"
        with mock.patch.object(fluid_route, "_ends", lambda *a: [("k", "water", "in", None)]), \
                mock.patch.object(fluid_route, "_world", lambda *a: (W(), {}, None)), \
                mock.patch.object(fluid_route, "_route_net", route_net), \
                mock.patch("time.monotonic", lambda: clock[0]):
            added, _how, failed = fluid_route.route(flat, lay, CAT, ["a", "b"],
                                                    box=(0, 0, 30, 14), budget=budget)
        return added, failed, calls

    def test_a_second_pass_that_fits_the_budget(self):
        for pass_s in (1, 10, 1000):                     # whatever the clock says
            added, failed, calls = self.run_fluid(budget=3, pass_s=pass_s)
            self.assertEqual(calls, ["a", "b", "b", "a"])
            self.assertEqual((sorted(added), failed), (["a", "b"], {}))

    def test_one_pass_when_another_would_go_past_it(self):
        # a pass of two nets is two searches; one failed net at 0.05 buys one search
        for pass_s in (0.001, 10):
            added, failed, calls = self.run_fluid(budget=0.05, pass_s=pass_s)
            self.assertEqual(calls, ["a", "b"])
            self.assertIn("not tried again in another order", failed["b"])
            self.assertIn("searches 2 nets", failed["b"])
        added, failed, calls = self.run_fluid(budget=None, pass_s=10)
        self.assertEqual(calls, ["a", "b", "b", "a"])           # no budget: as before


if __name__ == "__main__":
    unittest.main()
