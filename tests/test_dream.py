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
        trip = (2 * 200 + 10) / 3.6                    # robot-seconds an item, cargo 1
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
