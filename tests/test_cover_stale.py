"""5.5.3 (exp11): a committed roboport stays while it reaches any chest, so one left from a module
since taken out can make the cover need more roboports than laying them fresh does. The cover
says so and names ``cover robots --fresh``; it keeps the committed one as before."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from fkcore import fkp, steps  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402

CAT = Catalog.load()


def layout(roboport_at=None):
    lay = fkp.Layout("factory", "f")
    lay.size = (60, 20)
    for k, x in (("a", 10), ("b", 50)):
        lay.add(lay.entity(f"{k}/c", "passive-provider-chest", x, 10, 0, {}))
    if roboport_at is not None:
        lay.add(lay.entity("robots/r0", "roboport", roboport_at, 8, 0, {}))
    return lay


class StaleRoboportTest(unittest.TestCase):
    def test_a_committed_roboport_that_costs_one_more_is_said(self):
        prev = layout(roboport_at=4)                 # reaches chest a only
        got = steps.cover_robots({"f": layout()}, {}, CAT, previous={"f": prev})
        said = [c for c in got.checks if c.code == "more-roboports"]
        self.assertEqual(len(said), 1, got.lines)
        self.assertIn("2 roboports with the committed ones kept", said[0].msg)
        self.assertIn("1 laid fresh", said[0].msg)
        self.assertIn("cover robots --fresh", said[0].msg)
        fresh = steps.cover_robots({"f": layout()}, {}, CAT, previous={"f": prev}, fresh=True)
        self.assertFalse([c for c in fresh.checks if c.code == "more-roboports"])

    def test_no_line_when_the_committed_cover_is_as_small(self):
        prev = layout(roboport_at=28)                # reaches both chests
        got = steps.cover_robots({"f": layout()}, {}, CAT, previous={"f": prev})
        self.assertFalse([c for c in got.checks if c.code == "more-roboports"], got.lines)


if __name__ == "__main__":
    unittest.main()
