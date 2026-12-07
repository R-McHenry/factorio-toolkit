"""A lane tree lays nothing over itself (5.0 overlap).

A leg out of a splitter cut into the tree (``_tree_starts``) could turn back over that
splitter's half beside the belt, which is not laid until the leg is: a belt and a splitter on
one tile (redgreen's ``iron`` once template frames were ground). ``_leg_clear`` refuses such a
start as it refuses a drop's hand tile, and every step that accepts a tree refuses one whose
carriers share a tile (``LaneTree.overlaps``). Random one-net jobs from a belt start, several
taps and machine drivers, rounds on."""
import random
import time
import unittest

from fkcore import lanesearch as ls
from fkcore.steiner import Grid, Tree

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
            for t in Tree.split_tiles(s, mv[1]):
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


if __name__ == "__main__":
    unittest.main()
