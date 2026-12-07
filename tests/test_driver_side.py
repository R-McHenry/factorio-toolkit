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

from fkcore import connect, expand, lanephys, lanes, route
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
        return flat, lay, route.route_layout(flat, lay, CAT, **kw)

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
        job = route.jobs(flat, lay, CAT)["o"]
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

    COSTS = {"carry": 3.0, "split": 50.0, "carry_rate": 2.5, "carry_name": "fast-inserter"}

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
        res = ls.route(_grid(), self.job(), costs={"split": 50.0})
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
        from fkcore import fkp
        res = ls.route(_grid({(0, 0)}), self.job(True))
        laid = route._carriers(None, res.trees[1].entities("n"), "n")
        chest = fkp.Entity("s", "wooden-chest", 0.5, 0.5, 0, {})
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
            r = route.route_layout(flat, lay, CAT)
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


if __name__ == "__main__":
    unittest.main()
