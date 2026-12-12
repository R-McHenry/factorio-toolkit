"""exp10 (5.0.1): a paste that writes a crafter's recipe in place leaves its input inserter holding
the old recipe's item; the inserter waits with it for ever and the machine never runs again (seen
twice in exp10: cable, then stone). The paste now orders such an inserter up, item and all, and
lays it fresh in the same apply: robots move the item, no script does (FAIR-PLAY).

5.0.8 (exp10 finding 15): the hands are read after the paste has written the recipe. 5.0.2 read
them before, and a hand that picked the old ingredient in the ticks between was never seen (3 of
4 exp10 replays stalled). ``tools/laptop_server.py stalehands`` forces that race in a game.

5.0.9 (exp10's boot_a): a hand mid-swing toward the old ingredient picks it ticks after the write,
so a read right after it sees an empty hand. Where the paste changes a crafter's recipe, every
input hand is now laid fresh, whatever it holds; output hands never are."""
import json
import re
import types
import unittest
from unittest import mock

from fkcore import apply as applymod, compose, fkp, link, own
from fkcore.catalog import Catalog
from fkcore.paste import Move
from tests import test_paste


def setUpModule():
    # no game answers a read here: a game read (apply's settings and stale-hands reads) fails at
    # once instead of waiting link.FILE_WAIT (180 s since 3.2.1)
    from unittest import mock as _mock
    from fkcore import link as _link
    global _no_wait
    _no_wait = _mock.patch.object(_link, "FILE_WAIT", 0.2)
    _no_wait.start()


def tearDownModule():
    _no_wait.stop()


#: the game's recipes, as prototypes.recipe[...].ingredients has them
INGREDIENTS = {"copper-cable": {"copper-plate"}, "iron-gear-wheel": {"iron-plate"},
               "electronic-circuit": {"iron-plate", "copper-cable"}, "stone-furnace": {"stone"}}


def answer(crafters, body):
    """What ``lua_stale_hands`` replies, the game being {(name, x, y): (recipe now, [(inserter, x,
    y, held[, "out"])])}: crafters with the inserters by them, dropping into them, or picking
    from them with "out" (an output hand: the Lua's ``drop_target == e`` passes it by).
    -> (what it asked, reply)."""
    data = json.loads(json.loads(re.search(r'json_to_table\(("(?:[^"\\]|\\.)*")\)',
                                           body).group(1)))
    out = []
    for i, (name, x, y, recipe, other, swapped) in enumerate(data, 1):
        got = crafters.get((name, x, y)) or (other and crafters.get((other, x, y)))
        if not got or got[0] != recipe:            # not written: the hand is the old recipe's
            continue
        for ins, ix, iy, held, *role in got[1]:
            if role == ["out"]:
                continue
            if swapped or (held and held not in INGREDIENTS[recipe]):
                out.append([ins, ix, iy, held or "", i])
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
    """A design of one assembler at 2.5,2.5 making ``recipe``, fed by an inserter at 2.5,0.5 (the
    codec's rows: game positions; their origin cells 2,2 and 2,0)."""
    asm = types.SimpleNamespace(attrs={"recipe": recipe})
    s = types.SimpleNamespace(name="nauvis", entities={"f:asm": asm})
    rows = [{"src": "f:asm", "name": "assembling-machine-1", "x": 2.5, "y": 2.5},
            {"src": "f:ins", "name": "inserter", "x": 2.5, "y": 0.5}]
    return s, rows


def settings_move(name="assembling-machine-1"):
    return Move("settings", "f:asm", name, 2, 2, name, "recipe copper-cable -> iron-gear-wheel")


class StaleHandsTest(unittest.TestCase):
    def test_a_hand_with_the_old_ingredient_is_laid_fresh(self):
        s, rows = design("iron-gear-wheel")
        g = FakeGame({("assembling-machine-1", 2.5, 2.5):
                      ("iron-gear-wheel", [("inserter", 2.5, 0.5, "copper-plate")])})
        got = applymod.stale_hands(g, s, [settings_move()], rows)
        self.assertEqual(got, [("f:ins", "inserter", 2, 0, "copper-plate", "f:asm",
                                "iron-gear-wheel", False)])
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
        up = Move("upgrade", "f:asm", "assembling-machine-2", 2, 2, "assembling-machine-1")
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
        self.assertIn("e.burner and (held == '' or h.prototype.fuel_value > 0)", body)
        self.assertIn("ins.drop_target == e", body)          # an output hand picks, never drops
        self.assertIn("t[6] or", body)                       # a swap names every input hand


class SwapTest(unittest.TestCase):
    """5.0.9: the recipe changed, so every input hand is laid fresh, whatever it holds."""

    def test_a_swap_relays_the_input_hand_even_empty_and_never_the_output_hand(self):
        s, rows = design("iron-gear-wheel")
        rows.append({"src": "f:out", "name": "inserter", "x": 4.5, "y": 2.5})
        for held in (None, "iron-plate", "copper-plate"):
            g = FakeGame({("assembling-machine-1", 2.5, 2.5):
                          ("iron-gear-wheel", [("inserter", 2.5, 0.5, held),
                                               ("inserter", 4.5, 2.5, "iron-gear-wheel", "out")])})
            got = applymod.stale_hands(g, s, [settings_move()], rows,
                                       {"f:asm": "copper-cable"})
            self.assertEqual(got, [("f:ins", "inserter", 2, 0, held or "", "f:asm",
                                    "iron-gear-wheel", True)], held)
        rep = applymod.ApplyReport("nauvis", "player", False, (0, 0, 5, 5), stale_hands=got)
        lines = "\n".join(rep.lines())
        self.assertIn("1 input inserters re-laid, the recipe changed: its input hands are laid "
                      "fresh (ins (held copper-plate) into asm, now iron-gear-wheel)", lines)
        self.assertNotIn("held the old recipe's item", lines)

    def test_no_swap_no_relay(self):
        # same recipe (an upgrade, or another setting): an empty or fed hand stays
        s, rows = design("iron-gear-wheel")
        for held in (None, "iron-plate"):
            g = FakeGame({("assembling-machine-1", 2.5, 2.5):
                          ("iron-gear-wheel", [("inserter", 2.5, 0.5, held)])})
            self.assertEqual(applymod.stale_hands(g, s, [settings_move()], rows,
                                                  {"f:asm": "iron-gear-wheel"}), [], held)
            self.assertIs(g.asked[0][5], False)

    def test_the_old_recipe_is_read_from_the_scene_before_the_paste(self):
        up = Move("upgrade", "f:asm", "assembling-machine-2", 2, 2, "assembling-machine-1")
        same = Move("settings", "f:b", "assembling-machine-1", 8, 2, "assembling-machine-1")
        before = types.SimpleNamespace(live={"things": [
            {"name": "assembling-machine-1", "x": 2, "y": 2, "recipe": "copper-cable"},
            {"name": "assembling-machine-1", "x": 8, "y": 2}]})
        self.assertEqual(applymod.swapped_recipes(before, [up, same]),
                         {"f:asm": "copper-cable"})


CAT = Catalog.load()


def boot(recipe):
    """exp10's boot_a in small: a chest, its fast inserter and an assembler making ``recipe``."""
    lay = fkp.loads("fkp 2 factory b\nbox 0,0 6,2\ne box/c0 wooden-chest 0,1\n"
                    "e ~n/i0 fast-inserter 1,1 W net=n\n"
                    f"e m/m0 assembling-machine-1 3,1 recipe={recipe}\n"
                    "e ~o/o0 fast-inserter 5,1 W net=o\n"
                    "e box/c1 wooden-chest 6,1\n")
    return compose.compose(fkp.loads("fkp 2 surface nauvis\nplot b origin 0,0 rot 0 box 0,0 6,2\n"),
                           {"b": lay}, CAT)


class RaceGame(test_paste.FakeGame):
    """The game around one paste: before it boot_a makes stone furnaces and its hand is empty;
    the paste writes circuits. ``held``: the input hand at the read right after the write (stone:
    picked in the tick before it, 5.0.8's case; None: mid-swing, it picks the stone ticks later,
    exp10's boot_a). The output hand holds a stone furnace throughout."""

    def __init__(self, held):
        super().__init__()
        self.held = held
        self.written_now = False
        self.reads = []                          # (written yet, reply) for each hands read

    def lua(self, body):
        if "drop_target == e" in body:
            out_hand = ("fast-inserter", 5.5, 1.5, "stone-furnace", "out")
            crafters = {("assembling-machine-1", 3.5, 1.5):
                        ("electronic-circuit", [("fast-inserter", 1.5, 1.5, self.held), out_hand])
                        if self.written_now else
                        ("stone-furnace", [("fast-inserter", 1.5, 1.5, None), out_hand])}
            self.calls.append(body)
            got = answer(crafters, body)[1]
            self.reads.append((self.written_now, got))
            return got
        return super().lua(body)


class AfterTheWriteTest(unittest.TestCase):
    def test_the_swapped_crafters_input_hand_is_relaid_whatever_it_holds(self):
        for held in ("stone", None):
            with self.subTest(held=held):
                self.swap(held)

    def test_off_by_default_the_paste_only_says_it_swapped(self):
        """5.0.10 (Rory 12-08): a recipe swap's hands are the player's to manage in game; the
        re-lay is `apply --relay-hands`, off by default. The paste names the swap and lays nothing."""
        rep, r, alone = self.run_apply("stone", relay=False)
        self.assertEqual(rep.stale_hands, [])
        self.assertEqual([w for w, _got in r.reads], [])          # no hand read at all
        self.assertNotIn(("fast-inserter", 1.5, 1.5), r.ordered)
        self.assertEqual(alone, [])
        self.assertTrue(any("recipe swapped in place on 1 crafters (b/m/m0 (stone-furnace -> "
                            "electronic-circuit))" in n for n in rep.notes), rep.notes)

    def run_apply(self, held, relay=True):
        s0, s1 = boot("stone-furnace"), boot("electronic-circuit")
        r = RaceGame(held)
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
                                 net_items=test_paste.NETS, own=own.rows_of(s0),
                                 relay_hands=relay)
        return rep, r, alone

    def swap(self, held):
        rep, r, alone = self.run_apply(held)
        self.assertEqual([m.key for m in rep.plan.of("settings")], ["nauvis:b/m/m0"])
        # read once, after the write
        self.assertEqual([w for w, _got in r.reads], [True])
        # the input hand only: the output hand carries the product
        self.assertEqual([k for k, *_ in rep.stale_hands], ["nauvis:b/~n/i0"])
        # ordered up after the paste (robots take what it holds), and laid fresh as a single ghost
        i = r.calls.index("PASTE")
        self.assertTrue(any("order_deconstruction" in c and "fast-inserter" in c
                            for c in r.calls[i:]))
        self.assertIn(("fast-inserter", 1.5, 1.5), r.ordered)
        self.assertNotIn(("fast-inserter", 5.5, 1.5), r.ordered)
        self.assertEqual(alone, [("fast-inserter", 1.5, 1.5)])
        self.assertIn(("nauvis:b/~n/i0", "b/m/m0's recipe changed to electronic-circuit: its "
                       "input hands are laid fresh" + (f" (held {held})" if held else "")),
                      rep.fresh)
        lines = "\n".join(rep.lines())
        self.assertIn("1 input inserters re-laid, the recipe changed: its input hands are laid "
                      "fresh (b/~n/i0", lines)
        self.assertIn("1 ordered out after the paste laid fresh as single ghosts", lines)
        self.assertNotIn("the paste refused", lines)


if __name__ == "__main__":
    unittest.main()
