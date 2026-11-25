"""4.0.28 (Rory 11-24, Gleba): spoilage in the netlist and the circuit fixes the Gleba loops found
on the lab (C:\\fk-exp\\gleba, Factorio 2.1.25 + Space Age).

- facts.json's ``spoils``: what each item spoils into and when (read from the game);
- a machine whose ingredients or fuel spoil may drive what they spoil into (at 0/s), so a
  biochamber drives a spoilage belt; a machine with a spoilage-only net of its own keeps that item
  off its other hands;
- ``Reactor<machine=heating-tower, fuel=spoilage>``: the end of a spoilage belt;
- the filters the router works out from the netlist survive the circuit step (cleared there
  before, they never reached a built .fkp);
- a wire reads a net laid on both lanes of its belt (``net=s|s``), and a ``hold-all`` reading
  goes on the trunk, past the side-loads, where it sees the whole belt;
- ``fk catalog learn`` keeps a product's chance on 2.1 (``independent_probability``)."""
import os
import unittest
from unittest import mock

from fkcore import circuits, expand, facts, fkp, lang, learn, route, templates
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURE = os.path.join(HERE, "data", "learned", "foundry.json")

CHAMBER = """
src = Chest<requester, item=yumako, rate=2/s> @(0, 0)
fu  = Chest<requester, item=nutrients, rate=1/s> @(0, 4)
a   = Machine<entity=biochamber, recipe=yumako-processing> @(4, 0)
box = Chest<plain> @(10, 0)
bin = Chest<plain> @(4, 6)
net y: src -> a
net n: fu -> a
net m items yumako-mash, yumako-seed, spoilage: a -> box
net sp items spoilage: a -> bin
"""


def flat_of(src, cat):
    f = lang.parse(src, "t.fk")
    return elaborate(f, dict(f.modules), cat, "t")


class SpoilFactsTest(unittest.TestCase):
    def test_the_games_spoil_results(self):
        self.assertEqual(facts.spoil_result("iron-bacteria"), "iron-ore")
        self.assertEqual(facts.spoil_result("copper-bacteria"), "copper-ore")
        self.assertEqual(facts.spoil_result("nutrients"), "spoilage")
        self.assertIsNone(facts.spoil_result("pentapod-egg"))      # it vanishes (hatches)
        self.assertIsNone(facts.spoil_result("iron-plate"))        # it never spoils
        self.assertEqual(facts.spoils()["yumako-mash"], (10800, "spoilage"))   # 3 minutes


class SpoilDriverTest(unittest.TestCase):
    def setUp(self):
        p = mock.patch.dict(os.environ, {"FK_LEARNED": FIXTURE})
        p.start()
        self.addCleanup(p.stop)
        self.cat = Catalog.load()

    def test_a_chamber_drives_what_spoils_in_it(self):
        flat = flat_of(CHAMBER, self.cat)
        m = flat.machines["a/m0"]
        self.assertEqual(m.makes["spoilage"], 0.0)
        self.assertEqual(m.extra["spoils"], ["spoilage"])
        codes = {c.code for c in flat.checks}
        self.assertNotIn("cannot-carry", codes)    # before: "driver a makes no spoilage"
        self.assertNotIn("two-nets", codes)        # the spoilage-only net takes it

    def test_bacteria_spoil_into_ore(self):
        spec = templates._crafter(self.cat, "m0", "biochamber", "iron-bacteria-cultivation",
                                  "nutrients")
        self.assertEqual(spec.makes["iron-ore"], 0.0)
        self.assertEqual(sorted(spec.extra["spoils"]), ["iron-ore", "spoilage"])

    def test_spoilage_stays_off_the_product_hand(self):
        flat = flat_of(CHAMBER, self.cat)
        lay, _notes = expand.expand_factory(flat, self.cat)
        r = route.route_layout(flat, lay, self.cat)
        self.assertEqual(r.failed, {})
        hands = {e.attrs.get("net"): e.attrs.get("filter") for e in r.layout.entities.values()
                 if "inserter" in e.name and e.attrs.get("net") in ("m", "sp")}
        self.assertEqual(hands, {"m": "yumako-mash|yumako-seed", "sp": "spoilage"})
        # and the circuit step, which clears every circuit setting and writes the source's
        # again, keeps them
        out, lines, _checks = circuits.lay(flat, r.layout, self.cat)
        kept = {e.attrs.get("net"): e.attrs.get("filter") for e in out.entities.values()
                if "inserter" in e.name and e.attrs.get("net") in ("m", "sp")}
        self.assertEqual(kept, hands)

    def test_a_zero_rate_driver_solves(self):
        from fkcore import rates
        model = rates.solve(flat_of(CHAMBER, self.cat))      # KeyError before: no grant at 0/s
        self.assertAlmostEqual(model.util["a/m0"], 1.0)


class NetlistFiltersKeptTest(unittest.TestCase):
    """The router's filter on a hand off a chest of several items (2.0.76) reaches the layout the
    floorplan composes."""

    SRC = """
bq   = Chest<requester, item="engine-unit,sulfur,plastic-bar"> @(3, 3)
bsc  = Assembler<recipe=chemical-science-pack> @(14, 0)
net eng items engine-unit: bq -> bsc
"""

    def test_kept_with_no_circuit_in_the_design(self):
        cat = Catalog.load()
        flat = flat_of(self.SRC, cat)
        lay, _notes = expand.expand_factory(flat, cat)
        r = route.route_layout(flat, lay, cat)
        before = {k: e.attrs.get("filter") for k, e in r.layout.entities.items()
                  if e.attrs.get("filter")}
        self.assertTrue(before)
        out, _lines, _checks = circuits.lay(flat, r.layout, cat)
        self.assertEqual({k: e.attrs.get("filter") for k, e in out.entities.items()
                          if e.attrs.get("filter")}, before)


class HeatingTowerTest(unittest.TestCase):
    def test_a_heating_tower_burns_spoilage(self):
        spec, = templates.reactor({"machine": "heating-tower"}, Catalog.load())
        self.assertEqual(spec.prototype, "heating-tower")
        self.assertAlmostEqual(spec.needs["spoilage"], 160.0)   # 40 MW / 250 kJ
        self.assertAlmostEqual(spec.makes["heat"], 100.0)        # 40 MW at 250%

    def test_a_heating_tower_takes_any_chemical_fuel(self):
        spec, = templates.reactor({"machine": "heating-tower", "fuel": "yumako"}, Catalog.load())
        self.assertAlmostEqual(spec.needs["yumako"], 20.0)       # 40 MW / 2 MJ

    def test_a_nuclear_reactor_is_as_it_was(self):
        spec, = templates.reactor({}, Catalog.load())
        self.assertEqual(spec.prototype, "nuclear-reactor")

    def test_no_other_machine(self):
        with self.assertRaises(templates.TemplateError):
            templates.reactor({"machine": "boiler"}, Catalog.load())


class BeltReaderTest(unittest.TestCase):
    def test_a_both_lanes_net_is_read(self):
        lay = fkp.Layout("factory", "t", size=(4, 4))
        for i in range(3):
            lay.add(fkp.Entity(f"~g/s/b{i}", "transport-belt", 0.5, i + 0.5, 0,
                               {"net": "g/s|g/s"}))
        cat = Catalog.load()
        flat = flat_of("a = Chest<plain>\n", cat)
        L = circuits._Layer(flat, lay, cat)
        self.assertIsNotNone(L.reader("g/s", "lw"))          # before: None, the gate stood open


class LearnProbabilityTest(unittest.TestCase):
    def test_the_lua_reads_21s_name(self):
        lua = learn.lua_recipes(["organic"])
        self.assertIn("independent_probability", lua)


if __name__ == "__main__":
    unittest.main()
