"""A host grown around its seeded shared belts grows from them (H4, S3, S4; router pass 18).

The setup of ``tests/test_holds_h.py`` (Seeded): the iron belt along y 5 is the player's seed,
named ``b_cu|a_fe`` (the copper rider on its left lane), and one belt of it is gone. Before, the
host was grown from its own pieces alone: the carried router placed it again one row over (y 4)
beside the seeds, which then carried nothing. Now seeds on a shared belt go with the patch and are
kept (``kept_seeds``), handed over by the host's own lane (``ends._own_seed``): the gap is
filled and nothing else of the host is placed. (The rider, whose hand stood on the seeds, rides
the grown host: router pass 25, tests/test_router_pass25_rider_rides.py.)
"""
import unittest

from fk.router import standing as st

from tests._judgekit import judge, route
from tests.test_holds_h import Shared


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


class GrownFromSeeds(unittest.TestCase):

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

    def test_H4_S4_only_the_gap_is_placed(self):
        """H4, S4: the host's new belts stand on row 5 only (the gap), none on another row."""
        new = [e for e in self.r.layout.entities.values()
               if e.owner == "~a_fe" and e.owned_by != "player" and "belt" in e.name
               and e.key not in self.lay.entities]
        rows = {self.r.layout.xy(e)[1] for e in new}
        self.assertEqual(rows, {5}, [(e.key, self.r.layout.xy(e)) for e in new])

    def test_H4_the_seeds_stand_and_both_nets_are_complete(self):
        seeds = [k for k, e in self.lay.entities.items() if e.attr("seed")]
        for k in seeds:
            self.assertEqual(self.r.layout.xy(self.r.layout.entities[k]),
                             self.lay.xy(self.lay.entities[k]))
        j = judge(self.s.d, self.r.layout, self.s.t, routed=self.r)
        self.assertTrue(j.verdict.complete, j.lines)


if __name__ == "__main__":
    unittest.main()
