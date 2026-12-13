"""The router's own hands take the busy-lane rule (SPEC F1, P2): a driver end whose hands drop
onto a lane others already load is laid again with more hands (``fk.router.crossing
._busy_again``), so the net the judge called short at that drop routes complete. The case is
hourglass-uneven (the corpus), confirmed in the game (NOTES "judge pass 16")."""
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
    def test_F1_P2_a_driver_short_on_a_busy_lane_gets_another_hand_and_the_net_is_met(self):
        from fk import api
        from fk.corpus.rounds import ROUNDS
        d = design(UNEVEN)
        t = api.asks(d)
        r = api.route(d, api.standing_layout(d, None), t, options=ROUNDS[0])
        j = api.judge(d, r.layout, t, routed=r, options=ROUNDS[0])
        self.assertTrue(j.verdict.complete, j.lines)
        from fk.facts.catalog import Catalog
        cat = Catalog.load()
        # p0's chest (8,8) has two hands now: one inserter alone onto the lane its neighbours
        # load carries 2.18 of its 2.4/s (the judge's busy-lane rule; the game measured 2.2)
        near = [e for e in r.layout.entities.values() if "inserter" in e.name
                and e.key.startswith("~") and any(abs(x - 8) + abs(y - 8) <= 2
                                                  for x, y in r.layout.cells(cat, e))
                and not any(y >= 10 for _x, y in r.layout.cells(cat, e))]
        self.assertGreaterEqual(len(near), 2, [(e.key, e.name) for e in near])


if __name__ == "__main__":
    unittest.main()
