"""4.1: quality is part of an item's identity (fkcore.quality), the rate model keys it, the paste
carries it, ``fk plan`` takes modules and beacons, and ``fk quality`` plans the upcycling loop.

The roll tables below are the game's: ``LuaQualityPrototype.get_roll_chances`` on a 2.1.25 laptop
server with every quality unlocked (tools/read_facts.py stores them in facts.json ``qualities``).
"""
import base64
import json
import os
import zlib
import tempfile
import unittest

from fkcore import codec, elaborate, expand, facts, lang, plan, quality as Q, qualityplan, rates
from fkcore import templates
from fkcore.catalog import Catalog

CAT = Catalog.load()


class KeyTest(unittest.TestCase):
    def test_normal_is_the_bare_name(self):
        self.assertEqual(Q.key("iron-plate"), "iron-plate")
        self.assertEqual(Q.key("iron-plate", "normal"), "iron-plate")
        self.assertEqual(Q.key("iron-plate", "rare"), "iron-plate@rare")
        self.assertEqual(Q.canon("iron-plate@normal"), "iron-plate")
        self.assertEqual(Q.split("iron-plate@rare"), ("iron-plate", "rare"))
        self.assertEqual(Q.split("iron-plate"), ("iron-plate", "normal"))

    def test_a_rare_plate_is_another_item(self):
        self.assertNotEqual(Q.key("iron-plate", "rare"), Q.key("iron-plate"))

    def test_no_such_quality_and_no_fluid_quality(self):
        with self.assertRaises(Q.QualityError):
            Q.canon("iron-plate@shiny")
        with self.assertRaises(Q.QualityError):
            Q.canon("water@rare", fluid=CAT.is_fluid)

    def test_tiers_in_order(self):
        self.assertEqual(Q.names(), ["normal", "uncommon", "rare", "epic", "legendary"])
        self.assertEqual(Q.level("legendary"), 5)


class RollTest(unittest.TestCase):
    """``roll`` against the game's own tables, every one facts.json holds."""

    def test_every_table_the_game_gave(self):
        n = 0
        for q, row in facts.load()["qualities"].items():
            for r in row.get("rolls") or ():
                got = Q.roll(q, r["effect"])
                for k, p in r["chances"].items():
                    self.assertAlmostEqual(got.get(k, 0.0), p, places=6, msg=(q, r["effect"], k))
                self.assertAlmostEqual(sum(got.values()), 1.0, places=9)
                n += 1
        self.assertGreaterEqual(n, 16)

    def test_normal_at_ten_percent(self):
        got = Q.roll("normal", 0.1)
        for k, p in {"normal": 0.9, "uncommon": 0.09, "rare": 0.009, "epic": 0.0009,
                     "legendary": 0.0001}.items():
            self.assertAlmostEqual(got[k], p)

    def test_only_up_and_never_below_zero(self):
        self.assertEqual(Q.roll("rare", -0.05), {"rare": 1.0})
        for q in Q.names():
            self.assertTrue(all(Q.level(k) >= Q.level(q) for k in Q.roll(q, 0.3)))

    def test_capped_at_the_unlocked(self):
        got = Q.roll("normal", 0.1, top="rare")
        self.assertEqual(set(got), {"normal", "uncommon", "rare"})
        self.assertAlmostEqual(got["rare"], 0.01)
        self.assertEqual(Q.roll("rare", 0.1, top="rare"), {"rare": 1.0})


class FactsTest(unittest.TestCase):
    def test_machine_speed_by_quality(self):
        self.assertAlmostEqual(Q.machine_speed("assembling-machine-3"), 1.25)
        self.assertAlmostEqual(Q.machine_speed("assembling-machine-3@legendary"), 3.125)
        self.assertAlmostEqual(Q.machine_speed("recycler@rare"), 0.8)

    def test_module_quality_scales_the_good_effects_only(self):
        self.assertAlmostEqual(Q.module_effects("quality-module-3")["quality"], 0.025)
        self.assertAlmostEqual(Q.module_effects("quality-module-3@legendary")["quality"], 0.0625)
        self.assertAlmostEqual(Q.module_effects("quality-module-3@legendary")["speed"], -0.05)
        self.assertAlmostEqual(Q.module_effects("productivity-module-3@rare")["productivity"], 0.16)

    def test_recipe_categories_and_base_effect(self):
        self.assertTrue(facts.crafts("electromagnetic-plant", "electronic-circuit"))
        self.assertTrue(facts.crafts("assembling-machine-3", "electronic-circuit"))
        self.assertFalse(facts.crafts("assembling-machine-3", "casting-iron"))
        self.assertEqual(facts.entity("foundry")["base_effect"]["productivity"], 0.5)

    def test_a_reread_keeps_what_it_does_not_read(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "read_facts", os.path.join(os.path.dirname(__file__), "..", "tools", "read_facts.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "facts.json")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump({"spoils": {"x": 1}, "notes": {"spoils": "kept"}, "entities": {"a": 1}}, fh)
            got = mod.keep_unread({"entities": {"b": 2}, "notes": {"energy_w": "W"}}, path)
        self.assertEqual(got["spoils"], {"x": 1})
        self.assertEqual(got["entities"], {"b": 2})
        self.assertEqual(got["notes"], {"energy_w": "W", "spoils": "kept"})


class LanguageTest(unittest.TestCase):
    def test_a_word_takes_a_quality(self):
        toks = [t.text for t in lang.tokenize(
            "g = Assembler<recipe=iron-gear-wheel@rare, entity=assembling-machine-3@epic> @(1,2)\n"
            "net n items iron-plate@normal, copper-plate@legendary: a -> b\n"
            "d = Drill@patch(\"iron\")")]
        self.assertIn("iron-gear-wheel@rare", toks)
        self.assertIn("assembling-machine-3@epic", toks)
        self.assertIn("iron-plate", toks)                     # @normal is the bare name
        self.assertIn("copper-plate@legendary", toks)
        self.assertEqual(toks[toks.index("Drill") + 1:toks.index("Drill") + 3], ["@", "patch"])


def _model(text):
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "q.fk")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        flat = elaborate.elaborate_file(path, CAT)
        return flat, rates.solve(flat)


class TemplateTest(unittest.TestCase):
    def test_a_rare_recipe_needs_rare_ingredients(self):
        (m,) = templates.machines("Machine", {"recipe": "iron-gear-wheel@rare",
                                                "machine": "assembling-machine-3@legendary"}, CAT)
        self.assertEqual(m.prototype, "assembling-machine-3")
        self.assertEqual(m.recipe, "iron-gear-wheel")
        self.assertEqual(m.extra["quality"], "legendary")
        self.assertEqual(m.extra["recipe_quality"], "rare")
        self.assertEqual(set(m.needs), {"iron-plate@rare"})
        self.assertEqual(set(m.makes), {"iron-gear-wheel@rare"})
        self.assertAlmostEqual(m.makes["iron-gear-wheel@rare"], 3.125 / 0.5)   # 2.5x of 1.25

    def test_quality_modules_roll_the_products(self):
        (m,) = templates.machines("Machine", {"recipe": "iron-gear-wheel",
                                                "machine": "assembling-machine-3",
                                                "modules": "quality-module-3"}, CAT)
        full = 1.25 * 0.8 / 0.5
        self.assertAlmostEqual(m.extra["quality_effect"], 0.1)
        self.assertAlmostEqual(m.makes["iron-gear-wheel"], full * 0.9)
        self.assertAlmostEqual(m.makes["iron-gear-wheel@uncommon"], full * 0.09)
        self.assertAlmostEqual(sum(m.makes.values()), full)

    def test_speed_modules_cancel_quality(self):
        (m,) = templates.machines("Machine", {"recipe": "iron-gear-wheel",
                                                "machine": "assembling-machine-3",
                                                "modules": ["quality-module-3", "speed-module-3",
                                                            "speed-module-3", "speed-module-3"]},
                                  CAT)
        self.assertEqual(set(m.makes), {"iron-gear-wheel"})

    def test_no_quality_on_a_fluid_recipe(self):
        with self.assertRaises(templates.TemplateError):
            templates.machines("Machine", {"entity": "foundry", "recipe": "casting-iron@rare"}, CAT)

    def test_a_lab_takes_any_quality(self):
        (m,) = templates.machines("Lab", {}, CAT)
        self.assertIn("automation-science-pack@legendary", m.takes)


class BeaconQualityTest(unittest.TestCase):
    def test_speed_beacons_take_quality_away(self):
        """4 speed-module-3 in 2 beacons: 1.5 x 1/sqrt(2) x 4 x -2.5% = -10.6%, more than the
        machine's own 10%: nothing rolls; one beacon alone leaves 10% - 7.5%."""
        def made(n):
            f = lang.parse("g = Machine<entity=assembling-machine-3, recipe=iron-gear-wheel, "
                           f"modules=quality-module-3, beacons={n}, beacon=speed-module-3>\n",
                           "<t>")
            return elaborate.elaborate(f, dict(f.modules), CAT).machines["g/m0"]
        self.assertEqual(set(made(2).makes), {"iron-gear-wheel"})
        m = made(1)
        self.assertAlmostEqual(m.extra["quality_effect"], 0.1 - 1.5 * 2 * 0.025)
        speed = 1.25 * (0.8 + 1.5 * 2 * 0.5) / 0.5
        self.assertAlmostEqual(sum(m.makes.values()), speed)
        self.assertAlmostEqual(m.makes["iron-gear-wheel@uncommon"], speed * 0.025 * 0.9)


class ModelTest(unittest.TestCase):
    def test_rare_iron_is_not_an_input_to_a_normal_iron_chest(self):
        _flat, model = _model(
            "src = Chest<requester, item=iron-plate@rare, rate=1/s>\n"
            "keep = Chest<provider, item=iron-plate>\n"
            "net n: src -> keep\n")
        row = model.nets[("n", "iron-plate@rare")]
        self.assertAlmostEqual(row.to_sinks, 0.0)
        self.assertAlmostEqual(row.supply, 1.0)

    def test_quality_outputs_are_their_own_items(self):
        _flat, model = _model(
            "plates = Chest<requester, item=iron-plate, rate=10/s>\n"
            "gears = Assembler<recipe=iron-gear-wheel, machine=assembling-machine-3, "
            "modules=quality-module-3>\n"
            "out = Chest<provider>\n"
            "net p: plates -> gears\n"
            "net g: gears -> out\n")
        made = {item: r.supply for (net, item), r in model.nets.items() if net == "g"}
        self.assertAlmostEqual(made["iron-gear-wheel"], 2.0 * 0.9)
        self.assertAlmostEqual(made["iron-gear-wheel@uncommon"], 2.0 * 0.09)


class PasteTest(unittest.TestCase):
    def test_recipe_quality_and_entity_quality_round_trip(self):
        rows = [{"src": "g/m0", "name": "assembling-machine-3", "x": 0.5, "y": 0.5,
                 "attrs": {"recipe": "iron-gear-wheel@rare", "quality": "legendary",
                           "filter": "iron-plate@epic"}}]
        s = codec.blueprint(rows)
        bp = json.loads(zlib.decompress(base64.b64decode(s[1:])))["blueprint"]["entities"][0]
        self.assertEqual(bp["recipe"], "iron-gear-wheel")
        self.assertEqual(bp["recipe_quality"], "rare")
        self.assertEqual(bp["quality"], "legendary")
        self.assertEqual(bp["filters"][0]["quality"], "epic")
        back = codec.read_blueprint(codec.blueprint(rows))[0][0]["attrs"]
        self.assertEqual(back["recipe"], "iron-gear-wheel@rare")
        self.assertEqual(back["quality"], "legendary")

    def test_requests_and_module_requests_carry_quality(self):
        got = expand._request_fields(["iron-plate@rare"], None, 1.0)
        f = got["request_filters"]["sections"][0]["filters"][0]
        self.assertEqual((f["name"], f["quality"]), ("iron-plate", "rare"))
        (m,) = templates.machines("Machine", {"recipe": "iron-gear-wheel",
                                                "machine": "assembling-machine-3",
                                                "modules": "quality-module-3@epic"}, CAT)
        ids = [r["id"] for r in expand._module_fields(m, CAT)["items"]]
        self.assertEqual(ids, [{"name": "quality-module-3", "quality": "epic"}])


class PlanModulesTest(unittest.TestCase):
    """4.1: ``fk plan`` with modules and beacons, against the hand calc."""

    def test_productivity_and_beacons(self):
        p = plan.plan(CAT, "iron-gear-wheel", 10.0, asm="assembling-machine-3",
                      modules="productivity-module-3", beacons=4, beacon="speed-module-3",
                      raw=("iron-plate",))
        bonus = 1.5 * (1 / 2) * 8 * 0.5                     # 4 beacons: 1.5 x 1/sqrt(4) x 8 x 50%
        speed = 1 + 4 * -0.15 + bonus
        each = 1.25 * speed / 0.5 * 1.4
        self.assertAlmostEqual(p.row("iron-gear-wheel").machines, 10.0 / each)
        self.assertAlmostEqual(p.row("iron-plate").rate, 10.0 / 1.4 * 2)

    def test_no_productivity_where_the_recipe_takes_none(self):
        p = plan.plan(CAT, "transport-belt", 1.0, asm="assembling-machine-3",
                      modules="productivity-module-3")
        self.assertTrue(any("takes no productivity" in n for n in p.notes))

    def test_quality_modules_are_fk_quality(self):
        with self.assertRaises(plan.PlanError):
            plan.plan(CAT, "iron-gear-wheel", 1.0, modules="quality-module-3")

    def test_report_says_what_it_planned(self):
        p = plan.plan(CAT, "iron-gear-wheel", 1.0, asm="assembling-machine-3",
                      modules="speed-module-3")
        self.assertIn("modules speed-module-3 in every crafter with slots", plan.report(p))
        self.assertNotIn("no modules, beacons or quality", plan.report(p))


class QualityPlanTest(unittest.TestCase):
    def test_gears_to_legendary_without_productivity(self):
        """4 normal Q3 in an assembler and a recycler: 1 legendary gear per 1211.7 crafts' worth
        of normal plates (worked by hand, 2026-11-30, the same sweep)."""
        p = qualityplan.plan_quality(CAT, "iron-gear-wheel", 1.0, final_modules="none")
        self.assertAlmostEqual(1 / p.per_unit, 1211.72, places=1)
        self.assertAlmostEqual(p.inputs["iron-plate"], 2 * 1211.722, places=1)

    def test_one_pass_is_the_roll(self):
        p = qualityplan.plan_quality(CAT, "iron-gear-wheel", 1.0, target="uncommon", once=True,
                                     final_modules="none")
        self.assertAlmostEqual(p.per_unit, 0.1)

    def test_the_sweep_balances(self):
        """What reaches a tier is crafted; what is made below the target is recycled."""
        p = qualityplan.plan_quality(CAT, "electronic-circuit", 1.0, target="epic",
                                     modules="quality-module-3@rare",
                                     recycler_modules="quality-module-3@rare")
        for t in p.tiers:
            if Q.level(t.quality) < Q.level("epic"):
                self.assertAlmostEqual(t.recycled, t.made)
        self.assertAlmostEqual(sum(p.kept.values()), 1.0)

    def test_machine_for_circuits_and_its_productivity(self):
        p = qualityplan.plan_quality(CAT, "electronic-circuit", 1.0,
                                     machine="electromagnetic-plant")
        self.assertAlmostEqual(p.final.productivity, 1.0)        # +50% built in, 5 x 10%

    def test_refusals(self):
        with self.assertRaises(qualityplan.QualityPlanError):
            qualityplan.plan_quality(CAT, "iron-gear-wheel", 1.0, target="normal")
        with self.assertRaises(qualityplan.QualityPlanError):
            qualityplan.plan_quality(CAT, "iron-gear-wheel", 1.0, target="legendary", top="epic")
        with self.assertRaises(qualityplan.QualityPlanError):
            qualityplan.plan_quality(CAT, "iron-gear-wheel", 1.0, modules="none",
                                     recycler_modules="none")


if __name__ == "__main__":
    unittest.main()
