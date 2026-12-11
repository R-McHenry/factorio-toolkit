"""fkcore.flowcut (5.0, W7): the unit judge, its cuts, its bounds and its Short rows.

Each test routes one small bench job (well under a second) and judges it. What is held:

- the unit judge is the whole-layout judge where there is no boundary, row for row;
- a unit is judged over its own entities, the ports of the units sealed in it part of its
  boundary, and what the ports carry comes from the netlist alone;
- a fault inside a unit shows in that unit's judge and not in its parent's, and the other way
  round;
- ``cut`` names the element to act on, ``bounds`` the bound that binds, ``Short`` both.
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import route_bench       # noqa: E402
import shortfall         # noqa: E402

from fkcore import centres, expand, flowcut, lang, maxflow, rates, route, routed   # noqa: E402
from fkcore import lanes                                                  # noqa: E402
from fkcore.catalog import Catalog                                        # noqa: E402
from fkcore.elaborate import elaborate                                    # noqa: E402

CAT = Catalog.load()
JOBS = {j.name: j for j in route_bench.JOBS}
_ROUTED = {}
INF = float("inf")


def routed_job(name):
    """(job, flat, layout, failed) of a bench job, routed once per run. The layout is the
    router's (``centres.enter`` of the expanded one): the judge code under test stands behind
    the router's door, and the bench's ``bounds`` are the router's boxes."""
    if name not in _ROUTED:
        job = JOBS[name]
        f = lang.parse(job.text, f"{name}.fk")
        flat = elaborate(f, dict(f.modules), CAT, name)
        lay, _notes = expand.expand_factory(flat, CAT)
        r = route.route_layout(flat, centres.enter(lay, CAT), CAT, bounds=job.bounds)
        _ROUTED[name] = (job, flat, r.layout, dict(r.failed))
    return _ROUTED[name]


def whole(name):
    job, flat, lay, failed = routed_job(name)
    return shortfall.analyse(flat, lay, CAT, bounds=job.bounds, failed=failed)


def unit(name, path="", **kw):
    job, flat, lay, failed = routed_job(name)
    if not path:
        kw.setdefault("bounds", job.bounds)
    return flowcut.judge_unit(flat, lay, CAT, None, path, failed=failed, **kw)


#: the finish, W13: in its own frame ``alongside``'s iron chest has room for 3.70/s of hands
#: (its south tile faces the copper chest, west and north lie outside the frame), so its row is
#: the design's, by the sink bound. Judged in a box with room around the chests the same route
#: is short at the router's one hand: the router-bound row these tests read
ROOMY = (-4, -4, 24, 10)


def without(lay, keys):
    """A copy of the layout with some entities taken out."""
    out = lay.copy()
    for k in keys:
        del out.entities[k]
    return out


class OneJudgeTest(unittest.TestCase):
    def test_a_top_level_with_nothing_sealed_in_it_is_the_whole_layout(self):
        for name in ("alongside", "green_cell", "sink_bound", "hourglass"):
            with self.subTest(job=name):
                j = unit(name)
                self.assertIsNone(j.rr.ports)
                self.assertEqual(j.rows, whole(name))
                self.assertTrue(j.rows)

    def test_with_every_unit_inside_it_the_top_level_is_the_whole_layout(self):
        for name in ("sealed_module", "furnace_column"):
            with self.subTest(job=name):
                _job, _flat, lay, _failed = routed_job(name)
                j = unit(name, inner=True)
                self.assertEqual(len(j.rr.lay.entities), len(lay.entities))
                self.assertEqual(j.rows, whole(name))

    def test_asks_and_got_of_every_net_with_a_consumer(self):
        j = unit("alongside")
        self.assertAlmostEqual(j.asks[("fe", "iron-plate")], 5.0)
        self.assertAlmostEqual(j.got[("fe", "iron-plate")], 2.5)
        self.assertEqual(j.short_nets(), [("fe", "iron-plate")])
        self.assertFalse(j.met)
        self.assertTrue(unit("one_to_one").met)


class BoundaryTest(unittest.TestCase):
    def test_port_flows_come_from_the_netlist_and_are_conserved(self):
        _job, flat, _lay, _failed = routed_job("furnace_column")
        model = rates.solve(flat)
        pf = routed.port_flows(flat, model)
        self.assertAlmostEqual(pf[("col/0/ore_in", "iron-ore")], 4.0)      # 8 drills x 0.5
        for i in range(14):
            took = flat.machines[f"col/{i}/f/m0"].needs["iron-ore"] * model.util[f"col/{i}/f/m0"]
            made = flat.machines[f"col/{i}/f/m0"].makes["iron-plate"] * \
                model.util[f"col/{i}/f/m0"]
            self.assertAlmostEqual(pf[(f"col/{i}/ore_in", "iron-ore")]
                                   - pf[(f"col/{i}/ore_out", "iron-ore")], took)
            self.assertAlmostEqual(pf[(f"col/{i}/pl_out", "iron-plate")]
                                   - pf[(f"col/{i}/pl_in", "iron-plate")], made)
            if i:                              # what one cell passes on the next takes in
                self.assertAlmostEqual(pf[(f"col/{i - 1}/ore_out", "iron-ore")],
                                       pf[(f"col/{i}/ore_in", "iron-ore")])
        self.assertEqual(pf[("col/13/ore_out", "iron-ore")], 0.0)          # nothing past it
        self.assertIs(routed.port_flows(flat, model), pf)                  # kept on the model

    def test_a_unit_is_judged_over_its_own_entities(self):
        _job, flat, lay, _failed = routed_job("furnace_column")
        top = unit("furnace_column")
        inside = [k for k in lay.entities if k.lstrip("~").startswith("col/")
                  and k.lstrip("~").split("/")[1].isdigit()]
        self.assertTrue(inside)
        self.assertEqual(len(top.rr.lay.entities), len(lay.entities) - len(inside))
        self.assertEqual(top.rr.skip, tuple(routed.children(flat, "")))
        self.assertEqual(len(top.rr.skip), 14)
        self.assertFalse(any(n.startswith("col/0/") for n in top.nets))
        self.assertIn("ore_", top.nets)
        # a nested unit's in-port takes, its out-port brings: the other way round from inside
        self.assertEqual(top.ports["col/0/ore_in"]["iron-ore"][0], "out")
        self.assertEqual(top.ports["col/0/pl_out"]["iron-plate"][0], "in")
        cell = unit("furnace_column", "col/0")
        self.assertEqual(cell.ports["col/0/ore_in"]["iron-ore"][0], "in")
        self.assertEqual(cell.ports["col/0/pl_out"]["iron-plate"][0], "out")
        self.assertEqual(sorted(cell.nets), ["col/0/o", "col/0/p"])

    def test_every_unit_of_a_full_rate_job_is_met(self):
        for name in ("sealed_module", "furnace_column", "module_8ports"):
            _job, flat, _lay, _failed = routed_job(name)
            for path in [""] + sorted(flat.sealed):
                with self.subTest(job=name, unit=path):
                    j = unit(name, path)
                    self.assertTrue(j.met, [s.text for s in j.shorts])
                    self.assertEqual(j.shorts, [])
                    for key, items in j.ports.items():       # every port carries its ask
                        for item, (_way, asked, got) in items.items():
                            self.assertAlmostEqual(got, asked, places=3, msg=(key, item))

    def test_two_cells_that_meet_on_an_edge_are_joined_port_to_port(self):
        top = unit("furnace_column")
        # col/1's ore comes from col/0 over their shared edge: nothing is laid there, and the
        # parent's judge still sees it arrive
        way, asked, got = top.ports["col/1/ore_in"]["iron-ore"]
        self.assertEqual(way, "out")
        self.assertGreater(asked, 3.0)
        self.assertAlmostEqual(got, asked, places=3)

    def test_a_fault_inside_a_unit_is_that_units_and_not_its_parents(self):
        _job, flat, lay, _failed = routed_job("sealed_module")
        cut_lay = without(lay, ["~m/g/i0"])          # the hand out of the module's assembler
        inside = flowcut.judge_unit(flat, cut_lay, CAT, None, "m")
        self.assertFalse(inside.met)
        (edge,) = inside.port_rows
        self.assertEqual((edge["port"], edge["basis"]), ("m/g_out", "boundary"))
        self.assertAlmostEqual(edge["got"], 0.0)
        ports = [s for s in inside.shorts if s.port]
        self.assertEqual([s.port for s in ports], ["m/g_out"])
        self.assertEqual(ports[0].unit, "m")
        top = flowcut.judge_unit(flat, cut_lay, CAT, None, "")
        self.assertTrue(top.met, [s.text for s in top.shorts])

    def test_a_fault_outside_a_unit_is_its_parents_and_not_its_own(self):
        _job, flat, lay, _failed = routed_job("sealed_module")
        feed = [k for k, e in lay.entities.items() if e.attrs.get("net") == "fa"]
        self.assertTrue(feed)
        cut_lay = without(lay, feed)
        inside = flowcut.judge_unit(flat, cut_lay, CAT, None, "m")
        self.assertTrue(inside.met, [s.text for s in inside.shorts])
        top = flowcut.judge_unit(flat, cut_lay, CAT, None, "")
        self.assertFalse(top.met)
        self.assertEqual([r["port"] for r in top.port_rows], ["m/fe_in"])
        self.assertEqual(top.port_rows[0]["net"], "fa")

    def test_ents_are_laid_over_the_layout(self):
        _job, flat, lay, _failed = routed_job("sealed_module")
        feed = {k: e for k, e in lay.entities.items() if e.attrs.get("net") == "fa"}
        bare = without(lay, feed)
        self.assertFalse(flowcut.judge_unit(flat, bare, CAT, None, "").met)
        self.assertTrue(flowcut.judge_unit(flat, bare, CAT, feed, "").met)
        self.assertTrue(flowcut.judge_unit(flat, bare, CAT, list(feed.values()), "").met)

    def test_unit_of(self):
        _job, flat, _lay, _failed = routed_job("sealed_module")
        self.assertEqual(flowcut.unit_of(flat, "m/fe"), "m")
        self.assertEqual(flowcut.unit_of(flat, "fa"), "")
        self.assertTrue(routed.in_unit("~m/fe/b0", "m"))
        self.assertFalse(routed.in_unit("~go/b1", "m"))
        self.assertTrue(routed.in_unit("~go/b1", ""))


class CutTest(unittest.TestCase):
    def test_a_router_hand_at_capacity_is_the_cut(self):
        j = unit("alongside", bounds=ROOMY)
        els = flowcut.cut(j, "fe")
        # the chest's one hand at the source binds. The sink chest's first hand (``~fe/i0``)
        # is at capacity too, but ``~fe/i1`` drops into the same chest from further down the
        # belt with room: the row is not what binds, so it is no element of the cut (the
        # finish's target 2, group 6, ``flowcut._hand_row_binds``; it was the cut's second)
        self.assertEqual([e.kind for e in els[:1]], ["hand"])
        self.assertNotIn(("~fe/i0", ""), [e.node for e in els])
        first = els[0]
        self.assertEqual(first.node, ("~fe/i2", ""))             # the one the row names
        self.assertEqual((first.asked, first.carries, first.own), (5.0, 2.5, "router"))
        self.assertAlmostEqual(first.ratio, 2.0)
        self.assertEqual(first.tile, (1, 0))
        self.assertEqual(flowcut.cut(j, "cu"), [])               # not short: no cut

    def test_a_full_lane_is_the_cut_and_the_rows_tile_comes_first(self):
        j = unit("hourglass")
        (row,) = j.rows
        els = flowcut.cut(j, "plates")
        self.assertEqual(els[0].kind, "lane")
        self.assertEqual(els[0].node, (row["binding"]["key"], row["binding"]["lane"]))
        self.assertEqual(els[0].own, "router")
        ratios = [e.ratio for e in els if e.why == "at capacity"]
        self.assertEqual(ratios, sorted(ratios, reverse=True))   # worst first

    def test_both_lanes_of_one_belt_are_one_belt_element(self):
        j = unit("corridor_bound")
        els = flowcut.cut(j, "a")
        belts = [e for e in els if e.kind == "belt"]
        self.assertTrue(belts)
        self.assertEqual(belts[0].node[1], "")
        self.assertAlmostEqual(belts[0].carries, 15.0)
        self.assertFalse(any(e.kind == "lane" and (e.node[0], "") in {b.node for b in belts}
                             for e in els))

    def test_a_designed_carrier_is_the_designs(self):
        j = unit("green_cell")
        els = flowcut.cut(j, "w")
        self.assertTrue(els)
        self.assertTrue(all(e.own == "design" for e in els if e.why == "at capacity"))

    def test_maxflow_names_its_cut_as_elements(self):
        from fkcore.centres import Entity      # the judge's side: the router's rows
        ents = [Entity("src", "steel-chest", 0.5, 0.5, 0, {}),
                Entity("i0", "fast-inserter", 1.5, 0.5, 6, {}),
                Entity("b0", "transport-belt", 2.5, 0.5, 2, {}),
                Entity("b1", "transport-belt", 3.5, 0.5, 2, {}),
                Entity("i1", "fast-inserter", 4.5, 0.5, 6, {}),
                Entity("dst", "steel-chest", 5.5, 0.5, 0, {})]
        fl = maxflow.solve(ents, CAT, {"src": INF}, {"dst": INF}, demand=100.0, lanes=True)
        self.assertLess(fl.value, 100.0)
        self.assertEqual(len(fl.elements), len(fl.cut))
        for key, lane, kind, tile, carries in fl.elements:
            self.assertIn(kind, ("hand", "lane", "splitter", "belt"))
            self.assertIn(key, {e.key for e in ents})
            self.assertEqual(len(tile), 2)
            self.assertGreater(carries, 0.0)
            self.assertEqual(lane == "", kind in ("hand", "belt"))
        self.assertAlmostEqual(sum(e[4] for e in fl.elements), fl.value)


class BoundsTest(unittest.TestCase):
    def test_the_bound_that_binds_is_named(self):
        b = flowcut.bounds(unit("sink_bound"), "a")
        self.assertEqual(b.binding, "sink")
        self.assertLess(b["sink"], b.asked)
        self.assertGreaterEqual(b["source"], b.asked - 1e-6)
        b = flowcut.bounds(unit("corridor_bound"), "a")
        self.assertEqual(b.binding, "corridor")
        self.assertAlmostEqual(b["corridor"], 15.0)
        self.assertEqual(sorted(b), ["corridor", "sink", "source"])

    def test_a_router_bound_net_has_no_binding_bound(self):
        b = flowcut.bounds(unit("alongside", bounds=ROOMY), "fe")
        self.assertIsNone(b.binding)
        self.assertGreaterEqual(min(b.values()), b.asked - 1e-6)

    def test_the_hands_bound_counts_only_tiles_a_hand_can_work_from(self):
        # the finish, W13: in its own frame the iron chest has one line a hand can work from,
        # east (no hand between the two chests, none outside the frame), and a line holds one
        # hand (target 2: the short hand takes from the tile the long one would stand on).
        # So the bound is one fast hand, under the 5/s asked: the design's row, and the
        # route as laid is at the bound
        j = unit("alongside")
        b = flowcut.bounds(j, "fe")
        self.assertEqual(b.binding, "sink")
        self.assertAlmostEqual(b["sink"], j.ctx.fast)
        (s,) = j.shorts
        self.assertEqual((s.net, s.reason, s.by), ("fe", "design", "sink"))
        self.assertAlmostEqual(s.got, b["sink"])

    def test_a_net_that_is_not_short_is_bounded_too(self):
        b = flowcut.bounds(unit("alongside"), "cu")
        self.assertAlmostEqual(b.asked, 5.0)
        self.assertIsNone(b.binding)
        self.assertEqual(b.item, "copper-plate")


class ShortTest(unittest.TestCase):
    def test_a_router_short_names_its_element_and_tile(self):
        j = unit("alongside", bounds=ROOMY)
        (s,) = j.shorts
        self.assertIsInstance(s, flowcut.Short)
        self.assertEqual((s.net, s.item, s.reason, s.by), ("fe", "iron-plate", "router", "hand"))
        self.assertEqual((s.asked, s.got), (5.0, 2.5))
        self.assertEqual(s.element.node, ("~fe/i2", ""))
        self.assertEqual(s.at, (1, 0))
        self.assertFalse(s.follows)
        self.assertEqual(s.text, shortfall.line(s.row))
        self.assertEqual(j.roots(), [s])
        self.assertEqual(j.short("fe"), [s])

    def test_a_design_short_names_its_bound(self):
        (s,) = unit("sink_bound").shorts
        self.assertEqual((s.reason, s.by), ("design", "sink"))
        self.assertIsNone(s.element)

    def test_rows_that_follow_are_no_roots(self):
        j = unit("green_cell")
        by = {s.net: s for s in j.shorts}
        self.assertTrue(by["gc"].via)
        roots = j.roots()
        self.assertNotIn(by["gc"], roots)
        self.assertTrue(roots)
        got = [s.got / s.asked for s in roots]
        self.assertEqual(got, sorted(got))                       # the worst first

    def test_the_tools_rows_are_the_judges(self):
        self.assertEqual(whole("green_cell"), unit("green_cell").rows)
        self.assertIs(shortfall.Short, flowcut.Short)
        self.assertIs(shortfall.line, flowcut.line)
        self.assertIs(shortfall.design_asks, flowcut.design_asks)


class SolverTest(unittest.TestCase):
    """The two changes to the judge's solver that only save time."""

    def _graph(self, name):
        _job, flat, lay, _failed = routed_job(name)
        rr = routed.solve(flat, lay, CAT)
        return flat, lay, rr

    def test_the_required_flows_alone_are_the_required_flows(self):
        flat, lay, rr = self._graph("green_cell")
        _lg, full = routed.required(flat, lay, CAT, rr.model)
        _lg, lean = routed.required(flat, lay, CAT, rr.model, lean=True)
        self.assertEqual(lean.required, full.required)
        self.assertEqual(lean.required_edge, full.required_edge)
        self.assertEqual(rr.need, full.required)

    def test_a_machine_nothing_feeds_changes_no_flow(self):
        # crossing's assembler has no net: its falling ask used to solve every item again
        flat, lay, rr = self._graph("crossing")
        bare = without(lay, ["x/m0"])
        r2 = routed.solve(flat, bare, CAT)
        self.assertEqual(rr.res.flow, r2.res.flow)
        self.assertEqual(rr.res.delivered, r2.res.delivered)
        self.assertTrue(rr.res.settled)
        self.assertIn(("x/m0", ""), lanes.build(lay, CAT).nodes)


if __name__ == "__main__":
    unittest.main()
