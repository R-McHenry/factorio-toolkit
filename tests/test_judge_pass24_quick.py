"""Whether a net is met, read cheaply (A4, J1; judge pass 24, for the router's checks).

``calls.net_met`` gives the answer the net's line of ``calls.judge_net`` gives (routed, connected,
leaking nothing, its asks met), but where the net's route carries less than its total it stops
there: the net is not met whatever its rows say, so the solves for each connection alone and for
the first come along the belt are not made (``flow.net_flow(quick=True)``). The story's i7m3 with
yellow smelter belts: 6.0 and 12.1 s a reading for iron and ore, 0.13 s each quick.
"""
import unittest

from fk.judge import calls as judgecalls
from fk.judge import carriers as carriersmod
from fk.judge import flat as flatmod
from fk.judge import flow as flowmod
from fk.judge import lanes as lanesmod
from fk.router.standing import _satisfied

from tests import _pass24kit as K
from tests._judgekit import belts, cat, design, lay, standing
from tests.test_judge_busy_lane import BUSY, UP
from tests.test_judge_pass24_driver_waits import MSG, MSG_PIECES, TWO, TWO_PIECES


def setUpModule():
    K.force_none()


def tearDownModule():
    K.force_clear()


#: two drivers owed 2.3/s each, one by a long hand (1.2/s), one by a fast hand; one chest asked
#: 2.0/s: the net's total (2.0) is carried, but the long hand's driver is short alone, so the
#: quick reading must go on to the rows
ALONE = '''
p0 = Src<item=iron-plate> @(0, -4)
p1 = Src<item=iron-plate> @(3, -2)
c = Dst<item=iron-plate> @(6, 2)
net n: p0.take rate=2.3/s, p1.take rate=2.3/s -> c.fill rate=2.0/s
'''
ALONE_PIECES = (belts("~n/b", 0, 0, 8, net="n")
                + ["~n/i0 long-handed-inserter 0,-2 N net=n", "~n/i1 fast-inserter 3,-1 N net=n",
                   "~n/ic fast-inserter 6,1 N net=n"])


def _cases():
    out = []
    for src, pieces in ((TWO, TWO_PIECES), (MSG, MSG_PIECES), (ALONE, ALONE_PIECES),
                        (BUSY.replace("PY", "-2"), belts("~n/b", 0, 0, 9, net="n") + UP
                         + ["~n/ip fast-inserter 5,-1 N net=n"]),
                        (BUSY.replace("PY", "2"), belts("~n/b", 0, 0, 9, net="n") + UP
                         + ["~n/ip fast-inserter 5,1 S net=n"])):
        d = design(src)
        out.append((d, lay(standing(d), pieces), None))
    return out


def _quick_flow(d, layout, table, net):
    flat = flatmod.flatten(d, layout, table)
    lg = lanesmod.build(carriersmod.graph(flat.layout, cat()), cat(), flat)
    fn = next(n for n in flat.nets if n.net == net)
    return flowmod.net_flow(lg, fn, flowmod.reserved_for(lg, flat, net), quick=True)


class Quick(unittest.TestCase):

    def assertSame(self, d, layout, table, net):
        from fk.asks import step as asks_step
        table = table or asks_step.asks(d, catalog=cat())
        full = _satisfied(judgecalls.judge_net(d, layout, table, net, catalog=cat()), net)
        self.assertEqual(judgecalls.net_met(d, layout, table, net, catalog=cat()), full, net)
        return full

    def test_A4_hand_placed_nets_short_and_met_read_the_same(self):
        got = [self.assertSame(d, layout, t, "n") for d, layout, t in _cases()]
        self.assertEqual(got, [False, False, False, True, True])

    def test_A4_a_net_carried_whole_but_short_alone_is_not_met_quickly_either(self):
        d, layout, _t = _cases()[2]
        from fk.asks import step as asks_step
        t = asks_step.asks(d, catalog=cat())
        self.assertFalse(_quick_flow(d, layout, t, "n").short)
        self.assertFalse(judgecalls.net_met(d, layout, t, "n", catalog=cat()))

    def test_A4_routed_designs_every_net_reads_the_same(self):
        for src in (K.LINE, K.SCI):
            d, t, r, _j = K.at_round(src, 4)
            for net in sorted({row.net for row in t.rows}):
                self.assertSame(d, r.layout, t, net)

    def test_A4_the_quick_reading_stops_at_the_net_test(self):
        d, t, r, _j = K.at_round(K.LINE, 1)
        nf = _quick_flow(d, r.layout, t, "p")
        self.assertTrue(nf.short)
        self.assertEqual(nf.alone, {})
        self.assertAlmostEqual(nf.total, 7.5, places=3)

    def test_A4_no_such_net_reads_none(self):
        d, t, r, _j = K.at_round(K.LINE, 1)
        self.assertIsNone(judgecalls.net_met(d, r.layout, t, "nothing", catalog=cat()))


if __name__ == "__main__":
    unittest.main()
