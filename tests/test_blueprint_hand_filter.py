"""An inserter's ``filter`` reaches the game and comes back (Y12): the judge counts on it (L1)."""
import unittest

from fk.facts.catalog import Catalog
from fk.layout import blueprint as B
from fk.layout import loads

LAY = "fkp 3 t\narea box 0,0,3,3\ne ~n/i0 fast-inserter 1,1 E net=n filter=%s\n"


class HandFilter(unittest.TestCase):
    def test_a_hands_filter_is_the_games_and_comes_back(self):
        cat = Catalog.load()
        for text, names in (("iron-plate", ["iron-plate"]),
                            ("coal|stone", ["coal", "stone"])):
            lay = loads(LAY % text)
            e = B.entity_json(lay, cat, next(iter(lay.entities.values())), 1)
            self.assertTrue(e["use_filters"])
            self.assertEqual([f["name"] for f in e["filters"]], names)
            back = B._entity_attrs(e, "fast-inserter", "inserter", cat)[1]
            self.assertEqual(dict(back), {"net": "n", "filter": text})


if __name__ == "__main__":
    unittest.main()
