"""The router and the busy-lane bound (SPEC F1, P2): a drop onto a lane others already load is
graded at the lesser of its rate and the lane's room (``fk.facts.rates.onto_busy_lane``, no fit).
hourglass-uneven's p0 (2.4/s behind 4.8/s on a 7.5/s lane) has room, so one hand serves it and the
net routes complete at round 1. (``crossing._busy_again`` stays: a driver end the judge finds short
is laid once more with more hands, kept only where the judge says it helps; under the bound it
helps where the hands, not the lane, are the limit. The game meters p0 at 2.2/s with one hand:
data in ``tools/measurements/lanes``, not read.)"""
import unittest

from tests._judgekit import design


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


UNEVEN = "\n".join(
    [f"p{i} = Src<item=iron-plate> @(8, {8 + 2 * i})" for i in range(8)]
    + [f"c{j} = Dst<item=iron-plate> @(28, {8 + 2 * j})" for j in range(8)]
    + ["net plates: " + ", ".join(f"p{i}.take rate={r}/s" for i, r in
                                  enumerate((2.4, 2, 1.6, 1.2, 0.8, 0.4, 0.4, 0.4)))
       + " -> " + ", ".join(f"c{j}.fill rate=1.15/s" for j in range(8))]) + "\n"


class BusyDrop(unittest.TestCase):
    def test_F1_P2_a_drop_with_room_on_a_busy_lane_is_met_with_one_hand(self):
        from fk import api
        from fk.corpus.rounds import ROUNDS
        d = design(UNEVEN)
        t = api.asks(d)
        r = api.route(d, api.standing_layout(d, None), t, options=ROUNDS[0])
        j = api.judge(d, r.layout, t, routed=r, options=ROUNDS[0])
        self.assertTrue(j.verdict.complete, j.lines)
        row = {x.port: x for x in j.rows}["p0.take"]
        self.assertAlmostEqual(row.got, 2.4, places=3)


if __name__ == "__main__":
    unittest.main()
