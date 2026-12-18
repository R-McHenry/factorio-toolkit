"""A ghost over an ordered-out entity of the same name and place (SPEC part 18: X1, X2, X4).

A paste with ghosts over a belt turned another way pastes a ghost and orders the old belt out: one
place holds two rows of one name, a ghost and an entity ordered out, and in a staged plan both
may carry the toolkit's key in their tags. The reading lists both, each with its own state and
its own blueprint fields, and never refuses a state the game can be in (X1). Two compiles' pieces
carrying one key at two cells read as well.
"""
import unittest

from fk.game import read as R, link
from fk.game.reading import GHOST, ORDERED_OUT, STANDING
from tests import _fake_link as F
from tests.test_game_read import CAT, at

SRC = {"tags": {"src": "~iron/b59", "net": "iron"}}


def repro():
    """The story's dump (repro read_duplicate_key.py): an ordered-out belt facing south and a
    ghost facing west at one place, both tagged ~iron/b59."""
    return {"tick": 1, "surface": "lab", "rows": [
        {"n": "transport-belt", "x": 0.5, "y": 0.5, "d": 4, "dec": True, "bp": SRC},
        {"n": "transport-belt", "x": 0.5, "y": 0.5, "d": 12, "g": True, "bp": SRC},
    ]}


class GhostOverOrderedOut(unittest.TestCase):
    def test_X1_both_rows_are_read_with_no_error(self):
        r = R.from_rows(repro(), (0, 0, 6, 1), catalog=CAT)
        self.assertEqual(sorted(r.layout.entities),
                         ["?/0,0,transport-belt", "?/0,0,transport-belt#2"])

    def test_X1_each_row_keeps_its_own_state_and_direction(self):
        r = R.from_rows(repro(), (0, 0, 6, 1), catalog=CAT)
        lay = r.layout
        first, second = "?/0,0,transport-belt", "?/0,0,transport-belt#2"
        self.assertEqual((r.seen[first].state, lay.dir(lay.entities[first])), (ORDERED_OUT, 4))
        self.assertEqual((r.seen[second].state, lay.dir(lay.entities[second])), (GHOST, 12))

    def test_X1_the_ghost_comes_second_whatever_order_the_game_lists_them(self):
        d = repro()
        d["rows"].reverse()
        r = R.from_rows(d, (0, 0, 6, 1), catalog=CAT)
        self.assertEqual(r.seen["?/0,0,transport-belt"].state, ORDERED_OUT)
        self.assertEqual(r.seen["?/0,0,transport-belt#2"].state, GHOST)

    def test_X1_the_net_tag_is_still_an_attribute_the_key_tag_is_not(self):
        r = R.from_rows(repro(), (0, 0, 6, 1), catalog=CAT)
        for e in r.layout.entities.values():
            self.assertEqual(e.attr("net"), "iron")
            self.assertIsNone(e.attr("src"))
            self.assertNotIn("src", str(e.attrs))

    def test_X1_each_row_keeps_its_own_blueprint_fields(self):
        d = F.dump(at("assembling-machine-1", (3, 3), dec=True,
                      bp={"recipe": "iron-gear-wheel", "tags": {"src": "m/a"}}),
                   at("assembling-machine-1", (3, 3), g=True,
                      bp={"recipe": "copper-cable", "tags": {"src": "m/a"}}))
        r = R.from_rows(d, (0, 0, 8, 8), catalog=CAT)
        lay = r.layout
        got = {r.seen[k].state: e.attr("recipe") for k, e in lay.entities.items()}
        self.assertEqual(got, {ORDERED_OUT: "iron-gear-wheel", GHOST: "copper-cable"})

    def test_X1_two_cells_carrying_one_key_both_read(self):
        d = F.dump(at("transport-belt", (0, 0), bp=SRC), at("transport-belt", (4, 0), bp=SRC))
        r = R.from_rows(d, (0, 0, 6, 1), catalog=CAT)
        self.assertEqual(sorted(r.layout.entities),
                         ["?/0,0,transport-belt", "?/4,0,transport-belt"])
        self.assertTrue(all(s.state == STANDING for s in r.seen.values()))

    def test_X1_read_on_a_game_gives_both(self):
        g = F.FakeGame(dump=repro())
        self.addCleanup(g.cleanup)
        r = R.read(g, (0, 0, 6, 1), catalog=CAT)
        self.assertEqual({s.state for s in r.seen.values()}, {GHOST, ORDERED_OUT})


class TheLuaKeysEachEntity(unittest.TestCase):
    def test_X1_blueprint_fields_are_found_by_the_entity_not_by_its_name_and_place(self):
        code = R.lua_read("lab", (0, 0, 4, 4))
        self.assertIn("row.bp = bpat[ekey(e)]", code)
        self.assertIn("bpat[ekey(e)] = copy", code)
        self.assertNotIn("bpat[pkey(", code)
        self.assertIn("e.unit_number", code)

    def test_X15_the_read_still_registers_nothing(self):
        link.assert_safe(R.lua_read("lab", (0, 0, 4, 4)))


if __name__ == "__main__":
    unittest.main()
