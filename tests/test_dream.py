"""fkcore.dream, the dream prototype (Rory, 2026-12-09): exact rates from the catalog, estimated
bills and robot time, the realism knob, and profiles."""
import math
import os
import unittest

from fkcore import dream
from fkcore.dream import Dream, DreamError, Script

HERE = os.path.dirname(os.path.abspath(__file__))
OPENING = os.path.join(HERE, "..", "games", "dream-opening")

BASE = """
kit iron-ore 1000
kit coal 100
kit stone-furnace 10
kit transport-belt 100
kit inserter 50
kit requester-chest 20
kit passive-provider-chest 20
kit construction-robot 10
kit logistic-robot 10
kit small-electric-pole 100
zone home @0,0
zone far @100,100
"""


def play(text, until=4 * 3600, **kw):
    return Dream(Script(BASE + text), **kw).run(until)


class ExactTest(unittest.TestCase):
    def test_a_furnace_smelts_at_the_catalog_rate(self):
        # stone furnace: speed 1, iron plate 3.2 s -> 0.3125 a second; 90 kW of coal at 4 MJ
        d = play("module smelt in home\n  local\n  1 stone-furnace iron-plate\n"
                 "paste smelt\nrun 0:05:20\n")
        self.assertAlmostEqual(d.made["iron-plate"], 0.3125 * (320 - d.mods["smelt"].active_at
                                                              + d.mods["smelt"].pasted), delta=3.2)
        self.assertAlmostEqual(d.stock["coal"], 100 - 0.0225 * d.made["iron-plate"] / 0.3125,
                               delta=0.3)

    def test_a_short_input_stops_the_machine(self):
        d = play("kit stone 10\nmodule f in home\n  local\n  1 assembling-machine-1 stone-furnace\n"
                 "kit assembling-machine-1 1\nkit small-electric-pole 10\npower 1MW\n"
                 "paste f\nrun 0:05:00\n")
        self.assertAlmostEqual(d.made["stone-furnace"], 2.0, places=6)    # 10 stone, 5 each
        self.assertEqual(d.stock["stone"], 0.0)

    def test_a_cap_stops_the_output(self):
        d = play("module smelt in home\n  local\n  2 stone-furnace iron-plate\n"
                 "paste smelt\ncap iron-plate 30\nrun 0:10:00\n")
        self.assertLess(d.stock["iron-plate"], 30 + 2 * 0.3125 * dream.DT + 1e-6)

    def test_research_takes_units_times_time_over_labs(self):
        techs = os.path.join(OPENING, "techs-sample.json")
        d = Dream(Script(BASE + f"techs {techs}\nkit automation-science-pack 100\nkit lab 2\n"
                         "kit small-electric-pole 10\npower 1MW\n"
                         "module labs in home\n  local\n  2 lab research\n"
                         "paste labs\nresearch automation\ngoal researched automation\n")).run()
        # 10 units x 10 s over 2 labs = 50 s after the labs stand
        self.assertAlmostEqual(d.goal_at - d.mods["labs"].active_at, 50, delta=dream.DT)
        self.assertAlmostEqual(d.stock["automation-science-pack"], 90, places=6)


class EstimateTest(unittest.TestCase):
    def test_robots_build_at_the_trip_rate(self):
        d = play("module smelt in far\n  2 stone-furnace iron-plate\npaste smelt\n"
                 "goal built smelt\n")
        bill = sum(d.mods["smelt"].est["bill"].values())
        trip = (2 * math.hypot(100, 100) + 10) / 3.6   # robot-seconds an item, cargo 1;
        #                                                robots fly straight
        self.assertAlmostEqual(d.goal_at, bill * trip / 10, delta=2 * dream.DT)

    def test_a_kit_budget_binds(self):
        d = play("kit assembling-machine-1 3\nmodule big in home\n"
                 "  5 assembling-machine-1 iron-gear-wheel\npaste big\ngoal built big\n",
                 until=3600)
        self.assertIsNone(d.goal_at)
        self.assertIn("assembling-machine-1", d.mods["big"].waiting_for)

    def test_far_robot_fed_cells_run_slower_than_belted_ones(self):
        near = play("module s in home\n  4 stone-furnace iron-plate\npaste s\nrun 0:30:00\n")
        far = play("module s in far\n  4 stone-furnace iron-plate\npaste s\nrun 0:30:00\n")
        self.assertLess(far.made["iron-plate"], 0.5 * near.made["iron-plate"])

    def test_robot_cells_use_chests_belted_ones_use_belts(self):
        cat = dream.Catalog.load()
        sc = Script(BASE + "module r in home\n  2 stone-furnace iron-plate\n"
                    "module b in home\n  local\n  2 stone-furnace iron-plate\n")
        p = dream.load_profile()
        r = dream.estimate(sc.specs["r"], cat, p, sc.zones, sc.storage)
        b = dream.estimate(sc.specs["b"], cat, p, sc.zones, sc.storage)
        self.assertIn("requester-chest", r["bill"])
        self.assertNotIn("transport-belt", r["bill"])
        self.assertGreater(b["bill"]["transport-belt"], 0)


class KnobTest(unittest.TestCase):
    TEXT = ("module a in home\n  2 stone-furnace iron-plate\n"
            "module b in home\n  2 stone-furnace iron-plate\n"
            "paste a\nrun 0:01:00\ntakeup a\npaste b\ngoal made iron-plate >= 200\n")

    def test_realism_zero_is_the_ideal(self):
        d = play(self.TEXT)
        self.assertTrue(all(m.route_delay == 0 and m.hazard_delay == 0
                            for m in d.mods.values()))

    def test_a_seed_plays_the_same_twice(self):
        a = play(self.TEXT, realism=1.0, seed=7)
        b = play(self.TEXT, realism=1.0, seed=7)
        self.assertEqual(a.goal_at, b.goal_at)

    def test_sampled_defects_never_make_it_faster_on_average(self):
        sc = Script(BASE + self.TEXT)
        r = dream.report(sc, realism=1.0, seeds=20, channels={"carriers": "off", "robots": "off"})
        self.assertGreaterEqual(r["realized"]["p50"], r["dream_time"])

    def test_the_ledger_prices_a_recipe_swap(self):
        sc = Script(BASE + "module a in home\n  1 assembling-machine-1 iron-gear-wheel\n"
                    "module b in home\n  1 assembling-machine-1 iron-chest\n"
                    "paste a\ntakeup a\npaste b\n")
        hz = dream.hazards(sc, dream.load_profile())
        self.assertEqual([h[0] for h in hz["b"]], ["recipe_swap"])

    def test_unknown_channel_is_refused(self):
        with self.assertRaises(DreamError):
            Dream(Script(BASE), channels={"route": "strict"})


class ProfileTest(unittest.TestCase):
    def test_fit_recovers_the_constants(self):
        samples = []
        for area, nets in ((50, 3), (120, 5), (300, 8), (800, 12)):
            belts = nets * (1.7 * math.sqrt(area) + 2.5)
            samples.append({"footprint": area / 3.0, "area": area, "nets": nets, "belts": belts})
        fit = dream.fit_carriers(samples, "synthetic")
        self.assertAlmostEqual(fit["craft"]["pack"], 3.0, places=3)
        self.assertAlmostEqual(fit["craft"]["belts_per_side"], 1.7, places=3)
        self.assertAlmostEqual(fit["craft"]["belts_per_net"], 2.5, places=3)

    def test_a_harsher_profile_costs_more_belts(self):
        cat = dream.Catalog.load()
        sc = Script(BASE + "module b in home\n  local\n  6 stone-furnace iron-plate\n")
        good = dream.load_profile()
        bad = dream.load_profile()
        bad["craft"] = dict(bad["craft"], pack=4.0, belts_per_side=2.0)
        e1 = dream.estimate(sc.specs["b"], cat, good, sc.zones, sc.storage)
        e2 = dream.estimate(sc.specs["b"], cat, bad, sc.zones, sc.storage)
        self.assertGreater(e2["belts"], e1["belts"])


class StepTest(unittest.TestCase):
    def test_an_agent_plays_step_by_step(self):
        d = Dream(Script(BASE + "module smelt in home\n  local\n  1 stone-furnace iron-plate\n"))
        d.act("paste smelt")
        d.advance(120)
        self.assertEqual(d.snapshot()["modules"]["smelt"]["state"], "active")
        self.assertTrue(d.act("when made iron-plate >= 10"))
        self.assertFalse(d.act("when made iron-plate >= 1000"))
        with self.assertRaises(DreamError):
            d.act("paste nothing")


class ScriptTest(unittest.TestCase):
    def test_errors_name_the_line(self):
        with self.assertRaisesRegex(DreamError, "line 2"):
            Script("zone a @0,0\nfly to the moon\n")
        with self.assertRaisesRegex(DreamError, "no such module"):
            Script("zone a @0,0\npaste nothing\n")

    def test_the_example_opening_meets_its_goal(self):
        path = os.path.join(OPENING, "opening.dream")
        with open(path, encoding="utf-8") as fh:
            sc = Script(fh.read(), OPENING)
        d = Dream(sc).run()                       # it names its own profile
        self.assertIsNotNone(d.goal_at)
        self.assertLess(d.goal_at, 3600)


if __name__ == "__main__":
    unittest.main()


class GameTechsTest(unittest.TestCase):
    """The game's own tech tree (fkcore/data/dream-techs.json, from factorio-data 2.0.77)."""

    def test_the_game_tree_has_the_known_numbers(self):
        t = dream.Techs.load(dream.GAME_TECHS, 15).techs
        self.assertEqual((t["electric-mining-drill"]["units"], t["electric-mining-drill"]["time"]),
                         (25, 10))
        self.assertEqual(t["steam-power"]["trigger"],
                         {"type": "craft-item", "item": "iron-plate", "count": 50})
        self.assertEqual(t["rocket-silo"]["units"], 1000)          # Space Age's edit kept
        self.assertEqual(set(t["rocket-silo"]["packs"]), {"automation-science-pack",
                                                          "logistic-science-pack",
                                                          "chemical-science-pack"})
        self.assertNotIn("energy-weapons-damage-1", t)             # Space Age removes it
        self.assertEqual(t["follower-robot-count-3"]["units"], 300)   # from a Lua helper

    def test_a_craft_trigger_fires_on_the_count_made(self):
        # steam-power: craft 50 iron plate; one furnace makes 0.3125 a second -> 160 s
        d = Dream(Script(BASE + "techs game\nmodule smelt in home\n  local\n"
                         "  1 stone-furnace iron-plate\npaste smelt\n"
                         "goal researched steam-power\n")).run()
        self.assertAlmostEqual(d.goal_at - d.mods["smelt"].active_at, 160, delta=dream.DT)

    def test_a_locked_recipe_waits_for_its_trigger(self):
        # electronics (craft 10 copper plate) unlocks copper cable
        d = Dream(Script(BASE + "techs game\nkit copper-ore 100\nkit assembling-machine-1 1\n"
                         "kit small-electric-pole 10\npower 1MW\n"
                         "module wire in home\n  local\n  1 assembling-machine-1 copper-cable\n"
                         "module cu in home\n  local\n  1 stone-furnace copper-plate\n"
                         "paste wire\nrun 0:05:00\npaste cu\ngoal made copper-cable >= 2\n")).run()
        done = dict((v, t) for t, k, v in d.events if k == "researched")
        self.assertIn("electronics", done)
        self.assertGreaterEqual(d.goal_at, done["electronics"])
        self.assertNotIn("copper-cable", {k for m in d.minute if m["t"] <= done["electronics"]
                                          for k in m["made"]})

    def test_queued_research_skips_trigger_techs_and_waits_on_them(self):
        d = Dream(Script(BASE + "techs game\nkit automation-science-pack 100\nkit lab 2\n"
                         "kit small-electric-pole 10\npower 1MW\n"
                         "researched steam-power electronics\n"
                         "module labs in home\n  local\n  2 lab research\n"
                         "paste labs\nresearch automation\nrun 0:10:00\n")).run()
        self.assertNotIn("automation", d.done)          # automation-science-pack: craft a lab
        self.assertEqual(d.stock["automation-science-pack"], 100)
        d2 = Dream(Script(BASE + "techs game\nkit automation-science-pack 100\nkit lab 2\n"
                          "kit small-electric-pole 10\npower 1MW\n"
                          "researched steam-power electronics automation-science-pack\n"
                          "module labs in home\n  local\n  2 lab research\n"
                          "paste labs\nresearch automation\ngoal researched automation\n")).run()
        self.assertAlmostEqual(d2.goal_at - d2.mods["labs"].active_at, 50, delta=dream.DT)

    def test_a_finite_count_formula_reads_its_level(self):
        self.assertEqual(dream._count_formula("2^(L-6)*1000", "x-7"), 2000)
        with self.assertRaises(DreamError):
            dream._count_formula("__import__('os')", "x-1")


class LuaReaderTest(unittest.TestCase):
    """tools/dream_techs.py reads factorio-data's Lua as data, never running it."""

    def test_extend_locals_edits_and_loops(self):
        import sys
        sys.path.insert(0, os.path.join(HERE, "..", "tools"))
        import dream_techs as dt
        raw = dt.Table(autoviv=True)
        rd = dt.Reader(raw)
        rd.run('local icon = "a.png" -- a comment\n'
               'data:extend({ { type = "technology", name = "t-1", icon = icon,\n'
               '  icons = util.f(icon), unit = { count = 10 * 2, time = 15,\n'
               '  ingredients = {{"automation-science-pack", 1}} },\n'
               '  prerequisites = {"a"}, effects = {{type = "unlock-recipe", recipe = "r"}} },\n'
               '  { type = "technology", name = "t-2", research_trigger = {type = "craft-item",\n'
               '  item = "iron-plate", count = 50}, unit = nil } })\n', "a")
        rd.run('data.raw.technology["t-1"].unit.count = 30\n'
               'table.insert(data.raw.technology["t-1"].prerequisites, "b")\n'
               'for k = 2, 2 do data.raw.technology["t-" .. k] = nil end\n', "b")
        out = dt.convert(raw.get("technology").py(), "x", ["base"])["techs"]
        self.assertEqual(out, {"t-1": {"pre": ["a", "b"], "unlocks": ["r"], "units": 30,
                                       "time": 15, "packs": {"automation-science-pack": 1}}})


class FluidTest(unittest.TestCase):
    OIL = ("techs game\nresearched steam-power electronics automation-science-pack "
           "oil-gathering oil-processing\npower 20MW\nkit pumpjack 2\nkit oil-refinery 1\n"
           "kit pipe 1000\nkit small-electric-pole 50\nzone oil @50,0 ore crude-oil 250\n")

    def test_a_well_gives_ten_a_second_at_its_yield(self):
        d = Dream(Script(BASE + self.OIL + "module wells in oil\n  2 pumpjack crude-oil\n"
                         "  belt crude-oil from home\npaste wells\nrun 0:10:00\n")).run()
        self.assertAlmostEqual(d.rate("crude-oil"), 2 * 10 * 2.5 * 60, places=3)
        self.assertEqual(d.mods["wells"].est["bill"]["pipe"], 50)   # 50 tiles, one pipe
        self.assertNotIn("transport-belt", d.mods["wells"].est["bill"])

    def test_robots_do_not_carry_fluids(self):
        sc = Script(BASE + self.OIL + "module wells in oil\n  2 pumpjack crude-oil\n"
                    "paste wells\nrun 0:01:00\n")
        with self.assertRaises(DreamError):
            Dream(sc).run()

    def test_the_far_end_of_a_trunk_costs_nothing(self):
        d = Dream(Script(BASE + self.OIL + "module wells in oil\n  2 pumpjack crude-oil\n"
                         "  belt crude-oil\nmodule refine in home\n"
                         "  1 oil-refinery basic-oil-processing\n  belt crude-oil from oil\n"
                         "  belt petroleum-gas\npaste wells\npaste refine\nrun 0:10:00\n")).run()
        self.assertNotIn("pipe", d.mods["wells"].est["bill"])
        self.assertEqual(d.mods["refine"].est["bill"]["pipe"], 50)
        self.assertNotIn("inserter", d.mods["refine"].est["bill"])   # all fluids: no hands
        self.assertGreater(d.made.get("petroleum-gas", 0), 0)


class Game21Test(unittest.TestCase):
    def test_2_1_26_reads_its_own_changes(self):
        t = dream.Techs.load(os.path.join(os.path.dirname(dream.GAME_TECHS),
                                          "dream-techs-2.1.26.json"), 15).techs
        self.assertEqual(t["oil-processing"]["trigger"],
                         {"type": "mine-entity", "entity": "crude-oil"})   # entities = {...}
        self.assertIn("recycling", t)                         # from 2.1's recycler mod
        self.assertEqual(t["electric-mining-drill"]["units"], 25)

    def test_the_reader_takes_the_branch_the_mods_choose(self):
        import sys
        sys.path.insert(0, os.path.join(HERE, "..", "tools"))
        import dream_techs as dt
        raw = dt.Table(autoviv=True)
        dt.Reader(raw, mods=["base", "quality"]).run(
            'data:extend{{type = "technology", name = "a", unit = {count = 1}}}\n'
            'if mods["space-age"] then data.raw.technology.a.unit.count = 2\n'
            'elseif mods["quality"] then data.raw.technology.a.unit.count = 3\n'
            'else data.raw.technology.a.unit.count = 4 end\n', "x")
        self.assertEqual(raw.get("technology").py()["a"]["unit"]["count"], 3)


class RobotsTest(unittest.TestCase):
    """Robots carry maker to user, fly straight, and only what a module trades outside."""

    def test_robots_carry_from_maker_to_user_not_through_storage(self):
        # coal mined at 'far', burnt at 'near' (beside it): the trip is the short hop
        txt = ("zone near @100,110\nkit burner-mining-drill 4\nzone far2 @100,100 ore coal 99999\n"
               "module mine in far2\n  4 burner-mining-drill coal\n"
               "module smelt in near\n  2 stone-furnace iron-plate\n  belt iron-ore from home\n"
               "  belt iron-plate\npaste mine\npaste smelt\nrun 0:20:00\n")
        d = Dream(Script(BASE.replace("zone far @100,100\n", "") + txt))
        d.run()
        flows = {"mine": {"coal": 0.3}, "smelt": {"coal": -0.3}}
        direct = d._robot_need(flows)
        hop = d._rps(10.0, "logistic") * 0.3
        self.assertAlmostEqual(direct, hop, places=6)

    def test_what_a_cell_makes_for_itself_stays_on_its_belt(self):
        d = play("kit burner-mining-drill 2\nzone ore @20,0 ore iron-ore 99999\n"
                 "module cell in ore\n  2 burner-mining-drill iron-ore\n"
                 "  2 stone-furnace iron-plate\npaste cell\nrun 0:10:00\n")
        self.assertNotIn("iron-ore", Dream._by_robot(d.mods["cell"], {"iron-ore", "iron-plate"}))
        self.assertIn("iron-plate", Dream._by_robot(d.mods["cell"], {"iron-ore", "iron-plate"}))

    def test_a_stand_in_fills_a_bill_and_comes_back_as_itself(self):
        text = BASE.replace("kit inserter 50\n", "kit inserter 1\nkit fast-inserter 10\n")
        d = Dream(Script(text + "module smelt in home\n  2 stone-furnace iron-plate\n"
                         "paste smelt\nrun 0:05:00\ntakeup smelt\nrun 0:00:10\n")).run()
        self.assertEqual(d.stock["fast-inserter"], 10)
        self.assertEqual(d.stock["inserter"], 1)

    def test_a_drill_needs_its_ore_in_its_zone(self):
        with self.assertRaises(DreamError):
            play("module m in home\n  1 burner-mining-drill iron-ore\nkit burner-mining-drill 1\n"
                 "paste m\nrun 0:01:00\n")


class Exp10Test(unittest.TestCase):
    def test_the_exp10_ladder_plays(self):
        import sys
        sys.path.insert(0, os.path.join(HERE, "..", "games", "dream-exp10"))
        import variants
        kw = dict(variants.ladder())["poles-40"]
        d = Dream(Script(variants.render(**kw), base_dir=os.path.dirname(variants.__file__)))
        d.run(3 * 3600)
        self.assertIsNotNone(d.goal_at)
        base = Dream(Script(variants.render(), base_dir=os.path.dirname(variants.__file__)))
        base.run(2 * 3600)
        self.assertIsNone(base.goal_at)                 # 16 free poles: the pole wall
