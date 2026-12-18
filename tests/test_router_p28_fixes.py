"""Fix pass 28, the router: what a hand puts into a machine (H1, H3) and a wide net's balancer
search (N3, N4).

- The carried router read every machine as taking any item (``_Machine.takes`` was never set),
  so another net's item on a host's lane read as picked into any consumer beside it, and the
  host's last hand as taking the rider's items: no host was usable and no net rode. A machine
  with a recipe now takes its recipe's items (``World.takes`` widens it as the game does).
- ``wide(4, 5)`` on plain belts with the default reach: the 4-belt balancer placed a dealing belt
  short at every place tried, and that stopped the search before the other balancers. Now each
  other balancer is placed at its first place that places and the flawless one of fewest pieces is
  kept (here the 2-belt balancer, one splitter), so the net routes complete.
"""
import unittest

from tests._judgekit import asks, design, route
from tests.test_promises_n4_balance import PLAIN, go, record, wide


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


class WhatAHandPutsIn(unittest.TestCase):

    def test_H1_a_machine_with_a_recipe_takes_its_recipe_items_in_the_host_view(self):
        from fk.router.search import unitroute
        from tests.test_router_p26_h3_sharing import SRC
        seen = {}
        was = unitroute.World.__init__

        def spy(world, *a, **k):
            was(world, *a, **k)
            seen.update(world.takes)
        unitroute.World.__init__ = spy
        try:
            d = design(SRC)
            route(d, table=asks(d))
        finally:
            unitroute.World.__init__ = was
        self.assertEqual(seen.get("p/k/m/m"), frozenset({"copper-plate"}))
        self.assertEqual(seen.get("p/tb/m/m"), frozenset({"iron-plate", "iron-gear-wheel"}))
        self.assertIsNone(seen.get("p/cu/c/m/m", "absent"))      # a chest takes anything


class WideFourByFive(unittest.TestCase):

    def test_N3_N4_wide_4_by_5_with_the_default_reach_routes_complete_on_plain_belts(self):
        _d, _t, r, j = go(wide(4, 5), PLAIN)
        self.assertTrue(j.verdict.complete, j.lines)
        self.assertTrue(any(e.name == "splitter" for e in r.layout.route_of("plates")))
        self.assertEqual(record(r, "plates").reason, "")


if __name__ == "__main__":
    unittest.main()
