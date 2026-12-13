"""The ratio calculator (SPEC K24, A2, M11), through ``fk.ratio.ratio``, against figures worked by
hand from the game's recipes (15 assembling machines 2 on chemical science: 0.9375 packs/s)."""
import unittest

from fk.ratio import ratio
from fk.report import Misuse

FUEL = 90e3 / 4e6                                  # coal/s a stone furnace burns


def row(r, item):
    (got,) = [x for x in r.rows if x.item == item or item in x.also]
    return got


class FifteenBlueTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = ratio("chemical-science-pack", 0.9375)

    def test_K24_A2_every_machine_is_counted_at_full_speed(self):
        """Each count is the rate over one machine's full-speed output: 15 assemblers 2 make 0.9375 packs/s."""
        asm = "assembling-machine-2"
        for item, machine, n in (
                ("chemical-science-pack", asm, 15), ("engine-unit", asm, 12.5),
                ("advanced-circuit", asm, 11.25), ("electronic-circuit", asm, 1.875),
                ("iron-gear-wheel", asm, 0.625), ("pipe", asm, 1.25), ("copper-cable", asm, 4.6875),
                ("sulfur", "chemical-plant", 0.234375), ("plastic-bar", "chemical-plant", 1.40625),
                ("petroleum-gas", "oil-refinery", 3.90625), ("iron-plate", "stone-furnace", 36),
                ("steel-plate", "stone-furnace", 15), ("copper-plate", "stone-furnace", 22.5)):
            got = row(self.r, item)
            self.assertEqual(got.machine, machine, item)
            self.assertAlmostEqual(got.count, n, places=9, msg=item)
        self.assertEqual(self.r.machines["engine-unit"], row(self.r, "engine-unit").count)

    def test_K24_the_rates_each_item_is_made_at(self):
        """Each row's rate is what its consumers take: 11.25 iron plates/s, 2.8125 plastic, 35.16 gas."""
        for item, rate in (("iron-plate", 11.25), ("copper-plate", 7.03125), ("plastic-bar", 2.8125),
                           ("sulfur", 0.46875), ("petroleum-gas", 35.15625)):
            self.assertAlmostEqual(row(self.r, item).rate, rate, msg=item)
        self.assertEqual(row(self.r, "petroleum-gas").recipe, "basic-oil-processing")

    def test_K24_the_raw_inputs_and_their_drills(self):
        """Ore, coal (furnace fuel included), crude and water are raw inputs; ores get drills at 0.5/s."""
        raw = dict(self.r.raw)
        self.assertEqual(set(raw), {"iron-ore", "copper-ore", "coal", "crude-oil", "water"})
        self.assertAlmostEqual(raw["iron-ore"], 11.25)
        self.assertAlmostEqual(raw["copper-ore"], 7.03125)
        self.assertAlmostEqual(raw["coal"], 1.40625 + 73.5 * FUEL)
        self.assertAlmostEqual(raw["crude-oil"], 78.125)
        self.assertAlmostEqual(raw["water"], 7.03125)
        for ore, n in (("iron-ore", 22.5), ("copper-ore", 14.0625)):
            got = row(self.r, ore)
            self.assertEqual((got.machine, got.recipe), ("electric-mining-drill", ""))
            self.assertAlmostEqual(got.count, n, msg=ore)

    def test_K24_consumers_come_before_their_makers(self):
        """The item asked for is first, and every crafted row comes before what supplies it."""
        items = [x.item for x in self.r.rows]
        self.assertEqual(items[0], "chemical-science-pack")
        before = [("chemical-science-pack", "engine-unit"), ("engine-unit", "steel-plate"),
                  ("advanced-circuit", "electronic-circuit"), ("electronic-circuit", "copper-cable"),
                  ("steel-plate", "iron-plate"), ("plastic-bar", "petroleum-gas")]
        for a, b in before:
            self.assertLess(items.index(a), items.index(b), (a, b))

    def test_K24_F2_no_rate_in_the_data_is_said_not_guessed(self):
        """Crude oil and water get no machine count, and a no-rate finding says why."""
        items = [x.item for x in self.r.rows]
        self.assertNotIn("crude-oil", items)
        self.assertNotIn("water", items)
        self.assertEqual({f.where for f in self.r.findings if f.code == "no-rate"},
                         {"crude-oil", "water"})


class ScaleTest(unittest.TestCase):
    def test_K24_a_rate_scales_every_count(self):
        """Every count and rate is linear in the rate asked: 1/s takes 16 assemblers where 0.9375 takes 15."""
        a, b = ratio("chemical-science-pack", 1.0), ratio("chemical-science-pack", 0.9375)
        self.assertEqual([x.item for x in a.rows], [x.item for x in b.rows])
        for x, y in zip(a.rows, b.rows):
            self.assertAlmostEqual(x.count, y.count / 0.9375, msg=x.item)
            self.assertAlmostEqual(x.rate, y.rate / 0.9375, msg=x.item)
        self.assertAlmostEqual(a.machines["chemical-science-pack"], 16)

    def test_K24_mining_productivity_is_the_drills_only_bonus(self):
        """Each level adds 10% to a drill: 1 ore/s takes 1/0.6 drills at level 2; crafters are unchanged."""
        r = ratio("iron-ore", 1.0, mining_productivity=2)
        self.assertEqual([(x.item, x.machine) for x in r.rows], [("iron-ore", "electric-mining-drill")])
        self.assertAlmostEqual(r.rows[0].count, 1 / 0.6)
        a = ratio("iron-gear-wheel", 1.0, mining_productivity=3)
        self.assertAlmostEqual(row(a, "iron-gear-wheel").count, 1 / 1.5)
        self.assertAlmostEqual(row(a, "iron-ore").count, 2 / (0.5 * 1.3))

    def test_K24_a_machine_at_quality_crafts_at_its_quality_speed(self):
        """A legendary assembler 3 crafts at 3.125: 1 gear/s takes 0.16 of them."""
        r = ratio("iron-gear-wheel", 1.0, machines={"crafting": "assembling-machine-3@legendary"})
        self.assertAlmostEqual(row(r, "iron-gear-wheel").count, 0.16)


class OptionsTest(unittest.TestCase):
    def test_K24_A2_modules_count_at_the_machines_full_speed(self):
        """Four productivity 3 modules: speed x0.4, +40% product; four speed 3: speed x3."""
        prod = ratio("iron-gear-wheel", 1.0, machines={"crafting": "assembling-machine-3"},
                     modules="productivity-module-3")
        self.assertAlmostEqual(row(prod, "iron-gear-wheel").count, 1 / (2.5 * 0.4 * 1.4))
        self.assertAlmostEqual(row(prod, "iron-plate").rate, 2 / 1.4)
        fast = ratio("iron-gear-wheel", 1.0, machines={"crafting": "assembling-machine-3"},
                     modules="speed-module-3")
        self.assertAlmostEqual(row(fast, "iron-gear-wheel").count, 1 / 7.5)
        self.assertIn("no-slots", {f.code for f in prod.findings})          # the stone furnaces

    def test_K24_productivity_only_where_the_recipe_takes_it(self):
        """An iron chest takes no productivity: the modules are left out and a finding says so."""
        r = ratio("iron-chest", 1.0, machines={"crafting": "assembling-machine-3"},
                  modules="productivity-module-3")
        self.assertAlmostEqual(row(r, "iron-chest").count, 1 / (1.25 / 0.5))
        self.assertIn("no-productivity", {f.code for f in r.findings})
        # once for the machine, not once for each of its four slots
        self.assertEqual([f.where for f in r.findings if f.code == "no-productivity"],
                         ["iron-chest"])

    def test_K24_a_call_reads_the_facts_once_not_once_a_machine_and_recipe(self):
        """The machine for each recipe is found from the crafters read once a call (well under 0.1 s)."""
        import time
        ratio("processing-unit", 1.0)
        t = time.perf_counter()
        ratio("processing-unit", 1.0)
        self.assertLess(time.perf_counter() - t, 0.1)

    def test_K24_a_machine_that_takes_no_fluid_is_replaced(self):
        """Concrete asked of an assembler 1 is planned on an assembler 2, with a finding."""
        r = ratio("concrete", 1.0, machines={"crafting-with-fluid": "assembling-machine-1"})
        got = row(r, "concrete")
        self.assertEqual(got.machine, "assembling-machine-2")
        self.assertAlmostEqual(got.count, 1 / 0.75)
        self.assertIn("fluid-machine", {f.code for f in r.findings})

    def test_K24_an_electric_furnace_burns_no_coal(self):
        """Smelting on electric furnaces (speed 2) takes no fuel."""
        r = ratio("iron-plate", 1.0, machines={"smelting": "electric-furnace"})
        self.assertAlmostEqual(row(r, "iron-plate").count, 1 / 0.625)
        self.assertNotIn("coal", dict(r.raw))

    def test_K24_raw_items_stop_the_tree(self):
        """Items named raw are raw inputs at their rate, with nothing made for them."""
        r = ratio("chemical-science-pack", 0.9375, raw=["iron-plate", "copper-plate"])
        items = [x.item for x in r.rows]
        for gone in ("iron-plate", "copper-plate", "iron-ore", "copper-ore"):
            self.assertNotIn(gone, items)
        self.assertAlmostEqual(dict(r.raw)["iron-plate"], 11.25)
        self.assertAlmostEqual(dict(r.raw)["coal"], 1.40625 + 15 * FUEL)     # steel's furnaces only

    def test_K24_a_named_recipe_and_what_its_machines_also_make(self):
        """Advanced oil processing for gas: the gas binds, light oil is made by the same refineries."""
        r = ratio("rocket-fuel", 0.1, recipes={"petroleum-gas": "advanced-oil-processing"})
        self.assertAlmostEqual(row(r, "rocket-fuel").count, 2)
        gas = row(r, "petroleum-gas")
        self.assertEqual((gas.item, gas.recipe), ("petroleum-gas", "advanced-oil-processing"))
        self.assertIn("light-oil", gas.also)
        self.assertAlmostEqual(gas.count, 20 / 11)
        self.assertAlmostEqual(r.machines["light-oil"], 20 / 11)
        self.assertAlmostEqual(dict(r.raw)["crude-oil"], 20 / 11 * 20)

    def test_K24_a_recipe_nets_what_it_makes_for_itself(self):
        """Coal liquefaction makes 90 heavy oil from 25: 65 net a 5 s craft; its steam from boilers."""
        r = ratio("lubricant", 10, recipes={"heavy-oil": "coal-liquefaction"})
        self.assertAlmostEqual(row(r, "heavy-oil").count, 10 / 13)
        self.assertAlmostEqual(dict(r.raw)["coal"], 10 / 13 * 2)
        steam = row(r, "steam")
        self.assertEqual(steam.machine, "boiler")
        self.assertAlmostEqual(steam.count, 10 / 13 * 10 / 60)

    def test_K24_a_wrong_call_is_a_misuse(self):
        """A rate not above 0, an unknown item, a recipe that does not make it, a loop or a bad module raise Misuse."""
        cases = [dict(item="chemical-sience-pack", rate=1.0), dict(item="iron-plate", rate=0),
                 dict(item="iron-plate", rate=-1), dict(item="iron-plate", rate=float("inf")),
                 dict(item="iron-plate", rate=1.0, mining_productivity=-1),
                 dict(item="iron-plate", rate=1.0, recipes={"iron-plate": "copper-plate"}),
                 dict(item="iron-plate", rate=1.0, recipes={"iron-plate": "nope"}),
                 dict(item="iron-plate", rate=1.0, raw=["nope"]),
                 dict(item="iron-plate", rate=1.0, modules="nope-module"),
                 dict(item="iron-plate", rate=1.0, modules="quality-module")]
        for kw in cases:
            with self.assertRaises(Misuse, msg=kw):
                ratio(**kw)
        with self.assertRaisesRegex(Misuse, "water -> water-barrel -> water"):
            ratio("water", 1.0, recipes={"water": "empty-water-barrel"})

    def test_K24_M11_a_count_fills_a_build_scripts_parameter(self):
        """machines gives every item's count, a float the script rounds; the lines print each row."""
        r = ratio("iron-gear-wheel", 2.0)
        self.assertIsInstance(r.machines["iron-gear-wheel"], float)
        self.assertAlmostEqual(r.machines["iron-gear-wheel"], 2 / 1.5)
        self.assertEqual(len(r.lines), len(r.rows))
        self.assertTrue(r.lines[0].startswith("iron-gear-wheel: 2.000/s, 1.33 x assembling-machine-2"))


if __name__ == "__main__":
    unittest.main()
