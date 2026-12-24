"""An exit that states no rate, beside a consumer that does (A9): an end of its net like any
other. No game."""
import unittest

from fk import force
from tests._judgekit import codes, design, judge, route

#: plates to a steel furnace and out of the design; steel, coal and ore have ways of their own
SHOP = '''
import Furnace from "machines.fk"
port ore: in iron-ore @(0, 0, w)
port sheet: out iron-plate @(20, 0, e)
port alloy: out steel-plate @(20, 8, e)
port coal: in coal @(0, 14, w)
a = Furnace<entity=steel-furnace, recipe=iron-plate, fuel=coal> @(8, 5)
s = Furnace<entity=steel-furnace, recipe=steel-plate, fuel=coal> @(16, 8)
net ore1: ore -> a.feed
net plates: a.take -> sheet, s.feed
net steel: s.take -> alloy
net heat: coal -> a.feed, s.feed
'''


def setUpModule():
    force.force(research="all")


def tearDownModule():
    force.clear()


class OpenExit(unittest.TestCase):
    def test_A9_an_exit_with_no_rate_is_routed_to_and_its_cell_is_kept(self):
        d = design(SHOP, head=False)
        r = route(d)
        j = judge(d, r.layout, routed=r)
        self.assertEqual((j.verdict.line(), [f.where for f in codes(j, "no-rate")]),
                         ("verdict: complete", [".sheet"]))
        at = [e for e in r.layout.entities.values() if r.layout.xy(e) == (20, 0)]
        self.assertEqual([e.owner for e in at], ["~plates"])


if __name__ == "__main__":
    unittest.main()
