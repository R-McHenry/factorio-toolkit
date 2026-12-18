"""One lane net across two belts, each shared with a different partner net (F1, H1; router pass 38).

Two assembler cells stand side by side, each fed by one belt whose two lanes are two ports
(``a_in, b_in: in copper-cable | iron-plate``): the cable is ONE net (``cab``) on the left lane of
both cells' belts, and each cell's iron plate is a net of its own on the right lane (``fa`` into
the first cell, ``fb`` into the second). Sharing a belt is placement, never contract (J7): the
cable net is owed both makers, each iron net only its own, and nothing joins the two iron nets.

The cable shares belts with two nets, so it is no pair job (``lanes.belt_pairs``). Since pass 38
each end that two held nets share is a shared end (``lanes.shared_ends``): the net with fewer
shared ends is placed first, and the cable then side-loads onto the left lane of each iron belt at
the cell's edge (a host there, the search's ``NetJob.shared_goals``). The judge reads every net
connected, met and unmixed.
"""
import os
import tempfile
import unittest

from fk.asks import step as asks_step
from fk.design import elaborate

from tests import _pass18kit as K
from tests._judgekit import cat

SRC = K.COMMON + '''
module AsmCell box (0, 0) (5, 3) {
  c = Literal<file="ents/asm_cell.ent"> @(0, 0)
  m = Crafter<recipe=electronic-circuit> @(4, 1)
  port a_in, b_in: in copper-cable | iron-plate @(1, 3, s)
  net x_a: a_in -> m.feed
  net x_b: b_in -> m.feed
}
box (0, 0) (24, 16)
port cable: in copper-cable @(8, 16, s) rate=20/s
port fe_a: in iron-plate @(1, 16, s) rate=7/s
port fe_b: in iron-plate @(20, 16, s) rate=7/s
c1 = AsmCell @(2, 4)
c2 = AsmCell @(14, 4)
net cab: cable -> c1.a_in, c2.a_in
net fa: fe_a -> c1.b_in
net fb: fe_b -> c2.b_in
'''

ENTS = dict(K.ENTS)
# the belt up x=1 into the cell, a hand at (2, 1) picking from it (it faces the side it picks
# from) into the assembler on (3..5, 0..2)
ENTS["asm_cell.ent"] = "\n".join([
    "express-transport-belt 1,3 N", "express-transport-belt 1,2 N",
    "express-transport-belt 1,1 N", "feed: fast-inserter 2,1 W"]) + "\n"


def made():
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "ents"))
        for name, body in ENTS.items():
            with open(os.path.join(d, "ents", name), "w", encoding="utf-8") as f:
                f.write(body)
        p = os.path.join(d, "t.fk")
        with open(p, "w", encoding="utf-8") as f:
            f.write(SRC)
        dsn = elaborate(p, catalog=cat())
    return dsn, asks_step.asks(dsn, catalog=cat())


def setUpModule():
    K.force_all()


def tearDownModule():
    K.force_clear()


class TwoPartners(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.d, cls.t = made()
        cls.r, cls.j = K.at_round(cls.d, cls.t, 4)

    def test_J7_H1_the_cable_is_one_net_and_each_iron_net_its_own(self):
        """J7: two nets on one belt never become one: the cable is owed both makers, the iron
        nets one each; no pair job is made for a net that shares belts with two nets."""
        from fk.router import lanes, standing as st
        gs = {g.name: g for g in st.groups(self.d, self.d.layout, None)}
        self.assertEqual(lanes.group_lane(self.d, gs["cab"]), "L")
        self.assertEqual(lanes.group_lane(self.d, gs["fa"]), "R")
        self.assertFalse({"cab", "fa", "fb"} & set(lanes.belt_pairs(self.d, list(gs.values()),
                                                                   self.d.layout.node)))

    def test_F1_H1_every_net_routes_connected_met_and_unmixed(self):
        """F1, H1: the cable meets each iron belt on its own lane; the judge finds every net
        connected and met, and nothing leaks."""
        self.assertEqual({n: self.r.of(n).state for n in ("cab", "fa", "fb")},
                         {"cab": "routed", "fa": "routed", "fb": "routed"}, self.j.lines)
        v = self.j.verdict
        self.assertEqual((v.unrouted, v.leaking), (0, 0), self.j.lines)
        for n in ("cab", "fa", "fb"):
            self.assertTrue(self.j.of(n).met, self.j.lines)

    def test_F1_the_cable_rides_the_left_lane_of_each_shared_belt_end(self):
        """F1: the belt before each cell's edge carries the cable on its left lane and that
        cell's iron on its right (``cab|fa``, ``cab|fb``)."""
        lay = self.r.layout
        nets = {str(e.attr("net") or "") for e in lay.entities.values()
                if lay.xy(e) in ((3, 8), (15, 8))}
        self.assertEqual(nets, {"cab|fa", "cab|fb"}, nets)


if __name__ == "__main__":
    unittest.main()
