"""tools/shortfall.py on four bench jobs (5.0, W1): every root shortfall says what binds it, a
bound with its number or an element with its tile. Each job routes in well under a second."""
import os
import re
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import route_bench       # noqa: E402
import shortfall         # noqa: E402

from fkcore import centres, expand, flowcut, lang, route, routed   # noqa: E402
from fkcore.catalog import Catalog       # noqa: E402
from fkcore.elaborate import elaborate   # noqa: E402

CAT = Catalog.load()
JOBS = {j.name: j for j in route_bench.JOBS}


def judged(text, name, bounds=None):
    f = lang.parse(text, f"{name}.fk")
    flat = elaborate(f, dict(f.modules), CAT, name)
    lay = centres.enter(expand.expand_factory(flat, CAT)[0], CAT)
    r = route.route_layout(flat, lay, CAT, bounds=bounds)
    return flat, flowcut.judge_unit(flat, r.layout, CAT, None, None, bounds=bounds,
                                    failed=dict(r.failed))


def rows_of(name):
    job = JOBS[name]
    return judged(job.text, name, job.bounds)[1].rows


#: four labs on one belt of red packs, 1/s for all of them: 0.25/s each
LABS = """
module LabCell box (0,0) (4,2) {
  port p_in  : in  automation-science-pack @(0, 2, s)
  port p_out : out automation-science-pack @(0, 0, n)
  stack p_in -> p_out
  lab = Lab @(3, 1)
  net r: p_in -> lab, p_out
}
red  = Chest<requester, item=automation-science-pack, rate=1/s> @(2, 20)
labs = Stack<cell=LabCell, n=4> @(8, 13)
net r: red -> labs.p_in
"""


#: mall_cell's pipe corner alone, with iron for both makers: 1 pipe/s, all of it asked by ptg
PIPES = """
fe     = Chest<requester, item=iron-plate, rate=2/s> @(8, 9)
pipe   = Assembler<recipe=pipe>           @(1, 4)
ptg    = Assembler<recipe=pipe-to-ground> @(5, 4)
pipe_c = Chest<provider, limit=2>         @(1, 1)
ptg_c  = Chest<provider, limit=2>         @(5, 1)
net fe: fe -> pipe, ptg
net pipeo: pipe -> ptg, pipe_c
net ptgo: ptg -> ptg_c
"""


class RootsTest(unittest.TestCase):
    def test_a_walled_in_chest_is_bound_by_its_sink(self):
        (row,) = rows_of("sink_bound")
        self.assertEqual((row["verdict"], row["by"]), ("design", "sink"))
        self.assertLess(row["number"], row["asked"])
        self.assertTrue(shortfall.named(row))

    def test_a_one_tile_gap_is_bound_by_its_corridor(self):
        (row,) = rows_of("corridor_bound")
        self.assertEqual((row["verdict"], row["by"]), ("design", "corridor"))
        self.assertTrue(shortfall.named(row))

    def test_a_route_one_belt_wide_under_20_a_second_names_the_lane_and_its_tile(self):
        (row,) = rows_of("hourglass")
        self.assertEqual(row["verdict"], "router")
        self.assertFalse(shortfall.follows(row))
        el = row["binding"]
        self.assertTrue(el["key"].startswith("~plates/"))
        self.assertEqual(len(el["pos"]), 2)
        self.assertLess(el["carries"], el["required"])
        self.assertGreaterEqual(row["bounds"]["source"], 20.0 - 1e-6)

    def test_no_router_bound_root_is_left_without_an_element(self):
        for name in ("alongside", "green_cell", "hourglass"):
            rows = rows_of(name)
            self.assertTrue(rows, name)
            head = shortfall.headline([rows])
            self.assertEqual(head["unnamed"], 0, name)
            for row in rows:
                self.assertIn("-bound: ", shortfall.line(row))


class ShareTest(unittest.TestCase):
    """A sink or a consumer ahead on the way that takes more than the design asks of it is no
    shortfall of the route (5.0, the finish): the supply is the nominal total."""

    def test_labs_on_one_belt_take_each_their_share(self):
        flat, j = judged(LABS, "labs")
        res = j.rr.res
        labs = sorted(k for k, m in flat.machines.items() if m.sink and "lab" in k)
        self.assertEqual(len(labs), 4)
        for k in labs:                         # the first lab on the belt is no end of it
            self.assertAlmostEqual(res.demand[(k, "")]["automation-science-pack"], 0.25)
            self.assertAlmostEqual(res.delivered[(k, "")]["automation-science-pack"], 0.25,
                                   places=4, msg=k)
            self.assertAlmostEqual(j.rr.need[(k, "")]["automation-science-pack"], 0.25)
        self.assertEqual(j.rows, [])

    def test_a_sink_alone_on_its_item_takes_what_comes(self):
        # one chest at the end of a column of furnaces: held to the nominal total, furnaces
        # that run above nominal would stop one another at their outputs
        flat, j = judged(JOBS["furnace_column"].text, "furnace_column",
                         JOBS["furnace_column"].bounds)
        self.assertEqual(j.rr.res.demand[("box/c0", "")]["iron-plate"], float("inf"))
        self.assertEqual(j.rows, [])

    def test_an_overflow_chest_takes_what_the_other_consumers_leave(self):
        # a pipe assembler feeds the pipe-to-ground assembler and a chest (limit=2): the
        # chest's hand took half of the pipes, and the row read router-bound by it. (The
        # mall_cell bench job this read first has its pipe maker starved of iron since every
        # maker is sized at full speed, 12-07 "no mall rule": a design row, and no pipes to
        # share. The same three machines with iron enough stand here.)
        flat, j = judged(PIPES, "pipes")
        rr = j.rr
        self.assertEqual(routed.overflow(flat, "pipeo", "pipe"), {"pipe_c/c0"})
        per = shortfall.design_asks(flat, rr, "pipeo", "pipe", CAT)
        self.assertTrue(per)
        for k, asked, got in per:
            self.assertGreater(asked, 0.9, k)
            self.assertFalse(shortfall.is_short(asked, got), (k, asked, got))
        self.assertEqual([shortfall.line(r) for r in j.rows], [])
        # and without the rule the chest's hand takes its half
        with mock.patch.object(routed, "overflow", lambda *a, **k: set()):
            _flat, j2 = judged(PIPES, "pipes")
            self.assertIn("pipeo", [r["net"] for r in j2.rows])

    def test_a_consumer_ahead_that_takes_more_than_its_ask_is_the_designs(self):
        # _share on a judge's own flows: a hand under capacity into a machine that takes more
        # than the design asks of it, by what the row lacks or more; and never a taker that
        # explains only a part of what the row lacks
        flat, j = judged(JOBS["mall_cell"].text, "mall_cell", JOBS["mall_cell"].bounds)
        rr, ctx = j.rr, j.ctx
        hands = [n for n, node in rr.lg.nodes.items() if node.kind == "inserter"
                 and n[0].startswith("~") and not flowcut._full(ctx, n)]
        seen = 0
        for h in hands:
            for e in rr.lg.out.get(h, ()):
                m = e.dst
                if rr.lg.nodes[m].kind in flowcut._CARRIERS:
                    continue
                for item, took in rr.res.delivered.get(m, {}).items():
                    over = took - (rr.need or {}).get(m, {}).get(item, 0.0)
                    if over <= 1e-3:
                        continue
                    stop = ("taken", h, {"rate": took, "asked": took - over, "into": m[0]})
                    lacks = {"asked": 1.0, "got": 1.0 * flowcut.SLACK - over / 2}
                    more = {"asked": 1.0, "got": 1.0 * flowcut.SLACK - over * 2}
                    self.assertIn("takes this net's share",
                                  flowcut._share(ctx, lacks, stop, item) or "")
                    self.assertIsNone(flowcut._share(ctx, more, stop, item))
                    seen += 1
        self.assertGreater(seen, 0)              # the mall's first consumers run above nominal
        # a connector at capacity that is asked more than it carries is never the design's
        full = [n for n in rr.lg.nodes if flowcut._full(ctx, n) and rr.ratio(n) > 1 + 1e-6]
        for n in full:
            self.assertIsNone(flowcut._share(ctx, {"asked": 1.0, "got": 0.0},
                                             ("full", n, None), "iron-plate"))


EXAMPLES = os.path.join(ROOT, "agent", "docs", "examples")


def example(name, edit=None):
    with open(os.path.join(EXAMPLES, f"{name}.fk"), encoding="utf-8") as fh:
        text = fh.read()
    return judged(edit(text) if edit else text, name)


class LimitedTest(unittest.TestCase):
    """A net the source writes ``limited`` (a gated sushi loop) is judged with its gates open:
    the judge has no gate model, so a lane "full of other items" there is the design's, with
    the source's own reason (5.0, the finish)."""

    def test_a_loop_the_source_limits_has_no_router_row(self):
        flat, j = example("gleba-iron")
        rows = j.rows
        self.assertTrue(rows)
        self.assertEqual([shortfall.line(r) for r in rows if r["verdict"] == "router"], [])
        own = [r for r in rows if r["by"] == "limited"]
        self.assertTrue(own)
        for r in own:
            net = flat.nets[r["limited"]]
            self.assertTrue(net.limited, r["net"])
            self.assertIn(net.why, r["reason"])          # the source's words, as written
            self.assertIn("design-bound: limited: ", shortfall.line(r))
            self.assertTrue(shortfall.named(r))
            self.assertFalse(shortfall.follows(r))
        # a furnace's plates follow its ore, which the loop holds
        behind = [r for r in rows if r["by"] != "limited"]
        self.assertTrue(behind)
        for r in behind:
            self.assertEqual(r["verdict"], "design", shortfall.line(r))

    def test_it_is_the_sources_word_that_decides(self):
        # the same loop with every `limited "..."` taken out of the source: the same flows,
        # and the rows are the router's again
        strip = lambda text: re.sub(r' limited "[^"]*"', "", text)       # noqa: E731
        flat, j = example("gleba-iron", strip)
        self.assertFalse(any(n.limited for n in flat.nets.values()))
        rows = j.rows
        self.assertEqual([r for r in rows if r["by"] == "limited"], [])
        self.assertTrue([r for r in rows if r["verdict"] == "router"])

    def test_a_sink_without_a_rate_on_a_limited_net_asks_nothing(self):
        # the spoilage chest at the loop's head, and the chest at the spoilage belt's end that
        # only limited nets feed: "whatever comes" of a held flow is no row
        for name in ("gleba-iron", "gleba-flux"):
            flat, j = example(name)
            for r in j.rows:
                self.assertNotEqual(r["asked"], float("inf"), shortfall.line(r))
        strip = lambda text: re.sub(r' limited "[^"]*"', "", text)       # noqa: E731
        flat, j = example("gleba-iron", strip)
        self.assertTrue([r for r in j.rows if r["asked"] == float("inf")])

    def test_limited_by_reads_the_net_or_its_only_feed(self):
        flat, _j = example("gleba-flux")
        net, why = flowcut.limited_by(flat, "out/s", "spoilage")
        self.assertEqual((net, why), ("out/s", flat.nets["out/s"].why))
        # the spoilage belt's end is not written limited; the belt into it is
        self.assertFalse(flat.nets["se/sp"].limited)
        net, why = flowcut.limited_by(flat, "se/sp", "spoilage")
        self.assertTrue(flat.nets[net].limited)
        self.assertIn((flat.nets["se/sp"].drivers[0][0], "spoilage"), flat.nets[net].consumers)
        self.assertEqual(why, "the heating tower at the end takes it all")
        # a net a machine or a chest drives is nobody's but its own (a furnace's plates)
        flat, _j = example("gleba-iron")
        plain = [n for n, o in flat.nets.items() if not o.limited and o.drivers
                 and not any(flat.machines[k].extra.get("port") for k, _i in o.drivers)]
        self.assertTrue(plain)
        for n in plain:
            self.assertIsNone(flowcut.limited_by(flat, n))

    def test_a_row_behind_a_net_the_source_does_not_limit_is_not_read_limited(self):
        # compact-mall's `products` is written limited, and gets less than its chests ask
        # because its makers are short of iron: the rows are the iron's (the design's: the
        # machines ahead on the iron belt run above nominal), never "limited", whose reason
        # is the source's word for the net's own gate. (Before 12-07's tap order the iron
        # was short by a hand of the router's and these rows followed that row.)
        flat, j = example("compact-mall")
        rows = [r for r in j.rows if r["net"] == "products"]
        self.assertTrue(rows)
        self.assertTrue(flat.nets["products"].limited)
        for r in rows:
            self.assertNotEqual(r["by"], "limited", shortfall.line(r))
            self.assertEqual(r["verdict"], "design", shortfall.line(r))
        self.assertEqual([shortfall.line(r) for r in j.rows if r["verdict"] == "router"], [])


if __name__ == "__main__":
    unittest.main()
