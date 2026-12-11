"""Router 5.0, W8: a unit's nets negotiate for ground (``fkcore.unitroute``), by default.

The loop on a made-up search (what a round prices, what clashes, how it settles, what the last
tightening search gives back; the finish's W12: round 1 every net alone, a net's turn the
cheapest of the routes known for it, ``settle`` over the clashing nets only, ``give_way``, the
price of a tunnel under a tunnel), and through ``route_layout``: every build negotiates unless the
ladder's ``ground`` is off, the ribbons and seeded nets stand first, two runs lay the same
entities, and the names of the opt-in switch are gone.
"""
import os
import unittest
from unittest import mock

from fkcore import centres as fkpmod, connect, expand, lang, route, unitroute
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate
from fkcore.routesettings import Choice, NetSettings

CAT = Catalog.load()

# three nets that cross round a machine (the bench's ``crossing``, smaller)
CROSSING = """
w1 = Chest<requester, item=iron-plate, rate=1/s> @(0, 10)
e1 = Chest<provider> @(22, 11)
n1 = Chest<requester, item=copper-plate, rate=1/s> @(10, 0)
s1 = Chest<provider> @(12, 22)
d1 = Chest<requester, item=coal, rate=1/s> @(2, 2)
d2 = Chest<provider> @(20, 20)
x  = Assembler<recipe=iron-gear-wheel> @(11, 11)
net fe: w1 -> e1
net cu: n1 -> s1
net co: d1 -> d2
"""

# one assembler with a net in and a net out: its ring is ground both nets want
ONE_MACHINE = """
c = Chest<requester, item=iron-plate, rate=1/s> @(2, 5)
a = Assembler<recipe=iron-gear-wheel> @(9, 5)
d = Chest<provider> @(16, 5)
net x: c -> a
net y: a -> d
"""


def placed(text):
    f = lang.parse(text, "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    return flat, fkpmod.enter(expand.expand_factory(flat, CAT)[0], CAT)     # the router's side


def carriers(r):
    return sorted((e.key, e.name, e.x, e.y, e.dir, str(e.attrs.get("net")))
                  for e in r.layout.entities.values() if e.key.startswith("~"))


def row(net, y, xs, d=4):
    """East-going belts of ``net`` on row ``y``."""
    return [fkpmod.Entity(f"~{net}/b{x}_{y}", "transport-belt", x + 0.5, y + 0.5, d, {})
            for x in xs]


class Made:
    """A made-up search over rows of belts: each net has its rows in the order it likes them; on
    soft ground it takes the first row whose price it will pay (``pays``; its last row whatever
    the price: a net that cannot move), on hard ground the first row no entity stands on."""

    def __init__(self, rows, pays=None, width=4):
        self.rows, self.pays, self.width, self.calls = rows, pays or {}, width, []

    def __call__(self, net, ents, soft):
        self.calls.append((net, "soft" if soft is not None else "hard"))
        taken = {(int(e.x), int(e.y)) for e in ents}
        for y in self.rows[net]:
            tiles = [(x, y) for x in range(self.width)]
            if soft is not None:
                if y == self.rows[net][-1] \
                        or sum(soft.get(t, 0.0) for t in tiles) <= self.pays.get(net, 0.0):
                    return row(net, y, range(self.width)), f"row {y}"
            elif not any(t in taken for t in tiles):
                return row(net, y, range(self.width)), f"row {y}"
        return None, "no row left"


def rows_of(state):
    return {n: int(laid[0].y) for n, laid in state.routes.items()}


def tunnel(net, x0, x1, y):
    """An east-going yellow tunnel of ``net`` on row ``y``, in at ``x0`` and out at ``x1``."""
    return [fkpmod.Entity(f"~{net}/u{x}_{y}", "underground-belt", x + 0.5, y + 0.5, 4,
                          {"ug": ug}) for x, ug in ((x0, "in"), (x1, "out"))]


class LoopTest(unittest.TestCase):
    def test_holds_are_lane_slots_for_a_belt_and_tiles_for_what_it_forbids(self):
        on, forbid, spans = unitroute.holds(CAT, row("a", 0, [0, 1]))
        self.assertEqual(on, {(0, 0, "L"), (0, 0, "R"), (1, 0, "L"), (1, 0, "R")})
        self.assertLessEqual({(0, 0), (1, 0), (2, 0)}, forbid)       # its tiles and its front
        self.assertEqual(unitroute.tile_of((3, 4, "L")), (3, 4))
        self.assertEqual(unitroute.tile_of((3, 4)), (3, 4))

    def test_no_clash_is_one_round_and_no_last_search(self):
        search = Made({"a": [0], "b": [3]})
        st = unitroute.negotiate(unitroute.UnitState(CAT), ["a", "b"], search, lambda n: ())
        self.assertEqual((st.rounds, st.settled, st.tightened, st.hist), (1, [], [], {}))
        self.assertEqual(rows_of(st), {"a": 0, "b": 3})
        # W12: round 1 is every net alone on the hard ground (no price: nothing is laid yet)
        self.assertEqual(search.calls, [("a", "hard"), ("b", "hard")])

    def test_the_price_moves_the_net_that_can_move(self):
        # both like row 0 and each alone takes it (round 1). b pays up to 4; round 2's price
        # of a's four tiles, with history, is more, and a has no other row
        search = Made({"a": [0], "b": [0, 3]}, pays={"b": 4.0})
        st = unitroute.negotiate(unitroute.UnitState(CAT), ["a", "b"], search, lambda n: ())
        self.assertEqual(rows_of(st), {"a": 0, "b": 3})
        self.assertEqual(st.rounds, 2)
        self.assertEqual(st.settled, [])
        self.assertEqual(set(st.hist), {(x, 0) for x in range(4)})   # the tiles fought over
        self.assertEqual(st.pres, unitroute.NEG_PRES * unitroute.NEG_GROW)
        self.assertEqual(unitroute.clashes(st, lambda n: ()), (set(), set()))

    def test_a_weight_scales_what_a_net_pays(self):
        st = unitroute.UnitState(CAT)
        st.land("a", row("a", 0, range(4)))
        one, half = st.soft("b", 1.0), st.soft("b", 1.0, 0.5)
        self.assertEqual(one[(0, 0)], 1.0)
        self.assertEqual(half[(0, 0)], 0.5)
        self.assertEqual(st.soft("a", 1.0), {})                      # its own ground is free

    def test_a_net_goes_round_where_that_is_cheaper_than_the_price(self):
        # a and b both pay anything for row 0, and the search over soft ground keeps each on
        # it at any price (the tree search is greedy: it does not find the way round). W12:
        # in its turn a is searched on b's route as it stands too, and row 5 there costs less
        # than row 0 at b's price, so a goes round in round 2 and nothing is left to settle
        search = Made({"a": [0, 5], "b": [0, 1], "c": [3]}, pays={"a": 1e9, "b": 1e9})
        st = unitroute.negotiate(unitroute.UnitState(CAT), ["a", "b", "c"], search,
                                 lambda n: (), rounds=3)
        self.assertEqual(st.rounds, 2)
        self.assertEqual(st.settled, [])
        self.assertEqual(rows_of(st), {"a": 5, "b": 0, "c": 3})
        self.assertEqual(search.calls[:5], [("a", "hard"), ("b", "hard"), ("c", "hard"),
                                            ("a", "soft"), ("a", "hard")])
        self.assertEqual(unitroute.clashes(st, lambda n: ())[0], set())

    def test_settle_lays_only_what_clashes(self):
        # c stands before a in the order and clashes with nothing: it is not taken up and not
        # searched (before W12 every net from the first clashing one on was laid again)
        st = unitroute.UnitState(CAT)
        for net, y in (("c", 3), ("a", 0), ("b", 0)):
            st.land(net, row(net, y, range(4)))
        was = st.routes["c"]
        search = Made({"a": [0, 5], "b": [0, 1], "c": [3]})
        unitroute.settle(st, ["c", "a", "b"], {"a", "b"}, search, ends_of=lambda n: ())
        self.assertEqual(st.settled, ["a", "b"])
        self.assertEqual(rows_of(st), {"a": 0, "b": 1, "c": 3})
        self.assertIs(st.routes["c"], was)
        self.assertEqual(search.calls, [("a", "hard"), ("b", "hard")])
        self.assertEqual(unitroute.clashes(st, lambda n: ())[0], set())

    def test_settle_lays_the_most_ridden_net_first(self):
        # a and h clash on row 0 and r rides h: h is laid first (its rider needs it where it
        # is), though a comes first in the order
        st = unitroute.UnitState(CAT)
        st.land("a", row("a", 0, range(4)))
        st.land("h", row("h", 0, range(4)))
        st.land("r", row("r", 7, range(4)), ride=unitroute.Ride(hands=[("h", "~h/i0")]))
        self.assertEqual(st.riders_of("h"), ["r"])
        search = Made({"a": [0, 5], "h": [0, 2]})
        unitroute.settle(st, ["a", "h", "r"], {"a", "h"}, search, ends_of=lambda n: ())
        self.assertEqual(st.settled, ["h", "a"])
        self.assertEqual((rows_of(st)["a"], rows_of(st)["h"]), (5, 0))

    def test_a_rider_whose_host_moved_is_stale(self):
        st = unitroute.UnitState(CAT)
        host = row("h", 0, range(4))
        st.land("h", host)
        ride = unitroute.Ride(hands=[("h", host[0].key)])
        ride.need = {host[0].key: (host[0].name, host[0].x, host[0].y, host[0].dir)}
        st.land("r", row("r", 7, range(4)), ride=ride)
        self.assertEqual(st.stale(), [])
        st.land("h", list(host))            # laid again with the carrier r rides where it was
        self.assertEqual(st.stale(), [])
        st.land("h", row("h", 2, range(4)))
        self.assertEqual(st.stale(), ["r"])
        st.lift("h")
        self.assertEqual(st.stale(), ["r"])

    def test_host_and_rider_change_places_where_the_unit_gets_cheaper(self):
        # a alone lays 3 belts and b alone 12; either rides the other on one carrier. Which
        # hosts is whichever tightens first (the rider) and no single net's move turns it
        # round (a net another rides is not moved): ``swap`` takes both up, lays the rider
        # first and keeps it where the unit lays fewer carriers. Both orders end the same.
        own = {"a": 3, "b": 12}

        def search(net, ents, soft):
            other = "b" if net == "a" else "a"
            host = [e for e in ents if e.key.startswith(f"~{other}/b") and int(e.y) < 4]
            y = 0 if net == "a" else 2
            if host and soft is None:
                h = host[0]
                ride = unitroute.Ride([((int(h.x), int(h.y)), (True, False))],
                                      key_at={(int(h.x), int(h.y)): h.key})
                ride.need = {h.key: (h.name, h.x, h.y, h.dir)}
                return row(net, y + 6, [30]), "rides", ride
            return row(net, y, range(own[net])), "alone", None

        got = {}
        for order in (["a", "b"], ["b", "a"]):
            st = unitroute.negotiate(unitroute.UnitState(CAT), order, search, lambda n: (),
                                     can_ride=lambda net, ground: True)
            got[tuple(order)] = ({n: len(v) for n, v in st.routes.items()},
                                 {n: sorted(r.hosts) for n, r in st.rides.items()})
            self.assertEqual(st.stale(), [])
        self.assertEqual(got[("a", "b")], ({"a": 3, "b": 1}, {"b": ["a"]}))
        self.assertEqual(got[("a", "b")], got[("b", "a")])
        # with no swap the first to tighten rides, whatever that costs the unit
        with mock.patch.object(unitroute, "swap", lambda *a, **k: False):
            st = unitroute.negotiate(unitroute.UnitState(CAT), ["a", "b"], search,
                                     lambda n: (), can_ride=lambda net, ground: True)
        self.assertEqual({n: len(v) for n, v in st.routes.items()}, {"a": 1, "b": 12})

    def test_a_swap_that_is_no_cheaper_is_put_back(self):
        st = unitroute.UnitState(CAT)
        host = row("h", 0, range(4))
        st.land("h", host)
        ride = unitroute.Ride(hands=[("h", host[0].key)])
        ride.need = {host[0].key: (host[0].name, host[0].x, host[0].y, host[0].dir)}
        rider = row("r", 7, range(2))
        st.land("r", rider, ride=ride)
        # laid again, the rider first, the two lay 4 + 4 on rows of their own
        search = Made({"h": [0, 2], "r": [5]})
        self.assertFalse(unitroute.swap(st, ["h", "r"], search, lambda n: ()))
        self.assertIs(st.routes["h"], host)
        self.assertIs(st.routes["r"], rider)
        self.assertEqual(st.riders_of("h"), ["r"])

    def test_a_remembered_ride_is_judged_again_on_the_ground_of_now(self):
        # r knows a ride on h's belt (one carrier) and a row of its own (four). The ride was
        # clean when it was searched; once another net is on that lane it would mix, and the
        # remembered route is not taken for being short: every route a net takes is judged
        # on the ground it is taken on, a search's own or one known from before.
        st = unitroute.UnitState(CAT)
        host = row("h", 0, range(4))
        st.land("h", host)
        t = (int(host[1].x), int(host[1].y))
        ride = unitroute.Ride([(t, (True, False))], key_at={t: host[1].key})
        ride.need = {host[1].key: (host[1].name, host[1].x, host[1].y, host[1].dir)}
        rode = st.learn("r", row("r", 7, [30]), "rides", ride)
        own = st.learn("r", row("r", 5, range(4)), "alone")
        mixed, asked = [], []

        def clean(net, got, ground):
            asked.append((net, len(got), sorted({e.key.split("/")[0] for e in ground})))
            return not mixed
        st.clean, st.order = clean, ["h", "r"]
        self.assertIs(st.best("r", None, lambda n: ()), rode)
        self.assertEqual(asked[-1], ("r", 1, ["~h"]))
        mixed.append("another net rides the lane now")
        st.land("x", row("x", 9, range(2)))             # (a route moved: the ground is new)
        self.assertIs(st.best("r", None, lambda n: ()), own)
        # a rider that stands on a lane another net took after it is laid again at the end
        st.land("r", rode.got, rode.how, rode.ride)
        self.assertEqual(st.unclean(), {"r"})
        mixed.clear()
        self.assertEqual(st.unclean(), set())

    def test_a_net_takes_the_cheapest_route_known_for_it(self):
        st = unitroute.UnitState(CAT)
        short = st.learn("c", row("c", 1, range(3)), "short")
        long = st.learn("c", row("c", 6, range(4)), "long")
        self.assertIs(st.learn("c", row("c", 1, range(3))), short)      # one shape once
        self.assertEqual([f.how for f in st.known["c"]], ["short", "long"])
        st.land("b", row("b", 1, range(4)))
        ends = lambda n: ()
        # b is on the short one: at a price of 1 a tile it costs 3 + 3, the long one 4
        self.assertIs(st.best("c", st.soft("c", 1.0)), long)
        self.assertIs(st.best("c", st.soft("c", 0.25)), short)
        self.assertIs(st.best("c", None, ends), long)                   # hard: the clear one
        self.assertFalse(st.clear("c", short, ends))
        self.assertEqual(st.blockers("c", short, ends), {"b"})
        st.land("c", long.got)
        self.assertTrue(st.longer("c"))
        st.lift("b")                        # what pushed it off has left: back to the short one
        self.assertIs(st.best("c", st.soft("c", 1.0)), short)
        self.assertIs(st.best("c", None, ends), short)

    def test_a_net_no_soft_search_finds_keeps_its_route(self):
        # b's search over soft ground runs to its limit (no route): it is not failed, its
        # known route stands in, a goes round it, and b is not searched over soft ground again
        class Search(Made):
            def __call__(self, net, ents, soft):
                if net == "b" and soft is not None:
                    self.calls.append((net, "soft"))
                    return None, "limit"
                return Made.__call__(self, net, ents, soft)
        search = Search({"a": [0, 5], "b": [0]}, pays={"a": 1e9})
        st = unitroute.negotiate(unitroute.UnitState(CAT), ["b", "a"], search, lambda n: ())
        self.assertEqual(st.failed, {})
        self.assertEqual(rows_of(st), {"a": 5, "b": 0})
        self.assertEqual(search.calls.count(("b", "soft")), 1)

    def test_give_way_moves_two_nets_together_and_keeps_what_is_cheaper(self):
        # a is on its long route; its short one is where b stands, and b has another row of
        # the same length: a takes the short one, b is laid again, the unit is 2 carriers
        # cheaper. ``tighten`` cannot do it: it moves one net with the others standing
        def state():
            st = unitroute.UnitState(CAT)
            short = st.learn("a", row("a", 0, range(2)), "short")
            st.land("a", st.learn("a", row("a", 5, range(4)), "long").got)
            st.land("b", row("b", 0, range(4)))
            return st, short
        st, short = state()
        unitroute.tighten(st, ["a", "b"], Made({"a": [5], "b": [0]}), ends_of=lambda n: ())
        self.assertEqual(rows_of(st), {"a": 5, "b": 0})
        st, short = state()
        search = Made({"a": [5], "b": [0, 1]})
        self.assertTrue(unitroute.give_way(st, ["a", "b"], search, lambda n: ()))
        self.assertIs(st.routes["a"], short.got)
        self.assertEqual(rows_of(st), {"a": 0, "b": 1})
        self.assertEqual(search.calls, [("b", "hard")])     # no search for a: the route is known
        self.assertEqual(st.tightened, ["a"])
        # b has no other row: it would fail, so everything is put back
        st, short = state()
        was = dict(st.routes)
        self.assertFalse(unitroute.give_way(st, ["a", "b"], Made({"a": [5], "b": [0]}),
                                            lambda n: ()))
        self.assertEqual(st.routes, was)
        self.assertEqual(st.failed, {})
        self.assertEqual(unitroute.clashes(st, lambda n: ())[0], set())

    def test_a_net_that_fails_on_hard_ground_is_failed_with_the_reason(self):
        search = Made({"a": [0], "b": [0]}, pays={"a": 1e9, "b": 1e9})
        st = unitroute.negotiate(unitroute.UnitState(CAT), ["a", "b"], search, lambda n: (),
                                 rounds=2)
        self.assertEqual(rows_of(st), {"a": 0})
        self.assertEqual(st.failed, {"b": "no row left"})

    def test_the_last_search_gives_back_a_detour_whose_reason_left(self):
        # c stands on row 6, a detour from a round in which b held row 1; b has gone to row 9
        # since. ``tighten``: c's search on hard ground, the others standing, takes the
        # shorter route on row 1
        class Search(Made):
            def __call__(self, net, ents, soft):
                got = Made.__call__(self, net, ents, soft)
                if net == "c" and soft is None and got[0] is not None and int(got[0][0].y) == 1:
                    return got[0][:3], got[1]                         # the short way
                return got
        st = unitroute.UnitState(CAT)
        for net, y in (("a", 0), ("b", 9), ("c", 6)):
            st.land(net, row(net, y, range(4)))
        search = Search({"a": [0], "b": [1, 9], "c": [1, 6]})
        unitroute.tighten(st, ["a", "b", "c"], search, ends_of=lambda n: ())
        self.assertEqual(st.tightened, ["c"])
        self.assertEqual(rows_of(st), {"a": 0, "b": 9, "c": 1})
        self.assertEqual(len(st.routes["c"]), 3)
        # through the rounds (W12): c alone finds the short way in round 1, b gives way to
        # its price in round 2, and nothing is left for the last search to give back
        search = Search({"a": [0], "b": [1, 9], "c": [1, 6]}, pays={"c": 4.0})
        st = unitroute.negotiate(unitroute.UnitState(CAT), ["a", "b", "c"], search,
                                 lambda n: ())
        self.assertEqual(st.rounds, 2)
        self.assertEqual(st.tightened, [])
        self.assertEqual(rows_of(st), {"a": 0, "b": 9, "c": 1})
        self.assertEqual(len(st.routes["c"]), 3)

    def test_a_shorter_route_that_leaves_a_machine_short_is_not_kept(self):
        # the same unit, but c's short way leaves a machine short of what its hands ask
        # (``short_of``: W10, a splitter that halves a machine's flow lays fewer carriers)
        last = {}

        class Search(Made):
            def __call__(self, net, ents, soft):
                got = Made.__call__(self, net, ents, soft)
                last[net] = 0
                if net == "c" and soft is None and got[0] is not None and int(got[0][0].y) == 1:
                    last[net] = 1
                    return got[0][:3], got[1]
                return got
        search = Search({"a": [0], "b": [1, 9], "c": [1, 6]}, pays={"c": 4.0})
        st = unitroute.negotiate(unitroute.UnitState(CAT), ["a", "b", "c"], search,
                                 lambda n: (), short_of=lambda n: last[n])
        self.assertEqual(st.tightened, [])
        self.assertFalse(st.in_order)
        self.assertEqual(len(st.routes["c"]), 4)
        self.assertEqual(st.short, {"a": 0, "b": 0, "c": 0})

    def test_the_ring_price_is_hands_asked_over_free_tiles(self):
        near = [(0, 0), (1, 0), (2, 0), (3, 0)]
        self.assertEqual(unitroute.ring_price([(near, 1)]), {t: 0.25 for t in near})
        # a ring asked for whole, or for more, costs what a held tile costs in round 1
        self.assertEqual(unitroute.ring_price([(near[:2], 5)]),
                         {(0, 0): unitroute.NEG_PRES, (1, 0): unitroute.NEG_PRES})
        # nothing asked or no free tile: no price; a tile on two rings pays both
        self.assertEqual(unitroute.ring_price([(near, 0), ([], 3)]), {})
        self.assertEqual(unitroute.ring_price([(near[:2], 1), (near[1:3], 1)]),
                         {(0, 0): 0.5, (1, 0): 1.0, (2, 0): 0.5})

    def test_the_prior_prices_the_nets_with_no_route_yet(self):
        # a is searched first, when b has no route: the prior speaks for b on row 0, and a,
        # which pays nothing, keeps off it from the start, so nothing ever clashes
        asked = []

        def prior(net, routes):
            asked.append((net, sorted(routes)))
            return {(x, 0): 1.0 for x in range(4)} if net == "a" and "b" not in routes else {}
        search = Made({"a": [0, 5], "b": [0, 1]}, pays={"b": 0.5})
        st = unitroute.negotiate(unitroute.UnitState(CAT), ["a", "b"], search, lambda n: (),
                                 prior=prior)
        self.assertEqual(st.rounds, 1)
        self.assertEqual(rows_of(st), {"a": 5, "b": 0})
        # (W12: round 1 searches every net before any is laid, so the prior stands for all
        # the others, whatever the order)
        self.assertEqual(asked, [("a", []), ("b", [])])
        # without it each alone takes row 0, and it takes a second round to part them
        search = Made({"a": [0, 5], "b": [0, 1]}, pays={"b": 0.5})
        st = unitroute.negotiate(unitroute.UnitState(CAT), ["a", "b"], search, lambda n: ())
        self.assertEqual(st.rounds, 2)
        self.assertEqual(unitroute.clashes(st, lambda n: ())[0], set())

    def test_what_cannot_move_is_settled_first(self):
        # a and b clash on row 0 and b has no other row (a hand in the one gap between its
        # two machines): laid in order a would take it and b fail
        st = unitroute.UnitState(CAT)
        st.land("a", row("a", 0, range(4)))
        st.land("b", row("b", 0, range(4)))
        search = Made({"a": [0, 5], "b": [0]})
        unitroute.settle(st, ["a", "b"], {"a", "b"}, search, stuck=lambda n: n == "b",
                         ends_of=lambda n: ())
        self.assertEqual(st.settled, ["b", "a"])
        self.assertEqual(rows_of(st), {"a": 5, "b": 0})
        self.assertEqual(st.failed, {})

    def test_the_unit_in_order_is_kept_where_it_is_cheaper(self):
        # a and b stand on routes neither can shorten alone (each one's short way needs the
        # row the other's detour holds) and no search has found the short ways yet; laid
        # once in order both get them
        def search(net, ents, soft):
            taken = {int(e.y) for e in ents}
            if net == "a":
                return (row("a", 5, range(4)), "row 5") if 1 in taken else \
                    (row("a", 0, range(2)), "row 0, the short way")
            return (row("b", 1, range(4)), "row 1, the long way") if 5 in taken else \
                (row("b", 1, range(2)), "row 1, the short way")
        st = unitroute.UnitState(CAT)
        st.land("a", row("a", 5, range(4)))
        st.land("b", row("b", 1, range(4)))
        unitroute.tighten(st, ["a", "b"], search, ends_of=lambda n: ())
        self.assertEqual({n: len(v) for n, v in st.routes.items()}, {"a": 4, "b": 4})
        self.assertTrue(unitroute.ordered(st, ["a", "b"], search, ends_of=lambda n: ()))
        self.assertTrue(st.in_order)
        self.assertEqual({n: len(v) for n, v in st.routes.items()}, {"a": 2, "b": 2})
        self.assertEqual(unitroute.clashes(st, lambda n: ())[0], set())
        # once more: no cheaper, and the routes stand as they were
        was = dict(st.routes)
        self.assertFalse(unitroute.ordered(st, ["a", "b"], search, ends_of=lambda n: ()))
        self.assertFalse(st.in_order)
        self.assertTrue(all(st.routes[n] is was[n] for n in was))

    def test_ends_are_no_clash_and_tunnels_on_one_axis_are(self):
        st = unitroute.UnitState(CAT)
        st.land("a", row("a", 0, range(3)))
        st.land("b", [fkpmod.Entity("~b/b0", "transport-belt", 3.5, 0.5, 4, {})])
        # a's belt points into (3, 0), which b holds: b is on ground a forbids
        self.assertEqual(unitroute.clashes(st, lambda n: ())[0], {"a", "b"})
        self.assertEqual(unitroute.clashes(st, lambda n: {(3, 0)} if n == "b" else ())[0], set())

    def test_a_tunnel_under_a_tunnel_clashes_and_has_a_price(self):
        # W12: a's tunnel on row 5 from 3 to 5; b's from 1 to 6 on the same row covers it (no
        # tile of b's two ends is a tile of a's); c's crosses it going south
        st = unitroute.UnitState(CAT)
        st.land("a", tunnel("a", 3, 5, 5))
        soft = st.soft("b", 1.0)
        self.assertIsInstance(soft, unitroute.Soft)
        along = [ax for ax in (0, 1) if soft.spans[ax]]
        self.assertEqual(len(along), 1)
        self.assertEqual(soft.spans[along[0]], {(3, 5): 1.0, (4, 5): 1.0, (5, 5): 1.0})
        self.assertNotIn((4, 5), soft)                    # a hidden tile is free ground
        self.assertFalse(st.soft("a", 1.0))               # its own tunnel costs it nothing
        under = unitroute.Found(tunnel("b", 1, 6, 5))
        self.assertEqual(unitroute._paid(st, under, soft) - sum(
            soft.get((x, 5), 0.0) for x in (1, 6)), 2 + 3.0)
        self.assertFalse(st.clear("b", under, lambda n: ()))
        st.land("b", under.got)
        self.assertEqual(unitroute.clashes(st, lambda n: ())[0], {"a", "b"})
        st.lift("b")
        st.land("c", [fkpmod.Entity(f"~c/u{y}", "underground-belt", 4.5, y + 0.5, 8, {"ug": ug})
                      for y, ug in ((4, "in"), (6, "out"))])
        self.assertEqual(unitroute.clashes(st, lambda n: ())[0], set())

    def test_soft_ground_keeps_its_spans_without_the_blocked_tiles(self):
        self.assertFalse(unitroute.Soft())
        soft = unitroute.Soft({(0, 0): 1.0, (1, 0): 2.0}, ({(4, 5): 1.0}, {}))
        self.assertTrue(unitroute.Soft(spans=({(4, 5): 1.0}, {})))
        out = unitroute.unblocked(soft, {(1, 0)})
        self.assertEqual((dict(out), out.spans), ({(0, 0): 1.0}, soft.spans))
        self.assertEqual(unitroute.unblocked({(0, 0): 1.0, (1, 0): 2.0}, {(1, 0)}), {(0, 0): 1.0})
        self.assertIsNone(unitroute.unblocked(None, {(1, 0)}))

    def test_fits_reads_what_was_laid_after_the_negotiation(self):
        mine = row("a", 0, range(3))
        self.assertTrue(unitroute.fits(CAT, mine, []))
        self.assertTrue(unitroute.fits(CAT, mine, row("b", 5, range(3))))
        beside = [fkpmod.Entity("~b/b0", "transport-belt", 3.5, 0.5, 4, {})]
        self.assertFalse(unitroute.fits(CAT, mine, beside))           # a points into it
        self.assertTrue(unitroute.fits(CAT, mine, beside, ends={(3, 0)}))
        into = [fkpmod.Entity("~b/b0", "transport-belt", 1.5, 1.5, 0, {})]   # north, into a
        self.assertFalse(unitroute.fits(CAT, mine, into))

    def test_a_route_just_found_is_kept_among_the_known(self):
        """Review (negotiation[1]): ``learn`` cut the known routes to the ``KNOWN_MAX``
        shortest and returned the one it had just cut; ``best`` looks through the known only,
        so a net whose fresh route (on hard ground, the longest) was the one cut was lifted as
        failed with the search's own line as the reason."""
        state = unitroute.UnitState(CAT)
        for y in range(unitroute.KNOWN_MAX):
            state.learn("a", row("a", y, range(2 + y)), f"row {y}", lacks=0)
        fresh = state.learn("a", row("a", 20, range(30)), "row 20", lacks=0)
        known = state.known["a"]
        self.assertEqual(len(known), unitroute.KNOWN_MAX)
        self.assertTrue(any(f is fresh for f in known))
        self.assertEqual([len(f.got) for f in known], [2, 3, 4, 5, 6, 30])
        self.assertIs(state.best("a", None, lambda n: (), fresh), known[0])


class BuildTest(unittest.TestCase):
    def test_every_build_negotiates_and_leaves_its_record(self):
        seen = []

        def progress(attempt, k, order, net, promo=False, which=None):
            seen.append(which)
        with mock.patch.object(route, "_progress", progress):
            r = route.route_layout(*placed(CROSSING), CAT)
        self.assertFalse(r.failed, r.lines)
        self.assertIn("negotiate", seen)
        self.assertIn("pass 1", seen)                 # laid through the route-once loop
        rec = r.pressure[""]
        self.assertGreaterEqual(rec["rounds"], 1)
        self.assertIsNone(rec["key"])

    def test_ground_off_negotiates_nothing_and_keys_apart(self):
        off = {"": NetSettings(ground=Choice("off"))}
        with mock.patch.object(unitroute, "negotiate", side_effect=AssertionError("negotiated")):
            r = route.route_layout(*placed(CROSSING), CAT, net_settings=off)
        self.assertFalse(r.failed, r.lines)
        self.assertEqual(r.pressure, {})
        self.assertEqual(route.route_ctx(CAT).key_part(""), ())
        self.assertTrue(route.route_ctx(CAT, net_settings=off).key_part(""))

    def test_one_net_with_ground_off_is_left_out_of_the_negotiation(self):
        orders = []
        real = unitroute.negotiate

        def spy(state, order, *a, **kw):
            orders.append(list(order))
            return real(state, order, *a, **kw)
        with mock.patch.object(unitroute, "negotiate", spy):
            r = route.route_layout(*placed(CROSSING), CAT,
                                   net_settings={"": NetSettings(), "cu": NetSettings(ground=Choice("off"))})
        self.assertFalse(r.failed, r.lines)
        self.assertEqual(len(orders), 1)
        self.assertNotIn("cu", orders[0])
        self.assertEqual(sorted(orders[0]), ["co", "fe"])

    def test_a_leg_to_a_machine_ends_where_its_hand_picks(self):
        """Review (negotiation[1]'s fix exposed it): a leg met a tap where the machine's hand
        picks off a tile behind the leg's end (box's long hand on 4,6, the belt on to 3,6); the
        tree's sink was the end, so ins's hand dropped onto the dead tail and its items never
        reached box. Every route the unit lays for ``products`` that rides nothing joins its
        drivers to box on its own."""
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data",
                               "mall-shared.fk"), encoding="utf-8") as fh:
            flat, lay = placed(fh.read())
        ends = connect.endpoints(flat)
        landed = []
        real = unitroute.UnitState.land

        def land(state, net, got, *a, **kw):
            ride = a[1] if len(a) > 1 else kw.get("ride")
            if net == "products" and not ride:
                rep = connect.connect(connect.graph(list(state.hard) + list(got), CAT), CAT, ends)
                landed.append((len(got), rep.nets["products"].unreached))
            return real(state, net, got, *a, **kw)
        # (5.2.1: the hands as carriers off: with them on, mall-shared fails gear and is laid
        # again with carry=off, which this landing check then sees twice)
        with mock.patch.object(unitroute.UnitState, "land", land):
            r = route.route_layout(flat, lay, CAT, costs="carry=off")
        self.assertTrue(landed)
        self.assertEqual([u for _n, u in landed if u], [], landed)
        self.assertNotIn("products", r.failed)

    def test_two_runs_lay_the_same_entities(self):
        a = carriers(route.route_layout(*placed(CROSSING), CAT))
        b = carriers(route.route_layout(*placed(CROSSING), CAT))
        self.assertTrue(a)
        self.assertEqual(a, b)

    def test_both_ways_route_and_connect_every_net(self):
        from fkcore import connect
        for ladders in (None, {"": NetSettings(ground=Choice("off"))}):
            flat, lay = placed(CROSSING)
            r = route.route_layout(flat, lay, CAT, net_settings=ladders)
            self.assertFalse(r.failed, r.lines)
            rep = connect.connect(r.layout, CAT, connect.endpoints(flat), route._ports(flat))
            self.assertEqual({n: x.status for n, x in rep.nets.items()},
                             {"co": "connected", "cu": "connected", "fe": "connected"})
            self.assertFalse(rep.leaks)

    def test_the_switch_and_its_names_are_gone(self):
        for name in ("negotiate_on", "_negotiate", "_holds", "_tile_of", "_NEG_LAST",
                     "NEG_ROUNDS"):
            self.assertFalse(hasattr(route, name), name)
        with open(route.__file__, encoding="utf-8") as fh:
            self.assertNotIn("FK_NEGOTIATE", fh.read())
        # the variable set changes nothing
        a = carriers(route.route_layout(*placed(CROSSING), CAT))
        with mock.patch.dict(os.environ, {"FK_NEGOTIATE": "0"}):
            b = carriers(route.route_layout(*placed(CROSSING), CAT))
        self.assertEqual(a, b)

    def test_two_nets_on_one_machine_settle_by_price(self):
        # the finish, W10: a hand may stand on a tile another net's route holds, paying, and
        # the two then clash there like two belts. The chest c feeds a (net x) and the
        # assembler's product leaves to d (net y): both hands and belts go round one 3x3
        flat, lay = placed(ONE_MACHINE)
        r = route.route_layout(flat, lay, CAT)
        self.assertEqual(r.failed, {}, r.lines)
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat), route._ports(flat))
        self.assertEqual({x.status for x in rep.nets.values()}, {"connected"})
        self.assertFalse(rep.leaks)
        tiles = {}
        for e in r.layout.entities.values():
            if e.key.startswith("~"):
                for t in fkpmod.tiles_of(CAT, e):
                    tiles.setdefault(t, set()).add(e.owner)
        self.assertFalse({t: o for t, o in tiles.items() if len(o) > 1})

    def test_the_claims_the_reserve_and_the_group_try_are_gone(self):
        for name in ("_direct_claims", "_direct_pairs_of", "_leave", "_later_on",
                     "GROUP_BUDGET", "GROUP_MAX", "GROUP_MARGIN"):
            self.assertFalse(hasattr(route, name), name)
        with open(route.__file__, encoding="utf-8") as fh:
            src = fh.read()
        for word in ("def in_way", "def liftable", "the group of"):
            self.assertNotIn(word, src)

    def test_no_clock_in_the_negotiation(self):
        with open(unitroute.__file__, encoding="utf-8") as fh:
            src = fh.read()
        self.assertNotIn("import time", src)
        self.assertNotIn("monotonic", src)


if __name__ == "__main__":
    unittest.main()
