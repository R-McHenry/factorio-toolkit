"""Router 5.0, the finish, W9: every kind of lane job grows from what stands of it
(``route._grow_net``: the net's own lane job over ``lanesearch.Standing``), and a seed (``fk
seed``) is a standing route with nothing taken up (``must_keep``). A lane pair's growth and its
held case are ``tests.test_lanes_pairs.PatchPairTest``; a plain net's are
``tests.test_lane_growth`` and the planted hole of ``tests.test_net_contract``. Here: a wide net,
a pin, and a seed for a pair and for a wide net."""
import re
import unittest

from fkcore import centres, connect, expand, fkp, lang, route
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate
from tests.test_lanejob import PIN, WIDE
from tests.test_lanes_pairs import PAIR, SMELT, committed

CAT = Catalog.load()


def routed(text, **kw):
    f = lang.parse(text, "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    lay, _notes = expand.expand_factory(flat, CAT)
    return flat, route.route_layout(flat, centres.enter(lay, CAT), CAT, **kw)  # the router's side


class Base(unittest.TestCase):
    def sound(self, flat, r):
        self.assertEqual(r.failed, {})
        self.assertEqual(fkp.invariants(centres.leave(r.layout, CAT), CAT, nets=flat.nets), [])
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
        self.assertEqual({n: x.status for n, x in rep.nets.items()},
                         {n: "connected" for n in flat.nets})
        self.assertEqual(rep.checks, [])

    def stands(self, r, old):
        """Every carrier of ``old`` is in the layout as it was."""
        now = {(e.name, e.x, e.y, e.dir) for e in r.layout.entities.values()}
        self.assertEqual([e.key for e in old if (e.name, e.x, e.y, e.dir) not in now], [])


class WideGrowthTest(Base):
    @classmethod
    def setUpClass(cls):
        _flat, r = routed(WIDE)
        cls.old = committed(r)

    def test_a_new_driver_joins_the_wide_belt(self):
        flat, r = routed(WIDE.replace("dst = ", "s4  = Chest<requester, item=iron-plate, rate=5/s> "
                                                "@(0, 18)\ndst = ")
                         .replace("s1, s2, s3 ->", "s1, s2, s3, s4 ->"), patch=self.old)
        self.sound(flat, r)
        self.assertEqual((r.routed, r.again), ([], {}))
        self.assertRegex(r.patched["a"], r"^4 -> 1, s4\.out: \d+ belts, 2 inserters, .*; "
                                         r"(\d+) of \1 carriers kept$")
        self.stands(r, self.old["a"])

    def test_a_new_consumer_is_fed_from_the_wide_belt(self):
        flat, r = routed(WIDE.replace("net a", "dst2 = Chest<provider> @(16, 14)\nnet a")
                         .replace("-> dst", "-> dst, dst2"), patch=self.old)
        self.sound(flat, r)
        self.assertEqual((r.routed, r.again), ([], {}))
        m = re.match(r"^3 -> 2, dst2\.in1: .*; (\d+) of (\d+) carriers kept", r.patched["a"])
        self.assertTrue(m, r.patched["a"])
        kept, of = int(m.group(1)), int(m.group(2))
        self.assertGreaterEqual(kept, of - 1)        # at most the one belt a splitter or turn takes


class WideHoleTest(Base):
    """The review of 5.0 (builder-growth[1]): a wide net's route with a carrier gone is grown,
    and an end that stands with fewer hands than it had gets them again (``lanesearch._fill``
    over the ends that stand), not left with the one hand the hole left it and nothing said."""

    def hands(self, r):
        ins = [e for e in committed(r)["a"] if "inserter" in e.name]
        at = {"s1": (0, 0), "s2": (0, 6), "s3": (0, 12), "dst": (16, 6)}
        return {k: sum(abs(e.x - x - 0.5) <= 1.6 and abs(e.y - y - 0.5) <= 1.6 for e in ins)
                for k, (x, y) in at.items()}

    def test_an_end_cut_off_by_a_hole_gets_its_hands_again(self):
        # WIDE's dst is short by design (4 hands carry 10 of 15/s); with s3 gone it is whole,
        # and a driver's lost hand is laid again for its own sake (``owing``)
        two = WIDE.replace("s3  = Chest<requester, item=iron-plate, rate=5/s> @(0, 12)\n", "") \
            .replace("s1, s2, s3 ->", "s1, s2 ->")
        for text, holes in ((WIDE, ((14.5, 5.5), (0.5, 2.5))), (two, ((1.5, 0.5),))):
            _flat, r0 = routed(text)
            old = committed(r0)
            first = self.hands(r0)
            for x, y in holes:          # dst's feed belt; s1's first belt; s1's hand
                cut = dict(old)
                cut["a"] = [e for e in old["a"] if (e.x, e.y) != (x, y)]
                self.assertEqual(len(cut["a"]), len(old["a"]) - 1)
                flat, r = routed(text, patch=cut)
                self.sound(flat, r)
                self.assertIn("a", r.patched)
                self.assertEqual(self.hands(r), first, (x, y))


class PinGrowthTest(Base):
    def test_a_new_consumer_of_a_pinned_net(self):
        _flat, r0 = routed(PIN)
        old = committed(r0)
        text = PIN.replace("box   = Chest<provider> @(2, 30)",
                           "box   = Chest<provider> @(2, 30)\n"
                           "        gears2 = AsmRow<n=2, recipe=iron-gear-wheel> @(20, 20)") \
            .replace("smelt -> gears", "smelt -> gears, gears2")
        flat, r = routed(text, patch=old)
        self.sound(flat, r)
        self.assertEqual((r.routed, r.again), ([], {}))
        self.assertRegex(r.patched["plates"], r"^1 -> 2, gears2\.in1: .*; \d+ of \d+ carriers kept")
        # the pin still holds at both rows: plates on the left lane only
        from fkcore import routed as routedmod
        self.assertEqual(routedmod.lane_checks(routedmod.solve(flat, r.layout, CAT)), [])


class SeedTest(Base):
    def seeded(self, text, net, pick):
        _flat, r0 = routed(text)
        trunk = [e for e in committed(r0)[net] if e.name == "transport-belt"
                 and e.net == (net if "|" in net else f"{net}|{net}")]
        seed = pick(trunk)
        flat, r = routed(text, seeds={net: seed})
        self.sound(flat, r)
        line = next(x for x in r.lines if x.split()[1] == f"{net}:")
        self.assertRegex(line, rf"through your seed, {len(seed)} carriers; \d+ carriers by the "
                               r"lane search over it; ")
        self.stands(r, seed)
        return r, line

    def test_a_seed_for_a_lane_pair(self):
        # a run of the trunk, the two nets' drivers each onto their own lane of it
        for pick in (lambda t: t[3:6], lambda t: t[:1]):
            _r, line = self.seeded(SMELT, PAIR, pick)
            self.assertRegex(line, r"ore\.out: .* side-loaded onto the left lane of ")
            self.assertRegex(line, r"coal\.out: .* side-loaded onto the right lane of ")

    def test_a_seed_off_the_straight_line_is_fed_not_left_a_stub(self):
        # the review of 5.0 (dispatch-store[1]): the growth joined s straight down to t and
        # "extended" the seed (heading west, off the line) into that belt, fed by nothing
        text = """
s = Chest<requester, item=copper-plate, rate=1> @(1, 0)
t = Chest<provider> @(1, 9)
net top: s -> t
"""
        for x, y, d in ((3.5, 3.5, 12), (4.5, 4.5, 8)):
            seed = [centres.Entity("~top/seed0", "transport-belt", x, y, d, {})]
            flat, r = routed(text, seeds={"top": seed})
            self.sound(flat, r)
            self.stands(r, seed)
            step = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}
            into = [k for k, e in r.layout.entities.items()
                    if k.startswith("~top/") and e.name == "transport-belt" and k != "~top/seed0"
                    and (int(e.x) + step[e.dir][0], int(e.y) + step[e.dir][1]) == (int(x), int(y))]
            self.assertTrue(into, (x, y, r.lines))

    def test_a_seed_on_an_ends_hand_tile_names_that_end(self):
        # exp10's item 9: a seed run straight up to the chest it feeds, its last belt on the
        # tile the chest's inserter needs, failed naming the chain's first piece far away
        text = """
s = Chest<requester, item=copper-plate, rate=1> @(1, 0)
t = Chest<provider> @(1, 9)
net top: s -> t
"""
        seed = [centres.Entity(f"~top/seed{i}", "transport-belt", 1.5, y + 0.5, 8, {})
                for i, y in enumerate(range(3, 9))]
        # (5.2.1: with the hands as carriers, a hand takes the net round the seed's last belt;
        # this is the seed no route gets round)
        _flat, r = routed(text, seeds={"top": seed}, costs="carry=off")
        self.assertRegex(r.failed["top"], r"^through your seed: the seed's piece at 1,8 "
                                          r"takes the tile the inserter into t/c0 needs")

    def test_a_seed_for_a_wide_net(self):
        r, line = self.seeded(WIDE, "a", lambda t: [t[len(t) // 2]])
        self.assertIn("s1.out:", line)
        self.assertIn("a|a", {e.net for k, e in r.layout.entities.items() if k.startswith("~a/")})


#: the review of 5.0 (empirical[1]), designs of its inc batch (f2.json): a consumer m99 of the
#: iron net n2 added after a first build in which another net rides n2's belt
Z2_10 = """
m1 = Assembler<recipe=copper-cable> @(8, 8)
m2 = Assembler<recipe=electronic-circuit> @(14, 31)
m3 = Assembler<recipe=iron-gear-wheel> @(1, 2)
m4 = Assembler<recipe=iron-gear-wheel> @(8, 13)
m5 = Assembler<recipe=transport-belt> @(19, 1)
s_copper = Chest<requester, item=copper-plate, rate=4/s> @(7, 18)
s_iron = Chest<requester, item=iron-plate, rate=2/s> @(13, 0)
x_transp = Chest<provider> @(8, 2)
x_electr = Chest<provider> @(1, 24)
net n1: s_copper -> m1
net n2: s_iron -> m2, m3, m4, m5
net n3: m1 -> m2
net n4: m2 -> x_electr
net n5: m3, m4 -> m5
net n6: m5 -> x_transp
"""
Z2_8 = """
m1 = Assembler<recipe=copper-cable> @(29, 17)
m2 = Assembler<recipe=copper-cable> @(29, 11)
m3 = Assembler<recipe=electronic-circuit> @(29, 39)
m4 = Assembler<recipe=inserter> @(10, 4)
m5 = Assembler<recipe=iron-gear-wheel> @(38, 4)
m6 = Assembler<recipe=transport-belt> @(29, 1)
s_copper = Chest<requester, item=copper-plate, rate=2/s> @(9, 36)
s_iron = Chest<requester, item=iron-plate, rate=5/s> @(17, 16)
x_transp = Chest<provider> @(22, 14)
x_insert = Chest<provider> @(8, 17)
net n1: s_copper -> m1, m2
net n2: s_iron -> m3, m4, m5, m6
net n3: m1, m2 -> m3
net n4: m3 -> m4
net n5: m4 -> x_insert
net n6: m5 -> m4, m6
net n7: m6 -> x_transp
"""
Z2_43 = """
m1 = Assembler<recipe=copper-cable> @(9, 31)
m2 = Assembler<recipe=electronic-circuit> @(13, 14)
m3 = Assembler<recipe=electronic-circuit> @(15, 25)
m4 = Assembler<recipe=iron-gear-wheel> @(3, 13)
m5 = Assembler<recipe=transport-belt> @(8, 8)
s_copper = Chest<requester, item=copper-plate, rate=1/s> @(6, 13)
s_iron = Chest<requester, item=iron-plate, rate=1/s> @(7, 26)
x_transp = Chest<provider> @(13, 30)
x_electr = Chest<provider> @(14, 18)
net n1: s_copper -> m1
net n2: s_iron -> m2, m3, m4, m5
net n3: m1 -> m2, m3
net n4: m2, m3 -> x_electr
net n5: m4 -> m5
net n6: m5 -> x_transp
"""


def with_m99(text):
    """``text`` with a pipe assembler m99 east of everything on the iron net, and its chest."""
    xs = [int(m.group(1)) for m in re.finditer(r"@\((\d+), (\d+)\)", text)]
    ys = [int(m.group(2)) for m in re.finditer(r"@\((\d+), (\d+)\)", text)]
    x, y = max(xs) + 7, (min(ys) + max(ys)) // 2
    text = re.sub(r"^(net n2: s_iron -> .*)$", r"\1, m99", text, flags=re.M)
    return re.sub(r"^(net n1:)", f"m99 = Assembler<recipe=pipe> @({x}, {y})\n"
                  f"x99 = Chest<provider> @({x + 6}, {y + 5})\n\\1", text, count=1,
                  flags=re.M) + "net n99: m99 -> x99\n"


class RiderGrowthTest(Base):
    """The review of 5.0 (empirical[1]): a net another net rides grows like any other. The
    growth's judge knows the rider (a hand of the net that picks off the shared belt is no
    SPILL), and a new branch leaves where the rider is not aboard."""

    def grown(self, text):
        # (5.2.1: the hands as carriers off, so the first build is the ridden shape the tests
        # are about: with them on, n2's routes take another shape)
        f0, r0 = routed(text, costs="carry=off")
        old = committed(r0)
        self.assertTrue(any("|" in (e.net or "") and set(fkp.net_names(e.net)) - {"n2"}
                            for e in old["n2"]), "nothing rides n2 in the first build")
        flat, r = routed(with_m99(text), patch=old, costs="carry=off")
        self.sound(flat, r)
        return r, old

    def test_a_new_consumer_of_a_net_a_rider_shares_is_patched_in(self):
        # (Z2_8's cables rode n2 while the rate model asked its makers less than full speed;
        # at the table's figures the first build lays them a belt of their own)
        for text in (Z2_10,):
            r, old = self.grown(text)
            self.assertEqual((r.routed, r.again), (["n99"], {}))       # n99 is new
            m = re.search(r"m99\.in1: .*; (\d+) of (\d+) carriers kept", r.patched.get("n2", ""))
            self.assertTrue(m, r.patched.get("n2"))
            self.assertGreaterEqual(int(m.group(1)), int(m.group(2)) - 1)

    def test_a_net_with_no_branch_point_free_of_its_rider_is_laid_again_and_says_so(self):
        r, _old = self.grown(Z2_43)
        self.assertIn("n2", r.routed)
        self.assertRegex(r.again["n2"], r"a new branch off it would carry n3, which rides it$")


#: the review of 5.0 (builder-growth[0]): sci2's belt end (the tile behind its in-belt, 19,14)
#: is held by red's standing belt when sci2 is added
GOAL_PLAIN = """
ca  = Chest<requester, item=copper-plate, rate=1/s>    @(0, 0)
sci = AsmRow<n=2, recipe=copper-cable>                 @(20, 4)
box = Chest<provider>                                  @(30, 16)
net cu:   ca -> sci
net red:  sci -> box
"""
GOAL_PAIR = """
ca  = Chest<requester, item=copper-plate, rate=1/s>    @(0, 0)
cb  = Chest<requester, item=iron-gear-wheel, rate=1/s> @(0, 10)
sci = AsmRow<n=2, recipe=automation-science-pack>      @(20, 4)
box = Chest<provider>                                  @(30, 16)
net cu:   ca -> sci
net gear: cb -> sci
net red:  sci -> box
lanes cu | gear
"""


def with_sci2(text):
    recipe = re.search(r"sci = AsmRow<n=2, recipe=([\w-]+)>", text).group(1)
    text = text.replace("box = ", f"sci2 = AsmRow<n=1, recipe={recipe}> @(20, 14)\nbox = ")
    return re.sub(r"^(net \w+: +c[ab]) -> sci$", r"\1 -> sci, sci2", text, flags=re.M) \
        .replace("net red:  sci ->", "net red:  sci, sci2 ->")


class GoalTileTest(Base):
    """A new end whose belt end's tile another net's standing carrier holds is entered from a
    side that is clear (a lane pair's second net where the first went in), not laid onto that
    carrier."""

    def test_a_new_end_behind_another_nets_belt_is_entered_from_the_side(self):
        for text, net in ((GOAL_PLAIN, "cu"), (GOAL_PAIR, "cu|gear")):
            _f0, r0 = routed(text)
            old = committed(r0)
            self.assertIn((19.5, 14.5), {(e.x, e.y) for e in old["red"]})
            flat, r = routed(with_sci2(text), patch=old)
            self.sound(flat, r)
            self.assertRegex(r.patched.get(net, ""), r"sci2\.in1: .*; (\d+) of (\d+) carriers kept",
                             r.failed)


if __name__ == "__main__":
    unittest.main()
