"""The swap rule (X11) is in ``fk.api``: a script asks whether a paste swaps an entity in place
instead of reading kind and size itself (pass 59). The same rule ``record.dropped`` follows."""
import unittest

from fk import api
from fk.game import swaps


class SwapRule(unittest.TestCase):

    def test_X11_the_rule_is_in_the_api(self):
        self.assertIn("upgrades_in_place", api.__all__)
        cat = api.Catalog.load()
        for old, new, want in (("assembling-machine-1", "assembling-machine-2", True),
                               ("assembling-machine-2", "assembling-machine-1", True),
                               ("transport-belt", "fast-transport-belt", True),
                               ("inserter", "fast-inserter", True),
                               ("transport-belt", "underground-belt", False),
                               ("wooden-chest", "stone-furnace", False),
                               ("transport-belt", "transport-belt", False)):
            for c in (None, cat):
                self.assertEqual(api.upgrades_in_place(old, new, c), want, (old, new, c))
                self.assertEqual(api.upgrades_in_place(old, new, c),
                                 swaps.upgrades_in_place(old, new, c))


if __name__ == "__main__":
    unittest.main()
