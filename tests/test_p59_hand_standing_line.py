"""A hand from a belt the module already has (S3, M16; pass 59).

A module's own belt carries a net past two machines of it: one takes from the belt by the
module's own hands, the other is asked for the net by a cells port and has no hand. The inside
part (cut at the module's boxed port) is the missing hand alone: one inserter from the standing
belt into the machine, nothing else placed. The machine the line already serves is no end of it.
Before, the served machine's end was moved to the head of the whole line (in the other module's
box) and the net failed shut out of that box. No game.
"""
import os
import unittest

from fk import api, force

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "p59_hand_standing_line")


def setUpModule():
    force.force(research="all")


def tearDownModule():
    force.clear()


class HandFromStandingLine(unittest.TestCase):

    def test_S3_M16_one_hand_from_the_standing_belt(self):
        d = api.elaborate(os.path.join(HERE, "line.fk"), {})
        t = api.asks(d)
        opts = api.Options(effort=api.Scoped(api.Effort(
            inserters=("inserter", "long-handed-inserter", "fast-inserter"), lanes=True,
            ground=True)))
        lay0 = api.standing_layout(d, None)
        r = api.route(d, lay0, t, options=opts)
        j = api.judge(d, r.layout, t, routed=r, options=opts)
        self.assertTrue(j.verdict.complete, j.lines)
        new = [k for k in r.layout.entities if k not in lay0.entities]
        self.assertEqual(len(new), 1, new)
        e = r.layout.entities[new[0]]
        self.assertTrue(e.name.endswith("inserter"), e.name)
        # it stands between the module's belt and the machine asked for, picking from the belt
        belt = {lay0.xy(x) for x in lay0.entities.values() if x.name == "transport-belt"}
        y = lay0.entities["sink/c/y"]
        x, yy = r.layout.xy(e)
        self.assertIn((x, yy - 1), belt)
        self.assertIn((x, yy + 1), set(lay0.cells(api.Catalog.load(), y)))


if __name__ == "__main__":
    unittest.main()
