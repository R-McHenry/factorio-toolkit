"""5.0 step 2.3 (PLAN-ROUTER "inserter options, searched"): a machine end goes into the lane
search with its hand options (``fkcore.handopts``), and the search lays one of them: which
option, which tiles, the near or the far row, which side and which hand type.

The case is the 11-23 landfill assembler (a 3x3 machine asked for stone at 10/s and more), under
the hands a force has: Rory's two extremes are a ring of plain inserters on every near tile and
near hands with long-handed ones among them; with the fast inserter it is a handful of hands.
The flow is set by the stone chest's ``rate=`` (a landfill assembler takes 50 stone/s at full
speed, and the ask table asks a machine at full speed capped by what its net supplies)."""
import os
import tempfile
import unittest
from collections import Counter
from unittest import mock

from fkcore import avail, connect, expand, handopts, ladder, lang, route, supply
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate

CAT = Catalog.load()
#: what one hand moves at hand size 1 (items/s)
RATE = {"inserter": 6 / 7, "long-handed-inserter": 1.2, "fast-inserter": 2.5}

#: written as an Assembler and its nets
ONE = """
q = Chest<requester, item=stone, rate=60> @(2, 11)
a = Assembler<recipe=landfill> @(14, 10)
b = Chest<provider, rate=RATE> @(27, 11)
net st: q -> a
net lf: a -> b
"""
#: the same assembler inside a module, its stone off a belt port
MOD = """
module Fill size 13x13 {
  port s_in : in stone @w6
  port l_out : out landfill @e6
  a = Assembler<recipe=landfill> @(5, 5)
  net st: s_in -> a
  net lf: a -> l_out
}
q = Chest<requester, item=stone, rate=60> @(2, 11)
f = Fill @(9, 5)
b = Chest<provider, rate=RATE> @(27, 11)
net feed: q -> f.s_in
net out: f.l_out -> b
"""


#: ONE with the stone net named so that it is laid before the landfill net
STONE_FIRST = ONE.replace("net st", "net aa").replace("net lf", "net zz")
with open(os.path.join(os.path.dirname(__file__), "..", "agent", "docs", "examples",
                       "cells.fk"), encoding="utf-8") as _fh:
    _CELLS = _fh.read()
#: the same assembler as a Stack of the library's AsmCell1 (a 7x3 frame: the assembler between
#: its two through belts, so three near tiles on the stone belt's side and no far row)
STACK = _CELLS[_CELLS.index("module AsmCell1"):_CELLS.index("}", _CELLS.index("module AsmCell1")) + 1] + """
q = Chest<requester, item=stone, rate=60> @(2, 20)
s = Stack<cell=AsmCell1, n=1, recipe=landfill, ins=stone, out=landfill> @(10, 8)
b = Chest<provider, rate=RATE> @(27, 20)
net feed: q -> s.in_in
net out: s.out_out -> b
"""


def stock(*names):
    """A stock read in which robots can build ``names`` and nothing else."""
    rows = [{"entity": n, "item": n, "stock": 50, "known": True, "enabled": True} for n in names]
    return supply.from_raw({"tick": 1, "force": "player", "surface": "nauvis", "networks": 1,
                            "entities": rows, "recipes": [], "research": {}})


def routed(src, rate, settings=None, **kw):
    # the stone chest supplies what RATE landfill takes (50 stone each): the table asks a
    # machine at full speed, capped by what its net's drivers supply (SPEC A2, P1)
    f = lang.parse(src.replace("rate=60", f"rate={50 * rate:g}").replace("RATE", str(rate)),
                   "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    lay, _notes = expand.expand_factory(flat, CAT)
    # 5.0 step 7: the hand settings are the build ladder's ``hands`` (``route_layout(ladders=)``)
    if settings is not None:
        kw["ladders"] = {"": ladder.Ladder(hands=settings)}
    return flat, route.route_layout(flat, lay, CAT, **kw)


def hands_on(r, machine, owner):
    """Counter of (hand name, "near" | "far") of ``owner``'s hands standing in the two rings of
    3x3 ``machine``."""
    m = next(e for e in r.layout.entities.values() if e.key == machine)
    out = Counter()
    for e in r.layout.entities.values():
        if e.owner == owner and "inserter" in e.name:
            d = max(abs(e.x - m.x), abs(e.y - m.y))
            if d in (2, 3):
                out[(e.name, "near" if d == 2 else "far")] += 1
    return out


def line(r, net):
    return next(l for l in r.lines if l.split(":")[0].split()[-1] == net)


def carried(got):
    """What the hands of a ``hands_on`` count move together, items/s."""
    return sum(RATE[name] * n for (name, _ring), n in got.items())


class _Fresh(unittest.TestCase):
    def setUp(self):
        saved = avail._snapshot
        avail.install(None)         # nothing read: the catalog's hands, at hand 1
        self.addCleanup(setattr, avail, "_snapshot", saved)


class ExtremesTest(_Fresh):
    def test_fast_hands_a_few(self):
        # 10/s in fast inserters (2.5/s): four, and the end is met
        flat, r = routed(ONE, 0.2)
        self.assertEqual(r.failed, {})
        self.assertEqual(hands_on(r, "a/m0", "~st"), {("fast-inserter", "near"): 4})
        self.assertNotIn("a/m0 gets", line(r, "st"))
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
        self.assertEqual({n.status for n in rep.nets.values()}, {"connected"})

    def test_plain_inserters_meet_the_flow_on_the_ring_the_landfill_hand_leaves(self):
        # the same machine where the design pins the plain inserter (0.857/s): 9.4/s is eleven
        # of them. With the far row off that is the ring, every near tile but the landfill
        # hand's holding one. With it "last" (the default) the landfill net's end (0.188/s) is
        # one a long hand serves, priced against the short one and the belts (the finish's
        # target 3, PLAN-ROUTER "Changed 12-06 evening": carriers at or below 4.3.0); the
        # negotiation then keeps a whole set of plain and long hands round it, on 54 carriers
        # where the ring laid in order takes 69 (test round 1 of the finish)
        off = handopts.Settings(far=handopts.Choice("off"))
        flat, r = routed(ONE, 0.188, settings=off, hand="inserter")
        self.assertEqual(r.failed, {})
        self.assertEqual(hands_on(r, "a/m0", "~st"), {("inserter", "near"): 11})
        self.assertEqual(sum(hands_on(r, "a/m0", "~lf").values()), 1)
        flat, r = routed(ONE, 0.188, hand="inserter")
        self.assertEqual(r.failed, {})
        got = hands_on(r, "a/m0", "~st")
        self.assertLessEqual({n for n, _ring in got}, {"inserter", "long-handed-inserter"}, got)
        self.assertGreater(got[("inserter", "near")], 0, got)
        self.assertLessEqual(sum(got.values()), 11, got)
        self.assertGreaterEqual(carried(got) + 1e-6, 9.4, got)
        self.assertEqual(sum(hands_on(r, "a/m0", "~lf").values()), 1)
        self.assertNotIn("a/m0 gets", line(r, "st"))
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
        self.assertEqual({n.status for n in rep.nets.values()}, {"connected"})

    def test_past_the_ring_long_hands_join_the_near_ones(self):
        # 10/s is more than the eleven near tiles carry in plain inserters (9.4/s): long-handed
        # hands (1.2/s) stand among the near ones and in the far row, and the end is met
        # (the finish, W10: which whole set is laid follows the ground. The landfill net's one
        # hand stands on a near tile now, at the tile's price: the reserve had pushed it out
        # to the far row with a long hand. On the eleven near tiles left the cheapest whole
        # set the search finds is 8 plain + 3 long, 10.46/s, where it was 5 + 5, 10.29/s)
        _flat, r = routed(ONE, 0.2, hand="inserter")
        got = hands_on(r, "a/m0", "~st")
        self.assertEqual(set(got), {("inserter", "near"), ("long-handed-inserter", "near"),
                                    ("long-handed-inserter", "far")}, got)
        self.assertLessEqual(sum(got.values()), 11, got)
        self.assertEqual(sum(hands_on(r, "a/m0", "~lf").values()), 1)
        self.assertGreaterEqual(carried(got), 10.0)
        self.assertNotIn("a/m0 gets", line(r, "st"))

    def test_further_past_it_the_machines_hands_meet_the_flow(self):
        # the machine's end is met at 12/s and 15/s (near and far rows together; it was an
        # expected failure until the finish's W13, kept for the ladder's first rung: the lay
        # as it is since the unit's negotiation meets it, with no option forced). What is
        # left short is the chest's end, four near tiles in plain inserters, and the unit
        # judge says that is the design's (tests/test_ladder.py: the pinned hand's bound).
        # Test round 2: at 15/s a leg at a time drifted to 8 plain + 5 long (12.86/s), the
        # plain hands' belts on the far row the long hands needed; the search's last retry
        # lays towards the cheapest option (1 plain + 12 long) and meets it
        for rate, flow in ((0.24, 12.0), (0.3, 15.0)):
            _flat, r = routed(ONE, rate, hand="inserter")
            got = hands_on(r, "a/m0", "~st")
            self.assertGreaterEqual(carried(got) + 1e-6, flow, got)
            self.assertNotIn("a/m0 gets", line(r, "st"))

    def test_the_far_row_off_lays_no_long_hand(self):
        off = handopts.Settings(far=handopts.Choice("off"))
        _flat, r = routed(ONE, 0.24, settings=off, hand="inserter")
        names = {e.name for e in r.layout.entities.values()
                 if e.owner == "~st" and "inserter" in e.name}
        self.assertEqual(names, {"inserter"})
        self.assertEqual(hands_on(r, "a/m0", "~st"), {("inserter", "near"): 11})


class ForceTest(unittest.TestCase):
    """The same design under two forces (``--hand any``: the route's hand is the lowest rung, and
    the ``hands`` step sets each one afterwards): the options are in the inserters robots can
    build, so the force's stock chooses between the extremes."""

    def setUp(self):
        self.addCleanup(setattr, avail, "_snapshot", avail._snapshot)

    def test_no_fast_inserter_in_the_force_plain_and_long_hands(self):
        # (9.4/s: a whole set of the force's two hands, plain and long; which set follows the
        # ground and the landfill net's long hand: ExtremesTest)
        avail.install(stock("inserter", "long-handed-inserter"))
        _flat, r = routed(ONE, 0.188, hand="inserter", pinned_hand=False)
        got = hands_on(r, "a/m0", "~st")
        self.assertLessEqual({n for n, _ring in got}, {"inserter", "long-handed-inserter"}, got)
        self.assertGreater(got[("inserter", "near")], 0, got)
        self.assertGreaterEqual(carried(got) + 1e-6, 9.4, got)
        self.assertNotIn("a/m0 gets", line(r, "st"))
        _flat, r = routed(ONE, 0.2, hand="inserter", pinned_hand=False)
        got = hands_on(r, "a/m0", "~st")
        # a whole set of plain and long hands (which one follows the ground: ExtremesTest)
        long_ = got[("long-handed-inserter", "near")] + got[("long-handed-inserter", "far")]
        self.assertGreaterEqual(got[("inserter", "near")], 5, got)
        self.assertGreaterEqual(long_, 3, got)
        self.assertGreaterEqual(carried(got), 10.0, got)
        self.assertNotIn("a/m0 gets", line(r, "st"))

    def test_fast_inserters_in_the_force_a_few_hands(self):
        avail.install(stock("inserter", "fast-inserter", "long-handed-inserter"))
        _flat, r = routed(ONE, 0.188, hand="inserter", pinned_hand=False)
        # four hands, counted in the fast inserter and laid as the route's hand
        self.assertEqual(hands_on(r, "a/m0", "~st"), {("inserter", "near"): 4})
        self.assertNotIn("a/m0 gets", line(r, "st"))


class TypeTest(_Fresh):
    """Every inserter type the force has is an input of the options stage, with its own rate
    and price: which type a hand is comes out of the options and the search."""

    def test_every_short_rung_goes_in_with_its_own_rate(self):
        rates = route._hand_rates(CAT, ctx=route.route_ctx(CAT, hand_size=(1, 4)))
        self.assertEqual(sorted(rates), ["bulk-inserter", "fast-inserter", "inserter",
                                         "long-handed-inserter"])
        self.assertEqual((rates["fast-inserter"], rates["bulk-inserter"]), (2.5, 10.0))

    def test_a_type_turned_off_is_not_laid(self):
        off = handopts.Settings(far=handopts.Choice("last"),
                                types={"fast-inserter": handopts.Choice("off"),
                                       "bulk-inserter": handopts.Choice("off")})
        _flat, r = routed(ONE, 0.188, settings=off)
        laid = {e.name for e in r.layout.entities.values()
                if e.owner in ("~st", "~lf") and "inserter" in e.name}
        self.assertLessEqual(laid, {"inserter", "long-handed-inserter"}, laid)
        got = hands_on(r, "a/m0", "~st")
        self.assertGreater(got[("inserter", "near")], 0, got)
        self.assertGreaterEqual(carried(got) + 1e-6, 9.4, got)
        self.assertNotIn("a/m0 gets", line(r, "st"))

    def test_types_priced_apart_mix_on_one_machine(self):
        # 12.5/s at a bulk hand of 4 (a bulk inserter moves 10/s, a fast one 2.5): with the bulk
        # inserter twice the price, one of each (6) is cheaper than two bulk (8) or five fast (10)
        dear = handopts.Settings(far=handopts.Choice("last"),
                                 types={"bulk-inserter": handopts.Choice(weight=2.0)})
        _flat, r = routed(ONE, 0.25, settings=dear, hand_size=(1, 4))
        self.assertEqual(hands_on(r, "a/m0", "~st"), {("bulk-inserter", "near"): 1,
                                                      ("fast-inserter", "near"): 1})
        self.assertNotIn("a/m0 gets", line(r, "st"))
        # at one price the options are in the fastest rung alone: two hands, laid as the route's
        # hand for the hands step to set
        _flat, r = routed(ONE, 0.25, hand_size=(1, 4))
        self.assertEqual(hands_on(r, "a/m0", "~st"), {("fast-inserter", "near"): 2})


class PartialTest(_Fresh):
    def test_what_fits_is_laid_and_the_line_says_what_would_have_met_it(self):
        # (d): 10/s in plain inserters with the far row off asks twelve; the landfill's hand
        # keeps one near tile, so eleven are laid, and the line names what they carry, the
        # cheapest set of the force's hands that would have met the flow and what stands on the
        # machine's rings
        off = handopts.Settings(far=handopts.Choice("off"))
        _flat, r = routed(ONE, 0.2, settings=off, hand="inserter")
        self.assertEqual(r.failed, {})
        self.assertEqual(hands_on(r, "a/m0", "~st"), {("inserter", "near"): 11})
        text = line(r, "st")
        self.assertIn("short: a/m0 gets 9.43/s of 10.00/s by 11 inserter; 12 inserter would "
                      "meet it", text)
        self.assertIn("blocked: of its 12 near tiles 11 by this net's own belt and hands", text)

    def test_a_set_that_does_not_fit_is_named_with_what_blocked_it(self):
        # 30/s in fast hands is twelve; eleven near tiles are free of the net's own belt, and no
        # option with long hands fits either: the hands laid, and the line
        _flat, r = routed(ONE, 0.6)
        got = hands_on(r, "a/m0", "~st")
        self.assertGreaterEqual(carried(got), 27.5, got)
        text = line(r, "st")
        self.assertIn(f"short: a/m0 gets {carried(got):.2f}/s of 30.00/s by", text)
        self.assertIn("12 fast-inserter would meet it; blocked: of its 12 near tiles", text)


class PerimeterTest(_Fresh):
    """(c): two nets on one machine settle its ring tiles by price (the finish, W10). A hand
    may stand on a tile another net's route holds, paying; the two clash there and the
    negotiation prices the tile up, and one more hand of a machine that has one does not stand
    on a tile that costs as much as itself. The arithmetic reserve (``route._leave``,
    ``Tap.leave``) that stood in for this is gone, and with it its tests (the tiles kept, the
    refusal without it, a drop's kept tiles)."""

    def both(self, src, stone, fill):
        flat, r = routed(src, 1)
        self.assertEqual(r.failed, {}, r.lines)
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
        self.assertEqual({n.status for n in rep.nets.values()}, {"connected"})
        return hands_on(r, "a/m0", "~" + stone), hands_on(r, "a/m0", "~" + fill), r

    def test_the_net_laid_first_leaves_the_other_its_tile(self):
        # the stone net is laid first and no set meets its 50/s: it lays every hand that fits.
        # The landfill net's hand stands on one of its tiles at a price, the two clash, and the
        # stone net's twelfth hand is not worth the tile: eleven and one, neither refused
        stone, fill, r = self.both(STONE_FIRST, "aa", "zz")
        self.assertEqual(stone[("fast-inserter", "near")], 11)
        self.assertEqual(sum(fill.values()), 1)
        self.assertIn("short: a/m0 gets 27.50/s of 50.00/s by 11 fast-inserter", line(r, "aa"))
        self.assertGreater(r.pressure[""]["rounds"], 1)       # settled by the rounds' prices

    def test_the_same_hands_in_either_source_order(self):
        # the landfill net first in the order (its name sorts first): the same counts
        first = self.both(STONE_FIRST, "aa", "zz")[:2]
        other = self.both(ONE, "st", "lf")[:2]
        self.assertEqual(first, other)

    def test_a_hand_pays_for_a_tile_another_net_holds(self):
        # the driver side of the same rule (``lanesearch._driver_starts``): a first drop's hand
        # on a tile another net holds costs the tile's price more, and one more hand of a
        # machine that has a drop does not stand on a tile that costs as much as itself
        from fkcore import lanesearch as ls
        drv = ("source", "m", (0, 0, 3, 3))
        dear = {q: 9.0 for q, _g in ls._ring(drv[2], 1)}

        class _Tree:
            costs, me, drops = dict(ls.COSTS), 1, []
            soft = {}

            def preds(self):
                return {}

            def free(self, _q):
                return True

            def tiles(self):
                return {}

            def soft_at(self, *tiles):
                return sum(self.soft.get(t, 0.0) for t in tiles)

            class grid:
                @staticmethod
                def blocked(_q):
                    return False

        class _Spec:
            straight, attach_tiles, hosts, leaves, extra = False, (), {}, {}, set()
        tree = _Tree()
        free = ls._driver_starts(tree, _Spec(), drv, ("fast-inserter",))
        tree.soft = dear
        paid = ls._driver_starts(tree, _Spec(), drv, ("fast-inserter",))
        self.assertEqual(len(paid), len(free))
        self.assertEqual(sorted(round(g0 - 9.0, 6) for _s, g0, _h in paid),
                         sorted(round(g0, 6) for _s, g0, _h in free))
        tree.drops = [((9, 9), "fast-inserter", 0, "m", (9, 8))]
        self.assertEqual(ls._driver_starts(tree, _Spec(), drv, ("fast-inserter",)), [])
        tree.soft = {}
        self.assertEqual(len(ls._driver_starts(tree, _Spec(), drv, ("fast-inserter",))),
                         len(free))

    def test_the_reserve_is_gone(self):
        from fkcore import lanejob, lanesearch as ls
        for name in ("_leave", "_later_on", "_direct_claims", "_direct_pairs_of"):
            self.assertFalse(hasattr(route, name), name)
        self.assertFalse(hasattr(ls.Tap("m", (0, 0, 3, 3), {1}), "leave"))
        self.assertFalse(hasattr(ls.Put([]), "leave"))
        self.assertFalse(hasattr(lanejob.Delta(), "leave"))
        self.assertFalse(hasattr(route.NetJob("x"), "later"))


class StoreTest(_Fresh):
    def test_a_unit_stored_at_one_flow_is_laid_again_at_another(self):
        # 20/s and 30/s both count six in the old engines' ``_TAPS`` (TAPS_MAX), and the lane
        # search lays 8 and 11 hands: the end's flow and options are in the compile key
        with tempfile.TemporaryDirectory() as store:
            _f, a = routed(MOD, 0.4, store=store)
            self.assertEqual(sum(hands_on(a, "f/a/m0", "~f/st").values()), 8)
            _f, b = routed(MOD, 0.6, store=store)
            self.assertNotIn("1 from the compiled store",
                             next(l for l in b.lines if l.startswith("compile")))
            _f, fresh = routed(MOD, 0.6)
            self.assertEqual(hands_on(b, "f/a/m0", "~f/st"), hands_on(fresh, "f/a/m0", "~f/st"))
            self.assertIn("short: f/a/m0 gets", line(b, "f/st"))
            _f, c = routed(MOD, 0.6, store=store)
            self.assertIn("1 from the compiled store",
                          next(l for l in c.lines if l.startswith("compile")))
            self.assertEqual(hands_on(c, "f/a/m0", "~f/st"), hands_on(b, "f/a/m0", "~f/st"))


class HoweverWrittenTest(_Fresh):
    """The 11-23 landfill case: the assembler got 6, 3 or 1 hands by how it was written. The
    end's options come from its flow, whatever feeds the net: a chest's hands or a belt port."""

    def test_the_same_options_off_a_net_and_off_a_port(self):
        # the end is asked the same option set however it is written, and where a set fits
        # each build lays one of them whole (on 11-23 the count itself differed, and fell short
        # of the flow). Which of the options is laid is the search's choice on the ground it
        # has: since the finish's W12 (a net takes the cheapest route known for it) 12/s by
        # plain inserters is met by 7 plain + 5 long hands off the chest's net and by 10 + 3
        # in the module's frame, both whole options; before, both stopped at 9 + 3 (11.31/s).
        # So the mixes are not compared, the options and what they carry are
        seen, real = {}, route._end_options

        def spy(cat, net, key, side, rect=None, **k):
            out = real(cat, net, key, side, rect, **k)
            seen[(net, key, side)] = (round(out[3], 6), [o.hands for o in out[0]])
            return out
        for rate, kw in ((0.2, {}), (0.2, {"hand": "inserter"}), (0.24, {"hand": "inserter"}),
                         (1, {})):
            seen.clear()
            with mock.patch.object(route, "_end_options", spy):
                _f1, one = routed(ONE, rate, **kw)
                _f2, mod = routed(MOD, rate, **kw)
            self.assertEqual(mod.failed, {})
            asked = seen[("st", "a/m0", "in")]
            self.assertEqual(seen[("f/st", "f/a/m0", "in")], asked, (rate, kw))
            flow = 50 * rate
            for r, machine, net in ((one, "a/m0", "st"), (mod, "f/a/m0", "f/st")):
                got = hands_on(r, machine, "~" + net)
                mix = Counter()
                for (name, _ring), n in got.items():
                    mix[name] += n
                text = line(r, net)
                if asked[1]:
                    # a set fits: the hands laid are one of the options, whole
                    self.assertIn(dict(mix), [dict(o) for o in asked[1]], (rate, kw, net))
                    self.assertGreaterEqual(carried(got), flow - 1e-6, (rate, kw, net))
                    self.assertNotIn(f"short: {machine} gets", text)
                else:
                    # none does (50/s by fast inserters): what fits is laid and the line says so
                    self.assertLess(carried(got), flow)
                    self.assertIn(f"short: {machine} gets", text)
                    self.assertIn("no set of the force's hands meets it", text)

    def test_a_stack_cell_is_asked_the_same_set_and_says_what_its_frame_holds(self):
        # as ``Stack<cell=AsmCell1>`` (3 hands on 11-23, with only a too-thin check to say so):
        # the end has the same options (four fast hands at 10/s); the cell's 7x3 frame has three
        # near tiles between the assembler and its stone belt, so three are laid, and the line
        # names the set that would have met the flow and the frame as what blocked it
        seen, real = {}, route._end_options

        def spy(cat, net, key, side, rect=None, **k):
            out = real(cat, net, key, side, rect, **k)
            seen[(net, key, side)] = (round(out[3], 6), [o.hands for o in out[0]])
            return out
        with mock.patch.object(route, "_end_options", spy):
            _f1, one = routed(ONE, 0.2)
            _f2, stk = routed(STACK, 0.2)
        self.assertEqual(seen[("s/0/i", "s/0/a/m0", "in")], seen[("st", "a/m0", "in")])
        self.assertEqual(stk.failed, {})
        self.assertEqual(hands_on(stk, "s/0/a/m0", "~s/0/i"), {("fast-inserter", "near"): 3})
        text = line(stk, "s/0/i")
        self.assertIn("short: s/0/a/m0 gets 7.50/s of 10.00/s by 3 fast-inserter; 4 fast-inserter "
                      "would meet it", text)
        self.assertIn("6 outside the unit's frame", text)

    @unittest.expectedFailure
    def test_an_asm_row_gets_the_same_set(self):
        # as ``AsmRow`` (1 hand on 11-23): the row is a fragment (``fragments.asm_row``) that
        # lays its own belts and one feeder a machine before the router runs, so no net of the
        # router has that machine end and no option list is asked. Open: rows are laid by the
        # fragment until they are Stacks of cells (``advice row-cell``)
        src = ("q = Chest<requester, item=stone, rate=60> @(0, 12)\n"
               "s = AsmRow<n=1, recipe=landfill> @(8, 2)\n"
               "b = Chest<provider, rate=0.2> @(8, 16)\n"
               "net st: q -> s\nnet lf: s -> b\n")
        f = lang.parse(src, "t.fk")
        flat = elaborate(f, dict(f.modules), CAT, "t")
        lay, _notes = expand.expand_factory(flat, CAT)
        r = route.route_layout(flat, lay, CAT)
        m = next(e for e in r.layout.entities.values()
                 if e.name.startswith("assembling-machine"))
        feeders = [e for e in r.layout.entities.values() if "inserter" in e.name
                   and max(abs(e.x - m.x), abs(e.y - m.y)) == 2]
        self.assertGreaterEqual(len(feeders), 4 + 1)     # four fast hands in, one out


#: ONE with a second landfill assembler on both nets
TWO = (ONE.replace("net st: q -> a", "a2 = Assembler<recipe=landfill> @(14, 20)\nnet st: q -> a, a2")
       .replace("net lf: a -> b", "net lf: a, a2 -> b"))


class GrownTest(_Fresh):
    """5.0 step 3 with step 2.3 (the integration): a net grown over what stands lays a new
    machine's hands from its options like a net routed whole, and its report says the same: every
    hand laid on the new end, and the ends the lane job left short."""

    def grown(self, rate, **kw):
        _flat, r = routed(ONE, rate, **kw)
        old = {}
        for e in r.layout.entities.values():
            if e.owner.startswith("~"):
                old.setdefault(e.owner[1:], []).append(e)
        _flat, r2 = routed(TWO, rate, patch=old, **kw)
        self.assertEqual(r2.failed, {})
        self.assertIn("st", r2.patched)
        return r2

    def test_the_report_counts_every_hand_laid_on_the_new_end(self):
        for rate, kw in ((0.2, {}), (0.4, {"hand": "inserter"})):
            r = self.grown(rate, **kw)
            n = sum(hands_on(r, "a2/m0", "~st").values())
            self.assertGreater(n, 1)
            said = line(r, "st")
            self.assertTrue(said.startswith("patched"), said)
            self.assertIn(f", {n} inserters", said.split(";")[0])

    def test_the_report_says_what_the_lane_job_left_short(self):
        # 20/s off one chest with plain and long hands: the chest's perimeter does not carry it,
        # routed whole or grown, and both reports say so in the same words
        r = self.grown(0.4, hand="inserter")
        _flat, whole = routed(TWO, 0.4, hand="inserter")
        short = [p for p in line(whole, "st").split("; short: ")[1:] if p.startswith("q/c0")]
        self.assertEqual(len(short), 1)
        said = line(r, "st")
        self.assertIn("; short: q/c0 puts on ", said)
        self.assertIn(" of 20.00/s by ", said)
        self.assertIn("carriers kept", said.rsplit(";", 1)[-1])


if __name__ == "__main__":
    unittest.main()
