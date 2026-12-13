"""The catalog holds every placeable entity the game has (Q4, Q9; the data is measured).

``fk/facts/data/prototype-types.json`` is the game's own list of entity prototypes by type
(Factorio 2.1.27 with Space Age, read over RCON on the project's private server): which are
placeable (an item places them) and which of those take electricity. The catalog has a row for
each placeable one, and nothing else; every type it lacks is one no item places (corpses,
explosions, units, trees, resources ...).
"""
import json
import os
import unittest

from fk.facts.catalog import Catalog
from fk.facts import facts as F
from fk.covers.areas import on_the_grid
from fk.covers.power import cover_power
from fk.geom import Node
from fk.layout import InstRec, Layout

_TYPES = os.path.join(os.path.dirname(__file__), "..", "fk", "facts", "data",
                      "prototype-types.json")


def game_types():
    with open(_TYPES, encoding="utf-8") as f:
        return json.load(f)["types"]


class TestCatalogTypes(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.cat = Catalog.load()
        cls.types = game_types()

    def test_Q9_catalog_rows_are_the_games_placeable_entities(self):
        """Q9: the catalog's rows are exactly the game's placeable entities, each of its type."""
        placeable = {n: t for t, row in self.types.items() for n in row["placeable"]}
        with open(os.path.join(os.path.dirname(_TYPES), "catalog.json"), encoding="utf-8") as f:
            rows = {e["name"]: e["type"] for e in json.load(f)["entities"]}
        self.assertEqual(sorted(set(placeable) - set(rows)), [])
        self.assertEqual(sorted(set(rows) - set(placeable)), [])
        for n, t in placeable.items():
            self.assertEqual(self.cat.kind(n), t, n)

    def test_Q9_every_type_the_catalog_lacks_has_nothing_placeable(self):
        """Q9: a type with no catalog row is one no item places."""
        kinds = {self.cat.kind(n) for t in self.types.values() for n in t["placeable"]}
        for t, row in self.types.items():
            if t not in kinds:
                self.assertEqual(row["placeable"], [], t)

    def test_Q4_every_placeable_electric_entity_is_on_the_grid(self):
        """Q4: each placeable entity with an electric energy source is on the grid by the
        catalog (it draws or feeds), except the poles and the switch, which are the grid."""
        for t, row in self.types.items():
            if t in ("electric-pole", "power-switch"):
                continue
            for n in row["electric"]:
                self.assertTrue(on_the_grid(n, self.cat), n)

    def test_Q4_a_small_lamp_is_a_lamp_on_the_grid_and_served(self):
        """Q4: the lamp is ``small-lamp`` (type ``lamp``; no entity is named ``lamp``), draws
        5 kW, and the power cover serves it."""
        self.assertTrue(self.cat.has_entity("small-lamp"))
        self.assertFalse(self.cat.has_entity("lamp"))
        self.assertEqual(self.cat.kind("small-lamp"), "lamp")
        self.assertTrue(self.cat.is_electric("small-lamp"))
        self.assertEqual(F.energy_w("small-lamp"), 5000)
        lay = Layout(name="t", node=Node("t"), insts={"s": InstRec("s", "S", 0, 0)})
        lay = lay.with_entities(add=[lay.entity("s/l", "small-lamp", 0, 0, None, ())])
        c = cover_power(lay, catalog=self.cat)
        self.assertEqual(c.served, ("s/l",))


if __name__ == "__main__":
    unittest.main()
