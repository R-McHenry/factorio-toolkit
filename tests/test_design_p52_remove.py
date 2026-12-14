"""Card 0035: `fk.api.remove_net`, `fk.api.remove_instance` (B12) and the three quality facts
(`quality_roll`, `qualities`, `module_effects`). No game."""
import os
import unittest

from fk import api

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "corpus", "hourglass-8to8", "design.fk")


class Remove(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = api.elaborate(SRC)

    def test_B12_B19_remove_net_takes_the_net_away_and_leaves_the_design_given(self):
        d = api.remove_net(self.d, "plates")
        self.assertNotIn("plates", d.nets)
        self.assertNotIn("plates", d.layout.nets)
        self.assertIn("plates", self.d.nets)                      # B19
        self.assertEqual(set(d.ports), set(self.d.ports))       # the ports it met stay

    def test_B12_B16_a_name_that_is_not_there_is_misuse(self):
        with self.assertRaises(api.Misuse):
            api.remove_net(self.d, "nope")
        with self.assertRaises(api.Misuse):
            api.remove_instance(self.d, "nope")

    def test_B12_a_chest_added_and_removed_leaves_the_design_as_it_was(self):
        d = api.add_instance(self.d, "spare", "Chest", {"entity": "iron-chest"}, at=(18, 4))
        d = api.alter(d, "spare.fill", items=(("iron-plate",),))
        d = api.add_connection(d, "plates", "spare.fill", "consumer")
        d = api.remove_instance(d, "spare")
        self.assertEqual(sorted(d.instances), sorted(self.d.instances))
        self.assertEqual(sorted(d.ports), sorted(self.d.ports))
        self.assertEqual(sorted(d.layout.entities), sorted(self.d.layout.entities))
        self.assertEqual([c.port for c in d.nets["plates"].connections],
                         [c.port for c in self.d.nets["plates"].connections])

    def test_B12_a_net_an_instance_empties_stays_standing(self):
        d = api.add_instance(self.d, "q", "Chest", {"entity": "iron-chest"}, at=(18, 4))
        d = api.alter(d, "q.take", items=(("iron-plate",),))
        d = api.add_net(d, "lone", ("q.take",), ())
        d = api.remove_instance(d, "q")
        self.assertEqual(d.nets["lone"].connections, ())
        self.assertNotIn("lone", api.remove_net(d, "lone").nets)

    def test_B12_removing_a_source_takes_its_connection_out_of_the_net(self):
        d = api.remove_instance(self.d, "p0")
        ports = [c.port for c in d.nets["plates"].connections]
        self.assertNotIn("p0.take", ports)
        self.assertEqual(len(ports), 15)
        self.assertFalse([k for k in d.layout.entities if k.startswith("p0/")])


class QualityFacts(unittest.TestCase):
    def test_the_roll_is_cores(self):
        r = api.quality_roll("normal", 0.1)
        self.assertAlmostEqual(r["normal"], 0.9)
        self.assertAlmostEqual(r["uncommon"], 0.09)
        self.assertAlmostEqual(sum(r.values()), 1.0)
        self.assertEqual(api.quality_roll("normal", 0.1, top="uncommon"),
                         {"normal": 0.9, "uncommon": 0.1} | {})

    def test_qualities_lowest_first_with_the_chain(self):
        q = api.qualities()
        self.assertEqual(list(q)[:2], ["normal", "uncommon"])
        self.assertEqual(list(q)[-1], "legendary")
        self.assertEqual(q["normal"]["next"], "uncommon")
        self.assertAlmostEqual(q["normal"]["chain_probability"], 0.1)

    def test_module_effects_at_a_quality(self):
        self.assertAlmostEqual(api.module_effects("quality-module-3")["quality"], 0.025)
        self.assertAlmostEqual(api.module_effects("quality-module-3@legendary")["quality"], 0.0625)
        self.assertEqual(api.module_effects("no-such-module"), {})


if __name__ == "__main__":
    unittest.main()
