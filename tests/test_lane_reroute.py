"""Reroute rounds (5.0 step 1c) never return a tree with a hand dropping onto no belt.

A later driver joined by a hand onto another driver's belt (``drop_attach``) has no states of
its own, only a drop; taking up the belt it drops onto left the hand over nothing, and
``propagate`` skipped it. Random one-net jobs, several drivers and taps, rounds on."""
import random
import time
import unittest

from fkcore import lanesearch as ls
from fkcore.steiner import Grid

A = 1


def _grid(occ, w=20, h=16):
    occ = set(occ)
    occ |= {(x, y) for x in range(-1, w + 1) for y in (-1, h)}
    occ |= {(x, y) for x in (-1, w) for y in range(-1, h + 1)}
    return Grid(occ, (), {0: set(), 1: set()})


def _case(seed):
    r = random.Random(seed)
    rects = []

    def place():
        for _ in range(100):
            x, y = r.randint(1, 16), r.randint(1, 12)
            rc = (x, y, x + 1, y + 1)
            if all(rc[2] + 1 < o[0] or o[2] + 1 < rc[0] or rc[3] + 1 < o[1] or o[3] + 1 < rc[1]
                   for o in rects):
                rects.append(rc)
                return rc
        return None
    ns, ng = r.randint(2, 4), r.randint(1, 2)
    srcs = [(f"s{i + 1}", place()) for i in range(ns)]
    gl = [place() for _ in range(ng)]
    if any(rc is None for _k, rc in srcs) or any(rc is None for rc in gl):
        return None
    occ = {(x, y) for rc in rects for x in range(rc[0], rc[2] + 1)
           for y in range(rc[1], rc[3] + 1)}
    job = ls.LaneJob(["a"], sources={A: srcs},
                     goals=[ls.Tap(f"t{i}", rc, {A}) for i, rc in enumerate(gl)], rounds=3)
    return occ, job


def _orphans(tree):
    tiles = tree.tiles()
    rides = {(s[0], s[1]) for s in tree.rides}
    return [d for d in tree.drops if d[4] not in rides
            and not any(s[0] != "ins" for s in tiles.get(d[4], ()) if isinstance(s, tuple))]


class RerouteKeepsHands(unittest.TestCase):
    SEEDS = [228, 501, 679, 1039]      # each orphaned a driver's hand before the fix

    def check(self, seed):
        case = _case(seed)
        if case is None:
            return
        occ, job = case
        res = ls.route(_grid(occ), job, limit=8000)
        if res.problems:
            return
        self.assertEqual(_orphans(res.trees[A]), [], f"seed {seed}: {res.log}")

    def test_known_seeds(self):
        for seed in self.SEEDS:
            self.check(seed)

    def test_fuzz(self):
        t0 = time.time()                # a few seconds of random jobs
        for seed in range(2000, 2400):
            if time.time() - t0 > 4.0:
                break
            self.check(seed)

    def test_propagate_refuses_a_drop_onto_nothing(self):
        occ, job = _case(228)
        res = ls.route(_grid(occ), job, limit=8000)
        tree = res.trees[A].copy()
        tree.drops.append(((0, 0), "inserter", 0, "sx", (0, 1)))
        tree.touch()
        self.assertFalse(tree.propagate())


class StemSeesEveryTap(unittest.TestCase):
    def test_a_tap_met_second_on_a_state_still_ends_the_stem(self):
        """Review 7: ``stem(skip)`` built its ends from ``sink_at`` only, so skipping driver
        A's own tap there dropped the state where B's tap is met too (``also``), and A was
        offered the belt downstream of B: order-dependent."""
        def stem_with(first, second):
            tree = ls.LaneTree(_grid(()), A)
            row = [(x, 0, 1, 0) for x in range(6)]
            tree.roots[row[0]] = ((A, A), ("start", 1))
            for a, b in zip(row, row[1:]):
                tree.succ[a] = ("step", b)
            tree.sink_at[row[2]] = first
            tree.also[second] = row[2]
            tree.sink_at[row[5]] = 2
            return sorted(s[0] for s in tree.stem({0}))
        self.assertEqual(stem_with(1, 0), [0, 1, 2])    # B met first, A also
        self.assertEqual(stem_with(0, 1), [0, 1, 2])    # A met first, B also


if __name__ == "__main__":
    unittest.main()
