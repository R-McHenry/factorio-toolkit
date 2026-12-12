"""SPEC Q3, Q6 for poles (5.8): ``cover power`` lays its poles from the layout alone, the
same ones whatever the last build laid; the design's own poles stand and join."""
import unittest

from fkcore import expand, fkp, lang, steps
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate

CAT = Catalog.load()
GEARS = """
inbox = Chest<requester, item=iron-plate, rate=1.25/s> @(2, 2)
gears = AsmRow<n=4, recipe=iron-gear-wheel>           @(6, 2)
box   = Chest<provider>                               @(2, 12)
net plates_in: inbox -> gears
net gear:      gears -> box
"""


def layout():
    f = lang.parse(GEARS, "gears.fk")
    lay, _ = expand.expand_factory(elaborate(f, dict(f.modules), CAT, "gears"), CAT)
    lay.name = "gears"
    return lay


def poles(lay):
    return sorted((e.key, e.name, *lay.xy(e)) for e in lay.entities.values() if e.owner == "power")


class PolesFromTheLayoutTest(unittest.TestCase):
    def test_the_last_builds_poles_are_laid_again_not_kept(self):
        first = steps.cover_power({"gears": layout()}, {}, CAT, flat=True).layouts["gears"]
        self.assertTrue(poles(first))
        key = poles(first)[0][0]
        x, y = first.xy(first.entities[key])
        moved = first.with_([first.entity(key, "medium-electric-pole", x + 1, y + 30)],
                            without=[key])
        again = steps.cover_power({"gears": moved}, {}, CAT, flat=True).layouts["gears"]
        self.assertEqual(poles(again), poles(first))

    def test_the_step_takes_no_committed_layout(self):
        with self.assertRaises(TypeError):
            steps.cover_power({"gears": layout()}, {}, CAT, previous={})


if __name__ == "__main__":
    unittest.main()
