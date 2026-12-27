"""The game's facts as data (SPEC F2, Q9, G6, N5, C3), through ``fk.facts``: the catalog, the facts
file, the rates of belts, inserters and pumps, reaches and areas, inserter arms and quality.

The measured fluid-box cases are what the game reported for entities on a lab surface
(LuaFluidBox.get_pipe_connections, 2.0.77)."""
import copy
import unittest

from fk.facts import arms, facts, quality, rates
from fk.facts.catalog import Catalog

CAT = Catalog.load()


def setUpModule():
    """F2: these tests read inserter hands, so the force is stated (research none)."""
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


def tile(v):
    return int(v // 1)


def with_rows(**changes):
    """A catalog whose rows ``name`` carry ``changes[name]`` (a dict of fields) on top of the game's."""
    data = {"version": CAT.version, "entities": [], "recipes": list(CAT.recipes())}
    for name, row in CAT._entities.items():
        r = copy.deepcopy(row)
        r.update(changes.get(name.replace("-", "_"), {}))
        data["entities"].append(r)
    return Catalog.from_dict(data)


class FileTest(unittest.TestCase):
    def test_C3_the_facts_were_read_from_the_supported_game(self):
        """The facts file is a read of Factorio 2.1 with its mods, holding each table the toolkit asks."""
        f = facts.load()
        self.assertTrue(str(f["version"]).startswith("2.1"))
        self.assertIn("base", f["mods"])
        for key in ("entities", "resources", "fuels", "modules", "fluids", "recipes",
                    "steam_per_s", "heat_w", "circuit", "signals", "never_transmit"):
            self.assertIn(key, f)
        self.assertIs(facts.load(), f)                       # read once

    def test_C3_every_catalog_entity_has_facts(self):
        """The catalog and the facts file name the same entities."""
        self.assertEqual(set(CAT._entities), set(facts.load()["entities"]))

    def test_C3_an_unknown_name_has_no_facts(self):
        """A name the game lacks reads as empty or None, and the catalog raises KeyError."""
        self.assertEqual(facts.entity("no-such-thing"), {})
        self.assertIsNone(facts.energy_w("no-such-thing"))
        self.assertIsNone(facts.mining_time("no-such-ore"))
        self.assertIsNone(facts.fuel_value("no-such-fuel"))
        with self.assertRaises(KeyError):
            CAT.entity("no-such-thing")
        self.assertFalse(CAT.has_entity("no-such-thing"))


class GameFactsTest(unittest.TestCase):
    def test_C3_energy_burners_and_fuels(self):
        """Energy use and fuel values are the game's: a stone furnace 90 kW, coal 4 MJ."""
        self.assertEqual(facts.energy_w("stone-furnace"), 90000)
        self.assertEqual(facts.energy_w("assembling-machine-2"), 150000)
        self.assertTrue(facts.is_burner("burner-mining-drill"))
        self.assertFalse(facts.is_burner("electric-mining-drill"))
        self.assertIn("biochamber", facts.burns("nutrients"))
        self.assertNotIn("biochamber", facts.burns("chemical"))
        self.assertEqual(facts.fuel_value("coal"), 4e6)
        self.assertEqual(facts.fuels("chemical")["solid-fuel"], 12e6)

    def test_C3_steam_and_heat(self):
        """A boiler makes 60 steam/s, an engine takes 30, a reactor gives 40 MW."""
        steam = facts.steam_per_s()
        self.assertEqual((steam["boiler"], steam["steam-engine"], steam["steam-turbine"]),
                         (60.0, 30.0, 60.0))
        water = facts.water_per_s()                     # a unit of water is ten of steam
        self.assertEqual(set(water), {"boiler", "heat-exchanger"})
        self.assertAlmostEqual(water["boiler"], 6.0)
        self.assertAlmostEqual(water["heat-exchanger"], 10.309, places=3)
        self.assertEqual(facts.heat_w()["nuclear-reactor"], 40e6)

    def test_C3_mining(self):
        """Mining times, categories and the fluid uranium ore needs come from the game."""
        self.assertEqual(facts.mining_time("uranium-ore"), 2.0)
        self.assertNotIn("crude-oil", facts.solid_resources())
        self.assertTrue(facts.mines("electric-mining-drill", "iron-ore"))
        self.assertFalse(facts.mines("electric-mining-drill", "tungsten-ore"))
        self.assertTrue(facts.mines("big-mining-drill", "tungsten-ore"))
        self.assertEqual(facts.required_fluid("uranium-ore")[0], "sulfuric-acid")
        self.assertIsNone(facts.required_fluid("iron-ore"))

    def test_C3_modules_and_productivity(self):
        """Module effects and slots, and which recipes take productivity."""
        self.assertEqual(facts.module_effects()["speed-module-3"], (0.5, 0.0))
        self.assertEqual(facts.module_slots()["assembling-machine-3"], 4)
        self.assertNotIn("assembling-machine-1", facts.module_slots())
        self.assertIn("iron-plate", facts.productive())
        self.assertNotIn("iron-chest", facts.productive())

    def test_C3_signals_by_type(self):
        """Every signal that can go on a wire, by type; each/everything/anything are never sent."""
        sig = facts.signals()
        self.assertIn("iron-plate", sig["item"])
        self.assertIn("water", sig["fluid"])
        self.assertIn("signal-A", sig["virtual"])
        for name in ("signal-everything", "signal-anything", "signal-each"):
            self.assertIn(name, facts.never_sent())
            self.assertNotIn(name, sig["virtual"])
        for name, kind in (("signal-A", "virtual"), ("signal-each", "virtual"), ("water", "fluid"),
                           ("iron-plate", "item"), ("basic-oil-processing", "recipe"),
                           ("legendary", "quality"), ("no-such-thing", "item")):
            self.assertEqual(facts.signal_type(name), kind, name)

    def test_C3_electric_consumers(self):
        """What draws from the grid is the game's word: not a power switch, an accumulator or a burner."""
        self.assertTrue(CAT.is_electric("programmable-speaker"))
        for name in ("power-switch", "accumulator", "solar-panel", "stone-furnace"):
            self.assertFalse(CAT.is_electric(name), name)


class RatesTest(unittest.TestCase):
    def test_F2_belt_rates_are_the_games(self):
        """A lane carries belt_speed x 240 items/s: 7.5, 15, 22.5 and 30 for the four belts."""
        for name, lane in (("transport-belt", 7.5), ("fast-transport-belt", 15.0),
                           ("express-transport-belt", 22.5), ("turbo-transport-belt", 30.0)):
            self.assertAlmostEqual(rates.belt_lane_rate(name), lane, msg=name)
            self.assertAlmostEqual(CAT.belt_throughput(name), 2 * lane, msg=name)
        self.assertAlmostEqual(rates.belt_lane_rate("fast-underground-belt"), 15.0)

    def test_F2_belt_rates_follow_the_data(self):
        """A catalog with another belt_speed gives another rate: the figure is read, not written in."""
        cat = with_rows(transport_belt={"belt_speed": 0.0625})
        self.assertAlmostEqual(rates.belt_lane_rate("transport-belt", cat), 15.0)

    def test_F2_inserter_rates_from_rotation_speed(self):
        """An inserter swings in 2 x floor(turn / rotation_speed) ticks; its hand and the stack bonus count."""
        self.assertEqual(CAT.entity("inserter")["rotation_speed"], 0.014)
        self.assertAlmostEqual(rates.inserter_rate("inserter"), 60 / 70)
        self.assertAlmostEqual(rates.inserter_rate("fast-inserter"), 2.5)
        self.assertAlmostEqual(rates.inserter_rate("fast-inserter", turn=0.25), 5.0)
        self.assertAlmostEqual(rates.inserter_rate("fast-inserter", hand=3), 7.5)
        self.assertAlmostEqual(rates.inserter_rate("bulk-inserter", hand=3, bulk_hand=2), 5.0)
        self.assertAlmostEqual(rates.inserter_rate("stack-inserter"), 12.5)       # its own +4
        self.assertLess(rates.inserter_rate("fast-inserter", hand=3, onto_belt=True), 7.5)

    def test_F2_inserter_rates_follow_the_data(self):
        """Another rotation_speed in the catalog gives the rate that speed swings at."""
        cat = with_rows(inserter={"rotation_speed": 0.028})
        self.assertAlmostEqual(rates.inserter_rate("inserter", cat=cat), 60 / 34)

    def test_F2_pump_rates_are_the_games(self):
        """A pump and an offshore pump move 1200 fluid/s (pumping_speed 20 a tick); a pipe has none."""
        self.assertEqual(rates.pump_rate("pump"), 1200.0)
        self.assertEqual(rates.pump_rate("offshore-pump"), 1200.0)
        with self.assertRaises(NotImplementedError):
            rates.pump_rate("pipe")

    def test_F2_a_pump_rate_in_the_catalog_is_taken(self):
        """A catalog row's pumping_speed comes before the table."""
        cat = with_rows(pump={"pumping_speed": 10})
        self.assertEqual(rates.pump_rate("pump", cat), 600.0)

    def test_Q9_reaches_and_areas_come_from_the_data(self):
        """Wire reaches, supply, logistic, construction and beacon areas are the game's figures."""
        self.assertEqual(rates.wire_reach(), 9.0)
        self.assertEqual(rates.wire_reach("big-electric-pole"), 32.0)
        self.assertEqual(rates.wire_reach("medium-electric-pole"), 9.0)
        self.assertEqual(rates.supply_area("medium-electric-pole"), 3.5)
        self.assertEqual(rates.supply_area("substation"), 9.0)
        self.assertEqual((rates.logistic_radius(), rates.construction_radius()), (25.0, 55.0))
        self.assertEqual(rates.beacon_effect_area(), 3.0)
        self.assertEqual(CAT.circuit_reach("power-switch"), 10.0)
        self.assertEqual(CAT.circuit_reach("pipe"), 9.0)          # no connector: the usual

    def test_Q9_a_reach_follows_the_data(self):
        """A catalog with another pole reach gives another reach."""
        cat = with_rows(big_electric_pole={"max_wire_distance": 40.0})
        self.assertEqual(rates.wire_reach("big-electric-pole", cat), 40.0)


class FluidBoxTest(unittest.TestCase):
    MEASURED = {
        ("chemical-plant", 758.5, 420.5, 4): [
            [("input", (759.5, 419.5), (760.5, 419.5))], [("input", (759.5, 421.5), (760.5, 421.5))],
            [("output", (757.5, 419.5), (756.5, 419.5))],
            [("output", (757.5, 421.5), (756.5, 421.5))]],
        ("oil-refinery", 766.5, 428.5, 8): [
            [("input", (767.5, 426.5), (767.5, 425.5))], [("input", (765.5, 426.5), (765.5, 425.5))],
            [("output", (768.5, 430.5), (768.5, 431.5))], [("output", (766.5, 430.5), (766.5, 431.5))],
            [("output", (764.5, 430.5), (764.5, 431.5))]],
        ("boiler", 759, 452.5, 4): [
            [("input-output", (758.5, 451.5), (758.5, 450.5)),
             ("input-output", (758.5, 453.5), (758.5, 454.5))],
            [("output", (759.5, 452.5), (760.5, 452.5))]],
        ("pump", 759, 476.5, 4): [[("input", (758.5, 476.5), (757.5, 476.5))],
                                  [("output", (759.5, 476.5), (760.5, 476.5))]],
        ("offshore-pump", 774.5, 524.5, 12): [[("output", (774.5, 524.5), (775.5, 524.5))]],
        ("pumpjack", 766.5, 532.5, 8): [[("output", (765.5, 533.5), (765.5, 534.5))]],
    }

    def test_G6_the_measured_connections(self):
        """Each pipe connection's tile and target, worked out from centre and direction, match the game's."""
        for (name, x, y, d), boxes in self.MEASURED.items():
            got = CAT.fluid_boxes_at(name, x, y, d)
            self.assertEqual(len(got), len(boxes), name)
            for b, want in zip(got, boxes):
                self.assertEqual(len(b.conns), len(want), name)
                for c, (flow, pos, target) in zip(b.conns, want):
                    self.assertEqual((c.flow, c.tile, c.target),
                                     (flow, (tile(pos[0]), tile(pos[1])),
                                      (tile(target[0]), tile(target[1]))), (name, d))

    def test_N5_a_pump_ends_two_nets(self):
        """A pump's box is two ends, input then output, each a box of its own."""
        a, b = CAT.fluid_boxes_at("pump", 0.5, 1, 0)
        self.assertEqual((a.production, b.production), ("input", "output"))
        self.assertEqual((a.conns[0].target, b.conns[0].target), ((0, 2), (0, -1)))

    def test_G6_the_recipe_makes_the_boxes_live(self):
        """A recipe sets which boxes are live and their fluid; an assembler 2 has none without one."""
        water, gas = CAT.fluid_boxes_at("chemical-plant", 1.5, 1.5, 0, "sulfur")
        self.assertEqual((water.fluid, [c.target for c in water.conns]), ("water", [(0, -1)]))
        self.assertEqual((gas.fluid, [c.target for c in gas.conns]), ("petroleum-gas", [(2, -1)]))
        (plastic,) = CAT.fluid_boxes_at("chemical-plant", 1.5, 1.5, 0, "plastic-bar")
        self.assertEqual(len(plastic.conns), 2)       # one fluid on a side: both inputs, one box
        self.assertEqual(len(CAT.fluid_boxes_at("chemical-plant", 1.5, 1.5, 0)), 4)
        self.assertEqual(CAT.fluid_boxes_at("assembling-machine-2", 1.5, 1.5, 0), [])
        (conc,) = CAT.fluid_boxes_at("assembling-machine-2", 1.5, 1.5, 0, "concrete")
        self.assertEqual(conc.fluid, "water")

    def test_G6_a_drill_has_a_fluid_box_only_on_ore_that_needs_one(self):
        """An electric drill's box is live with sulfuric acid on uranium ore and absent on iron ore."""
        (b,) = CAT.fluid_boxes_at("electric-mining-drill", 0.5, 0.5, 0, resource="uranium-ore")
        self.assertEqual(b.fluid, "sulfuric-acid")
        self.assertEqual(CAT.fluid_boxes_at("electric-mining-drill", 0.5, 0.5, 0,
                                            resource="iron-ore"), [])

    def test_G6_pipe_to_ground_and_the_offshore_pumps_water(self):
        """An underground pipe's far connection reaches 10; an offshore pump needs its 3x2 of water."""
        (b,) = CAT.fluid_boxes_at("pipe-to-ground", 0.5, 0.5, 12)
        normal, under = b.conns
        self.assertEqual((normal.dir, normal.target, under.type, under.dir, under.reach),
                         (12, (-1, 0), "underground", 4, 10))
        self.assertEqual(sorted(CAT.water_tiles("offshore-pump", 10.5, 10.5, 0)),
                         [(9, 8), (9, 9), (10, 8), (10, 9), (11, 8), (11, 9)])


class ArmsTest(unittest.TestCase):
    def test_G6_an_inserters_pickup_and_drop_from_its_cell_and_direction(self):
        """Pickup is reach tiles ahead, drop as far behind: 1 for an inserter, 2 for a long-handed one."""
        self.assertEqual(arms.tiles("inserter", 0, {}, (5, 5)), ((5, 4), (5, 6)))
        self.assertEqual(arms.tiles("long-handed-inserter", 4, {}, (5, 5)), ((7, 5), (3, 5)))
        self.assertIsNone(arms.tiles("inserter", 2, {}, (5, 5)))
        self.assertEqual(facts.inserter_reach()["long-handed-inserter"], 2)
        for n in ("inserter", "fast-inserter", "bulk-inserter", "stack-inserter", "burner-inserter"):
            self.assertEqual(facts.inserter_reach()[n], 1, n)

    def test_G6_own_vectors_and_their_turn(self):
        """pick=/drop= vectors replace the default; a corner swing is a quarter turn, straight a half."""
        self.assertEqual(arms.tiles("inserter", 0, {"pick": "1,0", "drop": "0,1"}, (0, 0)),
                         ((1, 0), (0, 1)))
        self.assertEqual(arms.canon("inserter", 0, (0, -1), (0, 1)), {})
        self.assertEqual(arms.turn((0, -1), (0, 1)), 0.5)
        self.assertEqual(arms.turn((1, 0), (0, 1)), 0.25)
        self.assertIsNone(arms.of(packed=False))                 # the base game: no custom vectors


class QualityTest(unittest.TestCase):
    def test_C3_quality_from_the_games_table(self):
        """Machine speed and module effects at a quality are the game's; a key carries its quality."""
        self.assertEqual(quality.names(), ["normal", "uncommon", "rare", "epic", "legendary"])
        self.assertEqual(quality.machine_speed("assembling-machine-3@legendary"), 3.125)
        self.assertEqual(quality.module_effects("quality-module-3@legendary"),
                         {"quality": 0.0625, "speed": -0.05})
        self.assertEqual(quality.key("iron-plate", "rare"), "iron-plate@rare")
        self.assertEqual(quality.canon("iron-plate@normal"), "iron-plate")
        with self.assertRaises(quality.QualityError):
            quality.canon("iron-plate@shiny")
        roll = quality.roll("normal", 0.1)
        self.assertAlmostEqual(sum(roll.values()), 1.0)
        self.assertAlmostEqual(roll["normal"], 0.9)
        self.assertEqual(quality.roll("normal", 0.1, top="normal"), {"normal": 1.0})


if __name__ == "__main__":
    unittest.main()
