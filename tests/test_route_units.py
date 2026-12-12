"""3.0.1: route-once across compile units.

The review of 3.0.0 found that a world net's group try could lift any sealed module's routes
(the top level counted every unit as nested), and that the negotiation ran 2.1's own passes, which
skipped seeds, holds and the failure memo. A group try now lifts a nested unit's nets only when
the failing net's way enters that unit's frame, and a negotiated route is laid through the same
route-once loop as any.
"""
import unittest
from unittest import mock

from fkcore import centres, expand, lang, route, unitroute
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate

CAT = Catalog.load()

# a thin sealed module whose belt runs down its east edge, and a world net beside it
BESIDE = """
module Edge box (0,0) (0,9) {
  c = Chest<requester, item=iron-plate, rate=1> @(0, 0)
  b = Chest<provider> @(0, 9)
  net e: c -> b
}
m = Edge @(0, 0)
s = Chest<requester, item=copper-plate, rate=1> @(1, 0)
t = Chest<provider> @(1, 9)
net top: s -> t
"""


def placed(text):
    f = lang.parse(text, "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    return flat, centres.enter(expand.expand_factory(flat, CAT)[0], CAT)


class UnitsTest(unittest.TestCase):
    def test_a_world_net_that_fails_lifts_nothing(self):
        # 3.0.1 held that a failed world net's group try never lifted a module it only ran
        # beside. The finish, W10: there is no group try, so a net that fails lifts no net at
        # all: the module's net stands as it was laid and no group pass is reported
        flat, lay = placed(BESIDE)
        real = route._route_one

        def top_fails(cat, job, ents, *a, **kw):
            if job.net == "top":
                return None, "made to fail"
            return real(cat, job, ents, *a, **kw)

        seen = []

        def progress(attempt, k, order, net, promo=False, which=None):
            seen.append((which, tuple(order), net))

        with mock.patch.object(route, "_route_one", top_fails), \
                mock.patch.object(route, "_route_promoted", lambda *a, **k: None), \
                mock.patch.object(route, "_progress", progress):
            r = route.route_layout(flat, lay, CAT)
        self.assertIn("top", r.failed)
        laid = {e.key for e in r.layout.entities.values() if e.key.startswith("~m/")}
        self.assertTrue(laid, r.lines)               # the module's net stands as it was laid
        self.assertFalse([w for w, _o, _n in seen if w and "group" in w], seen)
        self.assertFalse(any(l.startswith("group ") for l in r.lines), r.lines)

    def test_negotiated_routes_go_through_route_once(self):
        flat, lay = placed(BESIDE)
        seen = []

        def progress(attempt, k, order, net, promo=False, which=None):
            seen.append(which)

        with mock.patch.object(route, "_progress", progress):
            r = route.route_layout(flat, lay, CAT)
        self.assertFalse(r.failed, r.lines)
        self.assertIn("negotiate", seen)
        self.assertIn("pass 1", seen)                # laid through lay_net, not 2.1's passes

    def test_negotiation_leaves_a_seeded_net_to_its_seed(self):
        flat, lay = placed(BESIDE)
        negotiated = []
        real = unitroute.negotiate

        def spy(state, order, *a, **kw):
            negotiated.extend(order)
            return real(state, order, *a, **kw)

        seed = [centres.Entity("~top/seed0", "transport-belt", 1.5, 4.5, 8, {})]
        with mock.patch.object(unitroute, "negotiate", spy):
            route.route_layout(flat, lay, CAT, seeds={"top": seed})
        self.assertIn("m/e", negotiated)             # the module's own net negotiates
        self.assertNotIn("top", negotiated)


if __name__ == "__main__":
    unittest.main()
