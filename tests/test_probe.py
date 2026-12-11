"""fk inspect (exp10): the lines from a read, the census, the ghost count, and the CLI glue.
The Lua was run on a laptop server (tools/laptop_server.py) with a crafter, chests, a hand,
belts, a requester, a storage chest, a pole, a turret, a drill and ghosts with an insert plan.
The rows hold the game's positions; the lines say cells."""

import unittest

from fkcore import link, probe
from fkcore.__main__ import _glue
from fkcore.catalog import Catalog

CAT = Catalog.load()

ROWS = [
    {"n": "assembling-machine-2", "t": "assembling-machine", "x": 4.5, "y": 2.5,
     "rc": "iron-gear-wheel", "st": "working", "inp": {"iron-plate": 32},
     "out": {"iron-gear-wheel": 3}, "done": 3},
    {"n": "inserter", "t": "inserter", "x": 6.5, "y": 2.5, "st": "waiting_for_source_items",
     "pk": [5.5, 2.5], "dp": [7.69922, 2.5], "hs": "iron-gear-wheel"},
    {"n": "iron-chest", "t": "container", "x": 7.5, "y": 2.5, "st": "marked_for_deconstruction",
     "dec": True, "it": {"copper-plate": 33}},
    {"n": "requester-chest", "t": "logistic-container", "x": 9.5, "y": 2.5, "st": "normal",
     "lm": "requester", "req": {"steel-plate": 50}, "rq": {"steel-plate": 20}},
    {"n": "transport-belt", "t": "transport-belt", "x": 3.5, "y": 6.5, "st": "working", "d": 4,
     "ln": [{"coal": 1}, {}]},
    {"n": "transport-belt", "t": "transport-belt", "x": 2.5, "y": 6.5, "st": "working", "d": 4,
     "ln": {}},
    {"n": "small-electric-pole", "t": "electric-pole", "x": 0.5, "y": -3.5, "net": 7},
    {"n": "assembling-machine-1", "t": "assembling-machine", "x": 4.5, "y": 10.5, "g": True,
     "rc": "copper-cable", "ip": {"copper-plate": 50}},
    {"n": "iron-chest", "t": "container", "x": 8.5, "y": 10.5, "g": True},
    {"n": "iron-chest", "t": "container", "x": 9.5, "y": 10.5, "g": True},
]


class ProbeLinesTest(unittest.TestCase):
    def test_each_kind_says_what_it_does(self):
        out = probe.lines({"tick": 100, "rows": [dict(r) for r in ROWS]}, (0, -5, 20, 12),
                          cat=CAT)
        self.assertEqual(out[0], "inspect: 10 entities in 0,-5 to 20,12 at tick 100 (3 ghosts)")
        text = "\n".join(out)
        self.assertIn("assembling-machine-2 @4,2 [iron-gear-wheel] working | "
                      "in iron-plate=32 | out iron-gear-wheel=3 | made 3", text)
        self.assertIn("inserter @6,2 waiting_for_source_items | holds iron-gear-wheel "
                      "5,2 -> 7,2", text)
        self.assertIn("iron-chest @7,2 marked_for_deconstruction | holds copper-plate=33",
                      text)                                  # no second DECON
        self.assertIn("requester-chest @9,2 normal | requests steel-plate=50 | empty | "
                      "coming steel-plate=20", text)
        self.assertIn("transport-belt @3,6 working | east L1 coal=1 L2 -", text)
        self.assertIn("transport-belt @2,6 working | east empty", text)
        self.assertIn("small-electric-pole @0,-4 | network 7", text)
        self.assertIn("ghost assembling-machine-1 @4,10 [copper-cable] | asks copper-plate=50",
                      text)
        self.assertEqual(out[1].split(" @")[0], "small-electric-pole")    # sorted by y, then x

    def test_an_open_fluid_connection_is_named(self):
        row = {"n": "chemical-plant", "t": "assembling-machine", "x": -20.5, "y": -39.5,
               "rc": "sulfur", "st": "no_input_fluid", "fl": {"water": 50},
               "open": [[2, "input", -21.5, -41.5]]}
        self.assertTrue(probe.line(row, CAT).endswith("| fluid water=50 | unconnected box2 "
                                                      "input to -22,-42"), probe.line(row, CAT))
        self.assertTrue(probe.line(row, CAT).startswith("chemical-plant @-21,-40 "))

    def test_a_turned_machine_reads_its_origin_cell(self):
        # a 2x2 facing south at game position (10, 10) covers cells 9..10: its origin is (9, 9)
        row = {"n": "stone-furnace", "t": "furnace", "x": 10, "y": 10, "d": 8, "st": "no_fuel"}
        self.assertTrue(probe.line(row, CAT).startswith("stone-furnace @9,9 "))
        self.assertTrue(probe.line(dict(row, d=0), CAT).startswith("stone-furnace @10,10 "))

    def test_taps_carrying_and_room(self):
        belt = {"n": "transport-belt", "t": "transport-belt", "x": 4.5, "y": 10.5, "d": 4,
                "st": "working", "ln": [{"coal": 1}, {}],
                "taps": [["N", 4.5, 9.5, 4.5, 8.5], ["S", 4.5, 11.5, 4.5, 12.5]]}
        self.assertTrue(probe.line(belt, CAT).endswith(
            "| taps N hand 4,9 chest 4,8 S hand 4,11 chest 4,12"))
        rows = [belt, dict(belt, x=5.5, ln=[{"iron-plate": 2}, {}]), ROWS[0]]
        self.assertEqual([r["x"] for r in probe.carrying(rows, ["coal"])], [4.5])
        out = probe.lines({"tick": 1, "rows": rows}, (0, 0, 9, 9), carry=["iron-plate"], cat=CAT)
        self.assertEqual(len(out), 2)
        rl = probe.room_lines({"rooms": [[-8, -2, True, 0.5, -2.5, 8, "small-electric-pole"],
                                         [20, 0, False, False, False, False, False]]},
                              (-40, -40, 39, 39), 10, 8, cat=CAT)
        self.assertEqual(rl[1], "  -8,-2 to 1,5  roboport reaches it  pole 0,-3 (8 tiles)")
        self.assertEqual(rl[2], "  20,0 to 29,7  NO roboport reaches all of it  no pole near")
        self.assertIn("none", probe.room_lines({"rooms": {}}, (0, 0, 4, 4), 9, 9, cat=CAT)[1])
        link.assert_safe(probe.lua_room("nauvis", "player", (0, 0, 49, 49), 9, 9, 2, "t"))
        link.assert_safe(probe.lua_read("nauvis", "player", (0, 0, 9, 9), "t", taps=True))

    def test_the_limit_says_how_many_more(self):
        out = probe.lines({"tick": 1, "rows": [dict(r) for r in ROWS]}, None, limit=3, cat=CAT)
        self.assertEqual(len(out), 5)
        self.assertIn("7 more", out[-1])
        self.assertIn("the whole surface", out[0])

    def test_census_and_ghosts(self):
        cen = probe.census(ROWS, CAT)
        self.assertTrue(cen[0].startswith("     2  ghost iron-chest  around "), cen[0])
        belt = [c for c in cen if "transport-belt" in c][0]
        self.assertTrue(belt.startswith("     2  transport-belt  around ") and belt.endswith("working 2"), belt)
        mixed = probe.census([{"n": "a", "rc": "r", "x": 0, "y": 0, "st": "working"},
                              {"n": "a", "rc": "r", "x": 4, "y": 2, "st": "no_power"},
                              {"n": "a", "rc": "r", "x": 2, "y": 4, "st": "working"}], CAT)
        self.assertEqual(mixed, ["     3  a [r]  around 2,2  working 2, no_power 1"])
        burn = {"n": "stone-furnace", "t": "furnace", "x": 1, "y": 1, "st": "no_fuel", "done": 0}
        self.assertIn("fuel none", probe.line(dict(burn, fu=False), CAT))
        self.assertIn("fuel coal=5", probe.line(dict(burn, fu={"coal": 5}), CAT))
        self.assertNotIn("| fuel", probe.line(burn, CAT))
        gh = probe.ghosts(ROWS, {"iron-chest": 1, "assembling-machine-1": 4})
        self.assertEqual(gh, ["     2  iron-chest  the network holds 1  SHORT",
                              "     1  assembling-machine-1  the network holds 4"])
        self.assertEqual(probe.ghosts(ROWS[:2], {}), ["no ghosts"])

    def test_the_lua_is_safe(self):
        for lua in (probe.lua_read("nauvis", "player", (0, 0, 9, 9), "t"),
                    probe.lua_read("nauvis", "player", None, "t", ["a"], ["b"], light=True)):
            link.assert_safe(lua)
            for ln in lua.splitlines():
                self.assertFalse("--" in ln, ln)
        self.assertIn("area = {{0, 0}, {10, 10}}", probe.lua_read("nauvis", "player",
                                                                (0, 0, 9, 9), "t"))
        self.assertIn("find_entities_filtered{force = f}", probe.lua_read("nauvis", "player",
                                                                        None, "t"))

    def test_a_minus_area_is_no_option(self):
        self.assertEqual(_glue(["inspect", "g", "-60,-100,20,20", "--count"]),
                         ["inspect", "g", "--where=-60,-100,20,20", "--count"])
        self.assertEqual(_glue(["inspect", "g", "-23.5,-39.5"]),
                         ["inspect", "g", "--where=-23.5,-39.5"])
        self.assertEqual(_glue(["inspect", "g", "1,2,3,4"]), ["inspect", "g", "1,2,3,4"])


if __name__ == "__main__":
    unittest.main()
