"""The bus test design (pass 39; corpus candidates ``bus-4-hand`` and ``bus-4-routed``): a 4-belt
bus with eight one-lane inputs, merged by the zero-area merges into one net four belts wide, a
4-to-4 balancer and four taps. Built by hand (the balancer and the taps are the player's) and
left to the router, the same nets; both routed and judged offline. No game."""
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


def routed(name, n):
    d = api.elaborate(os.path.join(ROOT, name, "design.fk"))
    t = api.asks(d)
    r = api.route(d, api.standing_layout(d, None), t, options=ROUNDS[n - 1])
    j = api.judge(d, r.layout, t, routed=r, options=ROUNDS[n - 1])
    return d, t, r, j


def first_complete(name):
    for n in range(1, len(ROUNDS) + 1):
        d, t, r, j = routed(name, n)
        if j.verdict.complete:
            return n, d, t, r, j
    return None, d, t, r, j


class BusByHand(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.n, cls.d, cls.t, cls.r, cls.j = first_complete("bus-4-hand")

    def test_C1_the_hand_built_bus_judges_complete_at_a_round(self):
        self.assertIsNotNone(self.n, self.j.lines)

    def test_S2_S3_the_router_places_only_the_tap_legs(self):
        lay = self.r.layout
        mine = [e for k, e in lay.entities.items() if k.startswith("~")]
        own = {c for e in lay.entities.values() if e.owner.startswith("bus/")
               for c in lay.cells(_cat(), e)}
        placed = {c for e in mine for c in lay.cells(_cat(), e)}
        self.assertFalse(placed & own)                     # nothing on the balancer or the taps
        # every piece is on a tap leg: west of the bus (x < 6) or east of it (x > 11)
        self.assertTrue(all(lay.xy(e)[0] < 6 or lay.xy(e)[0] > 11 for e in mine))
        self.assertEqual({lay.xy(e)[1] for e in mine}, {0, 3})

    def test_J1_the_judges_balance_test_reads_the_players_balancer(self):
        # a splitter of the balancer taken out: the shares are no longer one (N3 balance belt)
        lay = self.r.layout
        k = next(k for k, e in lay.entities.items()
                 if e.owner == "bus/c" and e.name == "splitter" and lay.xy(e) == (8, 16))
        j = api.judge(self.d, lay.with_entities(remove=[k]), self.t)
        self.assertFalse(j.verdict.complete)


class BusRouted(unittest.TestCase):

    def test_C1_the_routed_bus_judges_complete_at_a_round(self):
        n, d, t, r, j = first_complete("bus-4-routed")
        self.assertIsNotNone(n, j.lines)
        self.assertTrue(any(e.name == "splitter" for k, e in r.layout.entities.items()
                            if k.startswith("~")))


class Entries(unittest.TestCase):

    def test_C2_both_entries_load_measured(self):
        # first measured and stored in the corpus pass of 2026-12-14 (they were unscored before)
        for name in ("bus-4-hand", "bus-4-routed"):
            e = E.load(os.path.join(ROOT, name))
            self.assertTrue(e.layout and os.path.exists(e.layout))
            self.assertTrue(e.scores)
            self.assertTrue(all(s >= 0.95 for _, s in e.scores), e.scores)
            self.assertEqual(e.research, "none")


_C = []


def _cat():
    if not _C:
        from fk.facts.catalog import Catalog
        _C.append(Catalog.load())
    return _C[0]


if __name__ == "__main__":
    unittest.main()
