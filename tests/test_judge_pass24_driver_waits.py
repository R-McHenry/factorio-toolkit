"""A driver that waits is not short by itself (A4, F1, J2; judge pass 24).

bay-ldsbay's iron line: thirteen furnaces drop their plates on one lane, offering more than it
carries, into steel furnaces asking a little more than the lane. The drivers were shared first
come along the belt, so the furnaces nearest the end read "can carry 0/s", where each can carry
its figure and the shortfall is the net's (the lane) or the consumers'. A4's own test of a
connection is alone; together, what is owed is the net's total. A driver's together figure (the
route's figure there with the net drawing) is kept; its row is met on its alone test
(``calls._grade``). A consumer met alone and short only with the net drawing says so (J2).
"""
import unittest

from tests import _pass24kit as K
from tests._judgekit import belts, design, judge, lay, rows_of, standing


def setUpModule():
    K.force_none()


def tearDownModule():
    K.force_clear()


class Line(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.d, cls.t, cls.r, cls.j = K.at_round(K.LINE, 1)
        cls.rows = {r.port: r for r in cls.j.rows if r.net == "p"}
        cls.short = {f.where for f in cls.j.findings if f.code == "short"}

    def test_A4_F1_no_furnace_take_is_short_on_a_lane_the_others_fill(self):
        takes = [p for p in self.rows if p.endswith("f.take")]
        self.assertEqual(len(takes), 6)
        for p in takes:
            self.assertTrue(self.rows[p].met, p)
            self.assertNotIn(p, self.short)

    def test_F1_the_waiting_furnace_keeps_its_together_figure(self):
        """F1: the furnace nearest the end gets the room the lane has left past its drop."""
        row = self.rows["fe/0/f.take"]
        self.assertLess(row.together, row.asked - 0.1)
        self.assertGreaterEqual(row.alone, row.asked - 1e-6)

    def test_A4_the_end_is_short_at_the_one_lane(self):
        row = self.rows[".plates"]
        self.assertAlmostEqual(row.got, 7.5, places=3)
        self.assertIn(".plates", self.short)
        self.assertFalse(self.j.verdict.complete)


#: two chests put plates on a belt running east by fast hands (2.5/s), each owed 0.8/s; one
#: chest asked 1.6/s takes them off by a basic hand (0.857/s)
TWO = '''
p0 = Src<item=iron-plate> @(0, -2)
p1 = Src<item=iron-plate> @(3, -2)
c = Dst<item=iron-plate> @(6, 2)
net n: p0.take rate=0.8/s, p1.take rate=0.8/s -> c.fill rate=1.6/s
'''
TWO_PIECES = (belts("~n/b", 0, 0, 8, net="n")
              + ["~n/i0 fast-inserter 0,-1 N net=n", "~n/i1 fast-inserter 3,-1 N net=n",
                 "~n/ic inserter 6,1 N net=n"])

#: one long hand (1.2/s) puts plates on the belt; two chests asked 1.0/s each take from it by
#: long hands: the first is met alone and together, the last is met alone only
MSG = '''
p = Src<item=iron-plate> @(0, -4)
c0 = Dst<item=iron-plate> @(3, 4)
c1 = Dst<item=iron-plate> @(6, 4)
net n: p.take rate=2.3/s -> c0.fill rate=1.0/s, c1.fill rate=1.0/s
'''
MSG_PIECES = (belts("~n/b", 0, 0, 8, net="n")
              + ["~n/ip long-handed-inserter 0,-2 N net=n",
                 "~n/i0 long-handed-inserter 3,2 N net=n",
                 "~n/i1 long-handed-inserter 6,2 N net=n"])


class HandLaid(unittest.TestCase):

    def test_A4_the_second_driver_waits_for_the_consumers_hand_and_is_not_short(self):
        d = design(TWO)
        j = judge(d, lay(standing(d), TWO_PIECES))
        rows = rows_of(j)
        self.assertLess(rows["p1.take"].together, 0.8 - 0.1)
        self.assertTrue(rows["p0.take"].met)
        self.assertTrue(rows["p1.take"].met)
        self.assertFalse(rows["c.fill"].met)
        short = {f.where for f in j.findings if f.code == "short"}
        self.assertEqual(short, {"c.fill"})

    def test_J2_a_consumer_short_only_with_the_net_drawing_says_so(self):
        d = design(MSG)
        j = judge(d, lay(standing(d), MSG_PIECES))
        rows = rows_of(j)
        self.assertTrue(rows["c0.fill"].met)
        self.assertFalse(rows["c1.fill"].met)
        msg = next(f.msg for f in j.findings if f.code == "short" and f.where == "c1.fill")
        self.assertIn("with the net drawing", msg)
        self.assertIn("first come along the belt", msg)


if __name__ == "__main__":
    unittest.main()
