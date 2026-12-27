"""The ground check's tunnels (Z9): nothing goes underground beneath lava or empty space."""
import unittest

from fk.api import check_ground
from fk.facts.catalog import Catalog
from fk.terrain import Terrain

CAT = Catalog.load()


def found(lay, **blocked):
    g = Terrain("vulcanus", (-20, -20, 40, 40), {k.replace("_", "-"): frozenset(v) for k, v in blocked.items()}, {})
    return [(f.where, f.msg) for f in check_ground(lay, g, catalog=CAT)]


class Tunnels(unittest.TestCase):
    def test_Z9_a_belt_that_goes_under_lava_is_a_finding(self):
        lay = belts()
        (where, msg), = found(lay, lava=[(2, 0)])
        self.assertEqual(where, "a")
        self.assertIn("under lava at 2,0", msg)
        self.assertIn("(tunnel)", msg)
        self.assertEqual(len(found(lay, empty_space=[(3, 0)])), 1)

    def test_Z9_lava_beside_the_tunnel_or_water_over_it_is_none(self):
        self.assertEqual(found(belts(), lava=[(2, 1), (5, 0)]), [])
        self.assertEqual(found(belts(), water=[(2, 0)]), [])

    def test_Z9_a_pipe_that_goes_under_lava_is_a_finding(self):
        lay = pipes()
        self.assertEqual(len(found(lay, lava_hot=[(2, 0)])), 1)
        self.assertEqual(found(lay), [])


def belts():
    from fk.geom import Node
    from fk.layout import Layout
    base = Layout(name="t", node=Node("t"))
    return base.with_entities(add=[base.entity("a", "underground-belt", 0, 0, 4, {"ug": "in"}),
                                   base.entity("b", "underground-belt", 4, 0, 4, {"ug": "out"})])


def pipes():
    from fk.geom import Node
    from fk.layout import Layout
    base = Layout(name="t", node=Node("t"))
    return base.with_entities(add=[base.entity("a", "pipe-to-ground", 0, 0, 12, {}),
                                   base.entity("b", "pipe-to-ground", 4, 0, 4, {})])


if __name__ == "__main__":
    unittest.main()
