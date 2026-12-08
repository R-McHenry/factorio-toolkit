"""A lane tree lays nothing over itself (5.0 overlap).

A leg out of a splitter cut into the tree (``_tree_starts``) could turn back over that
splitter's half beside the belt, which is not laid until the leg is: a belt and a splitter on
one tile (redgreen's ``iron`` once template frames were ground). ``_leg_clear`` refuses such a
start as it refuses a drop's hand tile, and every step that accepts a tree refuses one whose
carriers share a tile (``LaneTree.overlaps``). Random one-net jobs from a belt start, several
taps and machine drivers, rounds on."""
import os
import random
import time
import unittest
from unittest import mock

from fkcore import lanesearch as ls
from fkcore.steiner import Grid, split_tiles

A = 1


def _grid(occ, w=20, h=16):
    occ = set(occ)
    occ |= {(x, y) for x in range(-1, w + 1) for y in (-1, h)}
    occ |= {(x, y) for x in (-1, w) for y in range(-1, h + 1)}
    return Grid(occ, (), {0: set(), 1: set()})


def _case(seed):
    r = random.Random(seed)
    rects = []

    def place(wd=1, ht=1):
        for _ in range(100):
            x, y = r.randint(1, 18 - wd), r.randint(1, 14 - ht)
            rc = (x, y, x + wd, y + ht)
            if all(rc[2] + 1 <= o[0] or o[2] + 1 <= rc[0] or rc[3] + 1 <= o[1]
                   or o[3] + 1 <= rc[1] for o in rects):
                rects.append(rc)
                return rc
        return None
    srcs = [(f"s{i}", place(2, 2)) for i in range(r.randint(0, 2))]
    taps = [place(r.randint(1, 3), r.randint(1, 3)) for _ in range(r.randint(2, 5))]
    if any(x is None for _k, x in srcs) or any(x is None for x in taps):
        return None
    occ = {(x, y) for rc in rects for x in range(rc[0], rc[2]) for y in range(rc[1], rc[3])}
    start = (r.randint(0, 19), 0)
    if start in occ:
        return None
    goals = [ls.Tap(f"t{i}", rc, {A}) for i, rc in enumerate(taps)]
    job = ls.LaneJob(["a"], starts={A: [(start, 2, (A, A))]}, sources={A: srcs}, goals=goals,
                     rounds=3, no_stub=True)
    return occ, job


def _shared(tree):
    """The tiles two own carriers share, counted here apart from ``LaneTree.overlaps``."""
    owners = {}
    for s in tree.own():
        owners.setdefault((s[0], s[1]), set()).add(s)
        mv = tree.succ.get(s)
        if mv and mv[0] == "split":
            for t in split_tiles(s, mv[1]):
                owners.setdefault(t, set()).add(("splitter", s))
    for q, *_r in tree.taps + tree.drops + tree.links:
        owners.setdefault(q, set()).add(("ins", q))
    return sorted(t for t, o in owners.items() if len(o) > 1)


class NoSelfOverlap(unittest.TestCase):
    SEEDS = [599, 2686]       # each laid a belt on its own splitter's half before the fix

    def check(self, seed):
        case = _case(seed)
        if case is None:
            return
        occ, job = case
        res = ls.route(_grid(occ), job, limit=8000)
        self.assertEqual(_shared(res.trees[A]), [], f"seed {seed}: {res.log}")

    def test_known_seeds(self):
        for seed in self.SEEDS:
            self.check(seed)

    def test_known_seeds_by_the_leg_alone(self):
        """The leg is fixed at the cause: with the tree check off, still no overlap."""
        real = ls.LaneTree.overlaps
        ls.LaneTree.overlaps = lambda self: []
        try:
            for seed in self.SEEDS:
                self.check(seed)
        finally:
            ls.LaneTree.overlaps = real

    def test_fuzz(self):
        t0 = time.time()                 # a few seconds of random jobs
        for seed in range(10000, 11000):
            if time.time() - t0 > 4.0:
                break
            self.check(seed)

    def test_overlaps_sees_a_belt_on_a_splitter_half(self):
        tree = ls.LaneTree(_grid(()), A)
        row = [(x, 2, 1, 0) for x in range(4)]
        tree.roots[row[0]] = ((A, A), ("start", 1))
        tree.succ[row[0]] = ("split", 3, row[2], (2, 1, 1, 0))
        tree.succ[row[2]] = ("step", row[3])
        tree.touch()
        self.assertEqual(tree.overlaps(), [])
        tree.succ[(2, 1, 1, 0)] = ("step", (1, 1, 2, 0))   # back over the half at (1, 1)
        tree.touch()
        self.assertEqual(tree.overlaps(), [(1, 1)])


class EveryStartAlone(unittest.TestCase):
    """5.0 integ: a leg is refused at its end when it runs over itself, and the states it went
    through are then closed to the other starts: the search from every start at once finding
    nothing does not say that no start has a leg. The search says that it refused one
    (``sp.refused``, kernel 0.5.5), and ``_leg_clear`` then asks each start alone (redgreen's
    gear kept off a box: tests.test_footprint ``test_net_line_avoid``). Asked alone, a start's
    own tile is shut (``sp.extra``) for that search only (review fixes, balancers, d5c372e: a
    leg that steps back onto it is refused at its end anyway, and its loop closed the clean
    way round), so one start is asked again too."""

    class Spec:
        refused = False

        def __init__(self, extra=()):
            self.extra = set(extra)

    def clear(self, alone, refused=True, n=4):
        calls = []
        sp = self.Spec()

        def leg(sp, starts, _targets, _limit):
            calls.append([s[0] for s in starts])
            tiles = {(s[0][0], s[0][1]) for s in starts}
            sp.refused = False
            if len(starts) > 1:
                self.assertFalse(sp.extra & tiles)          # no start shut when asked together
                sp.refused = refused
                return None
            self.assertEqual(sp.extra, tiles)               # alone: its own tile shut, no other
            cost = alone.get(starts[0][0])
            return None if cost is None else ([(starts[0][0], -1)], 0, cost)
        starts = [((x, 0, 1, 0, 1, 1), 2.0) for x in range(n)]
        with mock.patch.object(ls, "_leg", leg):
            got = ls._leg_clear(sp, starts, {}, [0], 100)
        self.assertEqual(sp.extra, set())                   # every shut tile opened again
        return got, calls

    def test_the_cheapest_leg_of_the_starts_tried_alone(self):
        a, b, c = (1, 0, 1, 0, 1, 1), (2, 0, 1, 0, 1, 1), (3, 0, 1, 0, 1, 1)
        got, calls = self.clear({a: 9.0, b: 7.0, c: 7.0})
        self.assertEqual(got, ([(b, -1)], 0, 7.0))          # the first of equals
        self.assertEqual(len(calls), 5)                     # all at once, then each alone

    def test_not_where_the_search_refused_no_leg(self):
        # no leg and none refused: no start has one, and none is asked alone (every start
        # would cost a whole search)
        got, calls = self.clear({(1, 0, 1, 0, 1, 1): 3.0}, refused=False)
        self.assertIsNone(got)
        self.assertEqual(len(calls), 1)

    def test_no_start_has_one(self):
        got, calls = self.clear({})
        self.assertIsNone(got)
        self.assertEqual(len(calls), 5)

    def test_one_refused_start_is_asked_again_with_its_tile_shut(self):
        # (it was asked once before d5c372e: alone again, the same search refused the same leg)
        for extra, after in ((set(), set()), ({(0, 0)}, {(0, 0)})):
            calls = []
            sp = self.Spec(extra)

            def leg(sp, starts, _targets, _limit):
                calls.append((len(starts), (0, 0) in sp.extra))
                sp.refused = True
                return None
            with mock.patch.object(ls, "_leg", leg):
                self.assertIsNone(ls._leg_clear(sp, [((0, 0, 1, 0, 1, 1), 0.0)], {}, [0], 100))
            self.assertEqual(calls, [(1, bool(extra)), (1, True)])
            self.assertEqual(sp.extra, after)             # a tile shut before stays shut

    def test_the_search_says_that_it_refused_a_leg(self):
        # seed 395: a search from several starts finds no leg after refusing one that ran over
        # itself; the kernel says so, as Python does
        occ, job = _case(395)
        real, seen = ls._leg, []

        def leg(sp, starts, targets, limit=60000):
            got = real(sp, starts, targets, limit)
            if got is None and len(starts) > 1:
                said = sp.refused
                self.assertIsNone(ls._leg_py(sp, starts, targets, limit))
                self.assertEqual(sp.refused, said)
                seen.append(said)
            return got
        with mock.patch.object(ls, "_leg", leg):
            ls.route(_grid(occ), job, limit=20000)
        self.assertIn(True, seen)

    def test_a_refused_leg_cut_short_in_both(self):
        # kernel 0.5.12: a leg gives up ``LEG_CUT`` states after its first refused hit; the
        # kernel gives up at the state Python does (FK_NATIVE=check compares every leg and its
        # word that it refused one). Seed 599 at a cut of 5 has legs the cut ends with no leg
        # where the search on to the limit finds one
        if not ls.native_on():
            self.skipTest("no kernel")
        occ, job = _case(599)
        real, cut = ls._leg_py, []

        def leg_py(sp, starts, targets, limit):
            got = real(sp, starts, targets, limit)
            said = sp.refused
            if got is None and said:
                with mock.patch.object(ls, "LEG_CUT", 0):
                    if real(sp, starts, targets, limit) is not None:
                        cut.append(len(starts))
                sp.refused = said
            return got
        with mock.patch.object(ls, "LEG_CUT", 5), mock.patch.object(ls, "_leg_py", leg_py), \
                mock.patch.dict(os.environ, {"FK_NATIVE": "check"}):
            ls.route(_grid(occ), job, limit=20000)
        self.assertTrue(cut)


if __name__ == "__main__":
    unittest.main()
