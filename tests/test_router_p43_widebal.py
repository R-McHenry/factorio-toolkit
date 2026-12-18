"""A balancer placing's belts read apart (N3, F1; router pass 43, card 0020).

hourglass-32to32 round 3 was judged 63 of 64/s, two producers at 1.5 of 2/s and c31 at 1.0: a
gathering belt of four 2/s producers place all four on one 7.5/s lane. Not the turn under p24's
drop (the router's lane reckoning already reads a drop on a turn as landing on its inner lane,
as the judge does): each belt of a balancer placing keys its pieces from ``~net/b0``, and the
next belt's lane check (``pairs._lanes_hold``) built its lane graph by key, so two belts' ``b14``
read as one piece, a lane of the both-lanes tree read empty, and the belt fell back to one lane.
No game.
"""
import os
import unittest

from fk import api
from fk.corpus import entry as E
from fk.corpus.rounds import ROUNDS

ROOT = E.root()


def setUpModule():
    api.force(research="none")


def tearDownModule():
    from fk import force
    force.clear()


class ApartKeys(unittest.TestCase):

    def test_N3_F1_hourglass_32to32_round_3_is_complete(self):
        d = api.elaborate(os.path.join(ROOT, "hourglass-32to32", "design.fk"))
        t = api.asks(d)
        r = api.route(d, api.standing_layout(d, None), t, options=ROUNDS[2])
        j = api.judge(d, r.layout, t, routed=r, options=ROUNDS[2])
        self.assertTrue(j.verdict.complete, j.lines)


if __name__ == "__main__":
    unittest.main()
