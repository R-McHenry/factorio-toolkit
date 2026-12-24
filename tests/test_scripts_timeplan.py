"""The plan over time (``scripts/timeplan``): what a goal needs, the states a plan starts from, the audit
(that it finds what is wrong with a plan, not only that it passes a good one), the table; and, where the
solver is installed, plans found from scratch and checked by the audit."""
import copy
import importlib.util
import json
import os
import types
import unittest

from fk.api import Misuse
from scripts import timeplan as TP
from scripts.timeplan import state as S
from scripts.timeplan.audit import audit
from scripts.timeplan.table import clock, lines, many, stretches
from scripts.timeplan.world import World, facts, needed, real

HERE = os.path.dirname(os.path.abspath(__file__))
SOLVER = all(importlib.util.find_spec(m) for m in ("highspy", "numpy", "scipy"))
#: a plan found by the program: 200 logistic science from a bare character, with electric drills
with open(os.path.join(HERE, "data", "timeplan.json"), encoding="utf-8") as f:
    PLAN = json.load(f)


def world(goal, learn=(), **kw):
    st = kw.pop("state", S.bare())
    return World(goal, learn, state=st, need=needed(facts(), st.technologies, frozenset(kw.get("without", ())),
                                                    st.stock), **kw)


class Needs(unittest.TestCase):
    def test_what_a_goal_needs_researched(self):
        """A rocket part needs the silo's 29 technologies on nauvis; nothing of another planet is made."""
        item, tech = needed(facts())
        self.assertEqual(len(item["rocket-part"]), 29)
        self.assertEqual(item["iron-gear-wheel"], frozenset())
        self.assertIn("steel-processing", tech["steel-axe"])
        for x in ("space-science-pack", "foundry", "tungsten-plate"):
            self.assertNotIn(x, item)

    def test_what_is_known_is_not_needed_again(self):
        item, _ = needed(facts(), frozenset(("electronics", "steam-power", "automation-science-pack")))
        self.assertEqual(item["assembling-machine-1"], {"automation"})

    def test_the_world_of_a_goal_grows_no_further_than_it_must(self):
        w = world({"logistic-science-pack": 100})
        self.assertEqual(set(w.must), {"electronics", "steam-power", "automation-science-pack",
                                       "logistic-science-pack"})
        self.assertNotIn("crude-oil", w.items)
        self.assertIn("burner-mining-drill on iron-ore", w.kinds)       # a drill stays on its ore
        self.assertEqual(real("electric-mining-drill on coal"), "electric-mining-drill")
        self.assertEqual(real("hand-fed furnace"), "stone-furnace")

    def test_what_cannot_be_made_is_said(self):
        for goal, learn, kw, word in (({"foundry": 1}, (), {}, "cannot be made from what this ground gives"),
                                      ({}, ("foundry",), {}, "cannot be researched"),
                                      ({"plastic-bar": 5}, (), {"without": ("chemical-plant",)}, "without chemical")):
            with self.subTest(goal=goal), self.assertRaises(Misuse) as e:
                world(goal, learn, **kw)
            self.assertIn(word, str(e.exception))

    def test_goals_as_written(self):
        self.assertEqual(TP.goal_of("rocket-part=100,coal=5"), ({"rocket-part": 100.0, "coal": 5.0}, ()))
        self.assertEqual(TP.goal_of("rocket-silo"), ({}, ("rocket-silo",)))
        for text, word in (("rocket-part", "is rocket-part=NUMBER"), ("rocket-prt=5", "did you mean rocket-part"),
                           ("rocket-silo=x", "is a number"), ("coal=0", "above 0"), ("automatio", "did you mean")):
            with self.subTest(text=text), self.assertRaises(Misuse) as e:
                TP.goal_of(text)
            self.assertIn(word, str(e.exception))


class States(unittest.TestCase):
    TEXT = """# where I stand
        machines:
          stone-furnace 48
          electric-mining-drill on iron-ore 30, electric-mining-drill 24
        stock:
          iron-plate 2000
        technologies: automation-2, electric-mining-drill
        power: 12
        """

    def test_a_state_from_text_and_json(self):
        a = TP.parse(self.TEXT)
        self.assertEqual(a.machines, {"stone-furnace": 48, "electric-mining-drill on iron-ore": 30,
                                      "electric-mining-drill": 24})
        self.assertEqual((a.stock, a.power), ({"iron-plate": 2000}, 12))
        self.assertIn("automation", a.technologies)             # what automation-2 needs first
        b = TP.parse(json.dumps({"machines": a.machines, "stock": a.stock, "power": 12,
                                 "technologies": ["automation-2", "electric-mining-drill"]}))
        self.assertEqual((a.machines, a.stock, a.technologies), (b.machines, b.stock, b.technologies))

    def test_a_mistake_in_a_state_says_where(self):
        for text, word in (("machines:\n  stone-furnce 4", "did you mean stone-furnace"),
                           ("machines:\n  stone-furnace", "line 2: a line is NAME COUNT"),
                           ("iron-plate 5", "stands under no machines: or stock:"),
                           ("robots: 5", "no part named robots"), ("power: lots", "power is a number"),
                           ("technologies: automatio", "did you mean automation"), ("{", "not JSON")):
            with self.subTest(text=text), self.assertRaises(Misuse) as e:
                TP.parse(text)
            self.assertIn(word, str(e.exception))

    def test_a_state_from_a_reading(self):
        """What stands and what lies in chests is counted; a ghost is not, and is said."""
        ent = lambda n: types.SimpleNamespace(name=n)
        seen = lambda state="standing", holds=(): types.SimpleNamespace(state=state, holds=holds)
        r = types.SimpleNamespace(tick=60, layout=types.SimpleNamespace(entities={
            "a": ent("assembling-machine-2"), "b": ent("assembling-machine-2"), "c": ent("iron-chest"),
            "d": ent("lab")}), seen={
                "a": seen(holds=(("crafter_modules", "speed-module", 2), ("crafter_input", "iron-plate", 9))),
                "b": seen("ghost"), "c": seen(holds=(("chest", "iron-plate", 40),)), "d": seen()})
        s = TP.of_reading(r, science="automation")
        self.assertEqual((s.machines["assembling-machine-2"], s.machines["speed-module"]), (1, 2))
        self.assertEqual(s.stock, {"iron-plate": 40})
        self.assertIn("automation", s.technologies)
        self.assertEqual(s.notes, ("1 ghost is not counted",))

    def test_the_kit(self):
        k = TP.kit()
        self.assertEqual(k.technologies, {"electronics", "steam-power", "worker-robots-speed-1",
                                          "worker-robots-storage-1"})
        self.assertGreater(k.power, 20)
        # three assembling machines lie in its chests: that is not to be able to make more
        self.assertIn("automation", needed(facts(), k.technologies, stock=k.stock)[0]["assembling-machine-1"])


class Audit(unittest.TestCase):
    """Each rule broken on purpose in a plan that holds."""

    def broken(self, change):
        p = copy.deepcopy(PLAN)
        change(p)
        return " | ".join(audit(p))

    def step(self, p, has):
        return next(s for s in p["steps"] if has(s))

    def test_the_plan_as_found_holds(self):
        self.assertEqual(audit(PLAN), {})

    def test_the_goal_short(self):
        self.assertIn("the goal: logistic-science-pack", self.broken(
            lambda p: p["goal"].update({"logistic-science-pack": 201})))

    def test_more_running_than_stands(self):
        def change(p):
            run = self.step(p, lambda s: any(r["machine"] == "lab" for r in s["runs"]))["runs"]
            next(r for r in run if r["machine"] == "lab")["seconds"] *= 3
        self.assertIn("more lab at work than stand", self.broken(change))

    def test_a_stock_that_runs_short(self):
        def change(p):
            s = self.step(p, lambda s: s["puts"].get("lab"))
            s["puts"]["lab"] += 5
        self.assertRegex(self.broken(change), "lab runs short")

    def test_a_technology_too_early(self):
        def change(p):
            i = next(i for i, s in enumerate(p["steps"]) if "logistic-science-pack" in s["opens"])
            p["steps"][i]["opens"].remove("logistic-science-pack")
            p["steps"][i - 1]["opens"].append("logistic-science-pack")
        self.assertIn("logistic-science-pack is not researched in time", self.broken(change))

    def test_a_technology_before_what_it_needs(self):
        def change(p):
            for s in p["steps"]:
                if "automation-science-pack" in s["opens"]:
                    s["opens"].remove("automation-science-pack")
        self.assertIn("opens before automation-science-pack", self.broken(change))

    def test_a_recipe_before_its_technology(self):
        def change(p):
            p["steps"][0]["crafts"]["logistic-science-pack"] = 0.001
        self.assertIn("logistic-science-pack is crafted by hand before its technology", self.broken(change))

    def test_power_and_fuel_and_time(self):
        def no_engines(p):
            for s in p["steps"]:
                s["runs"] = [r for r in s["runs"] if r["recipe"] != "steam power"]
        self.assertIn("power runs short", self.broken(no_engines))
        self.assertIn("fuel runs short", self.broken(lambda p: [s["burns"].clear() for s in p["steps"]]))
        self.assertIn("the player", self.broken(lambda p: p.update(place=5.0)))
        self.assertIn("the minutes do not add up", self.broken(lambda p: p.update(minutes=1.0)))

    def test_modules_and_machines_that_do_not_fit(self):
        def change(machine, recipe, modules):
            def f(p):
                p["steps"][-1]["runs"].append({"recipe": recipe, "machine": machine, "seconds": 1e-9,
                                               "modules": modules})
            return f
        self.assertIn("productivity-module does not go into", self.broken(
            change("assembling-machine-2", "inserter", {"productivity-module": 1})))
        self.assertIn("more modules than a", self.broken(
            change("assembling-machine-2", "iron-gear-wheel", {"speed-module": 3})))
        near = {"beacon": "beacon", "layout": "1 for 12 machines", "reach": 1, "share": 0.083333333,
                "modules": {"speed-module": 2}}
        run = {"recipe": "iron-gear-wheel", "machine": "assembling-machine-2", "seconds": 1e-9}
        self.assertEqual(self.broken(lambda p: p["steps"][-1]["runs"].append(dict(run, beacons=near))), "")
        for wrong, word in (({"share": 0.05}, "a beacon layout that is none"),
                            ({"modules": {"speed-module": 3}}, "more modules than a beacon holds"),
                            ({"modules": {"productivity-module": 2}}, "productivity-module in a beacon")):
            self.assertIn(word, self.broken(
                lambda p: p["steps"][-1]["runs"].append(dict(run, beacons=dict(near, **wrong)))))
        self.assertIn("lab on steam power", self.broken(change("lab", "steam power", {})))
        self.assertIn("lab does not craft", self.broken(change("lab", "iron-gear-wheel", {})))
        self.assertIn("digs coal", self.broken(
            change("electric-mining-drill on iron-ore", "dig coal", {})))

    def test_more_at_the_start_than_there_is(self):
        self.assertIn("at the start than there are", self.broken(
            lambda p: p["start"]["machines"].update({"lab": 4})))


class Table(unittest.TestCase):
    def test_the_words(self):
        text = "\n".join(lines(PLAN, seconds=12))
        self.assertTrue(text.startswith("200 logistic-science-pack: done after "))
        for word in ("assumes machines are real numbers", "build next", "found in 12 s and checked step by step",
                     "more time finds better plans", "at the end stand"):
            self.assertIn(word, " ".join(text.split()))
        self.assertLess(max(map(len, text.splitlines())), 130)
        for t in (t for s in PLAN["steps"] for t in s["opens"]):
            self.assertIn(t, text)

    def test_numbers_and_times(self):
        self.assertEqual((clock(65), clock(3725)), ("1:05", "1:02:05"))
        self.assertEqual((many(12.4), many(3.04), many(0.31)), ("12", "3", "0.3"))

    def test_stretches_cover_every_step_once(self):
        for every in (None, 1, 5):
            got = stretches(PLAN, every=every)
            self.assertEqual([i for a, z in got for i in range(a, z + 1)], list(range(len(PLAN["steps"]))))


@unittest.skipUnless(SOLVER, "the solver is not installed (pip install highspy numpy scipy)")
class Found(unittest.TestCase):
    """Plans from scratch; ``plan`` refuses one its audit finds fault with."""

    def test_from_a_bare_character(self):
        t = TP.plan("automation-science-pack=50", seconds=6)
        self.assertEqual(audit(t.data), {})
        self.assertTrue(4 < t.minutes < 9, t.minutes)

    def test_from_what_stands_is_sooner(self):
        here = TP.parse("machines:\n lab 5\n assembling-machine-1 10\n stone-furnace 20\n steam-engine 5\n"
                        " electric-mining-drill 20\ntechnologies: automation, electric-mining-drill")
        a, b = TP.plan("steel-processing", here, seconds=4), TP.plan("steel-processing", seconds=4)
        self.assertLess(a.minutes, 0.4 * b.minutes)
        ores = {k: n for k, n in a.data["start"]["machines"].items() if " on " in k}
        self.assertAlmostEqual(sum(ores.values()), 20, places=3)    # the plan says on which ore

    def test_a_goal_that_is_met_already(self):
        with self.assertRaisesRegex(Misuse, "met already"):
            TP.plan("coal=5", TP.parse("stock:\n coal 5"))


class NoSolver(unittest.TestCase):
    @unittest.skipIf(SOLVER, "the solver is installed")
    def test_a_missing_solver_is_one_line_with_what_to_install(self):
        with self.assertRaisesRegex(Misuse, "pip install highspy numpy scipy"):
            TP.plan("coal=5")


if __name__ == "__main__":
    unittest.main()
