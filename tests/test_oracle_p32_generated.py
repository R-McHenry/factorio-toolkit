"""What the oracle generated for a measurement (O2; the owner on proposal 14, 2026-12-13: "Makes
sense for the orcale, though it could raise some report about what items it generated").

The oracle's stand-in ground under drills, what each supplied driver end gave, the ingredients a
machine got freely, and the research, as ``Measurement.generated`` rows and report lines. Fakes,
no game.
"""
import unittest
from types import SimpleNamespace

from fk.design.model import CONSUMER, DRIVER
from fk.oracle import oracle as O


class Cat:
    def kind(self, name):
        return "mining-drill" if "drill" in name else "chest"


def placement(ground_from="stand-in"):
    things = {"d1": SimpleNamespace(name="electric-mining-drill", attrs={"resource": "iron-ore"}),
              "d2": SimpleNamespace(name="electric-mining-drill", attrs={"resource": "iron-ore"}),
              "k": SimpleNamespace(name="iron-chest", attrs={})}
    ground = tuple(("iron-ore", x, y, 10_000_000) for x in range(3) for y in range(6))
    conns = {
        "s0": O.Connection("s0", "s0", DRIVER, "chest", mode="top",
                           acc={"iron-plate": 450}),
        "s1": O.Connection("s1", "s1", DRIVER, "fluid", mode="meter", acc={"water": 1200.0}),
        "k0": O.Connection("k0", "k0", CONSUMER, "chest", mode="cap", acc={"iron-plate": 300}),
        "a1": O.Connection("a1", "a1.take", CONSUMER, "machine", key="a1/m/m",
                           gen={"coal": 24}),
        "a1b": O.Connection("a1b", "a1.take", DRIVER, "machine", key="a1/m/m",
                            gen={"coal": 6}),
    }
    return SimpleNamespace(ground=ground, ground_from=ground_from, things=things,
                           connections=conns)


class Generated(unittest.TestCase):
    def rows(self, p=None):
        return O.Oracle._generated(SimpleNamespace(catalog=Cat()), p or placement(), 60.0)

    def test_O2_the_stand_in_ground_is_reported_by_resource_with_its_drills(self):
        g = [r for r in self.rows() if r.kind == "ground"]
        self.assertEqual(g, [O.Generated("ground", "stand-in, under 2 drills", "iron-ore",
                                         18.0, 10_000_000.0)])
        t = [r for r in self.rows(placement("terrain")) if r.kind == "ground"]
        self.assertTrue(t[0].where.startswith("terrain"))

    def test_O2_each_supplied_driver_end_by_item_and_amount(self):
        s = {(r.where, r.item): (r.amount, r.rate) for r in self.rows() if r.kind == "supply"}
        self.assertEqual(s, {("s0", "iron-plate"): (450.0, 7.5), ("s1", "water"): (1200.0, 20.0)})

    def test_O2_free_ingredients_by_machine_and_item(self):
        f = [r for r in self.rows() if r.kind == "free"]
        self.assertEqual(f, [O.Generated("free", "a1/m/m", "coal", 30.0, 0.5)])

    def test_O2_a_consumers_sink_is_not_generated(self):
        self.assertNotIn("k0", [r.where for r in self.rows()])

    def test_O2_research_rows_name_the_force_and_the_labs_technology(self):
        self.assertEqual(O.research_rows("none"), (O.Generated("research", "force", "none"),))
        self.assertEqual(O.research_rows("all", "automation")[1],
                         O.Generated("research", "labs", "automation"))

    def test_O2_the_report_lines(self):
        lines = O.generated_lines(self.rows() + O.research_rows("none", "automation"))
        self.assertIn("generated: ground iron-ore on 18 cells, 1e+07 each (stand-in, under 2 "
                      "drills)", lines)
        self.assertIn("generated: supply at s0: iron-plate 7.500/s (450 in the window)", lines)
        self.assertIn("generated: free coal into a1/m/m: 0.500/s (30 in the window)", lines)
        self.assertIn("generated: research none (the force's stated research)", lines)
        self.assertTrue(any("automation started for the labs" in ln for ln in lines))

    def test_O2_a_measurement_carries_them_and_the_corpus_prints_them(self):
        m = O.Measurement(generated=O.research_rows("none"))
        self.assertEqual(m.generated_lines, ("generated: research none (the force's stated "
                                             "research)",))


if __name__ == "__main__":
    unittest.main()
