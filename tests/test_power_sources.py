"""A source of power on the grid (SPEC part 16: Q4, Q10, Q11; NOTES "Power sources on the grid").

A generator, a solar panel, an accumulator or an energy interface is on the electric network only
when a pole supplies it, as a machine is. So ``place_poles`` takes each one in the layout as a
target, and ``check power`` reports one that no pole supplies, so a factory's only source never
stands unconnected while the check says nothing.
"""
import unittest

from fk.covers import place_poles, check_power
from fk.covers import areas as A
from fk.covers.result import UNSERVED
from fk.facts.catalog import Catalog
from tests.test_covers_power import layout, merged, codes

CAT = Catalog.load()
ASM = "assembling-machine-1"
POLE = "small-electric-pole"
GEAR = {"recipe": "iron-gear-wheel"}


class OnTheGrid(unittest.TestCase):
    def test_Q4_sources_and_stores_are_on_the_grid(self):
        for n in ("electric-energy-interface", "steam-engine", "steam-turbine", "solar-panel",
                  "accumulator", "burner-generator"):
            self.assertTrue(A.feeds_electricity(n, CAT), n)
            self.assertTrue(A.on_the_grid(n, CAT), n)

    def test_Q4_machines_draw_and_feed_nothing(self):
        self.assertTrue(A.on_the_grid(ASM, CAT))
        self.assertFalse(A.feeds_electricity(ASM, CAT))

    def test_Q4_poles_switches_boilers_and_chests_are_not_on_the_grid(self):
        for n in (POLE, "substation", "power-switch", "boiler", "wooden-chest", "stone-furnace"):
            self.assertFalse(A.on_the_grid(n, CAT), n)


class CoverReachesTheSource(unittest.TestCase):
    """The story's defect: an energy interface 19 cells from an assembler got no pole."""

    def setUp(self):
        self.lay = layout(("power", "electric-energy-interface", 1, 1),
                          ("m", ASM, 20, 0, GEAR))

    def test_Q4_the_cover_serves_the_source_and_the_machine(self):
        c = place_poles(self.lay, catalog=CAT)
        self.assertEqual(set(c.served), {"power", "m"})
        self.assertEqual(len(c.networks), 1)
        self.assertEqual(c.findings, ())

    def test_Q6_the_source_and_the_machine_are_one_network(self):
        c = place_poles(self.lay, catalog=CAT)
        self.assertEqual(check_power(merged(self.lay, c), catalog=CAT), ())

    def test_Q4_a_source_named_in_targets_is_served(self):
        c = place_poles(self.lay, ["power"], catalog=CAT)
        self.assertEqual(c.served, ("power",))

    def test_Q4_a_source_left_out_of_targets_is_not(self):
        c = place_poles(self.lay, ["m"], catalog=CAT)
        self.assertEqual(c.served, ("m",))


class CheckReportsTheSource(unittest.TestCase):
    def test_Q11_a_source_no_pole_supplies_is_unserved(self):
        lay = layout(("power", "electric-energy-interface", 1, 1), ("m", ASM, 20, 0, GEAR),
                     ("p", POLE, 18, 0))
        found = check_power(lay, catalog=CAT)
        self.assertEqual(codes(found), [(UNSERVED, "power")])
        self.assertIn("source of power", found[0].text())

    def test_Q11_a_supplied_source_is_no_finding(self):
        lay = layout(("power", "electric-energy-interface", 1, 1), ("m", ASM, 6, 0, GEAR),
                     ("p", POLE, 3, 1))
        self.assertEqual(check_power(lay, catalog=CAT), ())

    def test_Q11_steam_engines_solar_panels_and_accumulators_are_reported_alike(self):
        lay = layout(("e", "steam-engine", 0, 0), ("s", "solar-panel", 10, 0),
                     ("a", "accumulator", 20, 0))
        self.assertEqual(sorted(w for _c, w in codes(check_power(lay, catalog=CAT), UNSERVED)),
                         ["a", "e", "s"])

    def test_Q10_a_layout_with_no_source_gets_no_new_finding(self):
        lay = layout(("m", ASM, 0, 0, GEAR), ("p", POLE, 2, 0))
        self.assertEqual(check_power(lay, catalog=CAT), ())


if __name__ == "__main__":
    unittest.main()
