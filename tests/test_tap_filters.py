"""4.0.6, a chest tapped off a belt that carries more than it takes (Rory 11-14: the core's
TapArm, a circuits | advanced-circuits pair into two provider chests, one item each; its 20 hands
stood unfiltered and each chest pulled both lanes' items): the hand is filtered to what the
netlist sends the chest. A hand into an assembler, or off a belt of only the chest's items, is
left alone."""
import unittest

from fkcore import centres, expand, lang, route
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate

CAT = Catalog.load()

# TapArm's shape: one pair belt (na | nb) past two chests, each the consumer of one lane
TAP = """
module Tap box (0,0) (19,13) {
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
    return flat, centres.enter(expand.expand_factory(flat, CAT)[0], CAT)     # the router's side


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
        # SPEC J1 (nothing leaks): a hand into a chest is filtered to the chest's item, or the
        # belt it picks from brings nothing else. Router 5.0 gives each lane of this pair its
        # own belt to its chest (the ends are apart), so no hand here needs a filter.
        from fkcore import connect, fkp
        lay = self.r.layout
        g = connect.graph(lay, CAT)
        for chest, item in (("t/ca/c0", "electronic-circuit"), ("t/cb/c0", "advanced-circuit")):
            hands = into(lay, chest)
            self.assertTrue(hands, chest)
            for key, filt in hands.items():
                carried = {i for a, via in g.pred.get(key, ()) if via == "pickup"
                           for n in fkp.net_names(lay.entities[a].attrs.get("net"))
                           for i in self.flat.nets[n].items}
                self.assertTrue(filt == item or carried == {item}, (key, filt, carried))

    def _on_a_shared_belt(self):
        """The routed layout with the belt ``ca``'s hand picks from made the pair's belt (both
        nets on it, as the TapArm's is), the filter pass run again. -> (layout, the hand)."""
        import copy
        from fkcore import connect
        lay = copy.deepcopy(self.r.layout)
        (key, filt), = into(lay, "t/ca/c0").items()
        self.assertIsNone(filt)
        g = connect.graph(lay, CAT)
        for a, via in g.pred.get(key, ()):
            if via == "pickup":
                lay.entities[a].attrs["net"] = "t/na|t/nb"
        self.assertEqual(route._filter_chest_taps(self.flat, lay, CAT, g), [])
        return lay, key

    def test_a_hand_off_a_belt_that_brings_more_is_filtered(self):
        lay, key = self._on_a_shared_belt()
        self.assertEqual(lay.entities[key].attrs.get("filter"), "electronic-circuit")

    def test_the_filter_reaches_the_blueprint(self):
        from fkcore import codec
        lay, key = self._on_a_shared_belt()
        fields = codec.control_behavior(lay.entities[key].attrs)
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
