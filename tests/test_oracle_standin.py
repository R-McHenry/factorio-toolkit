"""The oracle's stand-ins at a belt end (SPEC O2): every cell a stand-in needs lies straight out
from its port, so ports one cell apart (a balancer's four inputs) each get one; a lane feed is a
belt and an in-line chest, its line the lane it fills. No game runs."""
import unittest

from fk.facts.catalog import Catalog
from fk.geom.cells import E, side_step
from fk.oracle import standin as ST


class EndPlanTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cat = Catalog.load()

    def plans(self, cell, side):
        cat = self.cat
        return {"sink": ST.end_plan(cat, cell, side, "consumer"),
                "feed": ST.end_plan(cat, cell, side, "driver"),
                "L": ST.end_plan(cat, cell, side, "driver", "L"),
                "R": ST.end_plan(cat, cell, side, "driver", "R")}

    def test_O2_every_stand_in_lies_on_its_ports_axis(self):
        for side in "nesw":
            out = side_step(side)
            for name, plan in self.plans((0, 0), side).items():
                for t in plan["tiles"]:
                    # t = k * out for some k >= 1: on the axis, outside the layout
                    k = t[0] * out[0] + t[1] * out[1]
                    self.assertGreaterEqual(k, 1, (side, name, t))
                    self.assertEqual((t[0] - k * out[0], t[1] - k * out[1]), (0, 0),
                                     (side, name, t))

    def test_O2_adjacent_ports_stand_in_on_cells_of_their_own(self):
        a, b = self.plans((0, 5), "w"), self.plans((0, 6), "w")
        ta = {t for p in a.values() for t in p["tiles"]}
        tb = {t for p in b.values() for t in p["tiles"]}
        self.assertFalse(ta & tb)

    def test_O2_a_pair_ports_lanes_share_the_belt_and_not_the_chest(self):
        p = self.plans((0, 5), "w")
        self.assertEqual(p["L"]["belt"], p["R"]["belt"])
        self.assertNotEqual(p["L"]["chest"].cell, p["R"]["chest"].cell)
        self.assertEqual((p["L"]["line"], p["R"]["line"]), (1, 2))
        self.assertIsNone(p["L"]["loader"])
        # the belt runs into the layout
        self.assertEqual(p["L"]["belt"].d, E)
        self.assertEqual(p["L"]["belt"].cell, (-1, 5))

    def test_O2_the_lane_feed_registers_for_the_scenarios_tick(self):
        p = self.plans((0, 5), "w")["R"]
        lua = ST.lua_stand_lane(self.cat, p["belt"], p["chest"], p["line"], ["iron-plate"])
        self.assertIn("storage.fk_lanes", lua)
        self.assertIn("line = 2", lua)
        self.assertEqual(ST.assert_safe(lua), lua)              # registers no handler itself


if __name__ == "__main__":
    unittest.main()
