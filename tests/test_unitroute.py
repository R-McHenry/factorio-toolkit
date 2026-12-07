"""Router 5.0, W8: a unit's nets negotiate for ground (``fkcore.unitroute``), by default.

The loop on a made-up search (what a round prices, what clashes, how it settles, what the last
tightening search gives back), and through ``route_layout``: every build negotiates unless the
ladder's ``ground`` is off, the ribbons and seeded nets stand first, two runs lay the same
entities, and the names of the opt-in switch are gone.
"""
import os
import unittest
from unittest import mock

from fkcore import connect, expand, fkp as fkpmod, lang, route, unitroute
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate
from fkcore.ladder import Choice, Ladder

CAT = Catalog.load()

# three nets that cross round a machine (the bench's ``crossing``, smaller)
CROSSING = """
w1 = Chest<requester, item=iron-plate, rate=1/s> @(0, 10)
e1 = Chest<provider> @(22, 11)
n1 = Chest<requester, item=copper-plate, rate=1/s> @(10, 0)
s1 = Chest<provider> @(12, 22)
d1 = Chest<requester, item=coal, rate=1/s> @(2, 2)
d2 = Chest<provider> @(20, 20)
x  = Assembler<recipe=iron-gear-wheel> @(10, 10)
net fe: w1 -> e1
net cu: n1 -> s1
net co: d1 -> d2
"""

# one assembler with a net in and a net out: its ring is ground both nets want
ONE_MACHINE = """
c = Chest<requester, item=iron-plate, rate=1/s> @(2, 5)
a = Assembler<recipe=iron-gear-wheel> @(8, 4)
d = Chest<provider> @(16, 5)
net x: c -> a
net y: a -> d
"""


def placed(text):
    f = lang.parse(text, "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    return flat, expand.expand_factory(flat, CAT)[0]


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
        self.assertEqual(search.calls, [("a", "soft"), ("b", "soft")])

    def test_the_price_moves_the_net_that_can_move(self):
        # both like row 0; b pays up to 4 (round 1's price of a's four tiles is 4, so it stays
        # and clashes; round 2's, with history, is 16)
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

    def test_what_still_clashes_is_laid_in_order_from_the_first_of_them(self):
        # a and b both pay anything for row 0: no round settles it. c never clashed, but it
        # comes after a in the order, so it is laid again too, on what a and b left
        search = Made({"a": [0, 5], "b": [0, 1], "c": [3]}, pays={"a": 1e9, "b": 1e9})
        st = unitroute.negotiate(unitroute.UnitState(CAT), ["a", "b", "c"], search,
                                 lambda n: (), rounds=3)
        self.assertEqual(st.rounds, 3)
        self.assertEqual(st.settled, ["a", "b", "c"])
        self.assertEqual(rows_of(st), {"a": 0, "b": 1, "c": 3})
        self.assertEqual(search.calls[-3:], [("a", "hard"), ("b", "hard"), ("c", "hard")])
        self.assertEqual(unitroute.clashes(st, lambda n: ())[0], set())

    def test_a_net_before_the_first_clash_keeps_its_negotiated_route(self):
        search = Made({"z": [7], "a": [0, 5], "b": [0, 1]}, pays={"a": 1e9, "b": 1e9})
        st = unitroute.negotiate(unitroute.UnitState(CAT), ["z", "a", "b"], search,
                                 lambda n: (), rounds=2)
        self.assertEqual(st.settled, ["a", "b"])
        self.assertEqual(rows_of(st)["z"], 7)
        # the tightening search, and the unit once in order (W10, ``ordered``: not kept here)
        self.assertEqual([c for c in search.calls if c[0] == "z" and c[1] == "hard"],
                         [("z", "hard")] * 2)
        self.assertFalse(st.in_order)

    def test_a_net_that_fails_on_hard_ground_is_failed_with_the_reason(self):
        search = Made({"a": [0], "b": [0]}, pays={"a": 1e9, "b": 1e9})
        st = unitroute.negotiate(unitroute.UnitState(CAT), ["a", "b"], search, lambda n: (),
                                 rounds=2)
        self.assertEqual(rows_of(st), {"a": 0})
        self.assertEqual(st.failed, {"b": "no row left"})

    def test_the_last_search_gives_back_a_detour_whose_reason_left(self):
        # round 1: a on row 0, b pays nothing so it takes row 1, c likes row 1 and pays 4: it
        # clashes with b. Round 2: b moves on to row 9... the made-up search has b give way to
        # c's price, and c, still dearer on row 1, goes to row 6. At the end row 1 is free of
        # b, and c's last search on hard ground takes a shorter route there.
        class Search(Made):
            def __call__(self, net, ents, soft):
                got = Made.__call__(self, net, ents, soft)
                if net == "c" and soft is None and got[0] is not None and int(got[0][0].y) == 1:
                    return got[0][:3], got[1]                         # the short way
                return got
        search = Search({"a": [0], "b": [1, 9], "c": [1, 6]}, pays={"c": 4.0})
        st = unitroute.negotiate(unitroute.UnitState(CAT), ["a", "b", "c"], search,
                                 lambda n: ())
        self.assertEqual(st.rounds, 2)
        self.assertEqual(st.tightened, ["c"])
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
        self.assertEqual(asked, [("a", []), ("b", ["a"])])
        # without it a, first in the order, takes row 0 and b is the one that gives way
        search = Made({"a": [0, 5], "b": [0, 1]}, pays={"b": 0.5})
        st = unitroute.negotiate(unitroute.UnitState(CAT), ["a", "b"], search, lambda n: ())
        self.assertEqual(rows_of(st), {"a": 0, "b": 1})

    def test_what_cannot_move_is_settled_first(self):
        # a and b both pay anything for row 0 and b has no other row (a hand in the one gap
        # between its two machines): laid in order a would take it and b fail
        search = Made({"a": [0, 5], "b": [0]}, pays={"a": 1e9, "b": 1e9})
        st = unitroute.negotiate(unitroute.UnitState(CAT), ["a", "b"], search, lambda n: (),
                                 rounds=2, stuck=lambda n: n == "b")
        self.assertEqual(st.settled, ["b", "a"])
        self.assertEqual(rows_of(st), {"a": 5, "b": 0})
        self.assertEqual(st.failed, {})

    def test_the_unit_in_order_is_kept_where_it_is_cheaper(self):
        # the rounds part a and b on routes neither can shorten alone (each one's short way
        # needs the row the other's detour holds); laid once in order both get the short way
        class Search:
            def __init__(self):
                self.b_soft = 0

            def __call__(self, net, ents, soft):
                taken = {int(e.y) for e in ents}
                if soft is not None:
                    if net == "a":
                        return row("a", 5, range(4)), "row 5"
                    self.b_soft += 1
                    return (row("b", 5, range(4)), "row 5") if self.b_soft == 1 else \
                        (row("b", 1, range(4)), "row 1, the long way")
                if net == "a":
                    return (row("a", 5, range(4)), "row 5") if 1 in taken else \
                        (row("a", 0, range(2)), "row 0, the short way")
                return (row("b", 1, range(4)), "row 1, the long way") if 5 in taken else \
                    (row("b", 1, range(2)), "row 1, the short way")
        st = unitroute.negotiate(unitroute.UnitState(CAT), ["a", "b"], Search(), lambda n: ())
        self.assertEqual(st.rounds, 2)
        self.assertTrue(st.in_order)
        self.assertEqual({n: len(v) for n, v in st.routes.items()}, {"a": 2, "b": 2})
        self.assertEqual(unitroute.clashes(st, lambda n: ())[0], set())

    def test_ends_are_no_clash_and_tunnels_on_one_axis_are(self):
        st = unitroute.UnitState(CAT)
        st.land("a", row("a", 0, range(3)))
        st.land("b", [fkpmod.Entity("~b/b0", "transport-belt", 3.5, 0.5, 4, {})])
        # a's belt points into (3, 0), which b holds: b is on ground a forbids
        self.assertEqual(unitroute.clashes(st, lambda n: ())[0], {"a", "b"})
        self.assertEqual(unitroute.clashes(st, lambda n: {(3, 0)} if n == "b" else ())[0], set())

    def test_fits_reads_what_was_laid_after_the_negotiation(self):
        mine = row("a", 0, range(3))
        self.assertTrue(unitroute.fits(CAT, mine, []))
        self.assertTrue(unitroute.fits(CAT, mine, row("b", 5, range(3))))
        beside = [fkpmod.Entity("~b/b0", "transport-belt", 3.5, 0.5, 4, {})]
        self.assertFalse(unitroute.fits(CAT, mine, beside))           # a points into it
        self.assertTrue(unitroute.fits(CAT, mine, beside, ends={(3, 0)}))
        into = [fkpmod.Entity("~b/b0", "transport-belt", 1.5, 1.5, 0, {})]   # north, into a
        self.assertFalse(unitroute.fits(CAT, mine, into))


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
        off = {"": Ladder(ground=Choice("off"))}
        with mock.patch.object(unitroute, "negotiate", side_effect=AssertionError("negotiated")):
            r = route.route_layout(*placed(CROSSING), CAT, ladders=off)
        self.assertFalse(r.failed, r.lines)
        self.assertEqual(r.pressure, {})
        self.assertEqual(route.route_ctx(CAT).key_part(""), ())
        self.assertTrue(route.route_ctx(CAT, ladders=off).key_part(""))

    def test_one_net_with_ground_off_is_left_out_of_the_negotiation(self):
        orders = []
        real = unitroute.negotiate

        def spy(state, order, *a, **kw):
            orders.append(list(order))
            return real(state, order, *a, **kw)
        with mock.patch.object(unitroute, "negotiate", spy):
            r = route.route_layout(*placed(CROSSING), CAT,
                                   ladders={"": Ladder(), "cu": Ladder(ground=Choice("off"))})
        self.assertFalse(r.failed, r.lines)
        self.assertEqual(len(orders), 1)
        self.assertNotIn("cu", orders[0])
        self.assertEqual(sorted(orders[0]), ["co", "fe"])

    def test_two_runs_lay_the_same_entities(self):
        a = carriers(route.route_layout(*placed(CROSSING), CAT))
        b = carriers(route.route_layout(*placed(CROSSING), CAT))
        self.assertTrue(a)
        self.assertEqual(a, b)

    def test_both_ways_route_and_connect_every_net(self):
        from fkcore import connect
        for ladders in (None, {"": Ladder(ground=Choice("off"))}):
            flat, lay = placed(CROSSING)
            r = route.route_layout(flat, lay, CAT, ladders=ladders)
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
