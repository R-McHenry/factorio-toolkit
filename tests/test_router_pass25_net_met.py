"""The router's "is this net met" test is the judge's cheap reading (S2; router pass 25).

``standing.plan`` keeps a standing route and ``crossing._met`` keeps a grown one only when the
judge says the net is met. Both now ask ``fk.judge.calls.net_met``, which gives the same answer
as reading the net's line of ``judge_net`` but stops at "not met" without the per-end solves
(``crossing.net_met``, made once for one content; a whole reading already made answers it).
"""
import unittest

from fk.router import Options, crossing
from fk.router import standing as st
from fk.router.calls import _judge_for

from tests._judgekit import cat, judge
from tests.test_holds_h import Shared


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


class NetMet(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.s = Shared()

    def cut(self):
        lay = self.s.shared
        gone = [e.key for e in lay.entities.values()
                if e.owner == "~a_fe" and e.name == "transport-belt" and lay.xy(e)[0] == 23]
        return lay.with_entities(remove=gone)

    def test_S2_the_same_answer_as_the_full_reading(self):
        s = self.s
        for lay in (s.shared, self.cut()):
            for net in ("a_fe", "b_cu", "nosuch"):
                with self.subTest(net=net):
                    crossing._JUDGED.clear()
                    full = st._satisfied(crossing.judge_net(s.d, lay, s.t, net, catalog=cat()),
                                         net)
                    crossing._JUDGED.clear()
                    self.assertEqual(crossing.net_met(s.d, lay, s.t, net, catalog=cat()), full)

    def test_S2_the_plan_asks_the_cheap_reading(self):
        s = self.s
        lay = self.cut()
        jf = _judge_for(s.d, lay, s.t, cat(), whole=True)
        self.assertTrue(callable(getattr(jf, "met", None)))
        asked = []
        met = jf.met
        jf.met = lambda n: asked.append(n) or met(n)
        p = st.plan(s.d, lay, s.t, Options(), jf, (), cat())
        self.assertEqual(p.word("a_fe"), st.GROW)
        self.assertIn("a_fe", asked)
        self.assertEqual(judge(s.d, lay, s.t).verdict.complete, False)


if __name__ == "__main__":
    unittest.main()
