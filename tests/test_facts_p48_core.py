"""Pass 48: technology costs, space platforms (facts, ground, the ground check) and the data set
selection. Facts read from 2.1.27 (tools/read_research.py, tools/read_platform.py)."""
from __future__ import annotations

import os
import unittest

import fk.api as api
from fk.facts import pack, platform as P, research as R
from fk.terrain import dumps, loads
from tests.test_game_write import L


class TechCost(unittest.TestCase):
    def test_lab_trigger_infinite(self):
        c = api.tech_cost("automation")
        self.assertEqual((c.count, c.time, c.packs), (10, 10.0, {"automation-science-pack": 1}))
        self.assertEqual(c.total(), {"automation-science-pack": 10})
        t = api.tech_cost("steam-power")
        self.assertTrue(t.by_trigger)
        self.assertEqual(t.trigger, {"type": "craft-item", "item": "iron-plate", "count": 50})
        self.assertEqual(api.tech_cost("mining-productivity-3", 4).count, 2000)
        self.assertIn("automation", R.unlocked_by("assembling-machine-1"))

    def test_force_unchanged(self):
        from fk.force import force_of
        self.assertEqual(force_of("all").hands, (4, 12))
        self.assertEqual(force_of("none").hands, (1, 1))


class Platform(unittest.TestCase):
    BODY = {(x, y) for x in range(-2, 2) for y in range(-2, 3)}

    def test_conditions(self):
        self.assertFalse(api.surface_allows("iron-chest", "space-platform"))
        self.assertFalse(api.surface_allows("thruster", "nauvis"))
        self.assertTrue(api.surface_allows("assembling-machine-1", "space-platform"))
        self.assertIn("thruster", P.platform_only())

    def test_edge_rules(self):
        f, e = api.edge_rule("thruster", 8)            # it does not turn
        self.assertEqual((len(f), len(e)), (20, 352))
        f, e = api.edge_rule("asteroid-collector", 0)
        self.assertEqual({y for _, y in f}, {0, 1})
        self.assertEqual({y for _, y in e}, {-4, -3, -2, -1})

    def test_ground_round_trip(self):
        g = api.platform_ground(self.BODY, box=(-10, -10, 10, 100))
        self.assertEqual(loads(dumps(g)), g)
        self.assertEqual(api.foundation_of(g), frozenset(self.BODY))

    def test_check(self):
        g = api.platform_ground(self.BODY | {(5, -8)}, box=(-10, -10, 10, 100))
        lay = L(("a/t", "thruster", 0, 0, 0, ()), ("a/c", "iron-chest", 5, -8, None, ()),
                ("a/b", "transport-belt", 7, -8, 0, ()))
        got = {(f.where, f.msg.rsplit("(", 1)[1].rstrip(")")) for f in api.check_ground(lay, g)}
        self.assertEqual(got, {("a/c", "surface"), ("a/b", "empty-space")})
        self.assertEqual(api.check_ground(lay, None), [])


class DataSet(unittest.TestCase):
    def test_fallback(self):
        old = os.environ.get("FK_PACK")
        os.environ["FK_PACK"] = "no-such-set"
        try:
            self.assertEqual(pack.path("catalog.json"), os.path.join(pack.DATA, "catalog.json"))
            self.assertIn("catalog.json", pack.missing())
        finally:
            if old is None:
                os.environ.pop("FK_PACK")
            else:
                os.environ["FK_PACK"] = old


if __name__ == "__main__":
    unittest.main()
