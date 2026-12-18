"""A lane pair's pieces on a warm recompile (U1, F1; router pass 43, trial 42's finding).

bay-redbay round 4 routed, then routed again on its own result: c1/fep (short) was placed again
alone and its pieces shared with the kept c1/cup (``~c1/fep|c1/cup/...``, 78 of them) went with
it; cold 2 unresolved, warm 2 not routed and 4 unresolved. A piece two nets share is both nets':
where one is placed again the other is grown with it from what stands (``standing.plan``). No game.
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


class WarmPair(unittest.TestCase):

    def test_U1_a_warm_recompile_keeps_the_pair_partners_pieces(self):
        o = ROUNDS[3]
        d = api.elaborate(os.path.join(ROOT, "bay-redbay", "design.fk"))
        t = api.asks(d)
        cold = api.route(d, api.standing_layout(d, None), t, options=o)
        jc = api.judge(d, cold.layout, t, routed=cold, options=o)
        warm = api.route(d, api.standing_layout(d, cold.layout), t, options=o)
        jw = api.judge(d, warm.layout, t, routed=warm, options=o)
        gone = [k for k in cold.layout.entities if k not in warm.layout.entities and "|" in k]
        self.assertEqual(gone, [])
        self.assertEqual(jw.verdict.line(), jc.verdict.line())
        self.assertNotEqual(warm.of("c1/cup").state, "failed")
        self.assertTrue(warm.of("c1/cup").keys)


if __name__ == "__main__":
    unittest.main()
