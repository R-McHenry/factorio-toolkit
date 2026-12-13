"""A lane pair's item is graded at its own lane (F1, J1, C5; oracle pass 15, bay-redbay at round 2).

A science-cell-like module takes ``in iron-plate | copper-plate`` at its edge; inside, one net
carries the belt to four gear makers (iron) and two cable makers (copper). Outside, iron comes
from two edge ports on belts side-loading the trunk from the north (both their lanes onto the
trunk's left lane, F1), copper from two side-loads from the south (the right lane). Iron is asked
9.2/s; a basic lane carries 7.5/s. One max-flow over the joined net let the copper lane's room
carry the iron makers' ask ("complete, can carry 12.2/s"); item by item, iron has one lane."""
import unittest

from fk.judge import flow as flowmod

from tests._judgekit import belts, design, judge, lay, rows_of, standing


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


SRC = '''
import Assembler from "machines.fk"
box (0, -4) (16, 5)
module Cell box (0, -4) (12, 5) {
  g1 = Assembler<recipe=iron-gear-wheel> @(1, 3)
  g2 = Assembler<recipe=iron-gear-wheel> @(4, 3)
  g3 = Assembler<recipe=iron-gear-wheel> @(7, 3)
  g4 = Assembler<recipe=iron-gear-wheel> @(10, 3)
  w1 = Assembler<recipe=copper-cable> @(4, -3)
  w2 = Assembler<recipe=copper-cable> @(8, -3)
  port feed: in iron-plate | copper-plate @(0, 0, w)
  net a: feed -> g1.feed rate=2.3/s, g2.feed rate=2.3/s, g3.feed rate=2.3/s, g4.feed rate=2.3/s, w1.feed rate=1.5/s, w2.feed rate=1.5/s
}
port fe1: in iron-plate @(2, -4, n) rate=5/s
port fe2: in iron-plate @(3, -4, n) rate=5/s
port cu1: in copper-plate @(1, 5, s) rate=5/s
port cu2: in copper-plate @(3, 5, s) rate=5/s
c = Cell @(4, 0)
net fe: fe1, fe2 -> c.feed
net cun: cu1, cu2 -> c.feed
'''


def pieces(belt="transport-belt"):
    rows = belts("~fe/t", 0, 0, 4, net="fe|cun", name=belt)
    rows += belts("~c/a/t", 0, 4, 17, net="c/a", name=belt)
    rows += [f"~fe/a{y} {belt} 2,{y} S net=fe" for y in range(-4, 0)]
    rows += [f"~fe/b{y} {belt} 3,{y} S net=fe" for y in range(-4, 0)]
    rows += [f"~cun/c{y} {belt} 1,{y} N net=cun" for y in range(1, 6)]
    rows += [f"~cun/d{y} {belt} 3,{y} N net=cun" for y in range(1, 6)]
    rows += [f"~c/a/i{x} fast-inserter {x},1 N net=c/a" for x in (5, 8, 11, 14)]
    rows += ["~c/a/iw fast-inserter 8,-1 S net=c/a", "~c/a/iv fast-inserter 12,-1 S net=c/a"]
    return rows


def judged(belt="transport-belt"):
    d = design(SRC, head=False)
    return judge(d, lay(standing(d), pieces(belt)))


class PairCapacity(unittest.TestCase):
    def test_F1_J1_iron_on_one_basic_lane_is_short(self):
        j = judged()
        self.assertFalse(j.verdict.complete, j.lines)
        rows = rows_of(j)
        iron = sum(rows[f"c/g{k}.feed"].together for k in (1, 2, 3, 4))
        self.assertAlmostEqual(iron, 7.5, places=3)          # one basic lane of iron
        for k in (1, 2):                                      # copper on its own lane: met
            self.assertTrue(rows[f"c/w{k}.feed"].met)
        line = next(l for l in j.lines if l.startswith("net "))
        self.assertIn("short", line)

    def test_F1_J1_one_max_flow_alone_would_call_it_complete(self):
        # the fault: without the item split the copper lane's room carries the iron ask
        old = flowmod.by_item
        try:
            flowmod.by_item = lambda *a: []
            j = judged()
        finally:
            flowmod.by_item = old
        self.assertTrue(j.verdict.complete, j.lines)

    def test_F1_J1_a_fast_lane_carries_the_iron(self):
        j = judged("fast-transport-belt")
        self.assertTrue(j.verdict.complete, j.lines)

    def test_F1_the_net_can_carry_its_lanes_not_its_belt(self):
        j = judged()
        line = next(l for l in j.lines if l.startswith("net "))
        self.assertNotIn("can carry 12.2/s", line)


class RouterLaneNeed(unittest.TestCase):
    """P2/F1: the router's tier for a lane pair reads the fuller lane, and the busy-lane room."""

    def need(self, drivers):
        from types import SimpleNamespace
        from unittest import mock
        from fk.design.model import DRIVER
        from fk.router import crossing
        g = SimpleNamespace(conns=[SimpleNamespace(role=DRIVER, items=(i,), figure=f)
                                   for i, f in drivers])
        lanes = {"L": frozenset({"iron-ore"}), "R": frozenset({"coal"})}
        with mock.patch.object(crossing, "_lane_group", lambda d, gg: (lanes, None)):
            return crossing._lane_need(object(), g)

    def test_F1_P2_three_hands_at_one_pace_onto_one_lane_need_only_the_lane(self):
        # smelter-stack: three ore hands of 2.5/s fill a basic lane exactly; their equal periods
        # lock and the game gives the third its 2.5/s (j16: round 2's basic trunk, ore3 2.5/s
        # while the furnaces draw), so the lane asked is 7.5/s (a basic belt)
        self.assertAlmostEqual(self.need([("iron-ore", 2.5)] * 3 + [("coal", 0.54)]), 7.5)

    def test_F1_P2_hands_at_unequal_paces_need_room_for_the_last_drop(self):
        # 2.5, 2.0 and 1.0/s onto one lane: the traffic is not locked, so the last drop (2.5/s)
        # needs the room the busy-lane rule asks for 99% of it, past the 3.0/s the others put
        from fk.facts import rates
        got = self.need([("iron-ore", 2.5), ("iron-ore", 2.0), ("iron-ore", 1.0)])
        self.assertAlmostEqual(got, rates.lane_room_for(2.5, 3.0))
        self.assertGreater(got, 3.0 + 2 * 2.5)

    def test_F1_P2_one_driver_alone_on_its_lane_needs_only_its_rate(self):
        self.assertAlmostEqual(self.need([("iron-ore", 7.5), ("coal", 0.5)]), 7.5)


if __name__ == "__main__":
    unittest.main()
