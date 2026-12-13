"""H3: the player turns sharing off for a net, a module or a build, in the build script
(``Options.share``), on a design where sharing on would let the router lay a rider on a host.

The design (module ``Pair`` at ``p``): a gear maker feeding a belt maker 32 cells east (``a_gear``,
the host: a machine's output, so the lane trace knows what is on each lane and one lane is free),
and a copper chest just below that belt's path feeding a cable maker just above it (``b_cu``).
Riding the gear belt's free lane costs two hands; a belt of its own costs about 15 belts. The
router's hosted search does run for ``b_cu`` on this design (``unitroute.HostView`` builds hosts
for it), but today it lays ``b_cu`` a belt of its own: no design is known on which the router
lays a rider (NOTES.md, pass 18: "No design made the router lay a rider"). So the first test,
the precondition that makes the "off" tests mean something, is marked xfail; the "off" tests
hold the spec's side (no rider, every net its own carriers, the design still complete) and keep
holding once riding works. Two tests look inside the router (a spy on ``HostView._build``) so that
"off" is seen to change something today: with sharing on, the copper net's search is offered the
gear belt as a host; with sharing off at each scope it is offered none.

tests/test_holds_h.py checks the scopes as settings (``crossing.settings_of``) and routes a
design on which no net rode either way.
"""
import unittest

from fk.router import Options
from fk.router.options import Scoped
from tests._judgekit import asks, design, judge, route
from tests._marks import xfail

SRC = '''
import Assembler from "machines.fk"
module Pair box (0, 0) (40, 12) {
  g = Assembler<recipe=iron-gear-wheel> @(2, 5)
  tb = Assembler<recipe=transport-belt> @(34, 5)
  cu = Src<item=copper-plate> @(8, 8)
  k = Assembler<recipe=copper-cable> @(26, 2)
  net a_gear: g.take rate=1/s -> tb.feed rate=1/s
  net b_cu: cu.take rate=0.5/s -> k.feed rate=0.5/s
}
p = Pair @(0, 0)
'''

HOST, RIDER = "p/a_gear", "p/b_cu"


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


_D = []


def built():
    if not _D:
        d = design(SRC)
        _D.append((d, asks(d)))
    return _D[0]


def rides(r):
    """What of a route says a net rides another: route records with a host or riders, pieces
    with ``host=``, carriers whose ``net`` names two nets."""
    recs = [(x.net, x.host, x.riders) for x in r.routes if x.host or x.riders]
    hosted = sorted(k for k, e in r.layout.entities.items() if e.attr("host"))
    paired = sorted(k for k, e in r.layout.entities.items()
                    if e.owner.startswith("~") and "|" in (e.attr("net") or ""))
    return recs, hosted, paired


class SharingOn(unittest.TestCase):

    @xfail("H3: the router lays b_cu its own belt beside the gear belt's free lane; no design "
           "makes it lay a rider, so sharing off cannot be seen to change a route")
    def test_H3_H1_with_sharing_on_the_copper_net_rides_the_gear_belt(self):
        d, t = built()
        r = route(d, table=t)
        recs, hosted, paired = rides(r)
        self.assertIn((RIDER, HOST), [(n, h) for n, h, _r in recs])
        self.assertTrue(hosted and paired, (hosted, paired))
        self.assertTrue(judge(d, r.layout, t).verdict.complete)

    def test_H3_sharing_on_routes_the_design_complete(self):
        d, t = built()
        r = route(d, table=t)
        self.assertTrue(judge(d, r.layout, t).verdict.complete)


class SharingOff(unittest.TestCase):

    def own_belts(self, options):
        d, t = built()
        r = route(d, table=t, options=options)
        self.assertEqual(rides(r), ([], [], []))
        for net in (HOST, RIDER):
            pieces = r.layout.route_of(net)
            self.assertTrue(pieces, net)
            for e in pieces:
                self.assertEqual(e.owner, "~" + net, e.key)       # its own carriers only
                self.assertIn(e.attr("net"), (None, net), e.key)
        self.assertTrue(judge(d, r.layout, t).verdict.complete)
        return r

    def test_H3_off_for_the_build(self):
        self.own_belts(Options(share=Scoped(False)))

    def test_H3_off_for_the_rider_net(self):
        self.own_belts(Options(share=Scoped(True, nets=((RIDER, False),))))

    def test_H3_off_for_the_host_net_it_is_ridden_by_none(self):
        self.own_belts(Options(share=Scoped(True, nets=((HOST, False),))))

    def test_H3_off_for_the_module_that_holds_both_nets(self):
        self.own_belts(Options(share=Scoped(True, modules=(("p", False),))))

    def offered(self, options):
        """[(net searched, the nets offered as hosts)] of every host view the router builds
        (``unitroute.HostView``): where the router looks for a belt to ride."""
        from fk.router.carried import unitroute
        seen, was = [], unitroute.HostView._build

        def spy(view, net):
            got = was(view, net)
            if got is not None:
                seen.append((net, tuple(sorted(view.nets))))
            return got
        unitroute.HostView._build = spy
        try:
            d, t = built()
            route(d, table=t, options=options)
        finally:
            unitroute.HostView._build = was
        return seen

    def test_H3_sharing_on_offers_the_gear_belt_to_the_copper_net(self):
        """The precondition seen inside the router: with sharing on, the copper net's search
        is given hosts on a ground that holds the gear net."""
        self.assertIn(RIDER, [n for n, nets in self.offered(Options()) if HOST in nets])

    def test_H3_with_sharing_off_no_host_is_offered(self):
        """Off for the build, the rider, the module: the copper net's search is given no host;
        off for the gear net: no ground offered to anyone holds the gear net."""
        for o in (Options(share=Scoped(False)),
                  Options(share=Scoped(True, nets=((RIDER, False),))),
                  Options(share=Scoped(True, modules=(("p", False),)))):
            self.assertEqual([n for n, _nets in self.offered(o) if n == RIDER], [], o)
        o = Options(share=Scoped(True, nets=((HOST, False),)))
        self.assertEqual([x for x in self.offered(o) if HOST in x[1]], [])

    def test_H3_off_for_the_build_on_for_the_module_lets_the_module_share(self):
        """The most specific scope wins: off for the build, on for ``p``: the route is what
        sharing on gives (whatever riding it holds), not forced apart."""
        d, t = built()
        on = route(d, table=t)
        mixed = route(d, table=t, options=Options(share=Scoped(False, modules=(("p", True),))))
        self.assertEqual(rides(mixed), rides(on))
        self.assertTrue(judge(d, mixed.layout, t).verdict.complete)


if __name__ == "__main__":
    unittest.main()
