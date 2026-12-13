"""A together short that no connection shows names who shares it (A4, J2; router pass 18).

chain-redchain: ``net cup: short: , asked 32.2 can carry 29.6 together`` named no connection.
A together short with no short connection now says the connections that draw and the carriers
at capacity on the together test's cut. (The net there was copper and iron fused across a lane
pair; the two lanes are now two nets, each asking its own total.)
"""
import types
import unittest

from fk.judge import calls as judgecalls
from fk.judge import flow as flowmod


def fn():
    cs = (types.SimpleNamespace(port="a.take", figure=2.0, intermittent=False),
          types.SimpleNamespace(port="b.feed", figure=2.0, intermittent=False),
          types.SimpleNamespace(port="c.feed", figure=0.0, intermittent=False))
    return types.SimpleNamespace(net="cup", connections=cs)


class Names(unittest.TestCase):

    def test_A4_J2_with_no_cut_the_drawing_connections_are_still_named(self):
        flows = flowmod.NetFlow({}, {}, 3.0, {})
        got = judgecalls._together_short(fn(), flows, 4.0, 3.0, None)
        self.assertEqual(got, ("shared by a.take, b.feed",))

    def test_J2_the_drawing_connections_and_the_cut_are_named(self):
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
