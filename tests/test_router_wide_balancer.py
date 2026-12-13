"""A wide net under the default reach is joined by a balancer: every driver reaches every consumer
(N2, N3).

A net too big for one belt was laid as separate belts, each joining its share of the drivers to
its share of the consumers, and the judge rightly said "not connected" (hourglass-24to24, -32to16,
-32to32). Under the default reach the drivers are now gathered into the inputs of a measured
balancer and its outputs dealt out to the consumers (``fk.router.carried.widebal``). A net written
`any` keeps the separate belts. Where no balancer holds the belts or none fits, the net is short
with a reason that says so.
"""
import unittest

from fk.router import Effort, Options
from fk.router.options import Scoped
from fk.router.result import FAILED
from tests._judgekit import asks, codes, design, judge, route, standing


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


def source(n, rate, reach="", gap=20, box=None):
    rows = [f"box {box}"] if box else []
    rows += [f"p{k} = Src<item=iron-plate> @(8, {8 + 2 * k})" for k in range(n)]
    rows += [f"c{k} = Dst<item=iron-plate> @({8 + gap}, {8 + 2 * k})" for k in range(n)]
    drv = ", ".join(f"p{k}.take rate={rate}/s" for k in range(n))
    con = ", ".join(f"c{k}.fill rate={rate}/s" for k in range(n))
    word = f" {reach}" if reach else ""
    return "\n".join(rows) + f"\nnet plates{word}: {drv} -> {con}\n"


FAST = Options(effort=Scoped(Effort(lanes=True, ground=True, width=True,
                                    tier=("fast-transport-belt",))))
YELLOW = Options(effort=Scoped(Effort(lanes=True, ground=True, width=True)))


def splitters(layout, net="plates"):
    return [e for e in layout.route_of(net) if e.name.endswith("splitter")]


class Joined(unittest.TestCase):

    def test_N3_N2_a_wide_net_is_joined_every_driver_reaching_every_consumer(self):
        # 32/s: two fast belts; each driver must reach each of the 16 consumers
        d = design(source(16, 2))
        t = asks(d)
        r = route(d, standing(d), t, options=FAST)
        rec = {x.net: x for x in r.routes}["plates"]
        self.assertNotEqual(rec.state, FAILED, rec.reason)
        self.assertTrue(splitters(r.layout))
        j = judge(d, r.layout, t)
        self.assertFalse(codes(j, "partly-connected"), [f.msg for f in codes(j, "partly-connected")])
        self.assertFalse(codes(j, "no-route"))
        self.assertTrue(j.verdict.complete, [f.msg for f in j.findings])

    def test_N3_a_wide_net_written_any_keeps_its_separate_belts(self):
        d = design(source(16, 2, reach="any"))
        t = asks(d)
        r = route(d, standing(d), t, options=FAST)
        rec = {x.net: x for x in r.routes}["plates"]
        self.assertNotEqual(rec.state, FAILED, rec.reason)
        # no balancer: a splitter a ribbon lays to fan its own belt out to its consumers may
        # stand (three belts of one lane's drivers each, N4), never the 4-belt balancer's set
        from fk.router.carried import widebal
        bal = sum(1 for row in widebal.template(4, False, False) if row[0] == "splitter")
        self.assertLess(len(splitters(r.layout)), bal)
        self.assertNotIn("balancer", rec.reason or "")
        self.assertTrue(judge(d, r.layout, t).verdict.complete)

    def test_N3_more_belts_than_any_measured_balancer_is_short_with_its_reason(self):
        # 20 drivers of 7/s on yellow belts (15/s): 10 belts, and the facts hold 2, 4 and 8
        d = design(source(20, 7))
        t = asks(d)
        r = route(d, standing(d), t, options=YELLOW)
        rec = {x.net: x for x in r.routes}["plates"]
        self.assertEqual(rec.state, FAILED)
        self.assertIn("no measured balancer joins 10 belts", rec.reason)
        self.assertFalse(r.layout.route_of("plates"))

    def test_N3_no_room_for_a_balancer_is_short_with_its_reason(self):
        # 20/s: two yellow belts, between chests 4 tiles apart in a box that leaves no room
        d = design(source(4, 5, gap=4, box="(8, 8) (12, 14)"))
        t = asks(d)
        r = route(d, standing(d), t, options=YELLOW)
        rec = {x.net: x for x in r.routes}["plates"]
        self.assertEqual(rec.state, FAILED, rec.reason)
        self.assertIn("joined by a balancer of 2, 4 or 8 belts", rec.reason)
        self.assertIn("b2: no free place for it in the box", rec.reason)


class Templates(unittest.TestCase):

    def test_N3_the_measured_balancers_have_their_inputs_and_outputs(self):
        from fk.router.carried import widebal
        from tests._judgekit import cat
        for n in widebal.SIZES:
            for small, mix in ((False, False), (True, False), (False, True), (True, True)):
                rows = widebal.template(n, small, mix)
                self.assertIsNotNone(rows, (n, small, mix))
                for r in range(4):
                    spec, tiles, w, h = widebal._turned(cat(), rows, r)
                    ins, outs = widebal._ports(spec, "i"), widebal._ports(spec, "o")
                    self.assertEqual((len(ins), len(outs)), (n, n))
                    self.assertTrue(all(t in tiles for t, _h in ins + outs))
                    self.assertEqual({h for _t, h in ins + outs}, {(1 + r) % 4})
                    self.assertEqual(min(t[0] for t in tiles), 0)
                    self.assertEqual(min(t[1] for t in tiles), 0)


if __name__ == "__main__":
    unittest.main()
