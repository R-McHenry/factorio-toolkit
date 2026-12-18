"""A belt whose two lanes carry two nets that flow the same way (F1, H1, N3; router pass 18,
pass 37).

The PU cell (chain-puchain, bay-pubay): red circuits come up the east belt's left lane to a hand
into the assembler, and its units go back onto the right lane by another hand, both north. Since
pass 37 the belt's two lanes are two ports (``r_in, p_in``) and the two lanes' nets are two nets:
``rc`` (red circuits, the left lane) and ``out`` (the units, the right lane). They meet at no end,
so each is placed alone (``lanes.belt_pairs``): ``rc`` held to the left lane where it ends on the
cells' belt, ``out`` free from the cells' tail to ``chips``.

Leaks are judged by net (the owner): the red circuits left over on the tail's left lane would ride
the units' belt to ``chips``, a connection of ``out`` only, a leak of ``rc``. Before pass 37 a
router exemption (``flat.leftovers``) passed them; since pass 38 the router places a lane stop where
``out`` leaves the cells' tail (``lanes.lane_stops``): ``out``'s first piece is an underground
exit fed from its side by the cells' belt, whose closed side blocks the left lane (F1, measured
on 2.1.27 in tools/measurements/lanes/ugside), so the red circuits back up there.
"""
import unittest

from tests import _pass18kit as K


def setUpModule():
    K.force_all()


def tearDownModule():
    K.force_clear()


class PairFeedTake(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.d, cls.t = K.made(K.PU)
        cls.r, cls.j = K.at_round(cls.d, cls.t, 2)  # pass 38: the lane stop is underground (effort.ground)

    def test_F1_H1_both_nets_route_and_nothing_leaks(self):
        """F1, H1, J1: red circuits in on one lane and units out on the other both route and
        connect; the red circuits left over stop at the tail's lane stop, so nothing leaks."""
        self.assertEqual((self.r.of("rc").state, self.r.of("out").state), ("routed", "routed"))
        self.assertEqual(self.j.verdict.leaking, 0, self.j.lines)
        rest = [f.text() for f in self.j.findings if f.code != "no-rate" and not f.warning]
        self.assertEqual(rest, [])

    def test_F1_the_red_circuits_ride_the_left_lane_and_the_units_start_at_a_lane_stop(self):
        """F1: rc's pieces are placed onto the left lane; out's first piece, on the tile past the
        cells' tail (10, 29), is an underground exit fed from its side, and every piece of out
        names the whole belt (the units alone ride it)."""
        lay = self.r.layout
        rc = [e for e in lay.entities.values() if e.owner == "~rc"]
        self.assertTrue(rc)
        self.assertTrue(all(str(e.attr("net") or "") in ("rc", "rc|") for e in rc),
                        [(e.key, e.attr("net")) for e in rc])
        tail = [e for e in lay.entities.values() if e.owner == "~out"]
        self.assertTrue(tail)
        self.assertTrue(all(e.attr("net") == "out" for e in tail),
                        [(e.key, e.attr("net")) for e in tail])
        first = [e for e in tail if lay.xy(e) == (10, 29)]
        self.assertEqual([(e.name, e.attr("ug")) for e in first], [("underground-belt", "out")])
        self.assertIn(lay.dir(first[0]), (4, 12))

if __name__ == "__main__":
    unittest.main()
