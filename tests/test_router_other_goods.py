"""Belts that stand and are another net's in the grown layout are named (S2)."""
import unittest

from fk import force
from fk.api import plan_routes, route, standing_layout
from tests import _judgekit as J

A = """
box (0, 0) (20, 40)
port i: in iron-plate @(2, 0, n) rate=5/s
port o: out iron-plate @(2, 40, s) rate=2/s
net h: i -> o
"""
#: iron has moved to column 10, and what runs down column 2 is ITEM
B = """
box (0, 0) (20, 40)
port i: in iron-plate @(10, 0, n) rate=5/s
port o: out iron-plate @(10, 40, s) rate=2/s
port ki: in ITEM @(2, 0, n) rate=5/s
port ko: out ITEM @(2, 40, s) rate=2/s
net h: i -> o
net k: ki -> ko
"""


class OtherGoods(unittest.TestCase):
    def setUp(self):
        force.force(research="logistics")
        self.addCleanup(force.clear)

    def said(self, after):
        old = J.route(J.design(A, {}, head=False)).layout
        d = J.design(after, {}, head=False)
        t = J.asks(d)
        p = plan_routes(d, standing_layout(d, old), t, catalog=J.cat())
        r = route(d, p.layout, t, plan=p, catalog=J.cat())
        return [f for f in r.findings if f.code == "other-goods"]

    def test_S2_belts_that_carried_iron_and_carry_copper_are_a_warning(self):
        f, = self.said(B.replace("ITEM", "copper-plate"))
        self.assertTrue(f.warning)
        self.assertEqual(f.where, "k")
        self.assertIn("belts of h that stand now carry k", f.msg)

    def test_S2_the_same_goods_under_another_net_are_not(self):
        self.assertEqual(self.said(B.replace("ITEM", "iron-plate")), [])

    def test_S2_a_route_that_stays_its_own_is_not(self):
        self.assertEqual(self.said(A), [])


if __name__ == "__main__":
    unittest.main()
