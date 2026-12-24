"""An item a machine takes and makes in one recipe (A2, M41): kovarex enrichment's uranium-235, coal liquefaction's heavy oil.
Each side of the machine has its whole figure, and each fluid box is the one of its side."""
import os
import tempfile
import unittest

from fk.asks import nominal
from fk.asks import step as asks_step
from fk.design import elaborate
from fk.facts.catalog import Catalog
from fk.judge import carriers
from fk.router.search import connect

SRC = '''
module Centrifuge box (-1, -1) (1, 1) {
  m = Literal<file="ents/crafter.ent", entity=centrifuge, recipe=kovarex-enrichment-process> @(0, 0)
  port feed: in @cells box (-1, -1) (1, 1)
  port made: out uranium-235 @cells box (-1, -1) (1, 1)
}
module One box (-3, -3) (3, 3) {
  m = Centrifuge @(0, 0)
  port u: in uranium-235 @(-3, 0, w)
  port more: out uranium-235 @(3, 0, e)
  net u: u -> m.feed
  net more: m.made -> more
}
'''


class BothSides(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "one.fk")
            with open(path, "w", encoding="utf-8") as f:
                f.write(SRC)
            cls.design = elaborate(path, module="One")

    def test_A2_each_side_asks_its_own_figure(self):
        nets = {n.net: n for n in asks_step.asks(self.design).nets}
        self.assertAlmostEqual(nets["u"].need, 40 / 60)
        self.assertAlmostEqual(nets["more"].supply, 41 / 60)

    def test_A2_the_rates_of_a_machine_are_still_the_difference(self):
        e = self.design.layout.entities["m/m/m"]
        rates = nominal.machine_rates(self.design.layout, e, Catalog.shared())
        self.assertAlmostEqual(rates["uranium-235"], 1 / 60)

    def test_M41_the_box_that_gives_and_the_box_that_takes(self):
        boxes = Catalog.shared().fluid_boxes("oil-refinery", (0, 0), 0, recipe="coal-liquefaction")
        for mod in (carriers, connect):
            self.assertEqual(mod.endpoint_box(boxes, "heavy-oil", "in").production, "input")
            self.assertEqual(mod.endpoint_box(boxes, "heavy-oil", "out").production, "output")


if __name__ == "__main__":
    unittest.main()
