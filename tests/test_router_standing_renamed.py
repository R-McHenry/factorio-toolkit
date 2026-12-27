"""A net added to a joined net can give it a new name; what stands is still its own (S2, S4)."""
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
#: the way on: a net whose name sorts before ``h`` and one that sorts after it
B = "port far: out iron-plate @(20, 20, e) rate=1/s\nnet {}: i -> far\n"


def routes(lay):
    return {(e.name, lay.xy(e), lay.dir(e)) for k, e in lay.entities.items() if k.startswith("~")}


class Renamed(unittest.TestCase):
    def setUp(self):
        force.force(research="logistics")
        self.addCleanup(force.clear)

    def grown(self, name):
        d = J.design(A, {}, head=False)
        old = J.route(d).layout
        d = J.design(A + B.format(name), {}, head=False)
        t = J.asks(d)
        start = standing_layout(d, old)
        p = plan_routes(d, start, t, catalog=J.cat())
        r = route(d, p.layout, t, plan=p, catalog=J.cat())
        self.assertEqual([f.msg for f in r.findings if f.code == "unrouted"], [])
        J.judge(d, r.layout, routed=r)
        return start, routes(old), routes(r.layout)

    def test_S2_what_stands_is_called_by_the_name_the_joined_net_has_now(self):
        start, _old, _new = self.grown("a")
        self.assertEqual({e.owner for k, e in start.entities.items() if k.startswith("~")}, {"~a"})
        self.assertEqual({e.attr("net") for k, e in start.entities.items() if k.startswith("~")}, {"a"})

    def test_S4_it_grows_and_loses_no_more_than_under_a_name_that_changes_nothing(self):
        for name in ("a", "z"):
            _s, old, new = self.grown(name)
            self.assertGreater(len(new), len(old))
        self.assertEqual(self.grown("a")[2], self.grown("z")[2])


if __name__ == "__main__":
    unittest.main()
