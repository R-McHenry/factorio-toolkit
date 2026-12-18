"""A host grown from its seeds on a shared belt, and its rider riding it (H2, H4, S2, S3; router
pass 25, item 3).

The setup of ``tests/test_router_pass18_h4_seeds.py``: the iron belt along y 5 is the player's
seed, named ``b_cu|a_fe`` (the copper rider on its left lane), and one belt of it is gone. Since
pass 18 the host grows from its seeds (only the gap is placed), but the rider, sent to be judged
again because its host changed (H2), was placed a belt of its own. Now the rider is judged on the
host's new route with its own standing hands (``again._riders_kept``): they meet it, so they
stand and it rides (KEPT), and the host's new belt in the gap names the rider on its lane.
"""
import unittest

from fk.router import standing as st
from fk.router.result import KEPT

from tests._judgekit import judge, route
from tests.test_holds_h import Shared


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


class RiderRides(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        s = cls.s = Shared()
        lay = s.shared
        belts = [e.key for e in lay.entities.values()
                 if e.owner == "~a_fe" and e.name == "transport-belt" and lay.xy(e)[0] >= 4]
        seeded = st.seed_pieces(lay, belts)
        cut = [k for k in belts if seeded.xy(seeded.entities[k])[0] == 23]
        cls.lay = seeded.with_entities(remove=cut)
        from fk.router import plan_routes
        p = plan_routes(s.d, cls.lay, s.t)
        cls.r = route(s.d, p.layout, s.t, plan=p)

    def test_H4_only_the_gap_is_placed(self):
        new = [e for e in self.r.layout.entities.values()
               if e.owner == "~a_fe" and e.owned_by != "player" and "belt" in e.name
               and e.key not in self.lay.entities]
        self.assertEqual([self.r.layout.xy(e) for e in new], [(23, 5)])

    def test_H1_both_nets_are_complete(self):
        j = judge(self.s.d, self.r.layout, self.s.t, routed=self.r)
        self.assertTrue(j.verdict.complete, j.lines)


if __name__ == "__main__":
    unittest.main()
