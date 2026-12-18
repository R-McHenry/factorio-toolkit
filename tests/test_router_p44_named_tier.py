"""The script names one tier (P2, N2; router pass 44, card 0026).

The owner: "the script names one tier: width follows from that tier and the ask; a faster tier is
only ever the script's choice; corpus round 4 is redefined". ``Effort.tier`` is one belt's name
for a compile, a module or a net; the router places every new piece of the net at it (the lowest
where none is named), reckons the width from it, and places undergrounds of it. A list is refused.
A named tier below the net's standing tier: the new pieces are placed at the named tier and the row
names both (card 0033, ``tests/test_router_p40_tier_floor.py``). Round 4 of the corpus names red. Also the
coordinator's finding on pass 43: the "short at its standing tier" row is written only where the
standing tier cannot carry the ask. No game.
"""
import os
import unittest

from fk import api, force
from fk.corpus.rounds import ROUNDS
from fk.report import Misuse
from fk.router.options import Effort, Options, Scoped
from tests._judgekit import design, route

LINE = '''
box (0, 0) (12, 3)
port s1: in iron-plate @(0, 0, w) rate=RATE/s
port d: out iron-plate @(12, 0, e) rate=RATE/s
a = Chest @(4, 0)
b = Chest @(5, 0)
net n: s1 -> d
'''
ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "corpus")


def setUpModule():
    force.force("none")


def tearDownModule():
    force.clear()


def opts(**kw):
    return Options(effort=Scoped(Effort(lanes=True, ground=True, **kw)))


def names(layout, net):
    return sorted({e.name for e in layout.route_of(net)})


class NamedTier(unittest.TestCase):

    def test_P2_a_list_or_a_tuple_of_tiers_is_misuse(self):
        for bad in (("fast-transport-belt",), ["fast-transport-belt", "transport-belt"], ()):
            with self.assertRaises(Misuse) as got:
                Effort(tier=bad)
            self.assertIn("Effort.tier", str(got.exception))

    def test_P2_a_name_that_is_no_belt_is_misuse_when_routed(self):
        d = design(LINE.replace("RATE", "5"))
        with self.assertRaises(Misuse):
            route(d, options=opts(tier="red"))

    def test_P2_undergrounds_are_the_named_tier(self):
        # the chests stand in the line's way: it tunnels under them, at the named tier
        d = design(LINE.replace("RATE", "5"))
        r = route(d, options=opts(tier="fast-transport-belt"))
        self.assertEqual(names(r.layout, "n"), ["fast-transport-belt", "fast-underground-belt"],
                         r.lines)
        r = route(d, options=opts())
        self.assertEqual(names(r.layout, "n"), ["transport-belt", "underground-belt"], r.lines)

    def test_N2_the_width_is_the_ask_over_the_named_tier(self):
        # 40/s: two belts at red (30/s a belt), three at yellow (15/s); one port each side
        # cannot take them, and the row names the width the named tier gave
        d = design(LINE.replace("RATE", "40"))
        r = route(d, options=opts(width=True, tier="fast-transport-belt"))
        self.assertIn("width 4 (2 belts)", r.of("n").reason)
        r = route(d, options=opts(width=True))
        self.assertIn("width 6 (3 belts)", r.of("n").reason)

    def test_C6_round_4_names_red_and_round_5_express(self):
        self.assertEqual(ROUNDS[3].effort.default.tier, "fast-transport-belt")
        self.assertEqual(ROUNDS[4].effort.default.tier, "express-transport-belt")
        self.assertEqual(len(ROUNDS), 5)
        self.assertTrue(all(not r.effort.default.tier for r in ROUNDS[:3]))

    def test_J4_a_faster_tier_not_named_is_limited_by_setting(self):
        d = design(LINE.replace("RATE", "20"))
        r = route(d, options=opts())
        j = api.judge(d, r.layout, api.asks(d), routed=r, options=opts())
        self.assertIn("effort.tier", j.of("n").bound)
        self.assertIn("above transport-belt", j.of("n").bound)


class StandingTierRow(unittest.TestCase):
    """The coordinator's finding (pass 43, corpus bay-redbay): a lane pair's partner sent to be
    grown with the net placed again, left as it stood, was written "short at its standing tier"
    though its belt carries its ask. The row now says why it was left."""

    def test_P2_a_route_left_as_it_stood_is_not_called_tier_short(self):
        from fk.corpus import entry as E
        e = next(x for x in E.entries(ROOT) if x.name == "bay-redbay")
        api.force(research=e.research)
        try:
            d = api.elaborate(e.source)
            t = api.asks(d)
            o = ROUNDS[3]
            cold = api.route(d, api.standing_layout(d, None), t, options=o)
            warm = api.route(d, api.standing_layout(d, cold.layout), t, options=o)
        finally:
            force.force("none")
        rows = [r for r in warm.routes if "short at its standing tier" in r.reason]
        self.assertEqual(rows, [], [(r.net, r.reason) for r in rows])
        left = [r for r in warm.routes if r.reason.startswith("left as it stood")]
        for r in left:
            self.assertIn("sent to be grown", r.reason)


class RefusedSaysWhy(unittest.TestCase):
    """The coordinator's finding (pass 43, corpus round 1): a lane of a pair whose partner
    needs to go underground (off at round 1) was recorded routed with no piece and no reason,
    and counted unresolved (bay-pubay's c1/fe3; chain-yelchain's pu_ here, small). It now fails,
    naming its partner and why the partner was refused: limited by setting. A part refused
    while held to its module's box says so, naming the module (M14)."""

    def test_J2_a_lane_partner_left_with_nothing_fails_and_says_why(self):
        from fk.corpus import entry as E
        e = next(x for x in E.entries(ROOT) if x.name == "chain-yelchain")
        api.force(research=e.research)
        try:
            d = api.elaborate(e.source)
            t = api.asks(d)
            o = ROUNDS[0]
            r = api.route(d, api.standing_layout(d, None), t, options=o)
            j = api.judge(d, r.layout, t, routed=r, options=o)
        finally:
            force.force("none")
        for x in r.routes:
            if x.state in ("routed", "grown") and not x.reason:
                self.assertTrue(r.layout.route_of(x.net), x.net)
        rec = r.of("pu_")
        self.assertEqual(rec.state, "failed", rec)
        # card 0032 (pass 46): the pair's outer parts are shut out of the module's box, so both
        # lanes fail on their own, each saying it is held to and shut out of the box of c
        self.assertIn("(M14)", rec.reason)
        self.assertIn("area of c", rec.reason)
        self.assertEqual(j.of("pu_").cls, "limited-by-setting", j.lines)
        self.assertEqual(j.verdict.unresolved, 0, j.verdict.line())

    def test_J2_M14_a_part_held_to_its_box_names_the_module(self):
        from tests.test_router_p43_module_area import SRC
        d = design(SRC)
        r = route(d, None, api.asks(d), options=ROUNDS[0])
        self.assertEqual(r.of("outer").state, "failed")
        self.assertIn("held to the area of m", r.of("outer").reason)
        self.assertIn("underground", r.of("outer").reason)


if __name__ == "__main__":
    unittest.main()
