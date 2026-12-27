"""A held bus, cut into legs by the taps it runs through, grows and is not laid twice (S5)."""
import unittest

from fk import force
from fk.api import hold, plan_routes, route, standing_layout
from fk.router.options import Effort, Options, Scoped
from tests import _judgekit as J

TAP = {"tap.ent": "transport-belt 0,0 S\nsplitter 0,1 S\ntransport-belt 0,2 S\n"
                  "transport-belt 1,2 E\n"}
HEAD = """
module Tap box (0, 0) (1, 2) {
  b = Literal<file="tap.ent"> @(0, 0)
  port i: in iron-plate @(0, 0, n)
  port o: out iron-plate @(0, 2, s)
  port t: out iron-plate @(1, 2, e)
  net n: i -> o, t
}
"""


def bus(n):
    """A bus down column 2 through ``n`` taps, twelve rows apart, that ends nine rows on."""
    out = [HEAD, "box (0, 0) (20, 60)", "port i: in iron-plate @(2, 0, n) rate=10/s",
           f"port e: out iron-plate @(2, {12 * n + 7}, s) rate=0/s", "net a0: i -> t0.i",
           f"net end: t{n - 1}.o -> e"]
    for k in range(n):
        out += [f"t{k} = Tap @(2, {10 + 12 * k})",
                f"port o{k}: out iron-plate @(20, {14 + 12 * k}, e) rate=2/s",
                f"net x{k}: t{k}.t -> o{k}"]
    return "\n".join(out + [f"net n{k}: t{k}.o -> t{k + 1}.i" for k in range(n - 1)]) + "\n"


def places(lay):
    return [(e.name, lay.xy(e), lay.dir(e)) for k, e in lay.entities.items() if k.startswith("~")]


class HeldBus(unittest.TestCase):
    def setUp(self):
        force.force(research="logistics")
        self.addCleanup(force.clear)

    def test_S5_every_leg_keeps_its_own_held_belts(self):
        opts = Options(effort=Scoped(default=Effort(lanes=True, ground=True)))
        old = J.route(J.design(bus(2), TAP, head=False), options=opts).layout
        for net in (None, "n0"):
            d = J.design(bus(3), TAP, head=False)
            d = hold(d, net) if net else d
            t = J.asks(d)
            start = standing_layout(d, old)
            p = plan_routes(d, start, t, catalog=J.cat(), options=opts)
            r = route(d, p.layout, t, plan=p, catalog=J.cat(), options=opts)
            self.assertEqual([f.msg for f in r.findings if f.code == "unrouted"], [], net)
            now = places(r.layout)
            self.assertEqual(len(now), len(set(now)), net)
            self.assertEqual(set(places(start)) - set(now), set(), net)
            self.assertTrue(J.judge(d, r.layout, routed=r).verdict.complete, net)


if __name__ == "__main__":
    unittest.main()
