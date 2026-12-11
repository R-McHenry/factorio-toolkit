"""Router 5.0, the finish (W6): the driver side of the lane search. A drill is a start on its
drop tile (``LaneJob.mines``): no inserter, the lane the table's ``mine_lane`` names, and a row
of drills joins nearest the tree first, so it becomes one belt through the drop tiles. The carry
hop is the inserter move from a belt of the tree onto a new belt, offered only when ``carry`` is
priced. A source's two hands may share one tunnel under it: the first drops onto its entrance,
the second onto its exit."""
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

from fkcore import centres, connect, expand, lanephys, lanes, route
from fkcore import lanesearch as ls
from fkcore import steiner
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate_file

CAT = Catalog.load()


def _grid(blocked=()):
    return steiner.Grid(set(blocked))


class _Built(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fkdrv-")
        self.addCleanup(shutil.rmtree, self.dir, True)

    def write(self, name, ents, names):
        with open(os.path.join(self.dir, name), "w", encoding="utf-8") as fh:
            json.dump({"entities": ents, "names": names}, fh)

    def build(self, text, **kw):
        path = os.path.join(self.dir, "t.fk")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        flat = elaborate_file(path, CAT)
        lay, _notes = expand.expand_factory(flat, CAT)
        return flat, lay, route.route_layout(flat, centres.enter(lay, CAT), CAT, **kw)

    def laid(self, r, net):
        return [e for k, e in r.layout.entities.items() if k.startswith(f"~{net}/")]


class DrillRowTest(_Built):
    """Eight drills in a row, dropping south, into one chest."""

    N = 8

    def row(self):
        # electric drills are 3x3: side by side, their drop tiles lie three apart on one line
        self.write("row.json",
                   [{"name": "electric-mining-drill", "x": 1.5 + 3 * i, "y": 1.5, "direction": 8}
                    for i in range(self.N)], {f"d{i}": i for i in range(self.N)})
        ends = ", ".join(f"m.d{i}" for i in range(self.N))
        return self.build('m = Literal<file="row.json", resource=iron-ore> @(10, 10)\n'
                          "box = Chest<provider, limit=50> @(38, 13)\n"
                          f"net o items iron-ore: {ends} -> box\n")

    def test_one_belt_through_the_drop_tiles_and_no_inserter_at_a_drill(self):
        flat, lay, r = self.row()
        self.assertEqual(r.failed, {})
        job = route.jobs(flat, centres.enter(lay, CAT), CAT)["o"]
        drops = sorted(tuple(t) for t in job.drops.values())
        self.assertEqual(len(drops), self.N)
        self.assertEqual({y for _x, y in drops}, {13})          # one line, under the row
        laid = self.laid(r, "o")
        belts = {(int(e.x // 1), int(e.y // 1)) for e in laid if e.name == "transport-belt"}
        hands = [e for e in laid if CAT.kind(e.name) == "inserter"]
        # the hands are the chest's (4/s of ore: two of them); none stands at a drill
        xs = [x for x, _y in drops]
        self.assertTrue(hands)
        self.assertTrue(all(abs(e.x - 38.5) + abs(e.y - 13.5) == 1 for e in hands),
                        [(e.x, e.y) for e in hands])
        self.assertEqual({e.name for e in laid} - {"transport-belt"}, {e.name for e in hands})
        # the belts are the drop tiles' line and its run on to the chest: nothing else, and
        # nothing beside the row
        line = {(x, 13) for x in range(min(xs), max(xs) + 1)}
        self.assertLessEqual(line, belts)
        run = belts - line
        self.assertTrue(all(x > max(xs) for x, y in run), sorted(run))
        self.assertIn("lane search", "\n".join(r.lines))
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
        self.assertEqual((rep.nets["o"].status, rep.leaks), ("connected", []))

    def test_every_drill_drops_onto_the_near_lane_by_the_judge(self):
        _flat, _lay, r = self.row()
        lg = lanes.build(r.layout, CAT)
        mines = [e for e in lg.edges() if e.via == "mine"]
        self.assertEqual(len(mines), self.N)
        # the row lies north of a belt heading east: the near lane is its left one
        self.assertEqual({e.dst[1] for e in mines}, {"L"})


class MineStartTest(unittest.TestCase):
    """The move itself, on the search's own job."""

    def job(self, mines, sources, goals):
        return ls.LaneJob(["o"], {}, {1: sources}, goals, no_stub=True, mines=mines)

    def test_a_drill_starts_on_its_drop_tile_with_the_tables_lane(self):
        # a drill at 0,0..2,2 dropping south onto (1, 3); a belt end east of it
        goal = ls.Fixed("g0", (6, 3), 1, (ls.ANY, ls.ANY), nets={1})
        job = self.job({"d": ((1, 3), 2)}, [("d", (0, 0, 3, 3))], [goal])
        res = ls.route(_grid({(x, y) for x in range(3) for y in range(3)}), job)
        self.assertEqual(res.problems, [])
        tree = res.trees[1]
        self.assertEqual(tree.mines, [("d", (1, 3), 2)])
        self.assertEqual((tree.drops, tree.taps), ([], []))
        root, = tree.roots
        self.assertEqual((root[:2], tree.roots[root][1]), ((1, 3), ("mine", "d")))
        lane = lanephys.mine_lane(8, 4)                # dropping south onto a belt heading east
        self.assertEqual(tree.lanes[root], (1, 0) if lane == "L" else (0, 1))
        self.assertEqual([e["name"] for e in tree.entities("o")], ["transport-belt"] * 6)

    def test_no_belt_runs_into_the_machine(self):
        goal = ls.Fixed("g0", (1, -3), 0, (ls.ANY, ls.ANY), nets={1})   # north, past the drill
        job = self.job({"d": ((1, 3), 2)}, [("d", (0, 0, 3, 3))], [goal])
        res = ls.route(_grid({(x, y) for x in range(3) for y in range(3)}), job)
        self.assertEqual(res.problems, [])
        tree = res.trees[1]
        root, = tree.roots
        self.assertNotEqual(tree.out_heading(root), 0)

    def test_two_drills_facing_one_tile_fill_a_lane_each(self):
        goal = ls.Fixed("g0", (8, 3), 1, (ls.ANY, ls.ANY), nets={1})
        job = self.job({"n": ((1, 3), 2), "s": ((1, 3), 0)},
                       [("n", (0, 0, 3, 3)), ("s", (0, 4, 3, 7))], [goal])
        blocked = {(x, y) for x in range(3) for y in (0, 1, 2, 4, 5, 6)}
        res = ls.route(_grid(blocked), job)
        self.assertEqual(res.problems, [])
        tree = res.trees[1]
        self.assertEqual(sorted(k for k, _t, _m in tree.mines), ["n", "s"])
        root, = tree.roots
        self.assertEqual(tree.lanes[root], (1, 1))
        self.assertEqual(len(tree.entities("o")), 8)   # the one belt, 1..8

    def test_a_later_drill_joins_straight_into_the_back_of_the_one_before(self):
        goal = ls.Fixed("g0", (10, 3), 1, (ls.ANY, ls.ANY), nets={1})
        srcs = [("a", (0, 0, 3, 3)), ("b", (3, 0, 6, 3)), ("c", (6, 0, 9, 3))]
        job = self.job({"a": ((1, 3), 2), "b": ((4, 3), 2), "c": ((7, 3), 2)}, srcs, [goal])
        res = ls.route(_grid({(x, y) for x in range(9) for y in range(3)}), job)
        self.assertEqual(res.problems, [])
        tree = res.trees[1]
        # nearest the goal first: c is the first driver, then b, then a
        self.assertEqual([k for k, _t, _m in tree.mines], ["c", "b", "a"])
        ents = tree.entities("o")
        self.assertEqual({(e["x"], e["y"], e["direction"]) for e in ents},
                         {(x + 0.5, 3.5, 4) for x in range(1, 11)})

    def test_a_recycler_is_emptied_by_a_hand_where_its_tile_is_taken(self):
        goal = ls.Fixed("g0", (8, 1), 1, (ls.ANY, ls.ANY), nets={1})
        job = ls.LaneJob(["o"], {}, {1: [("r", (0, 0, 2, 4))]}, [goal], no_stub=True,
                         mines={"r": ((0, 4), 2, True)})
        blocked = {(x, y) for x in range(2) for y in range(4)} | {(0, 4)}
        res = ls.route(_grid(blocked), job)
        self.assertEqual(res.problems, [])
        tree = res.trees[1]
        self.assertEqual((tree.mines, len(tree.drops)), ([], 1))

    def test_a_drill_on_a_belt_that_stands_stands_in_it_and_a_new_one_joins(self):
        # growth (5.0 step 3): the standing belt is the tree's seed; the drill whose drop tile
        # lies on it is met with nothing laid, the one whose tile lies off it joins by a leg
        goal = ls.Fixed("g0", (6, 3), 1, (ls.ANY, ls.ANY), nets={1})
        srcs = [("a", (0, 0, 3, 3)), ("b", (0, 6, 3, 9))]
        st = ls.Standing([((x, 3), 1, "belt") for x in range(1, 7)])
        job = ls.LaneJob(["o"], {}, {1: srcs}, [goal], no_stub=True, standing={1: st},
                         mines={"a": ((1, 3), 2), "b": ((1, 5), 0)})
        blocked = {(x, y) for x in range(3) for y in (0, 1, 2, 6, 7, 8)}
        res = ls.route(_grid(blocked), job)
        self.assertEqual(res.problems, [])
        tree = res.trees[1]
        self.assertEqual(sorted(k for k, _t, _m in tree.mines), ["a", "b"])
        kinds = {s[:2]: how[0] for s, (_i, how) in tree.roots.items()}
        self.assertEqual(kinds, {(1, 3): "mine", (1, 5): "mine"})
        self.assertEqual(tree.drops, [])
        tiles = {(e["x"] - 0.5, e["y"] - 0.5) for e in tree.entities("o")}
        self.assertLessEqual({(x, 3) for x in range(1, 7)} | {(1, 5)}, tiles)
        self.assertLessEqual(len(tiles), 9)


class CarryHopTest(unittest.TestCase):
    """Belt, hand, belt: the carry hop, a start off a belt of the tree, only where priced."""

    # (5.2.1: the long hand off: these tests are about the short one)
    COSTS = {"carry": 3.0, "split": 50.0, "carry_rate": 2.5, "carry_name": "fast-inserter",
             "long_carry": None}

    def job(self, flow=1.0):
        a = ls.Fixed("a", (12, 5), 1, (ls.ANY, ls.ANY), nets={1})
        b = ls.Fixed("b", (6, 10), 2, (ls.ANY, ls.ANY), nets={1})
        return ls.LaneJob(["n"], {1: [((0, 5), 1, (1, 1))]}, {}, [a, b], no_stub=True, flow=flow)

    def test_belt_hand_belt_routes_with_carry_3(self):
        res = ls.route(_grid(), self.job(), costs=self.COSTS)
        self.assertEqual(res.problems, [])
        tree = res.trees[1]
        c = tree.counts()
        self.assertEqual((c["carries"], c["splitters"]), (1, 0))
        (q, name, g, key, tile), = tree.drops
        self.assertEqual((name, key[0]), ("fast-inserter", "carry"))
        # the hand stands between the belt it picks from and the belt it drops onto
        src = key[1]
        self.assertEqual((abs(q[0] - src[0]) + abs(q[1] - src[1]),
                          abs(q[0] - tile[0]) + abs(q[1] - tile[1]),
                          abs(src[0] - tile[0]) + abs(src[1] - tile[1])), (1, 1, 2))
        self.assertIn(src, {(s[0], s[1]) for s in tree.own()})
        root = next(s for s, (_i, how) in tree.roots.items() if how == ("carry", q))
        self.assertEqual(root[:2], tile)
        self.assertEqual(tree.met(), {0, 1})
        # the lane is the table's, for the heading the new belt takes
        lane = lanephys.drop_lane(((g + 2) % 4) * 4, tree.out_heading(root) * 4)
        self.assertEqual(tree.lanes[root], (1, 0) if lane == "L" else (0, 1))
        hands = [e for e in tree.entities("n") if "inserter" in e["name"]]
        self.assertEqual([(e["x"], e["y"]) for e in hands], [(q[0] + 0.5, q[1] + 0.5)])
        self.assertAlmostEqual(tree.cost(), sum(
            {"transport-belt": 1.0, "fast-inserter": 3.0}[e["name"]]
            for e in tree.entities("n")) + 0.6 * c["turns"], places=3)

    def test_no_hop_where_carry_is_not_priced(self):
        res = ls.route(_grid(), self.job(), costs={"split": 50.0, "carry": None})
        self.assertEqual(res.problems, [])
        c = res.trees[1].counts()
        self.assertEqual((c["carries"], c["splitters"]), (0, 1))

    def test_no_hop_for_more_than_one_hand_carries(self):
        # a branch that takes 4/s is a belt's work: a splitter, whatever it costs
        res = ls.route(_grid(), self.job(flow=4.0), costs=self.COSTS)
        self.assertEqual(res.problems, [])
        c = res.trees[1].counts()
        self.assertEqual((c["carries"], c["splitters"]), (0, 1))

    def test_a_driver_joins_upstream_of_the_hop(self):
        # the stem runs through the hop: a second driver belt joins the belt before it, where
        # its items reach both ends
        job = self.job()
        job.starts[1].append(((0, 0), 1, (1, 1)))
        res = ls.route(_grid(), job, costs=self.COSTS)
        self.assertEqual(res.problems, [])
        tree = res.trees[1]
        self.assertEqual(tree.counts()["carries"], 1)
        (q, _name, _g, key, _tile), = tree.drops
        src = next(s for s in tree.own() if (s[0], s[1]) == key[1])
        self.assertIn(src, tree.stem())
        toks = tree.tokens()
        root = next(s for s, (_i, how) in tree.roots.items() if how == ("carry", q))
        self.assertEqual(toks[root]["L"] | toks[root]["R"], {(0, 5), (0, 0)})


class TunnelUnderASourceTest(unittest.TestCase):
    """A chest's two hands on one tunnel under it: the first drops onto the entrance, the
    second onto the exit, and no belt goes round the chest."""

    def job(self, under):
        from fkcore import handopts
        opt = handopts.Option((("inserter", 2),), 1.66, 4.0)
        put = ls.Put([opt], {"inserter": 2.0}, {"inserter": 0.83}, 1.5)
        goal = ls.Fixed("g", (0, 8), 2, (ls.ANY, ls.ANY), nets={1})      # south of the chest
        return ls.LaneJob(["n"], {}, {1: [("s", (0, 0, 1, 1))]}, [goal], no_stub=True,
                          puts={"s": put}, cap=7.5, under={"s"} if under else ())

    def test_the_first_hand_drops_onto_the_entrance_the_second_onto_the_exit(self):
        res = ls.route(_grid({(0, 0)}), self.job(True))
        self.assertEqual(res.problems, [])
        tree = res.trees[1]
        self.assertEqual(tree.short, {})
        ents = tree.entities("n")
        ugs = {(e["x"] - 0.5, e["y"] - 0.5): e["belt_to_ground_type"] for e in ents
               if e["name"] == "underground-belt"}
        self.assertEqual(ugs, {(0, -2): "input", (0, 2): "output"})
        self.assertEqual(sorted((d[0], d[4]) for d in tree.drops),
                         [((0, -1), (0, -2)), ((0, 1), (0, 2))])
        belts = {(e["x"] - 0.5, e["y"] - 0.5) for e in ents if e["name"] == "transport-belt"}
        self.assertEqual(belts, {(0, y) for y in range(3, 9)})          # straight on, no wrap
        # both drops are in line with the tunnel: the table's right lane
        gate = next(s for s in tree.roots)
        self.assertEqual((gate[:2], tree.lanes[gate]), ((0, -2), (0, 1)))

    def test_the_judge_takes_a_drop_onto_either_underground_end(self):
        res = ls.route(_grid({(0, 0)}), self.job(True))
        laid = route._carriers(None, res.trees[1].entities("n"), "n")
        chest = centres.Entity("s", "wooden-chest", 0.5, 0.5, 0, {})
        lg = lanes.build([chest] + laid, CAT)
        self.assertEqual(lg.problems, [])
        ug = {e.key: e.attrs["ug"] for e in laid if e.name == "underground-belt"}
        drops = {ug[e.dst[0]]: e.dst[1] for e in lg.edges() if e.via == "drop"}
        self.assertEqual(drops, {"in": "R", "out": "R"})
        # and the two ends are one tunnel: what is dropped at the entrance comes up at the exit
        tunnel = [(e.src[0], e.dst[0]) for e in lg.edges() if e.via == "tunnel"]
        self.assertEqual({(ug[a], ug[b]) for a, b in tunnel}, {("in", "out")})

    def test_without_it_the_second_hand_s_belt_goes_round(self):
        res = ls.route(_grid({(0, 0)}), self.job(False))
        self.assertEqual(res.problems, [])
        under = ls.route(_grid({(0, 0)}), self.job(True))
        plain = res.trees[1].counts()
        self.assertEqual(plain["undergrounds"], 0)
        self.assertGreater(plain["belts"], under.trees[1].counts()["belts"])

    def test_the_builder_offers_it_beside_the_plain_job_and_the_cheaper_is_kept(self):
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))), "tools"))
        import route_bench
        from fkcore import lang
        from fkcore.elaborate import elaborate
        job = next(j for j in route_bench.JOBS if j.name == "green_cell")
        f = lang.parse(job.text, "green_cell.fk")
        flat = elaborate(f, dict(f.modules), CAT, "green_cell")
        lay, _notes = expand.expand_factory(flat, CAT)
        # both jobs are searched: the plain one and the one with the tunnel under the chest
        real, seen = ls.route, {}

        def both(grid, lj, *a, **kw):
            res = real(grid, lj, *a, **kw)
            if lj.nets == ["cu"] and not res.problems:
                seen[bool(lj.under)] = (res.cost, res.trees[1].counts())
            return res

        with mock.patch.object(ls, "route", both):
            r = route.route_layout(flat, centres.enter(lay, CAT), CAT)
        self.assertEqual(r.failed, {})
        self.assertEqual(set(seen), {False, True})
        # the tunnel job lays the tunnel (the first hand onto its entrance, the second onto
        # its exit); the plain job lays none
        self.assertEqual((seen[True][1]["undergrounds"], seen[False][1]["undergrounds"]), (2, 0))
        self.assertEqual((seen[True][1]["drops"], seen[False][1]["drops"]), (2, 2))
        cu = [e for k, e in r.layout.entities.items() if k.startswith("~cu/")]
        ends = [e for e in cu if e.name == "underground-belt"]
        belts = [e for e in cu if e.name == "transport-belt"]
        hands = {(int(e.x // 1), int(e.y // 1)) for e in cu if CAT.kind(e.name) == "inserter"}
        # the cheaper of the two is what stands. (The finish: the plain job is the cheaper
        # here, 7 belts: the second hand's belt is the first one's, turned past the chest. At
        # W6 the plain job went round the chest and the tunnel won.)
        kept = min(seen, key=lambda u: seen[u][0])
        self.assertEqual((len(ends), len(belts)),
                         (seen[kept][1]["undergrounds"], seen[kept][1]["belts"]))
        self.assertEqual(len(hands), 2)
        # the chest stands at 0,10: its two hands are beside it
        self.assertTrue(all(abs(x - 0) + abs(y - 10) == 1 for x, y in hands), hands)
        if kept:
            # an entrance two tiles off the chest, its exit two off the other side
            at = {(int(e.x // 1), int(e.y // 1)): e.attrs.get("ug") for e in ends}
            self.assertEqual((at.get((0, 8)), at.get((0, 12))), ("in", "out"))
            self.assertEqual(hands, {(0, 9), (0, 11)})
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
        self.assertEqual((rep.nets["cu"].status, rep.leaks), ("connected", []))


class HandLaidAtItsPriceTest(unittest.TestCase):
    """Review, sink-driver 1: two hands of one reach give one start state (the state names the
    tile, the heading and the lanes, not the hand). The leg is searched at the cheaper hand's
    price, and that hand is the one laid, whatever the names sort as."""

    def job(self, cheap, dear, under=()):
        from fkcore.handopts import Option
        # 2/s out of a chest: one ``cheap`` hand (price 3), or three ``dear`` ones (price 6)
        opts = [Option(((cheap, 1),), 2.31, 3.0), Option(((dear, 3),), 2.49, 6.0)]
        put = ls.Put(opts, {cheap: 3.0, dear: 2.0}, {cheap: 2.31, dear: 0.83}, 2.0)
        goal = ls.Fixed("g", (0, 8), 2, (ls.ANY, ls.ANY), nets={1})
        return ls.LaneJob(["n"], {}, {1: [("s", (0, 0, 1, 1))]}, [goal], no_stub=True,
                          puts={"s": put}, cap=7.5, under=under)

    def laid(self, cheap, dear, under=()):
        res = ls.route(_grid({(0, 0)}), self.job(cheap, dear, under))
        self.assertEqual(res.problems, [])
        tree = res.trees[1]
        self.assertEqual(tree.short, {})
        return sorted(d[1] for d in tree.drops), res.log

    def test_the_cheaper_option_s_hand_whichever_name_sorts_last(self):
        for cheap, dear in (("fast-inserter", "inserter"), ("inserter", "fast-inserter")):
            with self.subTest(cheap=cheap):
                hands, log = self.laid(cheap, dear)
                self.assertEqual(hands, [cheap])
                # the leg's price in the log is that hand's: 3.0 and seven belts
                self.assertIn("(10.00)", log[0])

    def test_the_same_onto_a_tunnel_under_the_machine(self):
        for cheap, dear in (("fast-inserter", "inserter"), ("inserter", "fast-inserter")):
            with self.subTest(cheap=cheap):
                self.assertEqual(self.laid(cheap, dear, under={"s"})[0], [cheap])

    def test_the_row_kept_for_a_state_is_the_one_the_leg_is_priced_at(self):
        st = (0, 2, 2, 0, 1, 0)
        a, b, c = ("drop", "a"), ("drop", "b"), ("drop", "c")
        self.assertEqual(ls._hows([(st, 4.0, a), (st, 6.0, b)]), {st: a})
        self.assertEqual(ls._hows([(st, 6.0, b), (st, 4.0, a)]), {st: a})
        # of equals the last, as the rows come
        self.assertEqual(ls._hows([(st, 4.0, a), (st, 6.0, b), (st, 4.0, c)]), {st: c})


def _below_hops(tree):
    """[(the hop's root, the goal indices met below it)] for every carry hop of ``tree``."""
    carried = tree.carried()
    met = list(tree.sink_at.items()) + [(s, i) for i, s in tree.also.items()]
    out = []
    for roots in carried.values():
        for r in roots:
            seen, todo = set(), [r]
            while todo:
                s = todo.pop()
                if s in seen:
                    continue
                seen.add(s)
                mv = tree.succ.get(s)
                todo += [c for c in (ls._children(mv) if mv else ()) if c is not None]
                todo += carried.get(s, [])
            out.append((r, sorted(i for s, i in met if s in seen)))
    return out


class CarryRoomPerGoalTest(unittest.TestCase):
    """Review, sink-driver 2: a carry hop is one hand, and the goals below it take no more
    than it passes, whichever other goals the leg could have ended at."""

    COSTS = CarryHopTest.COSTS

    def job(self, flow, chest):
        from fkcore.handopts import Option
        a = ls.Fixed("a", (12, 5), 1, (ls.ANY, ls.ANY), nets={1})
        b = ls.Fixed("b", (6, 10), 2, (ls.ANY, ls.ANY), nets={1})
        goals = [a, b]
        if chest:
            goals.append(ls.Tap("c", (30, 5, 31, 6), {1},
                                options=[Option((("inserter", 1),), 0.83, 2.0)],
                                prices={"inserter": 2.0}, rates={"inserter": 0.83}, flow=0.5))
        return ls.LaneJob(["n"], {1: [((0, 5), 1, (1, 1))]}, {}, goals, no_stub=True, flow=flow,
                          cap=7.5)

    def test_a_small_machine_in_the_net_opens_no_hop_to_a_belt_end(self):
        # CarryHopTest's job that takes 4/s at each belt end (or an unknown flow: a belt's),
        # and one chest that takes 0.5/s: the chest may hang on a hop, a belt end may not
        for flow in (4.0, None):
            with self.subTest(flow=flow):
                job = self.job(flow, True)
                res = ls.route(_grid({(30, 5)}), job, costs=self.COSTS)
                self.assertEqual(res.problems, [])
                tree = res.trees[1]
                self.assertEqual(tree.met(), {0, 1, 2})
                rate = self.COSTS["carry_rate"]
                for root, below in _below_hops(tree):
                    self.assertLessEqual(sum(ls._goal_need(job, i) for i in below), rate,
                                         (root, [job.goals[i].name for i in below]))
                # the two belt ends share the flow by a splitter, as without the chest
                self.assertEqual(tree.counts()["splitters"], 1)

    def test_the_room_is_asked_of_the_goal_the_leg_ends_at(self):
        # a start with room for 1/s reaches goal 1 (0.5/s) and not goal 0 (4/s), one with no
        # limit reaches both; the cheapest of the legs is kept
        job = self.job(4.0, True)
        lim, free = (1, 0, 1, 0, 1, 1), (2, 0, 1, 0, 1, 1)
        hows = {lim: ("carry", "x"), free: ("leaf", "y")}
        sp = mock.Mock(room={("carry", "x"): 1.0})
        asked = []

        def clear(_sp, starts, _hows, targets, _limit):
            asked.append(([s for s, _g in starts], list(targets)))
            return ([(starts[0][0], -1)], targets[0], 5.0 if starts[0][0] == lim else 7.0)
        with mock.patch.object(ls, "_leg_clear", clear):
            got = ls._leg_room(sp, [(lim, 0.0), (free, 0.0)], hows, [0, 2], 10, job)
        # (5.2.1: every start at once first; its leg ends past its start's room, so each
        # group is asked as before)
        self.assertEqual(asked, [([lim, free], [0, 2]), ([lim], [2]), ([free], [0, 2])])
        self.assertEqual((got[0][0][0], got[1]), (lim, 2))

    def test_a_hop_s_branch_gets_one_hand_s_worth_in_the_flow_count(self):
        # a belt 0,0 -> 2,0 to a belt end, and a hop off 1,0 onto a branch two fast hands of
        # one machine pick from (5/s asked): the branch gets the hop's 2.5/s, not a
        # splitter's half of the belt
        from fkcore.handopts import Option
        end = ls.Fixed("a", (2, 0), 1, (ls.ANY, ls.ANY), nets={1})
        m = ls.Tap("m", (3, 3, 4, 5), {1}, options=[Option((("fast-inserter", 2),), 5.0, 4.0)],
                   prices={"fast-inserter": 2.0}, rates={"fast-inserter": 2.5}, flow=5.0)
        job = ls.LaneJob(["n"], {1: [((0, 0), 1, (1, 1))]}, {}, [end, m], no_stub=True, cap=7.5)
        tree = ls.LaneTree(_grid(), 1, self.COSTS)
        tree.roots[(0, 0, 1, 0)] = ((1, 1), ("start", 1))
        tree.succ[(0, 0, 1, 0)] = ("step", (1, 0, 1, 0))
        tree.succ[(1, 0, 1, 0)] = ("step", (2, 0, 1, 0))
        tree.sink_at[(2, 0, 1, 0)], tree.terminal[(2, 0, 1, 0)] = 0, True
        tree.drops.append(((1, 1), "fast-inserter", 0, ("carry", (1, 0)), (1, 2)))
        tree.roots[(1, 2, 2, 0)] = ((0, 1), ("carry", (1, 1)))
        tree.succ[(1, 2, 2, 0)] = ("step", (1, 3, 2, 0))
        tree.succ[(1, 3, 2, 0)] = ("step", (1, 4, 2, 0))
        tree.sink_at[(1, 4, 2, 0)], tree.terminal[(1, 4, 2, 0)] = 1, False
        tree.taps += [((2, 3), "fast-inserter", 12, "m", None),
                      ((2, 4), "fast-inserter", 12, "m", None)]
        self.assertEqual([ls._tap_tile(t) for t in tree.taps], [(1, 3), (1, 4)])
        self.assertEqual(tree.carried(), {(1, 0, 1, 0): [(1, 2, 2, 0)]})
        got, want = ls._hand_flows(tree, job)
        self.assertAlmostEqual(want["m"], 5.0)
        self.assertAlmostEqual(got["m"], 2.5)


def _fed_unseen(tree):
    """The belts of ``tree`` that point into a carrier of its own with no move of the tree
    between them (the game feeds that carrier all the same): [(the belt, what it runs into)].
    Not a belt that faces the other head on, nor one behind an underground exit."""
    DX, DY = steiner.DX, steiner.DY
    own_at, split_at = {}, {}
    for s in tree.own():
        if s in tree.under:
            continue
        own_at[(s[0], s[1])] = s
        mv = tree.succ.get(s)
        if mv and mv[0] == "split":
            for t in steiner.split_tiles(s, mv[1]):
                split_at[t] = s
    out = []
    for s in tree.own():
        mv = tree.succ.get(s)
        if s in tree.under or (mv and mv[0] in ("jump", "split")):
            continue
        hd = tree.out_heading(s)
        f = (s[0] + DX[hd], s[1] + DY[hd])
        if f in split_at and split_at[f][2] == hd:
            out.append((s, ("splitter", split_at[f])))
        c = own_at.get(f)
        if c is None or (mv and c in ls._children(mv)):
            continue
        chd = tree.out_heading(c) if tree.carrier(c) == "belt" else c[2]
        if chd == (hd + 2) % 4 or (tree.carrier(c) == "ug_out" and chd == hd):
            continue
        out.append((s, c))
    return out


def _wall(w, h):
    return {(x, y) for x in range(-2, w + 2) for y in (-2, h + 1)} | \
        {(x, y) for x in (-2, w + 1) for y in range(-2, h + 2)}


class OwnFrontTest(unittest.TestCase):
    """Review, sink-driver 3: the tile ahead of an open end of the net's own tree (a tap's
    belt beside its machine) takes a new belt only as that end's own next belt, and no leg
    ends pointing into a belt of the tree: the game would feed it, and the tree's lanes and
    loads would be those of another build than the judge sees."""

    def opt(self, name, n):
        from fkcore.handopts import Option
        r = {"inserter": 0.83, "fast-inserter": 2.3}[name]
        return dict(options=[Option(((name, n),), r * n, 2.0 * n)], prices={name: 2.0},
                    rates={name: r}, flow=r * n * 0.95)

    def put(self, name, n):
        o = self.opt(name, n)
        return ls.Put(o["options"], o["prices"], o["rates"], o["flow"])

    def routed(self, blocked, job, costs=None):
        res = ls.route(_grid(blocked), job, costs=costs, limit=20000)
        self.assertEqual(res.problems, [])
        tree = res.trees[1]
        self.assertEqual(tree.met(), set(range(len(job.goals))))
        self.assertEqual(_fed_unseen(tree), [])
        return tree

    def test_a_driver_s_join_is_not_laid_in_front_of_a_tap_s_leaf(self):
        # the review's fuzz seed 93: a chest tapped from a leaf heading east, and a second
        # driver's join that ran down the tile ahead of it and side-loaded the belt behind:
        # a loop of four belts in the game, a tree with no such move
        blocked = _wall(14, 11) | {(0, -1), (1, 5), (2, 10), (9, 8), (13, -1)} | \
            {(x, y) for x in (7, 8, 9) for y in (1, 2, 3)}
        goal = ls.Tap("g0", (2, 10, 3, 11), {1}, **self.opt("fast-inserter", 1))
        job = ls.LaneJob(
            ["n"], {}, {1: [("s0", (1, 5, 2, 6)), ("s1", (9, 8, 10, 9)), ("s2", (7, 1, 10, 4))]},
            [goal], no_stub=True, cap=7.5, under={"s0", "s1"}, mines={"s2": ((8, 0), 0, True)},
            rounds=0, puts={"s0": self.put("inserter", 2), "s1": self.put("fast-inserter", 1),
                            "s2": ls.Put(self.opt("inserter", 1)["options"], {"inserter": 2.0},
                                         {"inserter": 0.83}, 0.8)})
        tree = self.routed(blocked, job)
        # every driver is in the tree
        self.assertEqual({d[3] for d in tree.drops} | {m[0] for m in tree.mines},
                         {"s0", "s1", "s2"})

    def test_a_leg_does_not_end_pointing_into_the_tree(self):
        # the review's fuzz seed 3133: the last hand's belt round a chest ended heading into
        # the belt the ring began with
        blocked = {(0, 2), (0, 5), (0, 9)} | {(x, y) for x in (5, 6, 7) for y in (4, 5, 6)}
        g0 = ls.Fixed("g0", (5, 9), 3, (ls.ANY, ls.ANY), nets={1})
        g1 = ls.Tap("g1", (0, 9, 1, 10), {1}, **self.opt("fast-inserter", 4))
        job = ls.LaneJob(["n"], {}, {1: [("s0", (5, 4, 8, 7)), ("s1", (0, 2, 1, 3))]}, [g0, g1],
                         no_stub=True, cap=7.5, mines={"s0": ((8, 5), 1, False)}, rounds=0,
                         puts={"s1": self.put("inserter", 1)})
        self.routed(blocked, job)

    def test_nor_into_the_back_of_a_splitter_of_the_tree(self):
        # the review's fuzz seed 3316: the fourth hand's belt ran round the chest into the
        # free input of the splitter its own branch leaves by
        blocked = {(3, 0), (3, 2), (3, 6), (8, 6), (11, 0), (13, 5)}
        goals = [ls.Tap("g0", (3, 6, 4, 7), {1}, **self.opt("fast-inserter", 4)),
                 ls.Tap("g1", (8, 6, 9, 7), {1}, **self.opt("fast-inserter", 4))]
        job = ls.LaneJob(["n"], {}, {1: [("s0", (13, 5, 14, 6))]}, goals, no_stub=True, cap=7.5,
                         rounds=0, puts={"s0": self.put("inserter", 1)})
        tree = self.routed(blocked, job)
        self.assertEqual(tree.short, {})

    def test_a_carry_root_is_not_laid_in_front_of_a_leaf(self):
        # the review's fuzz seed 710, ``carry`` priced: a hop's root on the tile ahead of a
        # leaf made the root a curve in the game and its hand's drop lane the other one
        blocked = {(0, 1), (0, 10), (5, 12), (7, 4), (10, 12)}
        goals = [ls.Tap("g0", (0, 1, 1, 2), {1}, **self.opt("fast-inserter", 1)),
                 ls.Tap("g1", (5, 12, 6, 13), {1}, **self.opt("inserter", 4))]
        job = ls.LaneJob(
            ["n"], {}, {1: [("s0", (7, 4, 8, 5)), ("s1", (10, 12, 11, 13)),
                            ("s2", (0, 10, 1, 11))]},
            goals, no_stub=True, cap=7.5, under={"s0"}, rounds=2, flow=None,
            puts={"s0": self.put("fast-inserter", 1), "s1": self.put("inserter", 4),
                  "s2": self.put("inserter", 4)})
        self.routed(blocked, job, costs={"carry": 1.0, "carry_rate": 2.5,
                                         "carry_name": "fast-inserter", "split": 50.0})

    def tapped(self):
        """A belt 0,0 -> 3,0 heading east whose last tile a chest's hand picks from."""
        tree = ls.LaneTree(_grid(), 1)
        tree.roots[(0, 0, 1, 0)] = ((1, 1), ("start", 1))
        for x in range(3):
            tree.succ[(x, 0, 1, 0)] = ("step", (x + 1, 0, 1, 0))
        tree.sink_at[(3, 0, 1, 0)], tree.terminal[(3, 0, 1, 0)] = 0, False
        tree.taps.append(((3, 1), "inserter", 8, "c", None))
        self.assertTrue(tree.propagate())
        return tree

    def test_the_fronts_of_a_tree(self):
        tree = self.tapped()
        self.assertEqual(tree.fronts(), {(4, 0): (3, 0)})
        # a Fixed end's front is its consumer's belt, no tile of the tree's to keep
        tree.terminal[(3, 0, 1, 0)] = True
        self.assertEqual(tree.fronts(), {})

    def leg(self, tree, start, goal):
        goals = [ls.Tap("c", (3, 2, 4, 3), {1}), goal]
        sp = ls._spec(tree, ls.build_hosts([], set()), goals, None, False, set())
        sp.no_stub = True
        return sp, [ls._leg_py(sp, [(start, 0.0)], [1], 5000)] + \
            ([ls._leg_native(sp, [(start, 0.0)], [1], 5000)] if ls.native_on() else [])

    def test_the_leaf_itself_goes_on_through_its_front(self):
        tree = self.tapped()
        end = ls.Fixed("e", (6, 0), 1, (ls.ANY, ls.ANY), nets={1})
        _sp, legs = self.leg(tree, (3, 0, 1, 0, 1, 1), end)
        for got in legs:
            self.assertEqual([p[:2] for p, _m in got[0]], [(3, 0), (4, 0), (5, 0), (6, 0)])
            self.assertEqual(got[2], 3.0)

    def test_another_start_goes_round_it(self):
        # a belt of the net's that starts south of the leaf's front, to an end north of it:
        # straight over the front is three belts; the leg goes round, in the kernel as in
        # Python
        tree = self.tapped()
        tree.taps[:] = [((3, -1), "inserter", 0, "c", None)]     # (the hand north of the leaf)
        tree.touch()
        tree.roots[(4, 2, 0, 0)] = ((1, 1), ("start", 0))
        self.assertTrue(tree.propagate())
        end = ls.Fixed("e", (4, -2), 0, (ls.ANY, ls.ANY), nets={1})
        sp, legs = self.leg(tree, (4, 2, 0, 0, 1, 1), end)
        self.assertEqual(sp.own_fronts.get((4, 0)), (3, 0))
        for got in legs:
            tiles = [p[:2] for p, _m in got[0]]
            self.assertNotIn((4, 0), tiles)
            self.assertEqual(tiles[-1], (4, -2))
        self.assertEqual(len({repr(g) for g in legs}), 1)
        # without the rule the same search runs straight over it
        sp.own_fronts = {}
        self.assertIn((4, 0), [p[:2] for p, _m in ls._leg_py(sp, [((4, 2, 0, 0, 1, 1), 0.0)],
                                                             [1], 5000)[0]])


if __name__ == "__main__":
    unittest.main()
