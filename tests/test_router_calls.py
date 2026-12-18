"""The router's calls (SPEC parts 4, 7, 8; P2; B9; U2; G26; Z5), calling the real carried router
on designs of a few chests (``tests/_judgekit``). Each design routes in well under a second.

What the router is held to: what a route call returns (``Routed``, ``RouteRec``, ``UnitRec``);
effort (P2) asked by the script for a compile, a module or a net; standing routes kept, grown or
placed again, and said so (S2, N6); the player's own entities and seeds (S3, S4, S5); the unit key
(U2); turn invariance (G26); cells to stay off (Z5).
"""
import tempfile
import unittest

from fk.compile.store import Store
from fk.layout import ops
from fk.layout.record import PLAYER
from fk.report import LIMITED
from fk.router import Effort, Options, Routed, RouteRec, UnitRec
from fk.router import calls as routercalls
from fk.router import seeds as seedsmod
from fk.router.options import Scoped
from fk.router.result import GROWN, HELD, KEPT, ROUTED
from fk.router.standing import standing_layout

from tests._judgekit import (asks, cat, codes, counts, design, dump, judge, route, standing)
from tests._marks import xfail


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


ONE = '''
a = Src<item=iron-plate> @(0, 0)
b = Dst<item=iron-plate> @(8, 0)
net n{words}: a.take rate={rate} -> b.fill rate={rate}
'''

EDGES = '''
module EIn box (0, 0) (0, 0) {
  port out: out iron-plate @(0, 0, e)
}
module EOut box (0, 0) (0, 0) {
  port feed: in iron-plate @(0, 0, w)
}
a = EIn @(0, 0)
b = EOut @(8, 0)
net n: a.out rate=RATE -> b.feed rate=RATE
'''

TIERS = ("fast-transport-belt", "express-transport-belt")


def one(rate="0.5/s", words=""):
    return design(ONE.format(rate=rate, words=words))


def effort(**kw):
    return Options(effort=Scoped(Effort(**kw)))


def again(src, before, options=Options(), files=None):
    """Compile ``src`` on what stands in ``before`` (the committed layout of an earlier compile)."""
    from fk.router import plan_routes
    d = design(src, files=files)
    t = asks(d)
    p = plan_routes(d, standing_layout(d, before), t, options=options)
    r = route(d, p.layout, t, options=options, plan=p)
    return d, t, r, judge(d, r.layout, t, routed=r, options=options)


def pieces(layout, net="n"):
    node = layout.node
    return sorted((e.name, e.piece.xy(node), e.piece.dir(node) or 0) for e in layout.route_of(net))


class Returns(unittest.TestCase):
    """B8, B9: what a route call returns."""

    def test_B8_a_route_returns_the_layout_a_record_per_net_and_per_unit(self):
        d = one()
        r = route(d)
        self.assertIsInstance(r, Routed)
        self.assertTrue(r.finished)
        rec = r.of("n")
        self.assertIsInstance(rec, RouteRec)
        self.assertEqual(rec.state, ROUTED)
        self.assertEqual(rec.unit, "")
        self.assertTrue(rec.keys)
        for k in rec.keys:                      # its keys are its pieces in the layout (L2)
            self.assertIn(k, r.layout.entities)
            self.assertTrue(k.startswith("~n/"))
        self.assertEqual(set(rec.keys), {e.key for e in r.layout.route_of("n")})
        self.assertGreater(rec.cost, 0)
        self.assertEqual([u.path for u in r.units], [""])
        u = r.units[0]
        self.assertIsInstance(u, UnitRec)
        self.assertTrue(u.key)
        self.assertIn(("n"), u.nets)
        hull = set(u.hull)
        for e in r.layout.route_of("n"):        # the hull holds its routes
            for c in r.layout.cells(cat(), e):
                self.assertIn(c, hull)
        self.assertTrue(judge(d, r.layout, routed=r).verdict.complete)

    def test_S1_every_piece_placed_has_one_owner_the_toolkit(self):
        d = one("2/s")
        r = route(d)
        for e in r.layout.route_of("n"):
            self.assertNotEqual(e.owned_by, PLAYER)
        for k, e in d.layout.entities.items():
            self.assertEqual(r.layout.entities[k], e)    # the design's own entities untouched

    def test_B9_the_whole_compile_is_the_unit_calls_in_turn(self):
        src = '''
module U box (0, 0) (8, 0) {
  a = Src<item=iron-plate> @(0, 0)
  b = Dst<item=iron-plate> @(8, 0)
  net n: a.take rate=0.5/s -> b.fill rate=0.5/s
}
u = U @(0, 0)
c = Src<item=copper-plate> @(0, 4)
e = Dst<item=copper-plate> @(8, 4)
net m: c.take rate=1/s -> e.fill rate=1/s
'''
        d = design(src)
        t = asks(d)
        whole = route(d, standing(d), t, units=("u",))
        first = routercalls.route_unit(d, standing(d), t, "u", units=("u",), catalog=cat())
        second = routercalls.route_unit(d, first.layout, t, "", units=("u",),
                                        records=first.units, catalog=cat())
        self.assertEqual(dump(whole.layout), dump(second.layout))
        chained = {x.net: x for x in first.routes}
        chained.update({x.net: x for x in second.routes})
        self.assertEqual(whole.routes, tuple(chained[n] for n in sorted(chained)))
        units = {u.path: u for u in first.units}
        units.update({u.path: u for u in second.units})
        self.assertEqual([(u.path, u.key, u.hull) for u in whole.units],
                         [(u.path, u.key, u.hull) for u in (units["u"], units[""])])
        self.assertEqual([u.path for u in whole.units], ["u", ""])     # innermost first
        self.assertEqual(whole.of("u/n").unit, "u")

    def test_B9_one_net_routed_alone_leaves_the_others_as_they_stand(self):
        src = '''
a = Src<item=iron-plate> @(0, 0)
b = Dst<item=iron-plate> @(8, 0)
c = Src<item=copper-plate> @(0, 4)
e = Dst<item=copper-plate> @(8, 4)
net n: a.take rate=0.5/s -> b.fill rate=0.5/s
net m: c.take rate=0.5/s -> e.fill rate=0.5/s
'''
        d = design(src)
        r = routercalls.route_net(d, standing(d), asks(d), "m", catalog=cat())
        self.assertEqual([x.net for x in r.routes], ["m"])
        self.assertTrue(r.layout.route_of("m"))
        self.assertFalse(r.layout.route_of("n"))

    def test_R2_J2_a_net_that_cannot_be_routed_is_a_failed_record_with_a_reason(self):
        # the source chest is walled in two deep by the player's own chests: no hand reaches it
        d = design('''
module Wall box (0, 0) (0, 0) {
  c = Chest @(0, 0)
}
a = Src<item=iron-plate> @(0, 0)
b = Dst<item=iron-plate> @(8, 0)
w1 = Wall @(1, 0)
w2 = Wall @(-1, 0)
w3 = Wall @(0, 1)
w4 = Wall @(0, -1)
w5 = Wall @(2, 0)
w6 = Wall @(-2, 0)
w7 = Wall @(0, 2)
w8 = Wall @(0, -2)
net n: a.take rate=0.5/s -> b.fill rate=0.5/s
''')
        r = route(d)                             # never raises
        self.assertTrue(r.failures())
        self.assertTrue(r.of("n").reason)
        self.assertTrue(codes(r, "unrouted"))


class Effort_(unittest.TestCase):
    """P2: unasked, only the inserters at a connection; lanes, ground, width and tier only when
    the script asks, for a compile, a module or a net (``Scoped``)."""

    WALL = '''
module Wall box (0, 0) (0, 0) {
  c = Chest @(0, 0)
}
''' + "\n".join(f"w{i} = Wall @(4, {y})" for i, y in enumerate(range(-3, 4))) + "\n"

    def test_P2_unasked_no_tunnel_and_no_belt_above_the_lowest_tier(self):
        d = design(self.WALL + ONE.format(rate="0.5/s", words=""))
        r = route(d)
        names = counts(r.layout)
        self.assertNotIn("underground-belt", names)
        self.assertTrue(set(names) <= {"transport-belt", "inserter", "long-handed-inserter",
                                       "fast-inserter", "bulk-inserter", "burner-inserter",
                                       "splitter"}, names)
        self.assertTrue(judge(d, r.layout).verdict.complete)

    def test_P2_ground_asked_lets_the_route_tunnel(self):
        d = design(self.WALL + ONE.format(rate="0.5/s", words=""))
        r = route(d, options=effort(ground=True))
        self.assertIn("underground-belt", counts(r.layout))
        self.assertTrue(judge(d, r.layout).verdict.complete)

    def test_P2_effort_scoped_to_a_net(self):
        d = design(self.WALL + ONE.format(rate="0.5/s", words=""))
        on = Options(effort=Scoped(Effort(), nets=(("n", Effort(ground=True)),)))
        self.assertIn("underground-belt", counts(route(d, options=on).layout))
        off = Options(effort=Scoped(Effort(ground=True), nets=(("n", Effort()),)))
        self.assertNotIn("underground-belt", counts(route(d, options=off).layout))

    def test_P2_effort_scoped_to_a_module(self):
        src = self.WALL + '''
module U box (0, 0) (8, 0) {
  a = Src<item=iron-plate> @(0, 0)
  b = Dst<item=iron-plate> @(8, 0)
  net n: a.take rate=0.5/s -> b.fill rate=0.5/s
}
u = U @(0, 0)
'''
        d = design(src)
        on = Options(effort=Scoped(Effort(), modules=(("u", Effort(ground=True)),)))
        self.assertIn("underground-belt", counts(route(d, options=on).layout))
        self.assertNotIn("underground-belt", counts(route(d).layout))

    def test_P2_Scoped_the_most_specific_wins(self):
        s = Scoped("compile", modules=(("a", "mod a"), ("a/b", "mod a/b")),
                   nets=(("a/b/n", "net"),))
        self.assertEqual(s.of("x", ""), "compile")
        self.assertEqual(s.of("a/m", "a"), "mod a")
        self.assertEqual(s.of("a/b/m", "a/b/c"), "mod a/b")
        self.assertEqual(s.of("a/b/n", "a/b"), "net")
        self.assertEqual(s.of("ab/m", "ab"), "compile")     # a path, not a prefix of letters

    def test_B19_options_are_values_never_words(self):
        for v in (Options().effort, Options().share):
            self.assertIsInstance(v, Scoped)
        e = Effort()
        self.assertIsInstance(e.inserters, tuple)
        self.assertIsInstance(e.tier, str)
        self.assertIsInstance(Options().keep_off, frozenset)

    def test_P2_inserters_asked_by_the_script_are_the_only_kinds_placed(self):
        d = one("2/s")
        r = route(d, options=effort(inserters=("inserter",)))
        kinds = {n for n in counts(r.layout) if "inserter" in n}
        self.assertEqual(kinds, {"inserter"})
        self.assertTrue(judge(d, r.layout).verdict.complete)

    def test_N2_M17_a_port_gets_the_hands_its_ask_needs(self):
        hands = []
        for rate in ("0.5/s", "2/s", "5/s"):
            d = one(rate)
            r = route(d)
            hands.append(sum(v for k, v in counts(r.layout).items() if "inserter" in k))
            self.assertTrue(judge(d, r.layout).verdict.complete, rate)
        self.assertLess(hands[0], hands[2])
        self.assertLessEqual(hands[0], hands[1])
        # slower kinds only: more of them for the same ask
        d = one("2/s")
        basic = route(d, options=effort(inserters=("inserter",)))
        self.assertGreater(counts(basic.layout)["inserter"], hands[1])

    def test_P2_every_new_piece_is_the_named_tier_whatever_the_ask(self):
        # card 0026: the script names the tier; the router picks none (the slowest that carries
        # was picked before)
        for rate in ("5/s", "12/s"):
            for tier in ("transport-belt", "fast-transport-belt", "express-transport-belt"):
                d = design(EDGES.replace("RATE", rate))
                r = route(d, options=effort(tier=tier))
                self.assertEqual(set(counts(r.layout)), {tier}, (rate, tier))
                self.assertTrue(judge(d, r.layout).verdict.complete, (rate, tier))
        # 20/s at the named yellow: placed yellow, short; at red, complete
        d = design(EDGES.replace("RATE", "20/s"))
        r = route(d, options=effort(tier="transport-belt"))
        self.assertEqual(set(counts(r.layout)), {"transport-belt"})
        self.assertFalse(judge(d, r.layout).verdict.complete)
        r = route(d, options=effort(tier="fast-transport-belt"))
        self.assertEqual(set(counts(r.layout)), {"fast-transport-belt"})
        self.assertTrue(judge(d, r.layout).verdict.complete)

    def test_P2_a_list_of_tiers_is_misuse_naming_the_setting(self):
        from fk.report import Misuse
        with self.assertRaises(Misuse) as got:
            Effort(tier=TIERS)
        self.assertIn("Effort.tier", str(got.exception))
        self.assertIn("one belt tier", str(got.exception))

    def test_P2_unasked_the_lowest_tier_only(self):
        d = design(EDGES.replace("RATE", "20/s"))
        r = route(d)
        self.assertEqual(set(counts(r.layout)), {"transport-belt"})

    def test_J4_a_capped_tier_is_limited_by_setting_not_design_bound(self):
        d = design(EDGES.replace("RATE", "20/s"))
        r = route(d)
        j = judge(d, r.layout, routed=r, options=Options())
        self.assertEqual(j.of("n").cls, LIMITED, j.lines)
        self.assertIn("effort.tier", j.of("n").bound)

    def test_J3_a_failure_no_setting_would_help_is_not_limited_by_setting(self):
        d = design('''
a = Chest @(0, 0)
b = Chest @(8, 0)
net n: a.take rate=1/s -> b.fill rate=1/s
''')
        r = route(d)
        self.assertTrue(r.failures())
        j = judge(d, r.layout, routed=r, options=Options(effort=Scoped(Effort(
            lanes=True, ground=True, width=True, tier="express-transport-belt"))))
        self.assertNotEqual(j.of("n").cls, LIMITED, j.lines)
        j = judge(d, r.layout, routed=r, options=Options())
        self.assertNotIn("effort.lanes", j.of("n").bound, j.lines)

    def test_Z5_no_piece_stands_on_a_keep_off_cell(self):
        d = one()
        off = frozenset({(3, 0), (4, 0), (5, 0)})
        r = route(d, options=Options(keep_off=off))
        for e in r.layout.route_of("n"):
            self.assertFalse(set(r.layout.cells(cat(), e)) & off, e)
        self.assertTrue(judge(d, r.layout).verdict.complete)

    def test_S6_a_skipped_net_is_left_alone(self):
        d = one()
        r = route(d, options=Options(skip=("n",)))
        self.assertEqual(r.of("n").state, "skipped")
        self.assertFalse(r.layout.route_of("n"))


class Standing(unittest.TestCase):
    """S2, N6, S3, S5: what stands is kept, grown or placed again, and said so."""

    def setUp(self):
        self.d = one()
        self.first = route(self.d)

    def test_S2_a_route_that_still_satisfies_its_net_is_kept(self):
        d, t, r, j = again(ONE.format(rate="0.5/s", words=""), self.first.layout)
        self.assertEqual(r.of("n").state, KEPT)
        self.assertTrue(r.of("n").reason)
        self.assertEqual(pieces(r.layout), pieces(self.first.layout))
        self.assertTrue(j.verdict.complete)

    def test_S2_a_route_short_of_a_raised_ask_is_grown_or_placed_again_and_meets_it(self):
        d, t, r, j = again(ONE.format(rate="3/s", words=""), self.first.layout)
        rec = r.of("n")
        self.assertIn(rec.state, (GROWN, ROUTED))
        if rec.state == ROUTED:
            self.assertIn("placed again", rec.reason)
        self.assertTrue(j.verdict.complete, j.lines)
        self.assertIn(f"route n: {rec.state}", " ".join(r.lines))

    def test_S2_U1_a_recompile_on_the_layout_it_wrote_changes_nothing(self):
        d, t, r, j = again(ONE.format(rate="3/s", words=""), self.first.layout)
        d2, t2, r2, j2 = again(ONE.format(rate="3/s", words=""), r.layout)
        self.assertEqual(r2.of("n").state, KEPT)
        self.assertEqual(pieces(r2.layout), pieces(r.layout))

    def test_N6_a_consumer_added_to_a_standing_net_grows_its_route(self):
        src = '''
a = Src<item=iron-plate> @(0, 0)
b = Dst<item=iron-plate> @(8, 0)
c = Dst<item=iron-plate> @(4, 3)
net n: a.take rate=0.5/s -> b.fill rate=0.5/s, c.fill rate=0.2/s
'''
        d, t, r, j = again(src, self.first.layout)
        self.assertEqual(r.of("n").state, GROWN)
        self.assertTrue(j.verdict.complete, j.lines)
        # what stood still stands (a toolkit piece may be turned to complete the route)
        before = {(n, xy) for n, xy, _ in pieces(self.first.layout)}
        self.assertTrue(before <= {(n, xy) for n, xy, _ in pieces(r.layout)})

    def test_S3_N1_S2_a_net_the_players_own_entities_carry_is_routed_with_nothing_placed(self):
        src = '''
module Fed box (0, 0) (2, 0) {
  a = Src<item=iron-plate> @(0, 0)
  b = Dst<item=iron-plate> @(2, 0)
  h = Literal<file="h.ent"> @(1, 0)
  port out: out iron-plate @cells (0, 0)
  port in: in iron-plate @cells (2, 0)
}
f = Fed @(0, 0)
net n{words}: f.out rate=0.5/s -> f.in rate=0.5/s
'''
        from fk.router import plan_routes
        files = {"h.ent": "inserter 0,0 W\n"}
        d = design(src.replace("{words}", ""), files=files)
        t = asks(d)
        p = plan_routes(d, d.layout, t)
        r = route(d, p.layout, t, plan=p)
        # S2 (pass 39): carried as it stands: routed, nothing placed, and the record says so
        self.assertEqual(r.of("n").state, ROUTED)
        self.assertIn("carried as it stands, nothing placed", r.of("n").reason)
        self.assertFalse(r.layout.route_of("n"))
        self.assertTrue(judge(d, r.layout).verdict.complete)
        # S5: a hold net the player's entities join is HELD
        d = design(src.replace("{words}", " hold"), files=files)
        t = asks(d)
        p = plan_routes(d, d.layout, t)
        r = route(d, p.layout, t, plan=p)
        self.assertEqual(r.of("n").state, HELD)
        self.assertFalse(r.layout.route_of("n"))

    def test_S5_a_held_route_that_connects_is_left_as_it_is(self):
        d, t, r, j = again(ONE.format(rate="0.5/s", words=" hold"), self.first.layout)
        self.assertEqual(r.of("n").state, HELD)
        self.assertEqual(pieces(r.layout), pieces(self.first.layout))
        for e in r.layout.route_of("n"):
            self.assertEqual(e.owned_by, PLAYER)          # hold makes the route the player's

    def test_S5_a_held_route_that_does_not_connect_is_completed(self):
        d = one("2/s")
        r = route(d)
        gap = sorted(k for k in r.layout.entities if k.startswith("~n/b"))[2]
        broken = r.layout.with_entities(remove=[gap])
        d2, t2, r2, j2 = again(ONE.format(rate="2/s", words=" hold"), broken)
        self.assertTrue(j2.of("n").connected, j2.lines)
        kept = {(e.name, e.piece.xy(broken.node)) for e in broken.route_of("n")}
        now = {(e.name, e.piece.xy(r2.layout.node)) for e in r2.layout.route_of("n")}
        self.assertTrue(kept <= now)

    def test_S4_S3_seeds_stand_and_the_route_is_completed_around_them(self):
        src = ONE.format(rate="0.5/s", words="") + (
            "seed n: transport-belt 4,1 E\nseed n: transport-belt 5,1 E\n")
        d = design(src)
        r = route(d)
        node = r.layout.node
        seeds = [e for e in r.layout.route_of("n") if e.attr("seed")]
        self.assertEqual(sorted((e.name, e.piece.xy(node), e.piece.dir(node)) for e in seeds),
                         [("transport-belt", (4, 1), 4), ("transport-belt", (5, 1), 4)])
        for e in seeds:
            self.assertEqual(e.owned_by, PLAYER)
        self.assertTrue(judge(d, r.layout).verdict.complete)

    def test_S5_seed_lines_written_into_the_source_give_the_same_route(self):
        lines = seedsmod.seed_lines(self.first.layout, "n")
        self.assertTrue(all(l.startswith("seed n: ") for l in lines))
        d = design(ONE.format(rate="0.5/s", words="") + "\n".join(lines) + "\n")
        r = route(d)
        self.assertEqual([(n, xy) for n, xy, _ in pieces(r.layout)],
                         [(n, xy) for n, xy, _ in pieces(self.first.layout)])
        self.assertTrue(judge(d, r.layout).verdict.complete)


class Keys(unittest.TestCase):
    """U2: the unit key covers what the search reads; U1: a stored result equals a fresh one."""

    def test_U2_the_same_inputs_give_the_same_key(self):
        self.assertEqual(route(one()).units[-1].key, route(one()).units[-1].key)

    def test_U2_scaling_only_an_ask_changes_the_key(self):
        self.assertNotEqual(route(one("0.5/s")).units[-1].key,
                            route(one("0.6/s")).units[-1].key)

    def test_U2_an_option_the_search_reads_changes_the_key(self):
        d = one()
        self.assertNotEqual(route(d).units[-1].key,
                            route(d, options=Options(keep_off=frozenset({(4, 0)}))).units[-1].key)

    def test_U1_a_unit_taken_from_the_store_is_the_unit_routed_fresh(self):
        d = one("2/s")
        t = asks(d)
        fresh = route(d, standing(d), t)
        with tempfile.TemporaryDirectory() as folder:
            store = Store(folder)
            first = route(d, standing(d), t, store=store)
            got = route(d, standing(d), t, store=store)
        self.assertEqual(dump(got.layout), dump(fresh.layout))
        self.assertEqual(dump(first.layout), dump(fresh.layout))
        self.assertEqual(got.routes, fresh.routes)
        self.assertEqual([(u.path, u.key, u.hull, u.nets) for u in got.units],
                         [(u.path, u.key, u.hull, u.nets) for u in fresh.units])


class Turns(unittest.TestCase):
    """G26: one design compiled at four turns gives four layouts that are exact rotations."""

    SRC = '''
module Top box (-1, -1) (9, 4) {
  a = Src<item=iron-plate> @(0, 0)
  b = Dst<item=iron-plate> @(8, 3)
  c = Src<item=copper-plate> @(0, 3)
  e = Dst<item=copper-plate> @(8, 0)
  net n: a.take rate=2/s -> b.fill rate=2/s
  net m: c.take rate=1/s -> e.fill rate=1/s
}
t = Top @(0, 0, rot ROT)
'''

    def test_G26_four_turns_route_the_same(self):
        seen = []
        for rot in range(4):
            d = design(self.SRC.replace("ROT", str(rot)))
            r = route(d)
            back = ops.turned(r.layout, (4 - rot) % 4)
            node = back.node
            ents = sorted((e.key, e.name, e.piece.xy(node), e.piece.dir(node) or 0)
                          for e in back.entities.values())
            costs = sorted((x.net, x.state, x.cost) for x in r.routes)
            verdict = judge(d, r.layout).verdict
            seen.append((ents, costs, verdict))
        for rot in (1, 2, 3):
            self.assertEqual(seen[rot][0], seen[0][0], rot)
            self.assertEqual(seen[rot][1], seen[0][1], rot)
            self.assertEqual(seen[rot][2], seen[0][2], rot)
        self.assertTrue(seen[0][2].complete)


class Shapes(unittest.TestCase):
    """Lane pairs, two nets at one machine port, a group cut at a module's own belts, unpinned
    edge ports (F1, N1, M17, J7, G14)."""

    def test_F1_N2_a_port_in_a_bar_b_is_placed_as_a_lane_pair(self):
        d = design('''
module Pair box (0, 0) (0, 0) {
  port fe, co: in iron-ore | coal @(0, 0, w)
}
o = Src<item=iron-ore> @(0, 4)
k = Src<item=coal> @(0, -4)
p = Pair @(12, 0)
net f: o.take rate=0.5/s -> p.fe rate=0.5/s
net g: k.take rate=0.5/s -> p.co rate=0.5/s
''')
        # pass 37: an edge of two lanes is two ports, a net each, placed as one pair job (F1, H1)
        r = route(d)
        self.assertEqual((r.of("f").state, r.of("g").state), (ROUTED, ROUTED))
        self.assertTrue(any(e.attr("net") == "f|g" for e in r.layout.route_of("f")))
        j = judge(d, r.layout, routed=r)
        self.assertTrue(j.verdict.complete, j.lines)       # each net on its lane, no leak

    def test_N1_M17_two_nets_ending_at_one_machine_port_each_get_their_own_hands(self):
        d = design('''
import Furnace from "machines.fk"
o = Src<item=iron-ore> @(0, 0)
k = Src<item=coal> @(0, 6)
s = Furnace<recipe=iron-plate, fuel=coal> @(6, 3)
net ore: o.take -> s.feed
net fuel: k.take -> s.feed
''')
        r = route(d)
        self.assertEqual({x.net: x.state for x in r.routes}, {"ore": ROUTED, "fuel": ROUTED})
        self.assertTrue(r.layout.route_of("ore") and r.layout.route_of("fuel"))
        self.assertFalse(set(e.key for e in r.layout.route_of("ore"))
                         & set(e.key for e in r.layout.route_of("fuel")))
        self.assertTrue(judge(d, r.layout, routed=r).verdict.complete)

    def test_J7_N1_a_group_is_cut_at_a_modules_own_belts(self):
        d = design('''
module Cell box (0, 0) (3, 0) {
  b = Dst<item=iron-plate> @(3, 0)
  l = Literal<file="cell.ent"> @(0, 0)
  port in: in iron-plate @(0, 0, w)
  net inner: in -> b.fill rate=0.5/s
}
a = Src<item=iron-plate> @(0, 3)
x = Cell @(6, 0)
net n: a.take rate=0.5/s -> x.in
''', files={"cell.ent": "transport-belt 0,0 E\ntransport-belt 1,0 E\ninserter 2,0 W\n"})
        r = route(d)
        node = r.layout.node
        placed = [e for e in r.layout.entities.values() if e.owner.startswith("~")]
        self.assertTrue(placed)
        for e in placed:                      # nothing placed inside the module: its belts carry it
            for c in r.layout.cells(cat(), e):
                self.assertFalse(6 <= c[0] <= 9 and c[1] == 0, (e.key, c))
        self.assertTrue(judge(d, r.layout, routed=r).verdict.complete)
        _ = node

    def test_G14_an_unpinned_port_gets_an_edge_on_its_side_reported(self):
        d = design('''
module EIn box (0, 0) (0, 0) {
  port out: out iron-plate @e
}
module EOut box (0, 0) (0, 0) {
  port feed: in iron-plate @w
}
a = EIn @(0, 0)
b = EOut @(8, 3)
net n: a.out rate=5/s -> b.feed rate=5/s
''')
        r = route(d)
        edges = dict(r.of("n").edges)
        self.assertEqual(set(edges), {"a.out", "b.feed"})
        node = r.layout.node
        self.assertEqual(edges["a.out"].at(node), ((0, 0), "e"))
        self.assertEqual(edges["b.feed"].at(node), ((8, 3), "w"))

    def test_G14_J1_a_routed_net_between_unpinned_ports_judges_complete(self):
        d = design('''
module EIn box (0, 0) (0, 0) {
  port out: out iron-plate @e
}
module EOut box (0, 0) (0, 0) {
  port feed: in iron-plate @w
}
a = EIn @(0, 0)
b = EOut @(8, 3)
net n: a.out rate=5/s -> b.feed rate=5/s
''')
        r = route(d)
        j = judge(d, r.layout, routed=r)
        self.assertTrue(j.verdict.complete, j.lines)


if __name__ == "__main__":
    unittest.main()
