"""One net's reading takes in its own pieces and the pieces they meet (J7; pass 46).

The judge's reading of one net (``judge_net``, ``net_met``, ``net_carried``) is made on the net's
scope (``fk.judge.scope``), never on the whole layout, and gives what the whole layout gives;
``FK_JUDGE_SCOPE_CHECK=1`` reads both and stops where they differ (the corpus and the story were
run so). What is kept between readings (each entity's cells and hands, the flattening of one
design, a layout's index) is a function of values that never change, so a piece changed is read
at once. No game.
"""
import os
import unittest

from fk.judge import calls, scope
from fk.router import readings
from tests._judgekit import asks, belts, cat, design, lay, standing

SRC = '''
a = Src<item=iron-plate> @(0, 0)
b = Dst<item=iron-plate> @(8, 0)
c = Src<item=copper-plate> @(0, 4)
e = Dst<item=copper-plate> @(8, 4)
f = Src<item=coal> @(0, 30)
g = Dst<item=coal> @(8, 30)
net n: a.take rate=0.5/s -> b.fill rate=0.5/s
net m: c.take rate=0.5/s -> e.fill rate=0.5/s
net k: f.take rate=0.5/s -> g.fill rate=0.5/s
'''
N = ["~n/i0 inserter 1,0 W net=n"] + belts("~n/b", 0, 2, 7) + ["~n/i1 inserter 7,0 W net=n"]
M = (["~m/i0 inserter 1,4 W net=m"] + belts("~m/b", 4, 2, 7, net="m")
     + ["~m/i1 inserter 7,4 W net=m"])
K = (["~k/i0 inserter 1,30 W net=k"] + belts("~k/b", 30, 2, 7, net="k")
     + ["~k/i1 inserter 7,30 W net=k"])
#: a second hand of n feeds a belt running south into the side of m's belt: n leaks onto m
SIDE = ["~n/x inserter 3,1 N net=n", "~n/y0 transport-belt 3,2 S net=n",
        "~n/y1 transport-belt 3,3 S net=n"]


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


def both(d, layout, t, net):
    """The scoped and the whole readings of ``net``, each as text."""
    out = []
    for s in (True, False):
        out.append((repr(calls.judge(d, layout, t, catalog=cat(), only=net, _scope=s)),
                    calls.net_met(d, layout, t, net, catalog=cat(), _scope=s),
                    calls.net_carried(d, layout, t, net, catalog=cat(), _scope=s)))
    return out


class Scope(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.d = design(SRC)
        cls.t = asks(cls.d)

    def test_J7_a_scoped_reading_is_the_whole_reading(self):
        for rows in (N + M + K, N + M + K + SIDE, N + K):
            lay_ = lay(standing(self.d), rows)
            for net in ("n", "m", "k"):
                a, b = both(self.d, lay_, self.t, net)
                self.assertEqual(a, b, (net, rows))

    def test_J7_the_scope_takes_in_the_belt_a_net_leaks_onto_and_not_a_far_net(self):
        from fk.judge import flat as flatmod
        lay_ = lay(standing(self.d), N + M + K + SIDE)
        fl = flatmod.flatten(self.d, lay_, self.t)
        sc = scope.scoped(fl, lay_, cat(), [x for x in fl.nets if x.net == "n"])
        keys = set(sc.layout.entities)
        self.assertTrue({"~m/b4", "~m/b5"} <= keys)        # the belt n side-loads onto
        self.assertFalse(any(k.startswith("~k/") for k in keys))
        j = calls.judge(self.d, lay_, self.t, catalog=cat(), only="n")
        self.assertTrue(any(x.leaks for x in j.nets if x.net == "n"))

    def test_J7_a_piece_taken_out_is_read_at_once(self):
        whole = lay(standing(self.d), N + M + K)
        self.assertTrue(calls.net_met(self.d, whole, self.t, "n", catalog=cat()))
        self.assertTrue(readings.net_met(self.d, whole, self.t, "n", catalog=cat()))
        cut = whole.with_entities(remove=["~n/b4"])
        self.assertFalse(calls.net_met(self.d, cut, self.t, "n", catalog=cat()))
        self.assertFalse(readings.net_met(self.d, cut, self.t, "n", catalog=cat()))
        # a piece turned in place (a new entity value under the same key) is read too
        turned = lay(whole, ["~n/b4 transport-belt 4,0 W net=n"])
        self.assertFalse(calls.net_met(self.d, turned, self.t, "n", catalog=cat()))

    def test_J7_the_debug_check_compares_both_readings(self):
        os.environ["FK_JUDGE_SCOPE_CHECK"] = "1"
        try:
            before = calls._checks[0]
            calls.net_met(self.d, lay(standing(self.d), N + M + K + SIDE), self.t, "m",
                          catalog=cat())
            self.assertEqual(calls._checks[0], before + 1)
        finally:
            del os.environ["FK_JUDGE_SCOPE_CHECK"]


if __name__ == "__main__":
    unittest.main()
