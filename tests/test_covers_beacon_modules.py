"""A beacon placed by the beacon cover carries its modules as the game's item requests into its
module inventory, as M38's ``modules =`` writes them (Q1, M38), and the layout -> blueprint ->
layout round trip stays exact (L4). No game."""
import json
import unittest

from fk.asks import nominal
from fk.covers import place_beacons
from fk.facts.catalog import Catalog
from fk.geom import Node
from fk.layout import Layout, dumps
from fk.layout import blueprint as BP
from fk.report import Misuse

CAT = Catalog.load()
ASM = "assembling-machine-2"


def row(n=2):
    base = Layout(name="t", node=Node("t"))
    return base.with_entities(add=[base.entity(f"m/{i}", ASM, 3 * i, 0, None, {"recipe":
                                                                                "iron-gear-wheel"})
                                   for i in range(n)])


class CoverBeaconModulesTest(unittest.TestCase):
    def cover(self, modules=("speed-module", "speed-module@rare"), lay=None):
        return place_beacons(lay or row(), {"m/0": 1, "m/1": 1}, modules=modules, catalog=CAT)

    def test_Q1_M38_a_cover_beacon_carries_item_requests_not_a_toolkit_attribute(self):
        cov = self.cover()
        self.assertTrue(cov.layout.entities)
        want = CAT.module_requests("beacon", ["speed-module", "speed-module@rare"])
        for e in cov.layout.entities.values():
            self.assertIsNone(e.attr("modules"))
            self.assertEqual(json.loads(e.attr("items")), want)
            self.assertEqual(want[0]["items"]["in_inventory"], [{"inventory": 1, "stack": 0}])

    def test_Q1_M38_the_blueprint_entity_has_the_games_items(self):
        cov = self.cover()
        bp = BP.to_blueprint(cov.layout, CAT)["blueprint"]
        for be in bp["entities"]:
            self.assertEqual(be["name"], "beacon")
            self.assertEqual(be["items"], [
                {"id": {"name": "speed-module"},
                 "items": {"in_inventory": [{"inventory": 1, "stack": 0}]}},
                {"id": {"name": "speed-module", "quality": "rare"},
                 "items": {"in_inventory": [{"inventory": 1, "stack": 1}]}}])
            self.assertNotIn("fkp", be["tags"])

    def test_L4_round_trip_with_place_beacons(self):
        lay = row()
        merged = lay.with_entities(add=self.cover(lay=lay).layout.entities.values())
        back = BP.from_blueprint(BP.encode(BP.to_blueprint(merged, CAT)), CAT)
        self.assertEqual(dumps(back), dumps(merged))

    def test_M38_comma_text_and_list_write_the_same(self):
        a = self.cover(("speed-module", "speed-module"))
        b = self.cover("speed-module,speed-module")
        self.assertEqual([e.attrs for e in a.layout.entities.values()],
                         [e.attrs for e in b.layout.entities.values()])

    def test_A2_the_asks_still_read_the_beacons_modules(self):
        cov = self.cover(("speed-module", "speed-module"))
        e = next(iter(cov.layout.entities.values()))
        self.assertEqual(nominal._modules(e), ["speed-module", "speed-module"])

    def test_no_modules_no_items(self):
        cov = self.cover(())
        self.assertTrue(all(e.attrs == () or not dict(e.attrs) for e in
                            cov.layout.entities.values()))

    def test_Q1_misuse(self):
        with self.assertRaises(Misuse):
            self.cover(("iron-plate",))
        with self.assertRaises(Misuse):
            self.cover(("speed-module",) * 3)


if __name__ == "__main__":
    unittest.main()
