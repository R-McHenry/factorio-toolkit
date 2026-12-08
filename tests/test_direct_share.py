"""One hand per (driver machine, consumer machine) pair, whatever nets want it (Rory 11-11: "Direct
insertion should have been solved by the router being smart enough to use one inserter when a
source and dest are a tile apart")."""
import unittest
from unittest import mock

from fkcore import connect, expand, fkp, lang, route, unitroute
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate

CAT = Catalog.load()

# a requester hub: one chest, an assembler on each side of it, so one free tile between the chest
# and each assembler, and no tile for a belt to leave by
HUB = """
q   = Chest<requester, item="iron-plate,iron-gear-wheel,copper-plate,wood,copper-cable"> @(5, 5)
n   = Assembler<recipe=iron-gear-wheel> @(4, 1)
e   = Assembler<recipe=transport-belt> @(7, 4)
s   = Assembler<recipe=copper-cable> @(4, 7)
w   = Assembler<recipe=small-electric-pole> @(1, 4)
"""


def build(text):
    f = lang.parse(text, "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    lay, _notes = expand.expand_factory(flat, CAT)
    return flat, lay


def routed(text):
    flat, lay = build(text)
    return flat, route.route_layout(flat, lay, CAT)


def status(flat, r):
    rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
    return {n: x.status for n, x in rep.nets.items()}, rep


def laid(r, kind=None):
    return {k: e for k, e in r.layout.entities.items()
            if k.startswith("~") and (kind is None or e.name == kind)}


def line(r, net):
    return next(l for l in r.lines if l.split()[1].rstrip(":") == net)


def riders(r):
    """{rider: the net whose hand it shares}. Which of two nets lays the hand and which rides
    on it is the negotiation's choice (5.0 W12: every net is searched alone first, then a net
    with something to ride takes it), so the tests read it from ``Routed.rides`` and hold what
    a shared hand is whichever way it went."""
    return {n: hosts[0] for n, hosts in r.rides.items() if len(hosts) == 1}


def names(r, kind=None):
    """The nets each laid carrier names, as sorted lists."""
    return sorted(sorted(fkp.net_names(e.attrs["net"])) for e in laid(r, kind).values())


def items_of(flat, *nets):
    return {i for n in nets for m in fkp.net_names(n) for i in flat.nets[m].items}


class DirectShareTest(unittest.TestCase):
    def assert_connected(self, flat, r):
        self.assertEqual(r.failed, {}, r.lines)
        self.assertEqual(fkp.invariants(r.layout, CAT, nets=flat.nets), [])
        st, rep = status(flat, r)
        self.assertEqual(set(st.values()), {"connected"}, rep.lines())
        self.assertEqual(rep.leaks, [])
        self.assertEqual(rep.checks, [])

    def assert_one_hand(self, flat, r, rider, host):
        """``rider`` and ``host`` are joined by one hand: the host's own carrier, written
        ``net=host+rider`` (the design's ``net=A+B``: the net that laid it first); where it
        has a filter (the chest holds more than its machine takes) the filter is every item of
        both (one net's would never let the other's through); and the rider's report line
        names whose hand it is."""
        both = sorted(fkp.net_names(host) + fkp.net_names(rider))
        got = [(k, e) for k, e in laid(r).items()
               if sorted(fkp.net_names(e.attrs["net"])) == both]
        self.assertEqual(len(got), 1, r.lines)
        key, e = got[0]
        self.assertEqual(unitroute.route_net_of(key), host)
        self.assertEqual(fkp.net_names(e.attrs["net"]),
                         fkp.net_names(host) + fkp.net_names(rider))
        if "filter" in e.attrs:
            self.assertEqual(set(e.attrs["filter"].split("|")), items_of(flat, host, rider))
        self.assertIn(f"shared with {host}'s", line(r, rider))
        return e

    def test_the_hub_of_one_net_per_item_shares_its_hands(self):
        # iron-plate goes into n and e, gears into e; wood and cable both into w. Each pair is one
        # hand: one of fe and gw rides on the other's hand into e, one of wd and cb on the
        # other's into w (both FAILED: "no free tile is reached from every driver and consumer")
        flat, r = routed(HUB + """
net fe items iron-plate: q -> n, e
net gw items iron-gear-wheel: q -> e
net cu items copper-plate: q -> s
net wd items wood: q -> w
net cb items copper-cable: q -> w
""")
        self.assert_connected(flat, r)
        self.assertEqual(laid(r, "transport-belt"), {})
        hands = laid(r)
        self.assertEqual(len(hands), 4)
        self.assertEqual(names(r), [["cb", "wd"], ["cu"], ["fe"], ["fe", "gw"]])
        rd = riders(r)
        self.assertEqual({frozenset(p) for p in rd.items()},
                         {frozenset(("fe", "gw")), frozenset(("cb", "wd"))}, r.rides)
        # a shared hand off the requester is filtered to every item of its nets, not to one
        # net's (gears would never reach e)
        for rider, host in rd.items():
            self.assertIn("filter", self.assert_one_hand(flat, r, rider, host).attrs)
        # a net with no hand of its own says so
        lone = next(n for n in rd if n in ("cb", "wd"))
        self.assertIn(f"its hand is shared with {rd[lone]}'s (direct insertion)", line(r, lone))
        by_net = {e.attrs["net"]: e for e in hands.values()}
        self.assertEqual(by_net["fe"].attrs["filter"], "iron-plate")

    def test_who_lays_the_shared_hand_does_not_follow_the_order_of_the_file(self):
        nets = ["net fe items iron-plate: q -> n, e", "net gw items iron-gear-wheel: q -> e",
                "net cu items copper-plate: q -> s", "net wd items wood: q -> w",
                "net cb items copper-cable: q -> w"]
        got = []
        for order in (nets, nets[::-1], [nets[i] for i in (1, 0, 4, 3, 2)]):
            _flat, r = routed(HUB + "\n".join(order) + "\n")
            got.append((r.rides, {k: e.attrs for k, e in laid(r).items()}))
        self.assertEqual(got[1], got[0])
        self.assertEqual(got[2], got[0])

    def test_a_rebuild_keeps_the_shared_hands(self):
        # route --only stale: a committed shared hand (filtered to both nets' items) stands, and
        # a rider with no carrier of its own to keep rides on it again instead of failing
        from fkcore import flow
        text = HUB + """
net fe items iron-plate: q -> n, e
net gw items iron-gear-wheel: q -> e
net cu items copper-plate: q -> s
net wd items wood: q -> w
net cb items copper-cable: q -> w
"""
        flat, r = routed(text)
        _flat, lay = build(text)
        pinned, again = flow._pinned_routes(flat, lay, r.layout, CAT)
        self.assertEqual(again, {})
        r2 = route.route_layout(flat, lay, CAT, patch=pinned)
        self.assert_connected(flat, r2)
        lone = {n: h for n, h in riders(r).items()
                if not any(unitroute.route_net_of(k) == n for k in laid(r))}
        self.assertTrue(lone, r.rides)
        for rider, host in lone.items():
            self.assertIn(f"its hand is shared with {host}'s", line(r2, rider))
        self.assertEqual({k: e.attrs for k, e in laid(r2).items()},
                         {k: e.attrs for k, e in laid(r).items()})

    def test_a_shared_hand_saves_a_belt(self):
        # fe into g and c, cu into c: one hand into c carries both (fe belted c, 6 belts, before)
        flat, r = routed("""
q   = Chest<requester, item="iron-plate,copper-cable"> @(5, 5)
g   = Assembler<recipe=iron-gear-wheel> @(7, 4)
c   = Assembler<recipe=electronic-circuit> @(1, 4)
net fe items iron-plate: q -> g, c
net cu items copper-cable: q -> c
""")
        self.assert_connected(flat, r)
        self.assertEqual(laid(r, "transport-belt"), {})
        self.assertEqual(names(r), [["cu", "fe"], ["fe"]])
        (rider, host), = riders(r).items()
        self.assert_one_hand(flat, r, rider, host)

    def test_two_chests_into_two_machines_each_beside_both(self):
        # several drivers and several consumers: every pair a hand, no belt (it laid 17 belts)
        flat, r = routed("""
q1  = Chest<requester, item=iron-plate> @(4, 0)
q2  = Chest<requester, item=iron-plate> @(4, 2)
a   = Assembler<recipe=iron-gear-wheel> @(0, 0)
b   = Assembler<recipe=iron-gear-wheel> @(6, 0)
net fe: q1, q2 -> a, b
""")
        self.assert_connected(flat, r)
        self.assertEqual(laid(r, "transport-belt"), {})
        self.assertEqual(len(laid(r, "fast-inserter")), 4)
        self.assertIn("4 inserters (direct insertion)", line(r, "fe"))

    def test_two_chests_each_beside_one_machine_still_belt_the_rest(self):
        # each chest beside one machine only: the netlist has each chest feed both machines, so
        # the pairs no hand joins are belted (a hand between two ends the belt joins is not laid)
        flat, r = routed("""
q1  = Chest<requester, item=iron-plate> @(5, 5)
q2  = Chest<requester, item=iron-plate> @(5, 15)
g   = Assembler<recipe=iron-gear-wheel> @(7, 4)
h   = Assembler<recipe=iron-gear-wheel> @(7, 14)
net fe: q1, q2 -> g, h
""")
        self.assert_connected(flat, r)
        self.assertTrue(laid(r, "transport-belt"))

    def test_an_adjacent_consumer_and_a_far_one(self):
        flat, r = routed("""
q   = Chest<requester, item=iron-plate> @(5, 5)
g   = Assembler<recipe=iron-gear-wheel> @(7, 4)
far = Assembler<recipe=iron-gear-wheel> @(20, 4)
net fe: q -> g, far
""")
        self.assert_connected(flat, r)
        self.assertIn("1 inserter (direct insertion), then ", line(r, "fe"))
        self.assertTrue(laid(r, "transport-belt"))

    def test_the_split_hub_goes_direct(self):
        # a requester's split: net, one pair per two items: one hand from the chest into each
        # assembler carries both nets of a pair (it wanted two, one per net, and failed), and the
        # hand into w carries the cable net and the copper-plate|wood pair
        flat, r = routed(HUB + """
net all items iron-plate, iron-gear-wheel, copper-plate, wood, copper-cable split: q -> n, e, s, w
""")
        self.assert_connected(flat, r)
        self.assertEqual(laid(r, "transport-belt"), {})
        self.assertEqual(len(laid(r)), 4)
        (rider, host), = riders(r).items()
        self.assertEqual({rider, host}, {"all_copper_cable", "all_copper_plate|all_wood"})
        self.assert_one_hand(flat, r, rider, host)

    # 12-08, the ask table of SPEC part 5: the chest is asked 4 plates/s and 2 gears/s (the
    # machines at full speed; it was asked nothing while nothing drained them), two hands a
    # net, and the pair's lane job fails: "all_iron_plate: q/c0 breaks the lanes". A case for
    # the one search of the solids (docs/notes-router.md)
    @unittest.expectedFailure
    def test_a_split_net_goes_direct_where_it_can_and_belts_the_rest(self):
        flat, r = routed("""
q   = Chest<requester, item="iron-plate,iron-gear-wheel"> @(15, 15)
n   = Assembler<recipe=iron-gear-wheel> @(14, 11)
e   = Assembler<recipe=transport-belt> @(17, 14)
far = Assembler<recipe=transport-belt> @(4, 20)
net all items iron-plate, iron-gear-wheel split: q -> n, e, far
""")
        self.assert_connected(flat, r)
        self.assertIn("2 inserters (direct insertion), then trunk",
                      line(r, "all_iron_plate|all_iron_gear_wheel"))
        keys = list(laid(r))
        self.assertEqual(len(keys), len(set(keys)))

    def test_a_rider_that_loses_its_hand_is_not_lost(self):
        # the hand a net rode on is laid without it (here: never tagged): the judge finds the
        # rider apart, and it is routed again on its own (B: a belt to c) or reported (the hub:
        # no way out of the chest)
        two = """
q   = Chest<requester, item="iron-plate,copper-cable"> @(5, 5)
g   = Assembler<recipe=iron-gear-wheel> @(7, 4)
c   = Assembler<recipe=electronic-circuit> @(1, 4)
net fe items iron-plate: q -> g, c
net cu items copper-cable: q -> c
"""
        hub = HUB + """
net fe items iron-plate: q -> n, e
net gw items iron-gear-wheel: q -> e
net cu items copper-plate: q -> s
net wd items wood: q -> w
net cb items copper-cable: q -> w
"""
        (rider2, _host), = riders(routed(two)[1]).items()
        lost = sorted(riders(routed(hub)[1]))
        self.assertEqual(len(lost), 2)
        with mock.patch.object(route.unitroute, "with_rider", lambda e, net, lanes=None: e):
            flat, r = routed(two)
            self.assert_connected(flat, r)
            self.assertNotIn("shared", line(r, rider2))
            self.assertTrue(laid(r, "transport-belt"))
            flat, r = routed(hub)
        self.assertEqual(sorted(r.failed), lost)
        for n in lost:
            self.assertIn("does not connect", r.failed[n])


if __name__ == "__main__":
    unittest.main()
