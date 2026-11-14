"""4.0.6, a chest tapped off a belt that carries more than it takes (Rory 11-14: the core's
TapArm, a circuits | advanced-circuits pair into two provider chests, one item each; its 20 hands
stood unfiltered and each chest pulled both lanes' items): the hand is filtered to what the
netlist sends the chest. A hand into an assembler, or off a belt of only the chest's items, is
left alone."""
import unittest

from fkcore import expand, lang, route
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate

CAT = Catalog.load()

# TapArm's shape: one pair belt (na | nb) past two chests, each the consumer of one lane
TAP = """
module Tap size 20x14 {
  qa = Chest<requester, item=electronic-circuit, rate=1> @(1, 2)
  qb = Chest<requester, item=advanced-circuit, rate=1> @(1, 10)
  ca = Chest<provider, limit=4> @(15, 4)
  cb = Chest<provider, limit=4> @(15, 9)
  net na items electronic-circuit: qa -> ca
  net nb items advanced-circuit: qb -> cb
  lanes na | nb
}
t = Tap @(0, 0)
"""


def placed(text):
    f = lang.parse(text, "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    return flat, expand.expand_factory(flat, CAT)[0]


def into(lay, chest):
    """{inserter key: its filter} of the route hands dropping into ``chest``."""
    from fkcore import connect
    g = connect.graph(lay, CAT)
    return {k: e.attrs.get("filter") for k, e in lay.entities.items()
            if "inserter" in e.name and e.owner.startswith("~")
            and any(via == "drop" and d == chest for d, via in g.succ.get(k, ()))}


class TapFilterTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.flat, lay = placed(TAP)
        cls.r = route.route_layout(cls.flat, lay, CAT)

    def test_it_routes(self):
        self.assertEqual(self.r.failed, {})

    def test_each_chest_takes_only_its_lane(self):
        a, b = into(self.r.layout, "t/ca/c0"), into(self.r.layout, "t/cb/c0")
        self.assertTrue(a and b, (a, b))
        self.assertEqual(set(a.values()), {"electronic-circuit"})
        self.assertEqual(set(b.values()), {"advanced-circuit"})

    def test_the_filter_reaches_the_blueprint(self):
        from fkcore import codec
        (key, _f), = list(into(self.r.layout, "t/ca/c0").items())[:1]
        fields = codec.control_behavior(self.r.layout.entities[key].attrs)
        self.assertEqual([f["name"] for f in fields["filters"]], ["electronic-circuit"])

    def test_a_belt_of_only_the_chests_item_is_left_alone(self):
        flat, lay = placed("""
q = Chest<requester, item=iron-plate, rate=1> @(1, 2)
c = Chest<provider> @(12, 2)
net fe: q -> c
""")
        r = route.route_layout(flat, lay, CAT)
        self.assertEqual(r.failed, {})
        self.assertEqual(set(into(r.layout, "c/c0").values()), {None})


if __name__ == "__main__":
    unittest.main()
