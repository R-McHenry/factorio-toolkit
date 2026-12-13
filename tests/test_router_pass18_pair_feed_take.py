"""A belt whose two lanes carry two nets that flow the same way (F1, H1, N3; router pass 18,
pass 37).

The PU cell (chain-puchain, bay-pubay): red circuits come up the east belt's left lane to a hand
into the assembler, and its units go back onto the right lane by another hand, both north. Since
pass 37 the belt's two lanes are two ports (``r_in, p_in``) and the two lanes' nets are two nets:
``rc`` (red circuits, the left lane) and ``out`` (the units, the right lane). They meet at no end,
so each is laid alone (``lanes.belt_pairs``): ``rc`` held to the left lane where it ends on the
cells' belt, ``out`` free from the cells' tail to ``chips``.

Leaks are judged by net (the owner): the red circuits left over on the tail's left lane ride the
units' belt to ``chips``, a connection of ``out`` only, and that is a leak of ``rc``. Before pass
37 a router exemption (``flat.leftovers``) passed them as "no foreign item"; it is gone. The leak
stands until the router lays a lane stop where ``out`` leaves the cells' tail (F1: the tail's
belt into the side of an underground, whose closed side blocks the left lane, or a belt that
takes only the right lane), which it does not lay today.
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
        cls.r, cls.j = K.at_round(cls.d, cls.t, 1)

    def test_F1_H1_both_nets_route_and_the_leftover_red_circuits_are_a_leak_of_rc(self):
        """F1, H1, J1: red circuits in on one lane and units out on the other both route and
        connect; the red circuits that ride the units' belt to ``chips`` are rc's leak (no lane
        stop is laid), and nothing else is found."""
        self.assertEqual((self.r.of("rc").state, self.r.of("out").state), ("routed", "routed"))
        self.assertEqual(self.j.verdict.leaking, 1, self.j.lines)
        leaks = [f for f in self.j.findings if f.code == "leak"]
        self.assertTrue(leaks and all(f.where == "rc" and "~out/" in f.msg for f in leaks))
        rest = [f.text() for f in self.j.findings
                if f.code not in ("leak", "no-rate") and not f.warning]
        self.assertEqual(rest, [])

    def test_F1_the_red_circuits_ride_the_left_lane_and_the_units_are_laid_straight(self):
        """F1: rc's pieces are laid onto the left lane; out's pieces name the whole belt and no
        stub side-loads them."""
        lay = self.r.layout
        rc = [e for e in lay.entities.values() if e.owner == "~rc"]
        self.assertTrue(rc)
        self.assertTrue(all(str(e.attr("net") or "") in ("rc", "rc|") for e in rc),
                        [(e.key, e.attr("net")) for e in rc])
        tail = [e for e in lay.entities.values() if e.owner == "~out"]
        self.assertTrue(tail)
        self.assertTrue(all(e.attr("net") == "out" for e in tail),
                        [(e.key, e.attr("net")) for e in tail])
        self.assertFalse([e for e in tail if "/z" in e.key])


if __name__ == "__main__":
    unittest.main()
