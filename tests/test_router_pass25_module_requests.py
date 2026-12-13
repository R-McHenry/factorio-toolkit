"""The carried router's module requests come from the one writer (M38; router pass 25, item 5).

``fk.router.carried.expand`` kept its own table of module inventories by machine kind and wrote
its own ``items`` field. It now hands ``modules`` to ``Catalog.module_requests``, which reads the
inventory from the game's facts (``fk/facts/data/module_inventories.json``). No game.
"""
import unittest

from fk.facts.catalog import Catalog
from fk.router.carried import expand
from fk.router.carried.fragments import FragmentError

CAT = Catalog.load()


class ModuleRequestsOneWriter(unittest.TestCase):
    def test_M38_no_table_of_its_own(self):
        self.assertFalse(hasattr(expand, "_MODULE_INVENTORY"))

    def test_M38_written_as_the_catalog_writes_them(self):
        for name, mods in (("assembling-machine-3", ["speed-module"] * 2 + ["productivity-module"]),
                           ("electric-furnace", ["productivity-module-2@rare", "speed-module"]),
                           ("beacon", ["speed-module-2", "speed-module-2"]),
                           ("electric-mining-drill", ["speed-module"]),
                           ("lab", ["speed-module"])):
            with self.subTest(name):
                got = expand.module_fields(name, mods, CAT)
                self.assertEqual(got, {"items": CAT.module_requests(name, mods)})
                inv = {s["inventory"] for r in got["items"] for s in r["items"]["in_inventory"]}
                self.assertEqual(inv, {CAT.module_inventory(name)})

    def test_M38_none_is_nothing(self):
        self.assertEqual(expand.module_fields("assembling-machine-3", [], CAT), {})
        self.assertEqual(expand.module_fields("assembling-machine-3", None, CAT), {})

    def test_M38_an_entity_without_slots_is_a_fragment_error(self):
        with self.assertRaises(FragmentError):
            expand.module_fields("assembling-machine-1", ["speed-module"], CAT)
        with self.assertRaises(FragmentError):
            expand.module_fields("assembling-machine-2", ["speed-module"] * 3, CAT)


if __name__ == "__main__":
    unittest.main()
