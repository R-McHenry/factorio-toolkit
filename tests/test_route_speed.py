"""The review of 5.0, empirical[5] and negotiation[2]: work a unit's routing did again that it
had done (the same search on the same ground, the confirming round of every propagation, a
host chain walked from each of its tiles, a machine's hand rows, a tree's walk), each kept once
now, the routes as they were. Each test fails without its fix."""
import random
import unittest
from unittest import mock

from fkcore import centres, expand, lang, lanephys, lanesearch as ls, route, unitroute
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate
from fkcore.steiner import Grid

A, B = 1, 2

GREEN_CELL = """
fe    = Chest<requester, item=iron-plate, rate=2/s> @(0, 0)
cu    = Chest<requester, item=copper-plate, rate=3/s> @(0, 10)
cable = AsmRow<n=3, recipe=copper-cable> @(4, 9)
circ  = AsmRow<n=2, recipe=electronic-circuit> @(4, 1)
box   = Chest<provider> @(22, 5)
net fe: fe -> circ
net cu: cu -> cable
net w:  cable -> circ
net gc: circ -> box
"""


def _grid(w=20, h=16):
    occ = {(x, y) for x in range(-1, w + 1) for y in (-1, h)}
    occ |= {(x, y) for x in (-1, w) for y in range(-1, h + 1)}
    return Grid(occ, (), {0: set(), 1: set()})


def _sig(layout):
    return sorted((e.key, e.name, e.x, e.y, e.dir, sorted(e.attrs.items()))
                  for e in layout.entities.values())


class SameSearchOnce(unittest.TestCase):
    """A net searched again on the same ground at the same prices (the rounds, settle,
    tighten and the tries put back ask it) takes the first search's answer: fewer searches,
    the same routes."""

    def routed(self, memo=True):
        cat = Catalog.load()
        f = lang.parse(GREEN_CELL, "g.fk")
        flat = elaborate(f, dict(f.modules), cat, "g")
        lay = centres.enter(expand.expand_factory(flat, cat)[0], cat)
        real, n = route._route_one, [0]

        def counted(*a, **kw):
            n[0] += 1
            return real(*a, **kw)
        with mock.patch.object(route, "_route_one", counted):
            if memo:
                r = route.route_layout(flat, lay, cat)
            else:
                # (every key a new one: no search is ever answered from an earlier one)
                with mock.patch.object(route, "_soft_key", lambda soft: object()):
                    r = route.route_layout(flat, lay, cat)
        return r, n[0]

    def test_fewer_searches_same_routes(self):
        r1, n1 = self.routed(memo=False)
        r2, n2 = self.routed(memo=True)
        self.assertEqual(_sig(r1.layout), _sig(r2.layout))
        self.assertEqual(sorted(r1.failed), sorted(r2.failed))
        self.assertLess(n2, n1)

    def test_far_ground_not_handed_on(self):
        """What stands far outside the unit's box is in no ground its searches are handed
        (negotiation[2]: every ground was the whole layout), and the routes are the same."""
        cat = Catalog.load()
        f = lang.parse(GREEN_CELL, "g.fk")
        flat = elaborate(f, dict(f.modules), cat, "g")
        lay0 = centres.enter(expand.expand_factory(flat, cat)[0], cat)
        lay1 = centres.enter(expand.expand_factory(flat, cat)[0], cat)
        w, h = lay1.box[2] + 1, lay1.box[3] + 1
        for i in range(300):
            lay1.add(centres.Entity(f"far/c{i}", "wooden-chest", w + 100 + (i % 30) + 0.5,
                                h + 100 + i // 30 + 0.5, None, {}))
        real, sizes = route._route_one, []

        def seen(cat_, job, ents, *a, **kw):
            sizes.append(sum(1 for e in ents if e.key.startswith("far/")))
            return real(cat_, job, ents, *a, **kw)
        r0 = route.route_layout(flat, lay0, cat)
        with mock.patch.object(route, "_route_one", seen):
            r1 = route.route_layout(flat, lay1, cat)
        self.assertTrue(sizes)
        self.assertEqual(max(sizes), 0)
        self.assertEqual([x for x in _sig(r1.layout) if not x[0].startswith("far/")],
                         _sig(r0.layout))

    def test_ground_named_by_its_routes(self):
        st = unitroute.UnitState(None, [object() for _ in range(5)])
        st.routes = {"a": [1, 2], "b": [3], "c": [4, 5, 6]}
        g = st.ground("b", ["a", "b", "c"])
        self.assertIsInstance(g, unitroute.Ground)
        self.assertEqual(len(g), 5 + 2 + 3)
        self.assertEqual(g.key, (("a", id(st.routes["a"])), ("c", id(st.routes["c"]))))
        self.assertEqual(g.key, st.ground("b", ["a", "b", "c"]).key)
        st.routes["a"] = [1, 2]             # a new route of the same carriers: a new ground
        self.assertNotEqual(g.key, st.ground("b", ["a", "b", "c"]).key)


class RateModelOnce(unittest.TestCase):
    """A build solves the design's rate model once and the sizing's unbounded model once
    (each step solved it again, six solves a build: 30 of z2_35's 34 s)."""

    def test_two_solves(self):
        from fkcore import rates
        cat = Catalog.load()
        f = lang.parse(GREEN_CELL, "g.fk")
        flat = elaborate(f, dict(f.modules), cat, "g")
        lay = centres.enter(expand.expand_factory(flat, cat)[0], cat)
        real, calls = rates.solve, []

        def solve(flat_, *a, **kw):
            calls.append(bool(kw.get("unbounded")))
            return real(flat_, *a, **kw)
        with mock.patch.object(rates, "solve", solve):
            route.route_layout(flat, lay, cat)
        self.assertEqual(sorted(calls), [False, True])


class OneRoundWhenInOrder(unittest.TestCase):
    """A tree whose states are walked each after what feeds it propagates in one round: the
    round that only confirmed it is not run."""

    def test_straight_run(self):
        tree = ls.LaneTree(_grid(), A)
        row = [(x, 2, 1, 0) for x in range(8)]
        tree.roots[row[0]] = ((A, A), ("start", 1))
        for a, b in zip(row, row[1:]):
            tree.succ[a] = ("step", b)
        tree.touch()
        real, calls = ls._ids, [0]

        def ids(*a, **kw):                  # once a state a round
            calls[0] += 1
            return real(*a, **kw)
        with mock.patch.object(ls, "_ids", ids):
            self.assertTrue(tree.propagate())
        self.assertEqual(calls[0], len(row))            # was 2 * len(row)
        self.assertEqual({tree.lanes[s] for s in row}, {(A, A)})

    def test_trial_takes_the_shape_once(self):
        """A trial (a copy with a phantom feed, ``_tree_entries``) propagated on the shape the
        first trial read ends as one that reads the shape itself."""
        tree = ls.LaneTree(_grid(), A)
        row = [(x, 2, 1, 0) for x in range(6)]
        side = [(3, y, 2, 0) for y in range(0, 2)]          # a branch side-loading row[3]
        tree.roots[row[0]] = ((A, A), ("start", 1))
        tree.roots[side[0]] = ((A, ls.EMPTY), ("start", 2))
        for a, b in zip(row, row[1:]):
            tree.succ[a] = ("step", b)
        tree.succ[side[0]] = ("step", side[1])
        tree.succ[side[1]] = ("side", row[3])
        tree.touch()
        tree.propagate()
        shape = None
        for s in tree.states():
            for src in range(4):
                for ln in ((A, ls.EMPTY), (ls.EMPTY, A), (B, ls.EMPTY)):
                    t1, t2 = tree.copy(), tree.copy()
                    ok1 = t1.propagate([(s, src, ln)])
                    ok2 = t2.propagate([(s, src, ln)], plan=shape)
                    shape = t2.last_plan
                    self.assertEqual((ok1, t1.lanes), (ok2, t2.lanes), (s, src, ln))

    def test_fed_kept(self):
        """``_fed_ids`` is ``lanephys.fed`` over lane ids, one answer a carrier and feeds."""
        r = random.Random(5)
        for _k in range(500):
            kind = r.choice(("belt", "ug_in", "ug_out", "splitter"))
            d = r.choice((0, 4, 8, 12))
            feeds = tuple((r.choice((0, 4, 8, 12)), (r.choice((ls.EMPTY, A, B)),
                                                     r.choice((ls.EMPTY, A, B))))
                          for _ in range(r.randint(0, 3)))
            want = lanephys.fed(kind, d, [(h, ls._lane_sets(ln)) for h, ln in feeds])
            self.assertEqual(ls._fed_ids(kind, d, feeds), want)
            self.assertEqual(ls._fed_ids(kind, d, feeds), want)


class HostWalkOnce(unittest.TestCase):
    """``_down_bad`` says in one pass what ``_down_ok`` says walking from each tile and lane."""

    def test_same_as_the_walk(self):
        r = random.Random(7)
        for _case in range(200):
            items, x, y, h = [], 0, 0, 0
            for k in range(r.randint(2, 12)):
                lanes = tuple(r.choice((ls.EMPTY, ls.EMPTY, A, B)) for _ in (0, 1))
                kind = "belt"
                items.append(((x, y), h, kind, lanes))
                if r.random() < 0.3:
                    h = (h + r.choice((1, 3))) % 4
                x, y = x + ls.DX[h], y + ls.DY[h]
                if (x, y) in {t for t, *_r in items}:
                    break
            hosts = ls.build_hosts(items, lambda t: True)
            for host in hosts.values():
                host.ends = r.random() < 0.05
                host.poison = r.random() < 0.05
            met, goals = {}, []
            bad = ls._down_bad(hosts, A, goals, met)
            for t in hosts:
                for ln in (0, 1):
                    self.assertEqual((t, ln) not in bad,
                                     ls._down_ok(hosts, t, ln, A, goals, met), (items, t, ln))


class HandRowsOnce(unittest.TestCase):
    """A machine's hand rows off a tile are worked out once; ``free`` is still asked each
    time."""

    def test_rows(self):
        tap = ls.Tap("m", (5, 5, 8, 8), {A})
        tap.inserters = ["inserter", "long-handed-inserter"]
        r = random.Random(3)
        for _k in range(300):
            tile = (r.randint(0, 12), r.randint(0, 12))
            blocked = {(r.randint(0, 12), r.randint(0, 12)) for _ in range(20)}
            want = []
            for h in range(4):
                for name in tap.inserters:
                    d = 2 if name == "long-handed-inserter" else 1
                    q = (tile[0] + ls.DX[h] * d, tile[1] + ls.DY[h] * d)
                    p = (q[0] + ls.DX[h] * d, q[1] + ls.DY[h] * d)
                    if q not in blocked and 5 <= p[0] < 8 and 5 <= p[1] < 8:
                        want.append(q)
            self.assertEqual([row[0] for row in tap.hands_at(tile, lambda q: q not in blocked)],
                             want)
        n = len(tap._geo)
        tap.hands_at((6, 4), lambda q: True)
        tap.hands_at((6, 4), lambda q: False)
        self.assertLessEqual(len(tap._geo), n + 1)


class WalkKept(unittest.TestCase):
    """``LaneTree.states`` keeps its walk while the moves and roots stand, and walks again
    after any change to them (a copy's own)."""

    def test_kept_and_renewed(self):
        tree = ls.LaneTree(_grid(), A)
        row = [(x, 2, 1, 0) for x in range(5)]
        tree.roots[row[0]] = ((A, A), ("start", 1))
        for a, b in zip(row, row[1:3]):
            tree.succ[a] = ("step", b)
        self.assertEqual(tree.states(), row[:3])
        with mock.patch.object(ls.LaneTree, "_walk", side_effect=AssertionError("walked")):
            self.assertEqual(tree.states(), row[:3])
        tree.succ[row[2]] = ("step", row[3])
        self.assertEqual(tree.states(), row[:4])
        t2 = tree.copy()
        t2.succ.pop(row[2])
        self.assertEqual(t2.states(), row[:3])
        self.assertEqual(tree.states(), row[:4])
        tree.roots.setdefault(row[4], ((A, A), ("start", 1)))
        self.assertEqual(tree.states(), row[:5])
        got = tree.states()
        got.append("x")                                  # a caller's list is its own
        self.assertEqual(tree.states(), row[:5])


if __name__ == "__main__":
    unittest.main()
