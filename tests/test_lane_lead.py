"""Which driver carries the trunk (router 5.0, target 3).

The lane search lays a net a leg at a time: the first driver's leg runs to the goal and every
other driver joins it. The reroute rounds look at branches again, never at which driver the
trunk starts from, so a first driver that stands a row off the belt end drew the trunk along its
own row with a jog at the far end, and the driver on the end's row side-loaded onto it (shape's
``m/g``: 20 belts where 19 do). Each other machine driver leads once (``lanesearch._leads``) and
the cheapest tree that leaves no machine with less is the net's."""
import unittest

from fkcore import lanesearch as ls
from fkcore.steiner import Grid

A = 1
EAST = next(h for h in range(4) if ls.DX[h] == 1)


def _grid(rects, w=30, h=14):
    occ = {(x, y) for x0, y0, x1, y1 in rects for x in range(x0, x1) for y in range(y0, y1)}
    occ |= {(x, y) for x in range(-1, w + 1) for y in (-1, h)}
    occ |= {(x, y) for x in (-1, w) for y in range(-1, h + 1)}
    return Grid(occ, (), {0: set(), 1: set()})


def _job(srcs, end=(25, 6), rounds=3):
    return ls.LaneJob(["a"], sources={A: list(srcs)},
                      goals=[ls.Fixed("out", end, EAST, (ls.ANY, ls.ANY), nets={A})],
                      rounds=rounds)


def _led(grid, job, n):
    """The tree with driver ``n`` first, as the search lays it with no other try."""
    return ls._route_tree(grid, job, A, {}, {}, None, 60000, [], ls.phys.table(), lead=n)


class TheCheapestDriverLeads(unittest.TestCase):
    # shape's m/g: a on rows 4-6, b one row lower, the belt end on b's top row
    SRCS = [("a", (4, 4, 7, 7)), ("b", (7, 6, 10, 9))]

    def routes(self, srcs):
        grid = _grid([rc for _k, rc in srcs])
        job = _job(srcs)
        res = ls.route(grid, job)
        self.assertEqual(res.problems, [], res.log)
        return grid, job, res

    def check(self, srcs):
        grid, job, res = self.routes(srcs)
        tree = res.trees[A]
        # every driver's hand is on the tree and the end is met
        self.assertEqual(sorted({d[3] for d in tree.drops}), sorted(k for k, _rc in srcs))
        self.assertTrue(tree.goals_ok(job.goals, strict=True))
        # no driver leading alone gives a cheaper tree than the one the search returned
        for n in range(len(srcs)):
            other, probs = _led(grid, job, n)
            if not probs:
                self.assertLessEqual(tree.cost(), other.cost() + 1e-9,
                                     f"driver {srcs[n][0]} first is cheaper: {res.log}")
        return res

    def test_the_trunk_runs_on_the_belt_ends_row(self):
        grid, job, res = self.routes(self.SRCS)
        first, _p = _led(grid, job, 0)
        second, _p = _led(grid, job, 1)
        self.assertLess(second.cost(), first.cost(), "the case: b first is the cheaper tree")
        self.check(self.SRCS)
        self.assertTrue(any("b leads" in line for line in res.log), res.log)
        # the trunk has no jog at the far end: every belt past the drivers is on the end's row
        far = [s for s in res.trees[A].own() if s[0] > 12]
        self.assertTrue(far and all(s[1] == 6 for s in far), sorted(far))

    def test_whichever_order_the_job_names_them_in(self):
        a = self.check(self.SRCS)
        b = self.check(self.SRCS[::-1])
        self.assertEqual(a.trees[A].cost(), b.trees[A].cost())

    def test_three_drivers(self):
        self.check(self.SRCS + [("c", (12, 9, 15, 12))])

    def test_a_first_driver_that_is_cheapest_stays_first(self):
        grid, job, res = self.routes(self.SRCS[::-1])
        self.check(self.SRCS[::-1])
        self.assertFalse(any(" leads " in line for line in res.log), res.log)

    def test_no_rounds_no_other_lead(self):
        # the reroute rounds are the search's effort (``LaneJob.rounds``): none, one tree
        srcs = self.SRCS
        grid = _grid([rc for _k, rc in srcs])
        res = ls.route(grid, _job(srcs, rounds=0))
        self.assertEqual(res.problems, [], res.log)
        self.assertEqual(res.trees[A].leads, [])


if __name__ == "__main__":
    unittest.main()
