"""What modules and beacons make of a machine (SPEC A2, K24, Q14; ``fk.facts.work``), against what
the game said of 240 random machines (``tests/data/work.json``, ``tools/measure_work.py``)."""
import json
import os
import unittest

from fk import api
from fk.asks import nominal
from fk.facts import quality
from fk.facts.catalog import Catalog
from fk.facts.work import beacon_share, beacon_strength, machine_work
from fk.geom import Node
from fk.layout import Layout
from fk.ratio import ratio
from fk.report import Misuse

CAT = Catalog.load()
with open(os.path.join(os.path.dirname(__file__), "data", "work.json"), encoding="utf-8") as f:
    MEASURED = json.load(f)["set_ups"]


def rates(name, attrs, beacons=()):
    """The nominal rates of one machine with beacons touching it, in a layout."""
    lay = Layout(name="t", node=Node("t"))
    e = lay.entity("m", name, 0, 0, None, attrs)
    w, _h = CAT.size(name)
    near = [lay.entity(f"b{i}", "beacon", w + 1 + 3 * i, 0, None, a) for i, a in enumerate(beacons)]
    return nominal.machine_rates(lay.with_entities(add=[e, *near]), e, CAT)


class Measured(unittest.TestCase):
    def test_A2_the_games_own_figures_of_240_random_machines(self):
        """A2: speed, productivity, energy use and quality chance of every measured set-up: machines
        and beacons of every quality, up to 12 beacons, some of them empty."""
        self.assertGreaterEqual(len(MEASURED), 240)
        for c in MEASURED:
            w = machine_work(c["machine"], c["recipe"], modules=c["modules"], beacons=c["beacons"])
            speed, prod, cons, chance, _n = c["game"]
            with self.subTest(**{k: c[k] for k in ("machine", "recipe", "modules", "beacons")}):
                self.assertAlmostEqual(w.speed, speed, delta=0.001)
                self.assertAlmostEqual(w.productivity, prod, delta=0.0001)
                self.assertAlmostEqual(w.consumption - 1, cons, delta=0.0002)
                self.assertAlmostEqual(w.quality, chance, delta=0.0002)


class Beacons(unittest.TestCase):
    def test_A2_a_beacons_quality_adds_to_its_strength(self):
        """A2: 1.5 for a normal beacon, 0.2 more a level, 2.5 for a legendary one."""
        self.assertEqual(beacon_strength(), 1.5)
        self.assertAlmostEqual(beacon_strength("beacon@rare"), 1.9)
        self.assertAlmostEqual(beacon_strength("beacon@legendary"), 2.5)

    def test_A2_a_beacon_with_no_module_counts_among_those_that_share(self):
        """A2: a second beacon, empty, takes the first one's share from 1 to 0.7071."""
        full = {"modules": "speed-module|speed-module"}
        one = rates("assembling-machine-2", {"recipe": "iron-gear-wheel"}, [full])
        lay_two = Layout(name="t", node=Node("t"))
        e = lay_two.entity("m", "assembling-machine-2", 0, 0, None, {"recipe": "iron-gear-wheel"})
        a = lay_two.entity("a", "beacon", 3, 0, None, full)
        b = lay_two.entity("b", "beacon", -3, 0)
        two = nominal.machine_rates(lay_two.with_entities(add=[e, a, b]), e, CAT)
        self.assertAlmostEqual(one["iron-gear-wheel"], 1.5 * 1.6)
        self.assertAlmostEqual(two["iron-gear-wheel"], 1.5 * (1 + 0.6 * beacon_share(2)))

    def test_A2_a_beacon_of_a_quality_in_a_layout(self):
        """A2: a legendary beacon of two speed modules gives +100%, its quality read off the layout."""
        r = rates("assembling-machine-2", {"recipe": "iron-gear-wheel"},
                  [{"modules": "speed-module|speed-module", "quality": "legendary"}])
        self.assertAlmostEqual(r["iron-gear-wheel"], 1.5 * 2.0)

    def test_A2_beacons_pass_on_the_quality_penalty_of_speed_modules(self):
        """A2: four quality modules roll less where a beacon of speed modules reaches the machine."""
        mods = ["quality-module"] * 4
        plain = machine_work("assembling-machine-3", "iron-gear-wheel", modules=mods)
        near = machine_work("assembling-machine-3", "iron-gear-wheel", modules=mods,
                            beacons=[("beacon", ["speed-module"] * 2)])
        self.assertAlmostEqual(plain.quality, 0.04)
        self.assertAlmostEqual(near.quality, 0.04 - 1.5 * 0.02)


class Machines(unittest.TestCase):
    def test_A2_a_machines_own_productivity_counts_where_no_module_may(self):
        """A2: an electromagnetic plant makes half as many speed modules again (measured: 28 done in
        a minute that has room for 20 crafts), though the recipe takes no productivity module."""
        r = rates("electromagnetic-plant", {"recipe": "speed-module"})
        self.assertAlmostEqual(r["speed-module"], 2 / 15 * 1.5)
        self.assertAlmostEqual(r["advanced-circuit"], -5 * 2 / 15)

    def test_A2_productivity_adds_nothing_to_what_a_recipe_gives_back(self):
        """A2: kovarex gives 41 U-235 for 40: +8% is 8% of one, and nothing of the 2 U-238."""
        r = rates("centrifuge", {"recipe": "kovarex-enrichment-process",
                                 "modules": "productivity-module|productivity-module"})
        crafts = 0.9 / 60
        self.assertAlmostEqual(r["uranium-235"], crafts * (1 + 0.08))
        self.assertAlmostEqual(r["uranium-238"], crafts * (2 - 5))

    def test_A2_a_better_drill_mines_no_faster(self):
        """A2: a legendary electric drill digs 0.5 a second as a normal one does (measured)."""
        for q in ("normal", "legendary"):
            self.assertAlmostEqual(rates("electric-mining-drill",
                                         {"resource": "iron-ore", "quality": q})["iron-ore"], 0.5)
        self.assertEqual(quality.machine_speed("big-mining-drill@epic", 2.5), 2.5)

    def test_A2_quality_modules_work_in_a_drill(self):
        """A2: three quality modules in a drill: 3% of the ore comes out better (measured with
        legendary ones: 7 of 32 ores)."""
        r = rates("electric-mining-drill", {"resource": "iron-ore",
                                            "modules": "quality-module|quality-module|quality-module"})
        total = sum(r.values())
        self.assertAlmostEqual(total, 0.5 * 0.85)
        self.assertAlmostEqual(r["iron-ore"] / total, 0.97)
        self.assertAlmostEqual(r["iron-ore@uncommon"] / total, 0.027)

    def test_A2_power_and_the_silo(self):
        """A2: what a machine draws: an assembler 3 375 kW and 12.5 kW drain, the first 3.8 times
        with four speed modules 3; the silo 258 kW while it makes parts (measured)."""
        self.assertAlmostEqual(machine_work("assembling-machine-3").power_w, 387500)
        four = machine_work("assembling-machine-3", modules=["speed-module-3"] * 4)
        self.assertAlmostEqual(four.power_w, 375000 * 3.8 + 12500)
        self.assertAlmostEqual(machine_work("rocket-silo", "rocket-part").power_w, 258333.333)
        self.assertEqual(machine_work("stone-furnace").power_w, 0)
        self.assertAlmostEqual(machine_work("stone-furnace").fuel_w, 90000)


class Ratio(unittest.TestCase):
    def test_K24_beacons_round_every_machine_of_a_kind(self):
        """K24: eight beacons of speed modules 3 round each foundry, by its machine name."""
        r = ratio("steel-plate", 1.0, machines={"steel-plate": "electric-furnace"},
                  beacons={"electric-furnace": (8, "speed-module-3")}, raw=["iron-plate"])
        speed = 2 * (1 + 8 * 2 * 0.5 * 1.5 * beacon_share(8))
        self.assertAlmostEqual(r.rows[0].count, 1 / (speed / 16))

    def test_K24_a_machines_own_productivity(self):
        """K24: a foundry gives half as much again of what it casts with no module in it."""
        r = ratio("steel-plate", 1.0, recipes={"steel-plate": "casting-steel"}, raw=["molten-iron"])
        self.assertAlmostEqual(dict(r.raw)["molten-iron"], 30 / 1.5)

    def test_K24_beacons_that_cannot_be(self):
        """K24: a module no beacon takes, a thing that is no beacon and an unknown machine name
        what is wrong."""
        for spec, word in (((8, "productivity-module"), "goes in no beacon"),
                           ((8, "speed-module", "inserter"), "not a beacon"),
                           ("speed-module", "count, modules"),
                           ({"fundry": (8, "speed-module")}, "no machine or recipe")):
            with self.subTest(spec=spec), self.assertRaises(Misuse) as e:
                ratio("iron-gear-wheel", 1.0, beacons=spec)
            self.assertIn(word, str(e.exception))


class Facts(unittest.TestCase):
    def test_F2_a_script_gets_a_copy_of_the_facts(self):
        """F2: ``game_facts()`` is the data set's facts; a change to it changes nothing."""
        a = api.game_facts()
        a["entities"]["beacon"]["module_slots"] = 99
        self.assertEqual(api.game_facts()["entities"]["beacon"]["module_slots"], 2)
        self.assertIn("crafting", a["character"]["crafting_categories"])

    def test_F4_what_a_technology_opens_beside_recipes(self):
        """F4: the qualities a technology unlocks and the productivity it adds to a recipe."""
        t = api.technologies()
        self.assertEqual(t["quality-module"].qualities, ("uncommon", "rare"))
        self.assertEqual(t["legendary-quality"].qualities, ("legendary",))
        self.assertEqual(t["processing-unit-productivity"].recipe_productivity, {"processing-unit": 0.1})


if __name__ == "__main__":
    unittest.main()
