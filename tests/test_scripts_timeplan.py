"""The plan over time (``scripts/timeplan``): what a goal needs, the states a plan starts from, the audit
(that it finds what is wrong with a plan, not only that it passes a good one), the table; and, where the
solver is installed, plans found from scratch and checked by the audit."""
import copy
import dataclasses
import importlib.util
import json
import os
import types
import unittest

from fk.api import Misuse
from scripts import timeplan as TP
from scripts.timeplan import attacks as A
from scripts.timeplan import robots as R
from scripts.timeplan import state as S
from scripts.timeplan.audit import audit
from scripts.timeplan.table import clock, lines, many, stretches
from scripts.timeplan.world import World, facts, needed, real

HERE = os.path.dirname(os.path.abspath(__file__))
SOLVER = all(importlib.util.find_spec(m) for m in ("highspy", "numpy", "scipy"))
#: a plan found by the program: 200 logistic science from a bare character, with electric drills
with open(os.path.join(HERE, "data", "timeplan.json"), encoding="utf-8") as f:
    PLAN = json.load(f)
#: 1,000 logistic science from a bare character on ground that takes up nothing before the nests do
with open(os.path.join(HERE, "data", "timeplan-attacks.json"), encoding="utf-8") as f:
    WAR = json.load(f)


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
                                       "logistic-science-pack", "gun-turret"})
        self.assertNotIn("gun-turret", world({"logistic-science-pack": 100}, nests="none").must)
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
        self.assertEqual((k.nests, S.bare().nests, S.parse("nests: 800").nests), ("far", "near", "800"))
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


class Robots(unittest.TestCase):
    #: robots, roboports, tiles, speed from research, things a second: built in the game (workbench/robots)
    BUILT = ((10, 1, 11.5, 0, 1.44), (10, 1, 41.5, 0, 0.42), (25, 1, 26.5, 0, 1.64), (50, 1, 11.5, 0, 6.68), (50, 1, 41.5, 0, 2.12),
             (20, 1, 16.5, .35, 2.69), (20, 1, 41.5, .75, 1.19), (20, 1, 41.5, 2.4, 2.08), (50, 1, 27.5, .35, 3.18),
             (100, 1, 27.5, .35, 3.74), (200, 1, 27.5, .35, 3.23), (100, 2, 27.5, .35, 5.34), (200, 4, 27.5, .35, 9.6),
             (100, 1, 27.5, 1.2, 4.18), (200, 2, 27.5, 1.2, 7.95), (200, 4, 27.5, 1.2, 12.5))

    def test_the_rule_against_what_robots_built(self):
        for n, ports, way, faster, got in self.BUILT:
            with self.subTest(robots=n, ports=ports, way=way, faster=faster):
                self.assertTrue(0.65 < R.pace(n, ports, way, faster) / got < 1.36)
        self.assertEqual(R.pace(400, 1, 30), R.pace(200, 1, 30))            # a roboport charges so many and no more

    def test_the_way_grows_with_the_base(self):
        self.assertEqual((R.trip(0), R.trip(0, 200)), (30, 200))
        self.assertGreater(R.trip(40000), 2 * R.trip(5000))

    def test_a_start_without_hands(self):
        kit = S.kit()
        self.assertFalse(kit.hands)
        self.assertEqual(kit.machines, {"roboport": 1, "construction-robot": 50})
        w = world({"logistic-science-pack": 50}, state=kit)
        self.assertEqual(w.soonest, 2)                                      # a machine is put down before anything is made
        self.assertEqual(w.instead["medium-electric-pole"], "small-electric-pole")
        self.assertIn(("fly", "construction-robot"), w.pairs)
        self.assertFalse(S.parse("hands: 0\nstock:\n roboport 1").hands)

    def test_robot_research_waits_for_its_science(self):
        """The kit knows robot speed 1 and not the science it takes: speed 2 opens after its packs all the same."""
        kit = S.kit()
        w = world({"rocket-part": 1}, state=kit, extras=("worker-robots-speed-2",))
        self.assertIn("logistic-science-pack", w.before["worker-robots-speed-2"])

    def test_the_audit_counts_who_builds(self):
        def broken(change):
            p = copy.deepcopy(PLAN)
            change(p)
            return " ".join(audit(p))
        self.assertIn("more is put down than hands and robots do", broken(lambda p: [s.update(lays={}) for s in p["steps"]]))
        self.assertIn("the player", broken(lambda p: p.update(hands=False)))

        def swarm(p, robots, trip):                 # robots in the place of hands, all that fly charged
            p["hands"] = True
            p["start"]["machines"].update({"construction-robot": robots, "roboport": 1})
            p["start"]["given"].update({"construction-robot": robots, "roboport": 1})
            p["start"]["stock"]["roboport"] = 5
            p["start"]["power"] = 100.0
            for s in p["steps"]:
                things, s["lays"], s["trip"] = sum(s["lays"].values()), {}, trip
                s["way"] = 3 + s.get("way", 0.0)       # the roboport takes ground too
                each, mj = R.flight(trip)
                s["runs"] += [{"recipe": "fly", "machine": "construction-robot", "seconds": things * each},
                              {"recipe": "charge", "machine": "roboport", "seconds": things * mj}]
        self.assertEqual(broken(lambda p: swarm(p, 2000, 40.0)), "")
        self.assertIn("more construction-robot at work than stand", broken(lambda p: swarm(p, 5, 40.0)))
        self.assertIn("robots fly further than the plan says", broken(lambda p: swarm(p, 2000, 10.0)))


class Attacks(unittest.TestCase):
    #: evolution, stronger-explosives known, attackers, mines gone: fields of mines and nothing else (workbench/attacks/mines.py)
    MINES = ((0.0, 0, 100, 14.3), (0.2, 0, 30, 5.7), (0.35, 0, 200, 23.3), (0.5, 0, 100, 15.3), (0.65, 0, 30, 7.3), (0.8, 0, 200, 38.0),
             (0.95, 0, 30, 28.3), (0.95, 0, 200, 100.7), (0.95, 2, 100, 47.7), (0.95, 4, 100, 40.0), (0.8, 4, 100, 17.7))
    #: evolution, physical-projectile-damage known, magazine, attackers, magazines shot (guns.jsonl)
    ROUNDS = ((0.2, 0, "firearm-magazine", 30, 9.0), (0.5, 0, "firearm-magazine", 30, 106.8), (0.8, 4, "firearm-magazine", 100, 345.0),
              (0.8, 0, "piercing-rounds-magazine", 30, 912.7), (0.65, 4, "piercing-rounds-magazine", 100, 97.8),
              (0.95, 6, "piercing-rounds-magazine", 30, 101.9))
    #: pollution a minute for so many minutes, the share of it nests took up in the half hour round then (cloud.jsonl): the
    #: kickoff's map, then another with its nests nearer
    CLOUD = {"far": ((3000, 75, 0.035), (3000, 135, 0.063), (10000, 45, 0.04), (10000, 75, 0.084), (10000, 135, 0.196), (30000, 45, 0.086),
                     (30000, 75, 0.175), (30000, 135, 0.328)),
             "near": ((1000, 75, 0.092), (1000, 135, 0.102), (10000, 45, 0.066), (10000, 75, 0.138), (10000, 135, 0.279))}

    def test_what_mines_and_rounds_do_against_fights_in_the_game(self):
        for evo, known, n, gone in self.MINES:
            with self.subTest(evolution=evo, known=known, attackers=n):
                techs = [f"stronger-explosives-{i}" for i in range(2, 2 + known)]
                self.assertTrue(0.75 < n * A.mines(evo, techs, n) / gone < 1.3)
        for evo, known, item, n, gone in self.ROUNDS:
            with self.subTest(evolution=evo, known=known, item=item):
                techs = [f"physical-projectile-damage-{i}" for i in range(1, 1 + known)]
                self.assertTrue(0.9 < n * A.magazines(item, evo, techs) / gone < 1.1)

    def test_what_stopping_them_uses_up(self):
        early, late = (A.bill("firearm-magazine", e) for e in (0.2, 0.7))
        self.assertEqual(early["gun-turret"], 0)                            # small biters do not reach the turrets
        self.assertAlmostEqual(late["gun-turret"], 0.03 * A.attackers(0.7))
        self.assertEqual(late["laid"], late["gun-turret"])
        mines = A.bill("land-mine", 0.7)
        self.assertEqual(mines, {"land-mine": A.toll("land-mine", 0.7), "laid": A.toll("land-mine", 0.7)})

    def test_where_pollution_goes_and_what_it_brings(self):
        for where, rows in self.CLOUD.items():
            for rate, minutes, share in rows:
                with self.subTest(nests=where, rate=rate, minutes=minutes):
                    got = A.reaching(minutes * 60, rate * minutes, A.NESTS[where])
                    self.assertTrue(0.7 < got / share < 1.5, got)
        self.assertEqual(A.reaching(600, 5e6), 0)                           # the cloud is still on its way
        self.assertEqual((A.nests_of("near"), A.nests_of("none"), A.nests_of("800")), (1500, None, 800))
        for wrong in ("close", "-1", "nan"):
            with self.subTest(nests=wrong), self.assertRaisesRegex(Misuse, "nests are far, near, none"):
                A.nests_of(wrong)
        self.assertAlmostEqual(A.evolution(150.33 * 60, 1503333), 0.5813, 2)        # as the game had it
        self.assertAlmostEqual(1 / A.attackers(0.1), 4.0, 6)                # a small biter
        self.assertGreater(1 / A.attackers(0.95), 100)

    def test_a_factory_that_stands_has_an_enemy_that_has_grown(self):
        here = S.parse("hours: 5\nevolution: 0.5\nmachines:\n stone-furnace 9")
        seconds, made = A.before(here.hours, here.evolution)
        self.assertAlmostEqual(A.evolution(seconds, made), 0.5, 6)
        self.assertEqual(world({"iron-plate": 5}, state=here).begun, (seconds, made))
        with self.assertRaisesRegex(Misuse, "how many hours"):
            world({"iron-plate": 5}, state=S.parse("evolution: 0.5"))

    def test_the_plan_pays_for_its_attacks(self):
        self.assertEqual(audit(WAR), {})

        def broken(change):
            p = copy.deepcopy(WAR)
            change(p)
            return " | ".join(audit(p))
        each = lambda f: lambda p: [f(s) for s in p["steps"]]
        self.assertIn("attackers are not stopped", broken(each(lambda s: s["guards"].clear())))
        self.assertIn("the enemy evolves further", broken(each(lambda s: s.update(evolution=0.0))))
        self.assertIn("more pollution reaches the nests", broken(each(lambda s: s.update(reaches=0.0))))
        self.assertIn("fewer come together", broken(each(lambda s: s.update(group=200))))
        self.assertIn("iron-plate stops nobody", broken(lambda p: p["steps"][-1]["guards"].update({"iron-plate": 1})))
        self.assertIn("firearm-magazine runs short", broken(lambda p: p["steps"][-1]["guards"].update({"firearm-magazine": 9})))
        self.assertIn("rounds are shot before there is a turret", broken(lambda p: p["steps"][0]["guards"].update({"firearm-magazine": 0.01})))
        self.assertIn("land-mine runs short", broken(lambda p: p["steps"][-1]["guards"].update({"land-mine": 1})))

    def test_the_table_says_who_comes_and_what_it_costs(self):
        text = " ".join(" ".join(lines(WAR)).split())
        self.assertRegex(text, r"attacks [\d,]+ biters, evolution 0\.\d\d at the end; stopped by [\d,.]+ firearm-magazine")
        self.assertNotIn("no enemies", text)
        self.assertIn("no enemies", " ".join(" ".join(lines(PLAN)).split()))

    def test_what_pollutes(self):
        w = world({"logistic-science-pack": 100})
        self.assertAlmostEqual(w.smoke("electric-mining-drill on coal"), 10 / 60)
        self.assertEqual(w.guards, ("firearm-magazine",))
        self.assertEqual(world({"logistic-science-pack": 100}, nests="none").guards, ())
        self.assertIn("land-mine", world({"rocket-part": 1}, extras=("land-mine",)).guards)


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

    def test_from_the_kit_robots_build_and_more_of_them_sooner(self):
        kit = S.kit()
        few, many_ = (TP.plan("logistic-science-pack=1000", dataclasses.replace(kit, machines=dict(kit.machines, **{
            "construction-robot": n})), seconds=8) for n in (10, 100))
        self.assertEqual((audit(few.data), audit(many_.data)), ({}, {}))
        self.assertTrue(all(not s["crafts"] and not s["digs"] and not s["lays"] for s in few.data["steps"]))
        self.assertLess(many_.minutes, 0.75 * few.minutes)
        self.assertIn("by robots", " ".join(few.lines))

    def test_nests_nearby_make_it_dearer(self):
        far, near = (TP.plan("logistic-science-pack=1000", seconds=6, nests=n) for n in ("far", 0))
        stopped = [sum(sum(s["guards"].values()) for s in t.data["steps"]) for t in (far, near)]
        self.assertGreater(stopped[1], 5 * stopped[0])
        self.assertEqual((audit(far.data), audit(near.data)), ({}, {}))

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
