"""Already routed, place nothing (pass 39; S2, S4, S5): before placing anything for a net, the
router asks the judge whether the layout carries it as it stands (the player's pieces, the seeds,
a held route, or nothing at all where its ports kiss): first by the loosest reach (every driver
reaches some consumer and every consumer is reached by some driver), then as the judge grades it
(its own reach, no leak, its asks met). A net carried so gets nothing placed, its record says so,
and it is never searched: never failed for want of a way, never refused on width. The plan reads
the layout with the seeds standing. No game."""
import unittest

from fk.design.edit import hold, seed
from fk.router import standing as st
from fk.router.calls import _judge_for
from fk.router.options import Options
from fk.router.result import HELD, ROUTED
from tests._judgekit import asks, cat, design, judge, lay, route, standing

#: a module's own belts from its in port to its out port, the design's ports on its edges
LINE = '''
module Line<item> box (0, 0) (5, 0) {
  c = Literal<file="line.ent"> @(0, 0)
  port i: in $item @(0, 0, w)
  port o: out $item @(5, 0, e)
  net nREACH: i -> o
}
port s: in iron-plate @(0, 0, w) rate=10/s
port d: out iron-plate @(5, 0, e) rate=10/s
l = Line<item=iron-plate> @(0, 0)
net p: s -> l.i
net q: l.o -> d
'''
LINE_ENT = "".join(f"transport-belt {x},0 E\n" for x in range(6))

#: one driver, then a second one on the south edge; ``MORE`` adds it
GROWN = '''
box (0, 0) (10, 3)
port s1: in iron-plate @(0, 0, w) rate=5/s
MORE
port d: out iron-plate @(10, 0, e) rate=10/s
net n: s1 DRIVERS -> d
'''

#: two belts of one net: 30/s, two yellow belts wide (each output takes its own share)
WIDE = '''
box (0, 0) (10, 1)
port a: in iron-plate @(0, 0, w) rate=15/s
port b: in iron-plate @(0, 1, w) rate=15/s
port o1: out iron-plate @(10, 0, e) rate=15/s
port o2: out iron-plate @(10, 1, e) rate=15/s
net w any: a, b -> o1, o2
'''


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


def toolkit(layout, net):
    return [e for e in layout.route_of(net) if e.owned_by != "player"]


class PlayersBelts(unittest.TestCase):

    def test_S2_a_net_the_players_belts_carry_is_routed_with_no_new_piece_at_each_reach(self):
        for reach in ("", " reach belt", " reach lane", " balance belt", " balance lane", " any"):
            with self.subTest(reach=reach or "default"):
                d = design(LINE.replace("REACH", reach), files={"line.ent": LINE_ENT},
                           head=False)
                t = asks(d)
                from fk.router import plan_routes
                p = plan_routes(d, d.layout, t)
                r = route(d, p.layout, t, plan=p)
                (rec,) = [x for x in r.routes]
                self.assertEqual(rec.state, ROUTED, rec)
                self.assertIn("carried as it stands, nothing placed", rec.reason)
                self.assertEqual([k for k in r.layout.entities if k.startswith("~")], [])
                j = judge(d, r.layout, t, routed=r)
                self.assertTrue(j.verdict.complete, j.lines)

    def test_S2_the_loosest_reach_is_read_first_and_met_after(self):
        d = design(LINE.replace("REACH", ""), files={"line.ent": LINE_ENT}, head=False)
        t = asks(d)
        jf = _judge_for(d, standing(d), t, cat())
        self.assertEqual(jf.carried("p"), (True, True))
        cut = standing(d).with_entities(remove=["l/c/3"])
        jf = _judge_for(d, cut, t, cat())
        self.assertEqual(jf.carried("p"), (False, False))


class Held(unittest.TestCase):
    """The story's first prior fault (pass 27): a held route the player's seeds join to a new
    driver, complete as it stands, failed the route step: the plan read the layout without the
    seeds."""

    def test_S5_S2_a_held_route_the_seeds_join_to_a_new_driver_is_held_with_nothing_placed(self):
        d1 = design(GROWN.replace("MORE", "").replace("DRIVERS", ""), head=False)
        first = route(d1).layout
        self.assertTrue(toolkit(first, "n"))
        src = GROWN.replace("MORE", "port s2: in iron-plate @(5, 3, s) rate=5/s") \
                   .replace("DRIVERS", ", s2")
        d = design(src, head=False)
        d = seed(d, "n", [lay(d.layout, [f"x transport-belt 5,{y} N"]).entities["x"]
                          for y in (3, 2, 1)])
        d = hold(d, "n")
        t = asks(d)
        from fk.router import plan_routes
        standing_ = st.standing_layout(d, first)
        p = plan_routes(d, standing_, t)
        r = route(d, p.layout, t, plan=p)
        self.assertEqual(r.of("n").state, HELD, r.lines)
        self.assertIn("carried as it stands, nothing placed", r.of("n").reason)
        placed = {k for k in r.layout.entities if k.startswith("~")}
        self.assertEqual(placed - set(first.entities), {"~n/s0", "~n/s1", "~n/s2"})
        j = judge(d, r.layout, t, routed=r)
        self.assertTrue(j.verdict.complete, j.lines)


class SeededWhole(unittest.TestCase):
    """The story's second prior fault (pass 27): every standing piece of a wide net seeded was
    refused on width before any search. A seed on a piece the toolkit placed for the same net now
    takes that piece over (S7), and the seeds that carry the net are read as they stand."""

    def test_S4_S7_every_piece_seeded_is_carried_with_nothing_placed_and_no_width_refusal(self):
        from fk.corpus.rounds import ROUNDS
        d = design(WIDE, head=False)
        t = asks(d)
        first = route(d, table=t, options=ROUNDS[2])
        self.assertTrue(judge(d, first.layout, t, routed=first).verdict.complete)
        mine = toolkit(first.layout, "w")
        self.assertTrue(mine)
        d2 = seed(d, "w", mine)
        from fk.router import plan_routes
        p = plan_routes(d2, st.standing_layout(d2, first.layout), t, options=ROUNDS[2])
        r = route(d2, p.layout, t, options=ROUNDS[2], plan=p)
        self.assertEqual(r.of("w").state, ROUTED, r.lines)
        self.assertIn("by the player's seeds", r.of("w").reason)
        self.assertNotIn("width", r.of("w").reason)
        # one piece on each cell, the player's
        pieces = r.layout.route_of("w")
        self.assertEqual(len(pieces), len(mine))
        self.assertTrue(all(e.owned_by == "player" for e in pieces))
        j = judge(d2, r.layout, t, routed=r)
        self.assertTrue(j.verdict.complete, j.lines)

    def test_S7_a_seed_on_a_toolkit_piece_of_its_net_takes_it_over(self):
        from fk.corpus.rounds import ROUNDS
        d = design(WIDE, head=False)
        t = asks(d)
        first = route(d, table=t, options=ROUNDS[2]).layout
        one = toolkit(first, "w")[0]
        d2 = seed(d, "w", [one])
        placed, _found = st.apply_seeds(st.standing_layout(d2, first), d2, cat())
        at = [e for e in placed.route_of("w") if placed.xy(e) == first.xy(one)]
        self.assertEqual(len(at), 1)
        self.assertEqual(at[0].owned_by, "player")
        p = st.plan(d2, st.standing_layout(d2, first), t, Options(), None, (), cat(),
                    judge_for=lambda l: _judge_for(d2, l, t, cat()))
        self.assertEqual(p.word("w"), st.KEEP, p.nets)


if __name__ == "__main__":
    unittest.main()
