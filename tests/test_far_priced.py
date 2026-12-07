"""The finish, target 3: a machine one long hand serves has the long hand priced against the
short one and the belts a short one would cost, in one search; short hands first stays for the
machine a long hand alone would leave short (``Tap.far_now``, ``Put.far_now``). A driver
machine a set of long hands serves (two side by side) has the set priced the same way, and the
set is laid whole or not started."""
import unittest

from fkcore import handopts, lanesearch as ls
from fkcore.steiner import Grid

A = 1
E = 1
RATES = {"fast-inserter": 2.5, "long-handed-inserter": 1.2}
PRICES = {"fast-inserter": 2.0, "long-handed-inserter": 2.5}
MACHINE = (10, 6, 13, 9)
#: another net's belt along y=10, open only at x=0: it lies where the belt of a short hand under
#: the machine (on y=9) would; a long hand on y=9 picks over it from y=11
WALL = {(x, 10) for x in range(1, 20)}
ROW = 11


def grid(occ, w=20, h=16):
    occ = set(occ)
    occ |= {(x, y) for x in range(-1, w + 1) for y in (-1, h)}
    occ |= {(x, y) for x in (-1, w) for y in range(-1, h + 1)}
    return Grid(occ, (), {0: set(), 1: set()})


def machine_tiles():
    x0, y0, x1, y1 = MACHINE
    return {(x, y) for x in range(x0, x1) for y in range(y0, y1)}


def opts(flow):
    return handopts.options(flow, RATES, PRICES, room={1: 6, 2: 6})


def tapped(flow, far_last=True, ask=None):
    job = ls.LaneJob(["a"], starts={A: [((8, ROW), E, (A, A))]},
                     goals=[ls.Tap("m", MACHINE, {A}, options=opts(flow), prices=PRICES,
                                   rates=RATES, flow=flow, ask=ask)],
                     far_last=far_last, no_stub=True)
    res = ls.route(grid(WALL | machine_tiles()), job)
    return job, res


def names(tree):
    return sorted(name for _q, name, _d, _sink, _arm in tree.taps)


class TapTest(unittest.TestCase):
    def test_a_long_hand_that_carries_the_ask_is_priced_against_the_belts(self):
        job, res = tapped(0.9)
        self.assertEqual(res.problems, [])
        t = res.trees[A]
        self.assertTrue(job.goals[0].far_now())
        self.assertEqual(names(t), ["long-handed-inserter"])
        # the hand stands over the wall from the belt it picks: no belt round the wall
        self.assertTrue(all(s[1] == ROW for s in t.own()), t.own())
        # and it carries what the machine asks
        self.assertGreaterEqual(job.goals[0].carried(job.goals[0].have(t)), 0.9)

    def test_a_makers_ask_decides_where_its_hands_are_not_sized(self):
        # a mall's maker: one hand of any kind (no flow), and the rate model's figure says
        # whether a long one carries it
        job, res = tapped(None, ask=0.3)
        self.assertEqual(res.problems, [])
        self.assertTrue(job.goals[0].far_now())
        self.assertEqual(names(res.trees[A]), ["long-handed-inserter"])
        job, res = tapped(None, ask=2.0)
        self.assertEqual(res.problems, [])
        self.assertFalse(job.goals[0].far_now())
        self.assertEqual(names(res.trees[A]), ["fast-inserter"])

    def test_an_ask_nobody_knows_keeps_the_short_hands_first(self):
        job, res = tapped(None)
        self.assertEqual(res.problems, [])
        self.assertFalse(job.goals[0].far_now())
        self.assertEqual(names(res.trees[A]), ["fast-inserter"])

    def test_a_short_hand_where_it_costs_no_more(self):
        # no wall: the short hand is the cheaper one and the belt to it no longer
        job = ls.LaneJob(["a"], starts={A: [((8, 10), E, (A, A))]},
                         goals=[ls.Tap("m", MACHINE, {A}, options=opts(0.9), prices=PRICES,
                                       rates=RATES, flow=0.9)], no_stub=True)
        res = ls.route(grid(machine_tiles()), job)
        self.assertEqual(res.problems, [])
        self.assertEqual(names(res.trees[A]), ["fast-inserter"])

    def test_short_hands_first_where_a_long_hand_would_leave_it_short(self):
        # 2/s: one fast hand or two long ones; the first long hand alone carries 1.2 of it
        job, res = tapped(2.0)
        self.assertEqual(res.problems, [])
        t = res.trees[A]
        self.assertFalse(job.goals[0].far_now())
        self.assertEqual(ls._far_rungs(job, job.goals, [0]), (False, True))
        self.assertEqual(names(t), ["fast-inserter"])
        self.assertGreaterEqual(job.goals[0].carried(job.goals[0].have(t)), 2.0)

    def test_the_rungs_of_a_leg(self):
        job, _res = tapped(0.9)
        self.assertEqual(ls._far_rungs(job, job.goals, [0]), (True,))


class PutTest(unittest.TestCase):
    def offers(self, flow, ask=None, more=()):
        put = ls.Put(opts(flow), PRICES, RATES, flow, ask=ask)
        job = ls.LaneJob(["a"], sources={A: [("s", MACHINE)]},
                         goals=[ls.Fixed("g0", (19, ROW), E, (ls.ANY, ls.ANY), nets={A})],
                         puts={"s": put}, no_stub=True)
        return job, put, ls.route(grid(WALL | machine_tiles() | set(more)), job)

    def carried(self, put, tree):
        return put.carried(ls._puts_of(tree, "s"))

    def test_a_driver_a_long_hand_serves_is_offered_every_hand_at_once(self):
        job, put, res = self.offers(0.5)
        self.assertTrue(put.far_now())
        self.assertEqual(res.problems, [])
        t = res.trees[A]
        self.assertEqual([d[1] for d in t.drops], ["long-handed-inserter"], t.drops)
        self.assertTrue(all(s[1] == ROW for s in t.own()), t.own())

    def test_a_driver_two_long_hands_serve_takes_the_set_side_by_side(self):
        # 2/s: one fast hand, or two long ones (2.4/s) over the wall; the fast one's belt
        # would run round the wall
        job, put, res = self.offers(2.0)
        self.assertTrue(put.far_now())
        self.assertEqual(res.problems, [])
        t = res.trees[A]
        self.assertEqual(sorted(d[1] for d in t.drops), ["long-handed-inserter"] * 2, t.drops)
        self.assertTrue(all(s[1] == ROW for s in t.own()), t.own())
        self.assertGreaterEqual(self.carried(put, t), 2.0)
        self.assertEqual(t.short, {})

    def test_a_long_set_that_does_not_fit_whole_is_not_started(self):
        # one long hand has room over the wall and its second has none anywhere: the machine
        # is not left at 1.2/s of its 2, it takes the short hand and the belt round the wall
        x0, y0, x1, y1 = MACHINE
        ring = {(x, y) for x in range(x0 - 1, x1 + 1) for y in range(y0 - 1, y1 + 1)}
        ring -= machine_tiles() | {(x0, y1), (x0 - 1, y0 + 1)}
        # (a long hand also stands a tile off the machine: those tiles, or where it would drop)
        off = {(x, y0 - 2) for x in range(x0, x1)} | {(x1 + 1, y) for y in range(y0, y1)}
        off |= {(x0 - 4, y) for y in range(y0, y1)} | {(x0 - 3, y0 + 1)}
        job, put, res = self.offers(2.0, more=ring | off)
        self.assertTrue(put.far_now())
        self.assertEqual(res.problems, [])
        t = res.trees[A]
        self.assertTrue(any("short hands first" in ln for ln in res.log), res.log)
        self.assertEqual([d[1] for d in t.drops], ["fast-inserter"], t.drops)
        self.assertGreaterEqual(self.carried(put, t), 2.0)
        self.assertEqual(t.short, {})
        self.assertTrue(put.done(ls._puts_of(t, "s")))

    def test_a_source_that_puts_out_more_than_a_long_hand_carries(self):
        # mall's iron chest: no flow its hands are sized by, 2/s by the model
        job, put, res = self.offers(None, ask=2.0)
        self.assertFalse(put.far_now())
        self.assertEqual(res.problems, [])
        self.assertEqual([d[1] for d in res.trees[A].drops], ["fast-inserter"])


class AskTest(unittest.TestCase):
    """``route._end_ask`` and the mall rows of ``route._sizing`` on the mall example."""

    def test_the_mall_example_serves_its_source_with_a_hand_that_carries_it(self):
        import contextlib
        import io
        import shutil
        from tests import test_examples_docs as ted
        from fkcore import route
        real, seen = route.route_layout, []

        def spy(*a, **k):
            r = real(*a, **k)
            seen.append(r)
            return r
        route.route_layout = spy
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                _code, _summary, _checks, d = ted.paper_build("mall")
        finally:
            route.route_layout = real
        shutil.rmtree(d, True)
        r = seen[-1]
        # the iron chest puts out 2/s: no long hand (1.2/s) takes it off the chest
        fe = [e for key, e in r.layout.entities.items()
              if key.startswith("~fe/") and "inserter" in e.name]
        self.assertTrue(fe)
        lines = [ln for ln in r.lines if ln.startswith("short") and "router-bound" in ln]
        self.assertEqual([ln for ln in lines if "long-handed" in ln or " fe:" in ln], [], lines)


if __name__ == "__main__":
    unittest.main()
