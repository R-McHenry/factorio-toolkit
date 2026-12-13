"""The module inventories read from the game (M38): ``fk/facts/data/module_inventories.json``,
written by ``tools/read_module_inventories.py``. No game."""
import unittest

from fk.facts import catalog as catmod
from fk.facts import facts as factmod
from fk.facts.catalog import Catalog

CAT = Catalog.load()
DOC = catmod.module_inventories()


def with_slots():
    """Every catalog entity the game gives module slots (facts.json's module_slots)."""
    ents = factmod.load()["entities"]
    return sorted(n for n, r in ents.items() if int(r.get("module_slots") or 0) > 0
                  and CAT.has_entity(n))


class ModuleInventoryTest(unittest.TestCase):
    def test_M38_the_data_covers_every_catalog_entity_with_module_slots(self):
        names = with_slots()
        self.assertTrue(names)
        self.assertEqual([n for n in names if n not in DOC["entities"]], [])
        for n in names:
            with self.subTest(n):
                self.assertIsNotNone(CAT.module_inventory(n))
                self.assertEqual(CAT.module_slots(n),
                                 int(factmod.load()["entities"][n]["module_slots"]))

    def test_M38_each_inventory_is_the_one_the_games_blueprint_names(self):
        for n, r in DOC["entities"].items():
            with self.subTest(n):
                self.assertEqual(r["inventory"], r["blueprint_inventory"])
                self.assertEqual(CAT.kind(n), r["type"])
                self.assertEqual(DOC["types"][r["type"]], r["inventory"])

    def test_M38_the_type_table_is_the_data(self):
        self.assertEqual(catmod.MODULE_INVENTORY, DOC["types"])
        self.assertEqual({t: DOC["types"][t] for t in ("assembling-machine", "furnace",
                                                       "rocket-silo", "beacon", "mining-drill",
                                                       "lab")},
                         {"assembling-machine": 4, "furnace": 4, "rocket-silo": 4, "beacon": 1,
                          "mining-drill": 2, "lab": 3})

    def test_M38_no_module_slots_no_inventory(self):
        self.assertIsNone(CAT.module_inventory("wooden-chest"))
        self.assertIsNone(CAT.module_inventory("assembling-machine-1"))
        self.assertEqual(CAT.module_slots("wooden-chest"), 0)
        self.assertEqual(CAT.module_inventory("beacon@legendary"), 1)

    def test_M38_module_requests(self):
        got = CAT.module_requests("assembling-machine-3", ["speed-module", "productivity-module",
                                                           "speed-module@rare"])
        self.assertEqual(got, [
            {"id": {"name": "speed-module"}, "items": {"in_inventory": [
                {"inventory": 4, "stack": 0}]}},
            {"id": {"name": "productivity-module"}, "items": {"in_inventory": [
                {"inventory": 4, "stack": 1}]}},
            {"id": {"name": "speed-module", "quality": "rare"}, "items": {"in_inventory": [
                {"inventory": 4, "stack": 2}]}}])
        self.assertEqual(CAT.module_requests("lab", []), [])
        with self.assertRaises(ValueError):
            CAT.module_requests("beacon", ["speed-module"] * 3)
        with self.assertRaises(ValueError):
            CAT.module_requests("wooden-chest", ["speed-module"])


if __name__ == "__main__":
    unittest.main()
