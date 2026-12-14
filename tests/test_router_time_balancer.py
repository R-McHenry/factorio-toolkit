"""Routing time: what a wide net's balancer placement costs, counted in full belt routes (N3).

A wide net under the default reach is laid as gathered belts, a balancer and dealt belts
(``fk.router.search.widebal``). Every place tried costs up to three orders of all its belts, each
a full route (``route._route_one``). The search leaves a balancer whose first ``_GIVE_UP`` places
lay nothing, and spends at most ``_ROUTES`` belt routes in all. These tests hold the count, not
the wall time.
"""
import unittest

from fk.router import timing
from fk.router.search import widebal
from fk.router.result import FAILED
from tests._judgekit import asks, design, route, standing
from tests.test_router_wide_balancer import FAST, YELLOW, source

ROUTES = "balancer: belt routes (_route_one)"
PLACES = "balancer: places laid"


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


def _routed(src, options):
    d = design(src)
    t = asks(d)
    timing.reset()
    r = route(d, standing(d), t, options=options)
    return r, timing.counts()


class Bound(unittest.TestCase):

    def test_N3_a_balancer_search_spends_no_more_than_its_route_budget(self):
        r, n = _routed(source(16, 2), FAST)
        rec = {x.net: x for x in r.routes}["plates"]
        self.assertNotEqual(rec.state, FAILED, rec.reason)
        searches = n.get("balancer: placement search", 0)
        self.assertGreaterEqual(searches, 1)
        # a search stops between orders: past the budget by at most one order of a b8's belts
        self.assertLessEqual(n.get(ROUTES, 0), searches * (widebal._ROUTES + 16))

    def test_N3_hourglass_24to24_round_3_lays_its_balancer_in_few_routes(self):
        # the corpus entry that tried 29 places in 532 belt routes (12 places each of b8 and
        # b8-small laid nothing; b4's fifth place laid clean): now b8 and b8-small are left after
        # 4 places each, every place is laid nearest group first only, and the same b4 place is
        # laid (107 routes)
        from fk import api
        from fk.corpus import entry
        from fk.corpus.rounds import ROUNDS
        e = next(x for x in entry.entries() if x.name == "hourglass-24to24")
        api.force(research=e.research)
        try:
            d = api.elaborate(e.source)
            t = api.asks(d)
            timing.reset()
            r = api.route(d, api.standing_layout(d, None), t, options=ROUNDS[2])
            n = timing.counts()
            self.assertTrue(api.judge(d, r.layout, t, routed=r, options=ROUNDS[2]).verdict.complete)
        finally:
            from fk import force
            force.force("none")
        # pass 44 (card 0031): b4's small one is laid first and judged; where it is short, the
        # throughput-unlimited one is laid in a second search: at most two searches
        self.assertLessEqual(n.get("balancer: placement search"), 2)
        self.assertLessEqual(n.get(PLACES, 0), 26)
        self.assertLessEqual(n.get(ROUTES, 0), 260)


class GiveUp(unittest.TestCase):

    def setUp(self):
        self._lay, self._give, self._routes = widebal._lay, widebal._GIVE_UP, widebal._ROUTES
        self.calls = []

    def tearDown(self):
        widebal._lay, widebal._GIVE_UP, widebal._ROUTES = self._lay, self._give, self._routes

    def fake(self, cost):
        def lay(cat, net, job, fn, flat, spec, ox, oy, *rest, spent=None, **kw):
            self.calls.append((tuple(row[0] for row in spec), ox, oy))     # by balancer
            if spent is None:
                spent = next((x for x in rest if isinstance(x, list) and len(x) == 1
                              and isinstance(x[0], int)), None)
            if spent is not None:
                spent[0] += cost
            return f"at {ox},{oy}: nothing laid (test)"
        return lay

    def test_N3_a_balancer_whose_first_places_lay_nothing_is_left(self):
        widebal._lay = self.fake(1)
        widebal._GIVE_UP = 4            # (pass 43: the shipped value is every place offered)
        r, n = _routed(source(4, 5), YELLOW)
        rec = {x.net: x for x in r.routes}["plates"]
        self.assertEqual(rec.state, FAILED)
        # b2 alone holds 2 belts of 4 drivers; b4, b8 and their small ones hold them too: each
        # tried at most _GIVE_UP places in the nearest-first order, and the same places again in
        # the two other orders when no place laid
        by = {}
        for size, _x, _y in self.calls:
            by[size] = by.get(size, 0) + 1
        searches = n.get("balancer: placement search", 0)
        self.assertTrue(by)
        self.assertTrue(all(k <= 2 * widebal._GIVE_UP * searches for k in by.values()), by)
        self.assertIn("laid nothing", rec.reason)
        self.assertIn("farther places were not tried", rec.reason)

    def test_N3_the_route_budget_stops_the_search(self):
        widebal._GIVE_UP = 99
        widebal._ROUTES = 100
        widebal._lay = self.fake(30)
        r, n = _routed(source(4, 5), YELLOW)
        rec = {x.net: x for x in r.routes}["plates"]
        self.assertEqual(rec.state, FAILED)
        # each search: 30, 60, 90, 120 routes, then stopped past 100
        searches = n.get("balancer: placement search", 0)
        self.assertGreaterEqual(searches, 1)
        self.assertLessEqual(len(self.calls), 4 * searches)
        self.assertIn("belt routes were spent", rec.reason)


if __name__ == "__main__":
    unittest.main()
