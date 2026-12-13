"""A together short that no connection shows names who shares it (A4, J2; router pass 18).

chain-redchain: ``net cup: short: , asked 32.2 can carry 29.6 together`` named no connection.
The net's total there was the largest of its parts' totals, more than its two items' own totals
summed (copper and iron, each the lesser of what its drivers supply and its consumers need), so
no route could meet it. A net split item by item now asks no more than that sum
(``NetFlow.asked``), and a together short with no short connection says, per item that falls
short, its lane and its connections, else the connections and the carriers at capacity.
"""
import types
import unittest

from fk.judge import calls as judgecalls
from fk.judge import flow as flowmod


def fn(lanes=None):
    cs = (types.SimpleNamespace(port="a.take", figure=2.0, intermittent=False),
          types.SimpleNamespace(port="b.feed", figure=2.0, intermittent=False),
          types.SimpleNamespace(port="c.feed", figure=0.0, intermittent=False))
    return types.SimpleNamespace(net="cup", connections=cs, lanes=lanes)


class Names(unittest.TestCase):

    def test_A4_J2_an_item_short_together_is_named_with_its_lane_and_connections(self):
        flows = flowmod.NetFlow({}, {}, 9.0, {}, asked=10.0,
                                items=(("copper-plate", 4.0, 3.0, ("a.take", "b.feed")),
                                       ("iron-plate", 6.0, 6.0, ("x.take",))))
        got = judgecalls._together_short(fn({"L": {"copper-plate"}, "R": {"iron-plate"}}),
                                         flows, 10.0, 9.0, None)
        self.assertEqual(len(got), 1)
        self.assertIn("copper-plate on the left lane asked 4 can carry 3", got[0])
        self.assertIn("a.take, b.feed", got[0])

    def test_J2_with_no_item_rows_the_drawing_connections_are_named(self):
        cut = flowmod.CutEl("~cup/b3", "L", "lane", (3, 0), 7.5)
        flows = flowmod.NetFlow({}, {}, 7.5, {"b.feed": (cut,)})
        got = judgecalls._together_short(fn(), flows, 8.0, 7.5, None)
        self.assertEqual(len(got), 1)
        self.assertIn("shared by a.take, b.feed", got[0])
        self.assertNotIn("c.feed", got[0])
        self.assertIn("~cup/b3 left lane", got[0])

    def test_J2_the_line_never_reads_short_with_nothing_after_it(self):
        from fk.judge.table import JudgeNet
        jn = JudgeNet(net="cup", routed=True, connected=True, asked=8.0, got=7.5, met=False,
                      shared=("shared by a.take",))
        line = judgecalls._line(jn, [])
        self.assertNotIn("short: ,", line)
        self.assertIn("short together: asked 8 can carry 7.5 (shared by a.take)", line)


if __name__ == "__main__":
    unittest.main()
