"""exp10 (5.0.1): a paste that writes a crafter's recipe in place leaves its input inserter holding
the old recipe's item; the inserter waits with it for ever and the machine never runs again (seen
twice in exp10: cable, then stone). The paste now orders such an inserter up, item and all, and
lays it fresh in the same paste: robots move the item, no script does (FAIR-PLAY)."""
import json
import re
import types
import unittest

from fkcore import apply as applymod
from fkcore.paste import Move

#: the game's recipes, as prototypes.recipe[...].ingredients has them
INGREDIENTS = {"copper-cable": {"copper-plate"}, "iron-gear-wheel": {"iron-plate"},
               "electronic-circuit": {"iron-plate", "copper-cable"}}


class FakeGame:
    """What ``lua_stale_hands`` reads: crafters standing {(name, x, y): (recipe now, [(inserter,
    x, y, held)])} with the inserters that drop into them; it answers as the Lua does."""

    def __init__(self, crafters):
        self.crafters = crafters
        self.asked = None

    def lua(self, body):
        data = json.loads(json.loads(re.search(r'json_to_table\(("(?:[^"\\]|\\.)*")\)',
                                               body).group(1)))
        self.asked = data
        out = []
        for i, (name, x, y, recipe) in enumerate(data, 1):
            got = self.crafters.get((name, x, y))
            if got is None or got[0] == recipe:
                continue
            for ins, ix, iy, held in got[1]:
                if held and held not in INGREDIENTS[recipe]:
                    out.append([ins, ix, iy, held, i])
        return json.dumps(out)


def design(recipe):
    """A design of one assembler at 2.5,2.5 making ``recipe``, fed by an inserter at 2.5,0.5."""
    asm = types.SimpleNamespace(attrs={"recipe": recipe})
    s = types.SimpleNamespace(name="nauvis", entities={"f:asm": asm})
    rows = [{"src": "f:asm", "name": "assembling-machine-1", "x": 2.5, "y": 2.5},
            {"src": "f:ins", "name": "inserter", "x": 2.5, "y": 0.5}]
    return s, rows


def settings_move(name="assembling-machine-1"):
    return Move("settings", "f:asm", name, 2.5, 2.5, name, "recipe copper-cable -> iron-gear-wheel")


class StaleHandsTest(unittest.TestCase):
    def test_a_hand_with_the_old_ingredient_is_laid_fresh(self):
        s, rows = design("iron-gear-wheel")
        g = FakeGame({("assembling-machine-1", 2.5, 2.5):
                      ("copper-cable", [("inserter", 2.5, 0.5, "copper-plate")])})
        got = applymod.stale_hands(g, s, [settings_move()], rows)
        self.assertEqual(got, [("f:ins", "inserter", 2.5, 0.5, "copper-plate", "f:asm",
                                "iron-gear-wheel")])
        rep = applymod.ApplyReport("nauvis", "player", False, (0, 0, 5, 5), stale_hands=got)
        self.assertTrue(any("inserters held the old recipe's item" in ln for ln in rep.lines()))

    def test_a_hand_with_a_new_ingredient_or_empty_is_left_alone(self):
        s, rows = design("iron-gear-wheel")
        for held in ("iron-plate", None):
            g = FakeGame({("assembling-machine-1", 2.5, 2.5):
                          ("copper-cable", [("inserter", 2.5, 0.5, held)])})
            self.assertEqual(applymod.stale_hands(g, s, [settings_move()], rows), [])

    def test_an_inserter_not_in_the_design_is_not_touched(self):
        s, rows = design("iron-gear-wheel")
        g = FakeGame({("assembling-machine-1", 2.5, 2.5):
                      ("copper-cable", [("inserter", 4.5, 2.5, "copper-plate")])})
        self.assertEqual(applymod.stale_hands(g, s, [settings_move()], rows), [])

    def test_an_upgrade_is_read_under_its_old_name_and_a_ghost_not_at_all(self):
        s, rows = design("iron-gear-wheel")
        up = Move("upgrade", "f:asm", "assembling-machine-2", 2.5, 2.5, "assembling-machine-1")
        g = FakeGame({("assembling-machine-1", 2.5, 2.5):
                      ("copper-cable", [("inserter", 2.5, 0.5, "copper-plate")])})
        self.assertEqual(len(applymod.stale_hands(g, s, [up], rows)), 1)
        ghost = settings_move()
        ghost.ghost = True
        g = FakeGame({})
        self.assertEqual(applymod.stale_hands(g, s, [ghost], rows), [])
        self.assertIsNone(g.asked)                     # nothing read: a ghost has no hand


if __name__ == "__main__":
    unittest.main()
