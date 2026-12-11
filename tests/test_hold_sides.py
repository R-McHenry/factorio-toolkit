"""The sink bound of a hold with few usable sides (5.0, the finish, target 2 group 4).

A chest takes one hand a side: the short hand beside it takes from the tile the long hand of
that line would stand on. A chest asked for more than its sides carry is the design's row,
whichever net's row shows it (a chest that feeds a bus starves a consumer behind a port, and the
chest's own net has no row there). Each test routes one small layout (about a second).
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from fkcore import centres, expand, flowcut, lang, route   # noqa: E402
from fkcore.catalog import Catalog                # noqa: E402
from fkcore.elaborate import elaborate            # noqa: E402

CAT = Catalog.load()
_ROUTED = {}

#: a chest on open ground asked for more than four fast hands move
OPEN = """
src = Chest<requester, item=iron-plate, rate=12/s> @(8, 8)
dst = Chest<provider> @(20, 8)
net a: src -> dst
"""


def routed(name, text):
    if name not in _ROUTED:
        f = lang.parse(text, f"{name}.fk")
        flat = elaborate(f, dict(f.modules), CAT, name)
        lay, _notes = expand.expand_factory(flat, CAT)
        r = route.route_layout(flat, centres.enter(lay, CAT), CAT)   # the router's side
        _ROUTED[name] = (flat, r)
    return _ROUTED[name]


def judge(name, text, unit=None):
    flat, r = routed(name, text)
    return flowcut.judge_unit(flat, r.layout, CAT, None, unit, failed=dict(r.failed))


def bus4ribs():
    with open(os.path.join(ROOT, "agent", "docs", "examples", "bus4ribs.fk"),
              encoding="utf-8") as fh:
        return fh.read()


class HandsTest(unittest.TestCase):
    def test_a_chest_on_open_ground_takes_one_hand_a_side(self):
        j = judge("open", OPEN)
        cap, why = j.ctx.hands("src/c0", "out", "a")
        self.assertAlmostEqual(cap, 4 * max(j.ctx.fast, j.ctx.long))
        self.assertIn("one hand an edge tile", why)

    def test_a_chest_asked_past_its_four_sides_is_the_designs_row(self):
        j = judge("open", OPEN)
        (row,) = j.rows
        self.assertEqual((row["verdict"], row["by"]), ("design", "sink"))
        self.assertAlmostEqual(row["number"], 4 * j.ctx.fast)
        self.assertLess(row["number"], row["asked"])
        # no route moves more than the bound says
        self.assertLessEqual(row["got"], row["number"] + 1e-6)

    def test_a_side_outside_the_frame_holds_no_hand(self):
        j = judge("bus4ribs", bus4ribs())
        cap, _why = j.ctx.hands("feed/c0", "out", "in1")
        self.assertAlmostEqual(cap, 3 * j.ctx.fast)       # the chest stands at x = 0


class HoldBoundTest(unittest.TestCase):
    def test_a_consumer_behind_a_port_reads_the_chests_bound(self):
        # the feed chest's net ends in the bus's port and has no row; the gear assembler of the
        # last rib is the row, and it names the chest's three sides, not one of their hands
        j = judge("bus4ribs", bus4ribs())
        row = next(r for r in j.rows if r["net"] == "rib3/fe")
        self.assertEqual((row["verdict"], row["by"]), ("design", "sink"))
        self.assertIsNone(row["binding"])
        self.assertAlmostEqual(row["number"], 3 * j.ctx.fast)
        self.assertLess(row["number"], row["sink_of"])
        self.assertIn("feed/c0", row["why"]["sink"])
        self.assertTrue(flowcut.named(row))
        self.assertIn("design-bound: sink", flowcut.line(row))

    def test_the_top_level_reads_it_at_the_port_with_no_source_of_nothing(self):
        # a net between a bus tap and a sealed module's in-port has no rate in V1's model:
        # that is no source bound of 0
        j = judge("bus4ribs", bus4ribs(), unit="")
        (row,) = [r for r in j.port_rows if r["net"] == "r3"]
        self.assertEqual((row["verdict"], row["by"]), ("design", "sink"))
        self.assertIsNone(row["bounds"]["source"])
        self.assertAlmostEqual(row["number"], 3 * j.ctx.fast)


if __name__ == "__main__":
    unittest.main()
