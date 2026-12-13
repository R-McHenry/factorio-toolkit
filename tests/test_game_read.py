"""The one read of a game (X1, G7) and a reading as a value (X2: dump and load).

``fk.game.read.from_rows`` is fed dumps written by hand in the shape ``lua/read.lua`` writes
(``{tick, surface, rows: [{n, t, x, y, d, g, dec, bp, up, st, pg, hold}], wires: [[a_n, a_x, a_y,
a_c, b_n, b_x, b_y, b_c, net]]}``); ``read`` runs against ``tests._fake_link.FakeGame``.
"""
import os
import tempfile
import unittest

from fk.facts.catalog import Catalog
from fk.game import read as R, reading as RD, link
from fk.game.reading import GHOST, ORDERED_OUT, STANDING
from fk.geom import boundary
from tests import _fake_link as F

CAT = Catalog.load()


def at(name, cell, d=0, **more):
    """A read row for ``name`` with its origin on ``cell`` (the game position made by G7)."""
    size = CAT.size(name)
    gx, gy = boundary.to_game(cell, size, None if size == (1, 1) else d)
    return F.row(name, gx, gy, d, **more)


def scene():
    return F.dump(
        at("wooden-chest", (0, 0), hold=[["chest", "iron-plate", 50]]),
        at("inserter", (1, 0), 12, st="waiting_for_source_items", hold=[["hand", "iron-plate", 1]]),
        at("transport-belt", (2, 0), 4, hold=[["lane1", "iron-plate", 2], ["lane2", "iron-plate", 1]]),
        at("transport-belt", (3, 0), 4, g=True),
        at("stone-furnace", (5, 0), st="no_fuel", pg=0.25, bp={"recipe": "iron-plate"},
           hold=[["furnace_source", "iron-ore", 3]]),
        at("wooden-chest", (8, 0), dec=True),
        at("assembling-machine-2", (11, 1), 4, bp={"recipe": "iron-gear-wheel"},
           up="assembling-machine-3"),
        tick=1234, surface="nauvis")


class FromRowsTest(unittest.TestCase):
    def setUp(self):
        self.r = R.from_rows(scene(), (0, 0, 15, 5), catalog=CAT)
        self.by = {(tuple(self.r.layout.xy(e)), e.name): k for k, e in self.r.layout.entities.items()}

    def key(self, cell, name):
        return self.by[(cell, name)]

    def test_X1_every_entity_of_the_area_is_listed_in_the_layout_form(self):
        lay = self.r.layout
        self.assertEqual(len(lay.entities), 7)
        want = {((0, 0), "wooden-chest"), ((1, 0), "inserter"), ((2, 0), "transport-belt"),
                ((3, 0), "transport-belt"), ((5, 0), "stone-furnace"), ((8, 0), "wooden-chest"),
                ((11, 1), "assembling-machine-2")}
        self.assertEqual(set(self.by), want)
        self.assertEqual(lay.dir(lay.entities[self.key((2, 0), "transport-belt")]), 4)
        self.assertEqual(lay.dir(lay.entities[self.key((1, 0), "inserter")]), 12)
        self.assertEqual(lay.entities[self.key((11, 1), "assembling-machine-2")].attr("recipe"),
                         "iron-gear-wheel")
        self.assertEqual(self.r.tick, 1234)
        self.assertEqual(self.r.surface, "nauvis")
        self.assertEqual(tuple(self.r.area), (0, 0, 15, 5))

    def test_X1_live_state_what_it_holds_and_what_it_is_doing(self):
        s = self.r.seen
        chest = s[self.key((0, 0), "wooden-chest")]
        self.assertEqual(chest.state, STANDING)
        self.assertIn(("chest", "iron-plate", 50), chest.holds)
        ins = s[self.key((1, 0), "inserter")]
        self.assertEqual(ins.doing, "waiting_for_source_items")
        self.assertIn(("hand", "iron-plate", 1), ins.holds)
        belt = s[self.key((2, 0), "transport-belt")]
        self.assertEqual(set(belt.holds), {("lane1", "iron-plate", 2), ("lane2", "iron-plate", 1)})
        fur = s[self.key((5, 0), "stone-furnace")]
        self.assertEqual((fur.doing, fur.progress), ("no_fuel", 0.25))
        self.assertIn(("furnace_source", "iron-ore", 3), fur.holds)

    def test_X1_ghosts_and_entities_ordered_out_are_marked(self):
        s = self.r.seen
        self.assertEqual(s[self.key((3, 0), "transport-belt")].state, GHOST)
        self.assertEqual(s[self.key((8, 0), "wooden-chest")].state, ORDERED_OUT)
        self.assertEqual(s[self.key((11, 1), "assembling-machine-2")].upgrade,
                         "assembling-machine-3")

    def test_X1_a_key_names_the_cell_and_the_name_never_a_unit_number(self):
        for k, e in self.r.layout.entities.items():
            x, y = self.r.layout.xy(e)
            self.assertEqual(k, f"?/{x},{y},{e.name}")

    def test_G7_every_position_of_a_reading_is_a_whole_cell_and_goes_back_to_the_game_position(self):
        rows = {(r["n"], r["x"], r["y"]) for r in scene()["rows"]}
        lay = self.r.layout
        for e in lay.entities.values():
            x, y = lay.xy(e)
            self.assertIsInstance(x, int)
            self.assertIsInstance(y, int)
            size = CAT.size(e.name)
            gx, gy = boundary.to_game((x, y), size, None if size == (1, 1) else lay.dir(e))
            self.assertIn((e.name, gx, gy), rows)

    def test_X1_rows_that_are_no_whole_cell_entity_are_listed_as_skipped_never_lost(self):
        d = scene()
        d["rows"] += [F.row("no-such-entity", 20.5, 0.5), F.row("straight-rail", 21, 1),
                      F.row("wooden-chest", 22.2, 0.5)]
        r = R.from_rows(d, (0, 0, 30, 5), catalog=CAT)
        self.assertEqual(len(r.layout.entities) + len(r.skipped), len(d["rows"]))
        why = {s[0]: s[3] for s in r.skipped}
        self.assertIn("catalog", why["no-such-entity"])
        self.assertIn("rail", why["straight-rail"])
        self.assertIn("wooden-chest", why)

    def test_X1_wires_are_read_by_cell_and_connector(self):
        d = F.dump(at("small-electric-pole", (0, 0)), at("small-electric-pole", (5, 0)),
                   at("decider-combinator", (8, 0), 0), at("wooden-chest", (10, 0)),
                   wires=[])
        p0, p1 = d["rows"][0], d["rows"][1]
        dc, ch = d["rows"][2], d["rows"][3]
        d["wires"] = [
            ["small-electric-pole", p0["x"], p0["y"], "pole_copper",
             "small-electric-pole", p1["x"], p1["y"], "pole_copper", 3],
            ["decider-combinator", dc["x"], dc["y"], "combinator_output_red",
             "wooden-chest", ch["x"], ch["y"], "circuit_red", False],
        ]
        r = R.from_rows(d, (0, 0, 12, 3), catalog=CAT)
        ws = {(w.colour, w.a, w.b, w.net) for w in r.layout.wires}
        self.assertIn(("copper", "?/0,0,small-electric-pole", "?/5,0,small-electric-pole", "3"), ws)
        dkey = [k for k in r.layout.entities if "decider" in k][0]
        reds = [w for w in r.layout.wires if w.colour == "red"]
        self.assertEqual(len(reds), 1)
        self.assertEqual({reds[0].a, reds[0].b}, {dkey + ".out", "?/10,0,wooden-chest"})

    def test_X1_a_control_behaviour_left_at_the_game_default_is_no_attribute(self):
        d = F.dump(at("inserter", (0, 0), 4, bp={"control_behavior": {
            "circuit_condition": {"comparator": "<", "constant": 1},
            "circuit_enabled": False}}))
        r = R.from_rows(d, (0, 0, 2, 2), catalog=CAT)
        e = next(iter(r.layout.entities.values()))
        self.assertEqual(e.attrs, ())

    def test_X1_an_empty_area_as_lua_writes_it(self):
        # Lua's empty table comes back as {}: no rows, no wires
        r = R.from_rows({"tick": 5, "surface": "nauvis", "rows": {}, "wires": {}}, (0, 0, 3, 3),
                        catalog=CAT)
        self.assertEqual(len(r.layout.entities), 0)
        self.assertEqual(r.layout.wires, ())
        self.assertEqual(r.tick, 5)


class ReadCallTest(unittest.TestCase):
    def test_X1_there_is_one_read_one_game_call_for_an_area(self):
        g = F.FakeGame(dump=scene())
        self.addCleanup(g.cleanup)
        r = R.read(g, "0,0,15,5", catalog=CAT)
        self.assertEqual(len(g.reads), 1)
        self.assertEqual(len(g.sent), 1)
        self.assertEqual(len(r.layout.entities), 7)
        self.assertEqual(tuple(r.area), (0, 0, 15, 5))

    def test_X15_the_read_lua_registers_nothing_and_writes_nothing_but_its_answer(self):
        code = R.lua_read("nauvis", (0, 0, 9, 9), force="player", tag="t")
        link.assert_safe(code)
        for bad in ("script.on_", "commands.add_command", "remote.add_interface",
                    "storage."):
            self.assertNotIn(bad, code)
        self.assertIn("fk/t.json", code)

    def test_G7_the_area_read_is_the_tiles_the_cells_cover(self):
        self.assertEqual(R.game_area((0, 0, 9, 4)), (0, 0, 10, 5))
        self.assertEqual(R.game_area((-3, -2, -1, -1)), (-3, -2, 0, 0))
        code = R.lua_read("nauvis", "-3,-2,-1,-1")
        self.assertIn("{{-3, -2}, {0, 0}}", code)


class DumpLoadTest(unittest.TestCase):
    def test_X2_a_reading_saved_and_loaded_is_the_same_value(self):
        r = R.from_rows(scene(), (0, 0, 15, 5), catalog=CAT)
        with tempfile.TemporaryDirectory() as d:
            p = RD.dump(r, os.path.join(d, "r.json"))
            back = RD.load(p)
        self.assertEqual(back.area, r.area)
        self.assertEqual(back.tick, r.tick)
        self.assertEqual(back.surface, r.surface)
        self.assertEqual(back.seen, r.seen)
        self.assertEqual(back.skipped, r.skipped)
        self.assertEqual(set(back.layout.entities), set(r.layout.entities))
        for k, e in r.layout.entities.items():
            b = back.layout.entities[k]
            self.assertEqual((b.name, back.layout.xy(b), back.layout.dir(b), b.attrs),
                             (e.name, r.layout.xy(e), r.layout.dir(e), e.attrs))

    def test_X2_X3_found_nets_survive_a_save(self):
        from fk.game import found
        r = found.found_nets(R.from_rows(scene(), (0, 0, 15, 5), catalog=CAT), catalog=CAT)
        self.assertTrue(r.nets)
        with tempfile.TemporaryDirectory() as d:
            back = RD.load(RD.dump(r, os.path.join(d, "r.json")))
        self.assertEqual(back.nets, r.nets)


if __name__ == "__main__":
    unittest.main()
