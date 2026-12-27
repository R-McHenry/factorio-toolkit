"""The ground check's mining drills (Z9): a drill with nothing to dig is a finding. Ground is
made by hand; no game.

An electric drill is 3x3 and mines 5x5 about its centre; a burner drill is 2x2 and mines 2x2.
"""
import unittest

from fk.api import check_ground
from fk.facts.catalog import Catalog
from fk.terrain import Terrain
from tests.test_covers_power import layout

CAT = Catalog.load()
DRILL = "electric-mining-drill"
IRON = {"resource": "iron-ore"}


def ground(box=(-20, -20, 40, 40), ungenerated=(), **ores):
    return Terrain("nauvis", box, {}, {k.replace("_", "-"): {c: 100 for c in v}
                                       for k, v in ores.items()},
                   ungenerated=frozenset(ungenerated))


def found(lay, g):
    return [(f.where, f.msg) for f in check_ground(lay, g, catalog=CAT)]


class DryDrills(unittest.TestCase):

    def test_Z9_a_drill_over_no_ore_is_a_finding_and_one_cell_of_ore_is_enough(self):
        lay = layout(("d", DRILL, 0, 0, IRON))           # it mines cells -2..2
        for cell in ((-2, -2), (2, 2), (0, 0)):
            self.assertEqual(found(lay, ground(iron_ore=[cell])), [], cell)
        for cell in ((-3, 0), (3, 0), (0, 3)):
            (where, msg), = found(lay, ground(iron_ore=[cell]))
            self.assertEqual(where, "d")
            self.assertIn("-2,-2..2,2", msg)
            self.assertIn("(dry-drill)", msg)

    def test_Z9_a_drill_with_none_of_what_it_is_set_to_mine_names_what_is_there(self):
        g = ground(copper_ore=[(1, 1)])
        (_w, msg), = found(layout(("d", DRILL, 0, 0, IRON)), g)
        self.assertIn("no iron-ore", msg)
        self.assertIn("only copper-ore", msg)
        self.assertEqual(found(layout(("d", DRILL, 0, 0)), g), [])      # set to nothing

    def test_Z9_a_resource_of_a_kind_the_drill_cannot_dig_is_nothing(self):
        (_w, msg), = found(layout(("d", DRILL, 0, 0)), ground(crude_oil=[(0, 0)]))
        self.assertIn("(dry-drill)", msg)
        self.assertEqual(found(layout(("p", "pumpjack", 0, 0)), ground(crude_oil=[(0, 0)])), [])

    def test_Z9_a_burner_drill_mines_its_own_cells_alone(self):
        lay = layout(("d", "burner-mining-drill", 0, 0))         # cells -1..0
        self.assertEqual(found(lay, ground(coal=[(-1, -1)])), [])
        self.assertEqual(len(found(lay, ground(coal=[(1, 0), (-2, 0)]))), 1)

    def test_Z9_where_the_ground_does_not_cover_the_area_it_is_said_as_not_known(self):
        lay = layout(("d", DRILL, 0, 0, IRON))
        for g in (ground(box=(0, 0, 40, 40)), ground(ungenerated=[(2, 2)])):
            (_w, msg), = found(lay, g)
            self.assertIn("(ground-unknown)", msg)
        self.assertEqual(found(lay, ground(box=(0, 0, 40, 40), iron_ore=[(1, 1)])), [])


if __name__ == "__main__":
    unittest.main()
