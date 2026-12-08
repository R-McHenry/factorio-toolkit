"""Flow above one belt (DESIGN-M2M.md; the finish, W14): the ladder's width rung on the hourglass
bench (``tools/hourglass.py``: a column of producers, a column of consumers, one net between
them), the augmenting run of the lane search (``lanesearch._augment``), the measure and the
loop (``fkcore.m2m``), and the max-flow of a laid net (``fkcore.maxflow``, the ``MAXFLOW``
line). Until the finish this was a router of its own behind ``route --m2m`` (a hub by the tree
search, then runs by steiner's A*); that search and the flag are gone, and these tests hold the
figures it reached (2.1.25, by the game's rules) on the one router with ``width`` on."""
import inspect
import os
import sys
import unittest

from fkcore import expand, fkp, flow, lanephys, lanes, lanesearch, lang, m2m, maxflow, route
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate
from fkcore.ladder import Choice, Ladder

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
import hourglass  # noqa: E402

CAT = Catalog.load()
#: what the consumers get by the game's rules, 2.1.25's table (docs/RELEASE-2.1.25.md): a case
#: not named got its demand
HELD = {"16to16": 21.5, "24to24": 44.5, "32to16": 61.5}


def flat_of(text):
    f = lang.parse(text, "t.fk")
    return elaborate(f, dict(f.modules), CAT, "t")


def side_loads(layout):
    """[(side-loading belt, belt)] of a layout's side-loads (2.1.24: m2m side-loads to fill a lane)."""
    lg = lanes.build(layout, CAT)
    return sorted({(e.src[0], e.dst[0]) for e in lg.edges() if e.via in ("side", "ug_side")})


def into_splitter_sides(layout):
    """[belt key] of the belts that point into a splitter from its side (a dead end)."""
    at = {}
    for e in layout.entities.values():
        for t in fkp.tiles_of(CAT, e):
            at[t] = e
    out = []
    for e in layout.entities.values():
        if e.name != "transport-belt" and e.attrs.get("ug") != "out":
            continue
        d = e.dir // 4 % 4
        t = (int(e.x // 1) + (0, 1, 0, -1)[d], int(e.y // 1) + (-1, 0, 1, 0)[d])
        o = at.get(t)
        if o is not None and o.name == "splitter" and o.dir != e.dir:
            out.append(e.key)
    return out


class HourglassTest(unittest.TestCase):
    """Every case of the bench with the width rung on: reach, the max-flow against the demand,
    the waist, what the game's rules deliver."""

    @classmethod
    def setUpClass(cls):
        cls.rows = {name: hourglass.measure(name, CAT) for name in hourglass.CASES}

    def test_reach_on_every_case(self):
        for name, m in self.rows.items():
            with self.subTest(case=name):
                self.assertFalse(m["failed"], m["line"])
                self.assertTrue(m["reach"], m["line"])

    def test_maxflow_meets_demand(self):
        for name, m in self.rows.items():
            with self.subTest(case=name):
                self.assertGreaterEqual(m["maxflow"], m["demand"] - 1e-6, m["line"])

    def test_a_net_one_belt_carries_gets_no_run(self):
        # 6.4/s fits a lane, and 8.8, 9.2 and 12/s fit the two lanes of one belt, which the
        # lane search fills by itself (every driver onto both lanes): nothing is short, so no
        # rung is asked and no splitter is laid
        for name in ("8to8", "16to4", "4to16", "uneven", "wall"):
            m = self.rows[name]
            with self.subTest(case=name):
                self.assertEqual((m["waist"], m["runs"], m["splitters"]), (1, 0, 0))
                self.assertNotIn("ladder", m["line"])
                self.assertFalse([ln for ln in m["lines"] if ln.startswith("MAXFLOW")])

    def test_the_waist_is_a_band_of_belts(self):
        # two lanes a run: the waist is the flow in belts, rounded up, on every line of the gap
        # between the belts the two columns' hands drop on and pick from (``hourglass._band``:
        # since target 3 a long hand can stand there, its belt two tiles further in)
        for name, m in self.rows.items():
            with self.subTest(case=name):
                need = -(-m["demand"] // 15.0)
                self.assertGreaterEqual(m["narrow"], need)
        self.assertEqual(self.rows["16to16"]["narrow"], 2)

    def test_drivers_drop_on_both_lanes(self):
        lg = lanes.build(self.rows["16to16"]["layout"], CAT)
        onto = {e.dst[1] for e in lg.edges() if e.via == "drop"
                and e.src[0].startswith("~plates/") and e.dst[1]}
        self.assertEqual(onto, {"L", "R"})

    def test_no_belt_points_into_a_splitters_side(self):
        for name, m in self.rows.items():
            with self.subTest(case=name):
                self.assertEqual(into_splitter_sides(m["layout"]), [])

    def test_under_the_games_rules(self):
        # what the consumers get as the game splits (fkcore.routed; the lab agreed, 2.1.24):
        # no case under what the m2m router reached
        for name, m in self.rows.items():
            with self.subTest(case=name):
                self.assertGreaterEqual(m["played"], HELD.get(name, m["demand"]) - 1e-6,
                                        m["line"])

    def test_a_run_comes_first_out_of_its_split(self):
        # a run that leaves a belt by a splitter gets its output priority: the splitter passes on
        # what the run can't take (an even split starves the run, 2.1.24's lab)
        ents = self.rows["16to16"]["layout"].entities.values()
        firsts = [e for e in ents if e.name == "splitter" and "output_priority" in
                  (e.attrs.get("config") or "")]
        self.assertTrue(firsts)

    def test_the_lines_of_a_widened_net(self):
        m = self.rows["16to16"]
        line = next(ln for ln in m["lines"] if ln.startswith("MAXFLOW"))
        self.assertIn("22.4 of 22.4/s", line)
        self.assertRegex(m["line"], r"; ladder: \d+ runs added, max-flow 14\.5 -> 22\.4 of "
                         r"22\.4/s, by the game's rules \d+\.\d -> \d+\.\d; ladder rung 5: ")
        self.assertGreater(m["runs"], 0)

    def test_table(self):
        text = hourglass.table(list(self.rows.values()))
        self.assertIn("waist", text.splitlines()[0])
        self.assertEqual(len(text.splitlines()), 2 + len(hourglass.CASES))
        with self.assertRaises(ValueError):
            hourglass.measure("8to8", CAT, router="m2m")


class BigTest(unittest.TestCase):
    """The higher-throughput cases (2.1.23): several belts' worth."""

    def test_twenty_four_to_twenty_four(self):
        m = hourglass.measure("24to24", CAT)
        self.assertTrue(m["reach"], m["line"])
        self.assertGreaterEqual(m["maxflow"], m["demand"] - 1e-6, m["line"])
        self.assertGreaterEqual(m["narrow"], 4)          # 48/s over 15 a belt, rounded up
        self.assertEqual(into_splitter_sides(m["layout"]), [])
        self.assertGreaterEqual(m["played"], HELD["24to24"], m["line"])

    def test_thirty_two_to_sixteen(self):
        # sixteen consumers at 4/s, two hands each on both sides: the belt that serves them
        # winds through the column with no three belts in a row, and a run ends at a belt
        # that runs on into a turn (``_augment``'s ``winding``); without those ends no run
        # reached the sink side (17.5 of 64/s)
        m = hourglass.measure("32to16", CAT)
        self.assertTrue(m["reach"], m["line"])
        self.assertGreaterEqual(m["maxflow"], m["demand"] - 1e-6, m["line"])
        self.assertGreaterEqual(m["played"], HELD["32to16"], m["line"])
        self.assertEqual(into_splitter_sides(m["layout"]), [])


class DefaultTest(unittest.TestCase):
    """At the defaults width is off: one trunk, and a line that says which rung is off."""

    def test_above_a_belt_the_default_stays_one_trunk_and_says_what_width_would_do(self):
        m = hourglass.measure("16to16", CAT, router="today")
        self.assertTrue(m["reach"], m["line"])
        self.assertEqual((m["narrow"], m["splitters"], m["runs"]), (1, 0, 0))
        self.assertLess(m["played"], 15.0 + 1e-6)
        self.assertFalse(any(ln.startswith("MAXFLOW") for ln in m["lines"]))
        short = next(ln for ln in m["lines"] if ln.startswith("short "))
        # Rory 12-07: rung 1 alone climbs by default; the lane that binds is the lanes rung's,
        # off, and what width would buy is not worked out unasked
        self.assertIn("ladder: design: rung 2 (lanes) is off: lane ~plates/", short)
        self.assertNotIn("would meet it", short)
        # above one lane the lane search puts the net on both lanes by itself
        lg = lanes.build(m["layout"], CAT)
        onto = {e.dst[1] for e in lg.edges() if e.via == "drop"
                and e.src[0].startswith("~plates/") and e.dst[1]}
        self.assertEqual(onto, {"L", "R"})

    def test_one_belts_worth_lays_the_same_with_width_on(self):
        a = hourglass.measure("uneven", CAT, router="today")
        b = hourglass.measure("uneven", CAT)
        self.assertEqual(sorted(map(repr, a["layout"].entities.values())),
                         sorted(map(repr, b["layout"].entities.values())))

    def test_a_width_above_two_is_a_ribbon(self):
        src = hourglass.source([0.8] * 8, 8).replace("net plates:", "net plates width 4:")
        flat = flat_of(src)
        lay, _notes = expand.expand_factory(flat, CAT)
        for ladders in (None, {"": Ladder(width=Choice("auto"))}):
            r = route.route_layout(flat, lay, CAT, bounds=(-8, -8, 29, 24), ladders=ladders)
            self.assertTrue(any(ln.startswith("ribbon") for ln in r.lines))
            self.assertFalse(any(ln.startswith("MAXFLOW") for ln in r.lines))


class GoneTest(unittest.TestCase):
    """The m2m router's own search and its switch are gone (the finish, W14)."""

    def test_no_search_in_m2m(self):
        for name in ("route", "_Ctx", "_Net", "_Run", "_improve", "LeftTap", "_EndTap"):
            self.assertFalse(hasattr(m2m, name), name)
        text = inspect.getsource(m2m)
        for word in ("import heapq", "_astar", "_hub_search", "from . import steiner"):
            self.assertNotIn(word, text)

    def test_no_m2m_switch(self):
        self.assertNotIn("m2m", inspect.signature(route.route_layout).parameters)
        self.assertNotIn("m2m", inspect.signature(route.route_ctx).parameters)
        self.assertFalse(hasattr(route.route_ctx(CAT), "m2m"))
        self.assertFalse(hasattr(route, "_mark_m2m"))
        self.assertNotIn("m2m", {f for f in route.NetJob.__dataclass_fields__})
        self.assertNotIn("m2m", inspect.getsource(flow))


def _grid(blocked, box=(-4, -6, 16, 8)):
    return route._Bounded(set(blocked), box, ctx=route.RouteCtx())


class AugmentTest(unittest.TestCase):
    """``lanesearch._augment`` on a belt laid by hand: ten belts east along y = 0."""

    BELTS = [(f"b{x}", (x, 0), 1, "belt") for x in range(10)]
    TILES = {(x, 0) for x in range(10)}

    def run_(self, cut, lane="L", **kw):
        return lanesearch._augment(_grid(self.TILES | set(kw.pop("blocked", ()))), self.BELTS,
                                   cut, lane, hands=("fast-inserter",), **kw)

    def test_a_split_upstream_to_a_merge_downstream(self):
        cut = lanesearch.Cut(up={("b2", "L")}, down={("b7", "L")})
        (adds, swaps, cost, start, end), why = self.run_(cut)
        self.assertIsNone(why)
        self.assertEqual((start[:2], end[:2]), (("split", "b2"), ("merge", "b7")))
        (i0, s0), (i1, s1) = swaps
        self.assertEqual((i0, i1), ("b2", "b7"))
        self.assertEqual({s0["name"], s1["name"]}, {"splitter"})
        side = start[2]
        # the run comes first out of the splitter it leaves by; the merge has no priority
        self.assertEqual(s0["config"], '{"output_priority": "%s"}' % ("right" if side == 1
                                                                      else "left"))
        self.assertNotIn("config", s1)
        y = 1 if side == 1 else -1                   # east: the right-hand side is south
        self.assertEqual((s0["x"], s0["y"]), (2.5, 0.5 + y / 2))
        # the run: from the tile ahead of the new half to the tile behind the merge's
        self.assertEqual([(p["name"], p["x"], p["y"], p["direction"]) for p in adds],
                         [("transport-belt", x + 0.5, y + 0.5, 4) for x in range(3, 7)])
        self.assertAlmostEqual(cost, 2 * (lanesearch.COSTS["split"] - lanesearch.COSTS["belt"])
                               + 3 * lanesearch.COSTS["belt"])

    def test_a_banned_start_is_left_out(self):
        cut = lanesearch.Cut(up={("b2", "L")}, down={("b7", "L")})
        first = self.run_(cut)[0][3]
        other = self.run_(cut, banned={first})[0][3]
        self.assertEqual((other[:2], other[2]), (("split", "b2"), 4 - first[2]))
        both = self.run_(cut, banned={first, other})
        self.assertEqual(both, (None, "no start or no target"))

    def test_only_on_the_lane_the_cut_names(self):
        cut = lanesearch.Cut(up={("b2", "L")}, down={("b7", "L")})
        self.assertEqual(self.run_(cut, "R"), (None, "no start or no target"))

    def test_a_drop_from_a_driver_with_supply_left_to_a_tap(self):
        # a source south of the belt's west end, a consumer south of its east end
        src, dst = (0, 3, 1, 4), (9, 3, 10, 4)
        cut = lanesearch.Cut(spare={"p"}, want={"c"})
        found = {}
        for lane in ("L", "R"):
            got, why = self.run_(cut, lane, sources={"p": src}, taps={"c": dst},
                                 blocked={(0, 3), (9, 3)})
            self.assertIsNone(why)
            adds, swaps, _cost, start, end = got
            self.assertEqual((swaps, start[:2], end), ([], ("src", "p"), ("tap", "c")))
            hand, first = adds[0], adds[1]
            self.assertEqual((hand["name"], first["name"]), ("fast-inserter", "transport-belt"))
            # the hand stands beside the source and drops on the lane asked for
            _k, _key, q, b, h, r = start
            self.assertEqual((hand["x"], hand["y"]), (q[0] + 0.5, q[1] + 0.5))
            self.assertEqual(lanephys.drop_lane(r * 4, h * 4), lane)
            self.assertEqual(sum(1 for p in adds if p["name"] == "fast-inserter"), 2)
            tiles = [(p["x"], p["y"]) for p in adds]
            self.assertEqual(len(set(tiles)), len(tiles))
            found[lane] = h
        self.assertNotEqual(found["L"], found["R"])

    def test_a_side_load_onto_a_lane_nothing_feeds(self):
        cut = lanesearch.Cut(up={("b1", "L")}, side={("b7", "R"), ("b7", "L")},
                             fed={("b7", "L")})
        (adds, swaps, _cost, start, end), _why = self.run_(cut)
        self.assertEqual((start[:2], end[:3]), (("split", "b1"), ("side", "b7", 1)))
        self.assertEqual([i for i, _p in swaps], ["b1"])
        last = adds[-1]                              # it points into b7 from the south
        self.assertEqual((last["x"], last["y"], last["direction"]), (7.5, 1.5, 0))

    def test_an_end_before_a_turn_only_where_the_net_winds(self):
        # the belt turns south after b9: b9 runs on into a turn, so it is an end only with
        # ``winding``; no start is ever there
        belts = self.BELTS + [("t", (10, 0), 2, "belt"), ("t2", (10, 1), 2, "belt")]
        tiles = self.TILES | {(10, 0), (10, 1)}
        cut = lanesearch.Cut(up={("b2", "L")}, down={("b9", "L")})
        grid = _grid(tiles)
        self.assertEqual(lanesearch._augment(grid, belts, cut, "L")[0], None)
        got, _why = lanesearch._augment(grid, belts, cut, "L", winding=True)
        self.assertEqual(got[4][:2], ("merge", "b9"))
        cut = lanesearch.Cut(up={("b9", "L")}, down={("b4", "L")})
        self.assertEqual(lanesearch._augment(grid, belts, cut, "L", winding=True),
                         (None, "no start or no target"))


class NetTest(unittest.TestCase):
    """``m2m.Net``: a net's carriers by key, with the runs added."""

    def test_a_run_laid_keeps_the_keys_that_stand(self):
        laid = [fkp.Entity(f"~n/b{x}", "transport-belt", x + 0.5, 0.5, 4, {"net": "n"})
                for x in range(10)]
        cut = lanesearch.Cut(up={("~n/b2", "L")}, down={("~n/b7", "L")})
        net = m2m.Net(CAT, "n", laid)
        self.assertEqual([r for r in net.belts() if r[0] == "~n/b2"],
                         [("~n/b2", (2, 0), 1, "belt")])
        found, _why = lanesearch._augment(_grid({(x, 0) for x in range(10)}), net.belts(), cut,
                                          "L")
        was = net.snap()
        net.lay(found)
        keys = set(net.items)
        self.assertEqual(len(keys), 10 - 2 + 2 + 4)
        self.assertFalse({"~n/b2", "~n/b7"} & keys)
        self.assertLessEqual({"~n/s0", "~n/s1", "~n/b10", "~n/b13"}, keys)
        self.assertEqual(net.version, 1)
        self.assertIn("output_priority", net.items["~n/s0"].attrs["config"])
        net.restore(was)
        self.assertEqual((set(net.items), net.version), ({e.key for e in laid}, 0))


class BalancerTest(unittest.TestCase):
    """Rory's balancer (n belts, layers of splitters alternating by one), as a plan. The
    comparison that laid one at the waist went with the tree search that fed it (W14)."""

    def test_n_minus_one_layers_reach_for_even_n_only(self):
        for n in range(2, 10):
            full = all(len(v) == n for v in hourglass.balancer_reach(n).values())
            with self.subTest(n=n):
                self.assertEqual(full, n % 2 == 0)
                self.assertEqual(hourglass.balancer_layers(n), n - 1 if n % 2 == 0 else n)
        # n = 3, two layers: the last input never meets the pair (0, 1)
        self.assertEqual(hourglass.balancer_reach(3)[2], {1, 2})

    def test_the_plan(self):
        plan, ins, outs = hourglass.balancer_plan(4, 0, 0)
        self.assertEqual(sum(p["name"] == "splitter" for p in plan), 2 + 1 + 2)
        self.assertEqual((len(ins), len(outs)), (4, 4))
        self.assertEqual(outs[0], (4, 0))


class MaxflowTest(unittest.TestCase):
    """fkcore.maxflow on hand-laid nets."""

    def lay(self, ents):
        flat = flat_of("a = Chest<requester, item=iron-plate, rate=2/s> @(0, 0)\n"
                       "b = Chest<requester, item=iron-plate, rate=2/s> @(0, 2)\n"
                       "c = Chest<provider, rate=2/s> @(6, 0)\n"
                       "d = Chest<provider, rate=2/s> @(6, 2)\n"
                       "net n: a, b -> c, d\n")
        lay, _notes = expand.expand_factory(flat, CAT)
        for e in ents:
            lay.add(e)
        return flat, lay

    @staticmethod
    def belt(k, x, y, d, name="transport-belt"):
        return fkp.Entity(f"~n/b{k}", name, x + 0.5, y + 0.5, d, {"net": "n"})

    @staticmethod
    def ins(k, x, y, d):
        return fkp.Entity(f"~n/i{k}", "fast-inserter", x + 0.5, y + 0.5, d, {"net": "n"})

    def test_one_belt_past_every_machine(self):
        # a belt down x=2 then east along y=3 and up x=4: a and b drop on it, c and d take off it
        ents = [self.ins(0, 1, 0, 12), self.ins(1, 1, 2, 12), self.ins(2, 5, 0, 12),
                self.ins(3, 5, 2, 12)]
        ents += [self.belt(0, 2, 0, 8), self.belt(1, 2, 1, 8), self.belt(2, 2, 2, 8),
                 self.belt(3, 2, 3, 4), self.belt(4, 3, 3, 4), self.belt(5, 4, 3, 0),
                 self.belt(6, 4, 2, 0), self.belt(7, 4, 1, 0), self.belt(8, 4, 0, 0)]
        flat, lay = self.lay(ents)
        f = maxflow.of_net(flat, lay, CAT, "n")
        self.assertAlmostEqual(f.demand, 4.0)
        self.assertAlmostEqual(f.value, 4.0)
        self.assertTrue(f.met)
        u = maxflow.of_net(flat, lay, CAT, "n", unbounded=True)
        self.assertAlmostEqual(u.lanes, 1.0)          # one run: one lane
        self.assertTrue(all(k.startswith("~n/b") for k in u.cut), u.cut)

    def test_lanes_a_belt_filled_from_one_side_carries_one_lane(self):
        ents = [self.ins(0, 1, 0, 12), self.ins(1, 1, 2, 12), self.ins(2, 5, 0, 12),
                self.ins(3, 5, 2, 12)]
        ents += [self.belt(0, 2, 0, 8), self.belt(1, 2, 1, 8), self.belt(2, 2, 2, 8),
                 self.belt(3, 2, 3, 4), self.belt(4, 3, 3, 4), self.belt(5, 4, 3, 0),
                 self.belt(6, 4, 2, 0), self.belt(7, 4, 1, 0), self.belt(8, 4, 0, 0)]
        flat, lay = self.lay(ents)
        f = maxflow.of_net(flat, lay, CAT, "n", lanes=True)
        self.assertAlmostEqual(f.value, 4.0)
        u = maxflow.of_net(flat, lay, CAT, "n", unbounded=True, lanes=True)
        self.assertAlmostEqual(u.lanes, 1.0)           # both drop on one side: one lane
        self.assertTrue(all(":" in k for k in u.cut), u.cut)

    def test_short_names_the_cut(self):
        ents = [self.ins(0, 1, 0, 12), self.ins(1, 1, 2, 12), self.ins(2, 5, 0, 12),
                self.ins(3, 5, 2, 12)]
        ents += [self.belt(0, 2, 0, 8), self.belt(1, 2, 1, 8), self.belt(2, 2, 2, 8),
                 self.belt(3, 2, 3, 4), self.belt(4, 3, 3, 4), self.belt(5, 4, 3, 0),
                 self.belt(6, 4, 2, 0), self.belt(7, 4, 1, 0), self.belt(8, 4, 0, 0)]
        flat, lay = self.lay(ents)
        supply, take = maxflow.rates_of(flat, "n")
        supply = {k: 6.0 for k in supply}           # 12/s on one lane: it binds at the run
        take = {k: 6.0 for k in take}
        mine = [e for e in lay.entities.values() if e.owner == "~n"]
        mine += [lay.entities[k] for k in set(supply) | set(take)]
        f = maxflow.solve(mine, CAT, supply, take)
        self.assertAlmostEqual(f.value, 5.0)           # two fast inserters' worth in, 2.5 each
        self.assertFalse(f.met)
        self.assertTrue(f.cut)


if __name__ == "__main__":
    unittest.main()
