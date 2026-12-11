"""A through belt a cell's machines add to (5.0, the finish, target 2 group 6).

A stack's cells pass one belt through each other (``stack p_out -> p_in``) and every cell is
laid alone, so no cell knows which lane the belt's items come in on. Where what comes in and
what the cell's machines put on are more than one lane carries, the two are kept on a lane each:
the machines' tree first, the belt end side-loaded onto the other lane (``lanejob.thru_of``,
``lanesearch.LaneJob.thru``). plastic-cell's four cells put 2/s each on the one lane their hands
reach, 8/s asked of 7.5. Each test routes the example once (about a second).
"""
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from fkcore import centres, expand, flowcut, lanejob, lang, route  # noqa: E402
from fkcore.catalog import Catalog                         # noqa: E402
from fkcore.elaborate import elaborate                     # noqa: E402

CAT = Catalog.load()
_ROUTED = {}


def plastic_cell():
    with open(os.path.join(ROOT, "agent", "docs", "examples", "plastic-cell.fk"),
              encoding="utf-8") as fh:
        return fh.read()


def routed(apart=True):
    """plastic-cell routed; ``apart`` False: as a router that keeps no through belt apart."""
    if apart not in _ROUTED:
        f = lang.parse(plastic_cell(), "plastic-cell.fk")
        flat = elaborate(f, dict(f.modules), CAT, "plastic-cell")
        lay = centres.enter(expand.expand_factory(flat, CAT)[0], CAT)
        if apart:
            r = route.route_layout(flat, lay, CAT)
        else:
            with mock.patch.object(lanejob, "thru_of", lambda cat, job, ctx: None):
                r = route.route_layout(flat, lay, CAT)
        _ROUTED[apart] = (flat, r)
    return _ROUTED[apart]


def judge(apart=True):
    flat, r = routed(apart)
    return flowcut.judge_unit(flat, r.layout, CAT, None, None, failed=dict(r.failed))


def lanes_reached(lg, starts, prefix, ends):
    """The lanes ("L", "R") of the carriers ``ends`` that ``starts`` (node ids) reach over the
    carriers whose key starts with ``prefix``."""
    seen, todo = set(starts), list(starts)
    while todo:
        v = todo.pop()
        for e in lg.out.get(v, ()):
            if e.dst not in seen and e.dst[0].startswith(prefix):
                seen.add(e.dst)
                todo.append(e.dst)
    return {lane for key, lane in seen if key in ends}


class ThroughBeltTest(unittest.TestCase):
    def test_every_net_of_the_stack_gets_what_it_asks(self):
        flat, r = routed()
        self.assertEqual(dict(r.failed), {})
        j = judge()
        self.assertEqual([(s.net, s.item) for s in j.shorts], [])
        for key, ask in j.asks.items():
            self.assertFalse(flowcut.is_short(ask, j.got[key]), key)

    def test_no_lane_of_the_through_belt_is_asked_more_than_it_carries(self):
        j = judge()
        rr = j.rr
        for nid, node in rr.lg.nodes.items():
            if node.kind == "lane" and "/p/" in nid[0]:
                self.assertLessEqual(rr.asked(nid), rr.res.cap[nid] + 1e-6, nid)

    def test_the_last_cell_keeps_what_comes_in_and_its_own_drops_on_a_lane_each(self):
        # whichever lane the cells above put their plastic on: both lanes of the belt end are
        # squeezed onto one lane of the belt out, and the cell's hand drops onto the other
        flat, r = routed()
        rr = judge().rr
        lg = rr.lg
        mine = {k: e for k, e in r.layout.entities.items() if k.startswith("~line/0/p/")}
        pe_in = flat._port_edges["line/0/p_in"]
        pe_out = flat._port_edges["line/0/p_out"]
        at = {(int(e.x), int(e.y)): k for k, e in mine.items()}
        first, last = at[tuple(pe_in.inside)], at[tuple(pe_out.inside)]
        through = lanes_reached(lg, [(first, "L"), (first, "R")], "~line/0/p/", {last})
        hands = [nid for nid, n in lg.nodes.items() if n.kind == "inserter" and nid[0] in mine]
        self.assertTrue(hands)
        own = lanes_reached(lg, hands, "~line/0/p/", {last})
        self.assertEqual(len(through), 1, through)
        self.assertEqual(len(own), 1, own)
        self.assertNotEqual(through, own)
        line = next(ln for ln in r.lines if "line/0/p:" in ln)
        self.assertIn("kept off the lane its machines drop on", line)

    def test_a_cell_whose_lane_takes_both_is_laid_as_before(self):
        # 4/s comes into line/1 and its plant adds 2: one lane carries both, nothing to keep
        # apart (its route is the straight run with its hands on it)
        flat, r = routed()
        line = next(ln for ln in r.lines if "line/1/p:" in ln)
        self.assertNotIn("its belt end", line)
        runs = {(e.x, e.dir) for k, e in r.layout.entities.items()
                if k.startswith("~line/1/p/b")}
        self.assertEqual(len(runs), 1, runs)          # one column, one heading


class ParallelHandsTest(unittest.TestCase):
    """The classifier, on the stack as a router lays it that keeps nothing apart: the chest's
    four hands stand in a row along one belt, and ``required`` puts the chest's whole ask on
    the first of them."""

    def test_a_row_of_hands_with_room_left_is_not_what_binds(self):
        j = judge(apart=False)
        (row,) = [s for s in j.shorts if s.net == "plastic"]
        self.assertEqual(row.reason, "router")
        self.assertIsNotNone(row.element)
        self.assertEqual(row.element.kind, "lane", row.text)
        # the lane is asked more than it carries; the chest's hands together carry the ask
        self.assertGreater(row.element.asked, row.element.carries)
        rr = j.rr
        hands = [nid for nid, n in rr.lg.nodes.items()
                 if n.kind == "inserter" and nid[0].startswith("~plastic/")]
        self.assertGreaterEqual(sum(rr.res.cap[h] for h in hands), row.asked)
        self.assertTrue(any(rr.res.load(h) < 1 - 1e-6 for h in hands))

    def test_the_cut_names_a_lane_first(self):
        j = judge(apart=False)
        els = flowcut.cut(j, "plastic", "plastic-bar")
        self.assertTrue(els)
        self.assertEqual(els[0].kind, "lane")
        self.assertFalse([e for e in els if e.kind == "hand"])


if __name__ == "__main__":
    unittest.main()
