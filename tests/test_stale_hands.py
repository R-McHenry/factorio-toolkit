"""exp10 (5.0.1): a paste that writes a crafter's recipe in place leaves its input inserter holding
the old recipe's item; the inserter waits with it for ever and the machine never runs again (seen
twice in exp10: cable, then stone). The paste now orders such an inserter up, item and all, and
lays it fresh in the same apply: robots move the item, no script does (FAIR-PLAY).

5.0.8 (exp10 finding 15): the hands are read after the paste has written the recipe. 5.0.2 read
them before, and a hand that picked the old ingredient in the ticks between was never seen (3 of
4 exp10 replays stalled). ``tools/laptop_server.py stalehands`` forces that race in a game."""
import json
import re
import types
import unittest
from unittest import mock

from fkcore import apply as applymod, compose, fkp, link, own
from fkcore.catalog import Catalog
from fkcore.paste import Move
from tests import test_paste

#: the game's recipes, as prototypes.recipe[...].ingredients has them
INGREDIENTS = {"copper-cable": {"copper-plate"}, "iron-gear-wheel": {"iron-plate"},
               "electronic-circuit": {"iron-plate", "copper-cable"}, "stone-furnace": {"stone"}}


def answer(crafters, body):
    """What ``lua_stale_hands`` replies, the game being {(name, x, y): (recipe now, [(inserter, x,
    y, held)])}: crafters with the inserters that drop into them. -> (what it asked, reply)."""
    data = json.loads(json.loads(re.search(r'json_to_table\(("(?:[^"\\]|\\.)*")\)',
                                           body).group(1)))
    out = []
    for i, (name, x, y, recipe, other) in enumerate(data, 1):
        got = crafters.get((name, x, y)) or (other and crafters.get((other, x, y)))
        if not got or got[0] != recipe:            # not written: the hand is the old recipe's
            continue
        for ins, ix, iy, held in got[1]:
            if held and held not in INGREDIENTS[recipe]:
                out.append([ins, ix, iy, held, i])
    return data, json.dumps(out)


class FakeGame:
    """A game read after the paste: ``crafters`` as :func:`answer` has them."""

    def __init__(self, crafters):
        self.crafters = crafters
        self.asked = None

    def lua(self, body):
        self.asked, got = answer(self.crafters, body)
        return got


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
                      ("iron-gear-wheel", [("inserter", 2.5, 0.5, "copper-plate")])})
        got = applymod.stale_hands(g, s, [settings_move()], rows)
        self.assertEqual(got, [("f:ins", "inserter", 2.5, 0.5, "copper-plate", "f:asm",
                                "iron-gear-wheel")])
        rep = applymod.ApplyReport("nauvis", "player", False, (0, 0, 5, 5), stale_hands=got)
        self.assertTrue(any("inserters held the old recipe's item" in ln for ln in rep.lines()))

    def test_a_hand_with_a_new_ingredient_or_empty_is_left_alone(self):
        s, rows = design("iron-gear-wheel")
        for held in ("iron-plate", None):
            g = FakeGame({("assembling-machine-1", 2.5, 2.5):
                          ("iron-gear-wheel", [("inserter", 2.5, 0.5, held)])})
            self.assertEqual(applymod.stale_hands(g, s, [settings_move()], rows), [])

    def test_a_crafter_the_paste_did_not_write_keeps_its_hands(self):
        # the read is after the write: a machine still on its old recipe is fed what it takes
        s, rows = design("iron-gear-wheel")
        g = FakeGame({("assembling-machine-1", 2.5, 2.5):
                      ("copper-cable", [("inserter", 2.5, 0.5, "copper-plate")])})
        self.assertEqual(applymod.stale_hands(g, s, [settings_move()], rows), [])

    def test_an_inserter_not_in_the_design_is_not_touched(self):
        s, rows = design("iron-gear-wheel")
        g = FakeGame({("assembling-machine-1", 2.5, 2.5):
                      ("iron-gear-wheel", [("inserter", 4.5, 2.5, "copper-plate")])})
        self.assertEqual(applymod.stale_hands(g, s, [settings_move()], rows), [])

    def test_an_upgrade_is_read_under_either_name_and_a_ghost_not_at_all(self):
        s, rows = design("iron-gear-wheel")
        up = Move("upgrade", "f:asm", "assembling-machine-2", 2.5, 2.5, "assembling-machine-1")
        for standing in ("assembling-machine-1", "assembling-machine-2"):
            # ordered to upgrade (robots), or fast-replaced already (where things are free)
            g = FakeGame({(standing, 2.5, 2.5):
                          ("iron-gear-wheel", [("inserter", 2.5, 0.5, "copper-plate")])})
            self.assertEqual(len(applymod.stale_hands(g, s, [up], rows)), 1, standing)
        ghost = settings_move()
        ghost.ghost = True
        g = FakeGame({})
        self.assertEqual(applymod.stale_hands(g, s, [ghost], rows), [])
        self.assertIsNone(g.asked)                     # nothing read: a ghost has no hand

    def test_the_lua_reads_the_written_recipe_and_skips_fuel_and_hands_ordered_out(self):
        body = applymod.lua_stale_hands("nauvis", [["assembling-machine-1", 2.5, 2.5,
                                                    "iron-gear-wheel", ""]])
        self.assertIn("cur and cur.name == t[4]", body)
        self.assertIn("not ins.to_be_deconstructed()", body)
        self.assertIn("e.burner and h.prototype.fuel_value > 0", body)


CAT = Catalog.load()


def boot(recipe):
    """exp10's boot_a in small: a chest, its fast inserter and an assembler making ``recipe``."""
    lay = fkp.loads("fkp 1 factory b\nsize 6x3\ne box/c0 wooden-chest 0.5,1.5\n"
                    "e ~n/i0 fast-inserter 1.5,1.5 W net=n\n"
                    f"e m/m0 assembling-machine-1 3.5,1.5 recipe={recipe}\n")
    return compose.compose(fkp.loads("fkp 1 surface nauvis\nplot b at 0,0 rot 0 size 6x3\n"),
                           {"b": lay}, CAT)


class RaceGame(test_paste.FakeGame):
    """The game around one paste: before it boot_a makes stone furnaces and its hand is empty;
    the paste writes circuits, and in the tick before the write the hand picked a stone."""

    def __init__(self):
        super().__init__()
        self.written_now = False
        self.reads = []                          # (written yet, reply) for each hands read

    def lua(self, body):
        if "drop_target == e" in body:
            crafters = {("assembling-machine-1", 3.5, 1.5):
                        ("electronic-circuit", [("fast-inserter", 1.5, 1.5, "stone")])
                        if self.written_now else
                        ("stone-furnace", [("fast-inserter", 1.5, 1.5, None)])}
            self.calls.append(body)
            got = answer(crafters, body)[1]
            self.reads.append((self.written_now, got))
            return got
        return super().lua(body)


class AfterTheWriteTest(unittest.TestCase):
    def test_a_hand_empty_before_the_write_and_holding_after_is_relaid(self):
        s0, s1 = boot("stone-furnace"), boot("electronic-circuit")
        r = RaceGame()
        live = test_paste.live_as_designed(s0)
        snap = test_paste.snapshot_of(live)
        alone = []

        def paste(*a, **k):
            r.written_now = True                 # the paste writes the recipe
            r.calls.append("PASTE")
            return "0"

        def ghosts(r_, surface_name, force, es, ws):
            alone.extend((e["name"], e["position"]["x"], e["position"]["y"]) for e in es)
            return {"n": len(es), "missed": {}}
        with mock.patch.object(link, "snapshot", snap), \
                mock.patch.object(link, "paste", paste), \
                mock.patch.object(applymod.wiresmod, "run", return_value=None), \
                mock.patch.object(link, "ghosts", ghosts), \
                mock.patch.object(link, "FILE_WAIT", 0.2):
            rep = applymod.apply(r, s1, CAT, None, policy=test_paste.WATCH,
                                 net_items=test_paste.NETS, own=own.rows_of(s0))
        self.assertEqual([m.key for m in rep.plan.of("settings")], ["nauvis:b/m/m0"])
        # read once, after the write; the hand held stone then
        self.assertEqual([w for w, _got in r.reads], [True])
        self.assertEqual([k for k, *_ in rep.stale_hands], ["nauvis:b/~n/i0"])
        # ordered up after the paste (robots take the stone), and laid fresh as a single ghost
        i = r.calls.index("PASTE")
        self.assertTrue(any("order_deconstruction" in c and "fast-inserter" in c
                            for c in r.calls[i:]))
        self.assertIn(("fast-inserter", 1.5, 1.5), r.ordered)
        self.assertEqual(alone, [("fast-inserter", 1.5, 1.5)])
        self.assertIn(("nauvis:b/~n/i0", "held stone, which b/m/m0's new recipe electronic-circuit "
                       "never takes"), rep.fresh)
        lines = "\n".join(rep.lines())
        self.assertIn("1 inserters held the old recipe's item", lines)
        self.assertIn("1 ordered out after the paste laid fresh as single ghosts", lines)
        self.assertNotIn("the paste refused", lines)


if __name__ == "__main__":
    unittest.main()
