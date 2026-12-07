"""Router 5.0, the finish's W12: one design routed with its nets in shuffled orders.

The measure is ``tools/route_orders.py`` (early-mall, compact-mall and redgreen in the order of
the file and three shuffled ones; about 50 s). Here its smallest source that shows an order
effect, early-mall, and ``tests/data/line11.fk``: every net routes and connects in every order,
with no leak, and the spread of carriers stays inside what was measured when W12 landed (149
to 156 on early-mall: 4.7%; 150 to 162 before it). The design's bar, 2%, is not reached: that
test is an expected failure, so the day the spread gets inside it this file says so.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))

import route_orders  # noqa: E402

from fkcore.catalog import Catalog  # noqa: E402

CAT = Catalog.load()
_ROWS = {}


def rows(name):
    """``route_orders.measure`` of ``name`` (a name of its ``NAMES`` or a path under the
    repository), once per run."""
    if name not in _ROWS:
        path = os.path.join(route_orders.ROOT, route_orders.NAMES.get(name, name))
        _ROWS[name] = route_orders.measure(path, CAT, 3)
    return _ROWS[name]


class OrdersTest(unittest.TestCase):
    def test_the_orders_differ(self):
        flat, _lay = route_orders.placed(
            os.path.join(route_orders.ROOT, route_orders.NAMES["early-mall"]), CAT)
        orders = [route_orders.order_of(flat, s) for s in (None, 1, 2, 3)]
        self.assertEqual(orders[0], ())
        self.assertEqual(len(set(orders)), 4)
        for o in orders[1:]:
            self.assertEqual(sorted(o), sorted(flat.nets))
        self.assertEqual(route_orders.order_of(flat, 1), orders[1])      # a fixed seed

    def test_every_net_routes_in_every_order(self):
        for name in ("early-mall", "tests/data/line11.fk"):
            for x in rows(name):
                self.assertEqual((x["failed"], x["open"], x["leaks"]), ([], [], 0),
                                 (name, x["seed"]))
                self.assertTrue(x["carriers"])

    def test_the_spread_is_no_wider_than_when_w12_landed(self):
        got = rows("early-mall")
        self.assertLessEqual(route_orders.spread(got), 6.0, [x["carriers"] for x in got])
        # no order lays more than the worst order did before W12 (162)
        self.assertLessEqual(max(x["carriers"] for x in got), 160)

    @unittest.expectedFailure
    def test_the_spread_is_inside_the_bar_of_the_design(self):
        got = rows("early-mall")
        self.assertLessEqual(route_orders.spread(got), 2.0, [x["carriers"] for x in got])

    def test_spread_is_most_over_fewest(self):
        self.assertEqual(route_orders.spread([{"carriers": 100}, {"carriers": 102}]), 2.0)
        self.assertEqual(route_orders.spread([{"carriers": 7}]), 0.0)


if __name__ == "__main__":
    unittest.main()
