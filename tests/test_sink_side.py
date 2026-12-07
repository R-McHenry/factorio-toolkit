"""The finish, W5: the sink side of a 1x1 end is the lane search's alone.

A chest's hands are one of its hand options, laid a leg at a time (step 2.3). Round a 1x1 chest
the belt goes on past the hand it has (a wrap, a tunnel under the chest); where it cannot, each
hand still lacking gets a splitter's branch of its own, kept only where the branch carries the
hand's share (``lanesearch._thin``, flow per branch by ``_hand_flows``). The old engine is no
longer asked beside the lane search for such a net (``route._lane_later`` and the compare of the
two plans are gone), and the options forced one at a time after a short search are gone too
(``route.FAR_TRIES``)."""
import os
import unittest
from unittest import mock

from fkcore import avail, expand, lang, lanephys, route
from fkcore import lanesearch as ls
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate
from fkcore.handopts import Option
from fkcore.steiner import Grid

CAT = Catalog.load()
A = 1
RATES = {"fast-inserter": 2.5}
PRICES = {"fast-inserter": 2.0}
EXAMPLES = os.path.join(os.path.dirname(__file__), "..", "agent", "docs", "examples")

#: a chest fed from the west whose belt can go no further: a wall on either side of the belt's
#: last tile and a row of walls east of the chest (no way round, no tunnel under it)
BOXED = """
src = Chest<requester, item=iron-plate, rate=RATE/s> @(1, 5)
dst = Chest<provider> @(15, 5)
w0 = Chest<storage> @(13, 4)
w1 = Chest<storage> @(13, 6)
""" + "".join(f"e{i} = Chest<storage> @({x}, 5)\n" for i, x in enumerate(range(16, 21))) + """
net a: src -> dst
"""
#: the same chest with only the two walls beside the belt: the way on is a tunnel under it
TUNNEL = "\n".join(l for l in BOXED.splitlines() if not l.startswith("e"))
#: three chests into one (the bench's many_to_one): 6/s, three hands round the sink
THREE = """
s1  = Chest<requester, item=iron-plate, rate=2/s> @(0, 0)
s2  = Chest<requester, item=iron-plate, rate=2/s> @(0, 6)
s3  = Chest<requester, item=iron-plate, rate=2/s> @(0, 12)
dst = Chest<provider> @(14, 6)
net a: s1, s2, s3 -> dst
"""


def routed(text, **kw):
    f = lang.parse(text, "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    lay, _notes = expand.expand_factory(flat, CAT)
    return flat, route.route_layout(flat, lay, CAT, **kw)


def laid(r, net):
    """{belts, undergrounds, splitters, inserters} of ``net``'s carriers."""
    out = {"belts": 0, "undergrounds": 0, "splitters": 0, "inserters": 0}
    for e in r.layout.entities.values():
        if e.owner == "~" + net:
            out["inserters" if "inserter" in e.name else "undergrounds" if "underground" in e.name
                else "splitters" if "splitter" in e.name else "belts"] += 1
    return out


def hands_at(r, net, chest):
    """How many of ``net``'s inserters stand beside the 1x1 ``chest``."""
    c = next(e for e in r.layout.entities.values() if e.key == chest)
    return sum(1 for e in r.layout.entities.values()
               if e.owner == "~" + net and "inserter" in e.name
               and abs(e.x - c.x) + abs(e.y - c.y) == 1)


def line(r, net):
    return next(l for l in r.lines if l.split(":")[0].split()[-1] == net)


class _Fresh(unittest.TestCase):
    def setUp(self):
        saved = avail._snapshot
        avail.install(None)
        self.addCleanup(setattr, avail, "_snapshot", saved)


class OneEngineTest(_Fresh):
    def test_the_bridge_names_are_gone(self):
        for name in ("_lane_later", "_plan_price", "_hands_in", "_one_tile", "FAR_TRIES"):
            self.assertFalse(hasattr(route, name), name)

    def test_the_switch_is_gone(self):
        # FK_LANE_LATER was read by ``_lane_later`` alone
        root = os.path.join(os.path.dirname(__file__), "..", "fkcore")
        for fn in os.listdir(root):
            if fn.endswith(".py"):
                with open(os.path.join(root, fn), encoding="utf-8") as fh:
                    self.assertNotIn("FK_LANE_LATER", fh.read(), fn)

    def test_k_hands_on_a_chest_are_the_lane_searchs(self):
        # 6/s into one chest: three hands, by a belt that wraps it; no other engine is asked
        asked = []
        with mock.patch.object(route, "_hub_search", side_effect=lambda *a, **k: asked.append(
                "hub") or (None, "not asked")), \
                mock.patch.object(route, "_tree_job", side_effect=lambda *a, **k: asked.append(
                    "tree") or (None, "not asked")):
            _flat, r = routed(THREE)
        self.assertEqual(r.failed, {})
        self.assertEqual(asked, [])
        self.assertIn("lane search", line(r, "a"))
        self.assertEqual(hands_at(r, "a", "dst/c0"), 3)
        self.assertEqual(laid(r, "a")["splitters"], 0)
        self.assertNotIn("short:", line(r, "a"))


class RoundTheChestTest(_Fresh):
    def test_the_belt_goes_on_under_the_chest(self):
        # the way round is walled off on both sides: the second hand picks from the far side
        # of a tunnel under the chest
        _flat, r = routed(TUNNEL.replace("RATE", "5"))
        self.assertEqual(r.failed, {})
        got = laid(r, "a")
        self.assertEqual(hands_at(r, "a", "dst/c0"), 2)
        self.assertEqual((got["splitters"], got["undergrounds"]), (0, 2))
        self.assertNotIn("short:", line(r, "a"))

    def test_where_it_cannot_a_hand_gets_a_branch_of_its_own(self):
        # no way on at all: the second hand's belt is a splitter's branch
        _flat, r = routed(BOXED.replace("RATE", "5"))
        self.assertEqual(r.failed, {})
        self.assertEqual(hands_at(r, "a", "dst/c0"), 2)
        self.assertEqual(laid(r, "a")["splitters"], 1)
        self.assertNotIn("short:", line(r, "a"))

    def test_and_the_branch_wraps_in_its_turn(self):
        # 7.5/s is three hands: the branch serves the north side and goes on to the south one
        _flat, r = routed(BOXED.replace("RATE", "7.5"))
        self.assertEqual(r.failed, {})
        self.assertEqual(hands_at(r, "a", "dst/c0"), 3)
        self.assertEqual(laid(r, "a")["splitters"], 1)
        self.assertNotIn("dst/c0 gets", line(r, "a"))


def _grid(occ):
    return Grid(set(occ), (), {0: set(), 1: set()})


def _opt(n):
    return Option((("fast-inserter", n),), 2.5 * n, 2.0 * n)


def _job(hands, flow=4.0):
    """A chest putting 4/s on a belt that runs to a belt end of the net (which takes whatever
    comes), past a 1x1 chest asking ``flow`` by ``hands`` fast hands."""
    put = ls.Put([_opt(1)], PRICES, RATES, 4.0)
    goals = [ls.Fixed("g0", (20, 5), 1, (ls.ANY, ls.ANY), nets={A}),
             ls.Tap("c", (10, 3, 11, 4), {A}, options=[_opt(hands)], prices=PRICES, rates=RATES,
                    flow=flow)]
    return ls.LaneJob(["a"], {}, {A: [("s", (0, 5, 1, 6))]}, goals, hands=("fast-inserter",),
                      no_stub=True, puts={"s": put}, cap=7.5)


#: the source chest, the tapped chest and a wall under the belt's row
OCC = {(0, 5), (10, 3)} | {(x, 6) for x in range(2, 21)}


class BranchShareTest(unittest.TestCase):
    """A splitter's branch is kept only where it carries its hands' share."""

    def setUp(self):
        self.one = _job(1)
        res = ls.route(_grid(OCC), self.one)
        self.assertEqual(res.problems, [])
        self.tree = res.trees[A]

    def fill(self, job):
        log = []
        tree = ls._fill(self.tree.copy(), 1, job, A, {}, {}, None, lanephys.table(), 60000,
                        log, False)
        return tree, log

    def test_the_flow_down_a_tree(self):
        # one hand on the way to the belt end: it gets its 2.5/s of the 4/s first
        got, want = ls._hand_flows(self.tree, self.one)
        self.assertEqual((got, want), ({"c": 2.5}, {"c": 2.5}))

    def test_a_branch_ahead_of_the_first_hand_carries_the_share(self):
        # two hands for 4/s. A splitter after the first hand halves the 1.5/s it leaves
        # between the branch and the belt end (0.75/s of the 1.5/s the second hand asks): too
        # thin. One ahead of the first hand gives each branch 2/s: laid
        two = _job(2)
        tree, log = self.fill(two)
        self.assertEqual(two.goals[1].have(tree), {"fast-inserter": 2})
        self.assertNotIn(1, tree.short)
        got, want = ls._hand_flows(tree, two)
        self.assertAlmostEqual(got["c"], 4.0)
        self.assertAlmostEqual(want["c"], 4.0)
        self.assertEqual(sum(1 for mv in tree.succ.values() if mv[0] == "split"), 1)

    def test_a_thin_branch_is_not_laid_and_the_tree_says_so(self):
        two = _job(2)
        with mock.patch.object(ls, "SPLIT_TRIES", 1):
            tree, log = self.fill(two)
        self.assertEqual(two.goals[1].have(tree), {"fast-inserter": 1})
        self.assertEqual(sum(1 for mv in tree.succ.values() if mv[0] == "split"), 0)
        gain, ask, lose = tree.short[1]["thin"]
        self.assertLess(gain, ask)
        self.assertAlmostEqual(ask, 1.5)
        self.assertEqual(lose, [])
        self.assertIn("a splitter's branch would carry", log[-1])

    def test_the_line_says_it(self):
        two = _job(2)
        with mock.patch.object(ls, "SPLIT_TRIES", 1):
            tree, _log = self.fill(two)
        text = route._short_lines(None, two, tree, None)[0]
        self.assertIn("c gets 2.50/s of 4.00/s by 1 fast-inserter; 2 fast-inserter would meet "
                      "it", text)
        self.assertIn("a splitter's branch to one more hand would carry", text)
        self.assertIn("of the 1.50/s it asks", text)

    def test_a_tap_with_a_plain_count_is_not_judged(self):
        # a pair's or a wide net's tap (no options, no rates): nothing to count by
        job = _job(1)
        job.goals[1] = ls.Tap("c", (10, 3, 11, 4), {A}, k=1)
        res = ls.route(_grid(OCC), job)
        self.assertEqual(res.problems, [])
        self.assertIsNone(ls._hand_flows(res.trees[A], job))
        self.assertIsNone(ls._thin(res.trees[A], res.trees[A], "c", job))

    def test_a_splitter_gives_an_output_what_the_other_leaves(self):
        # both outputs feed hands of one chest and nothing else: 5/s for two hands of 2.5/s
        # arrives in full however the splitter stands (the BOXED chest, as a job)
        _flat, r = routed(BOXED.replace("RATE", "5"))
        self.assertNotIn("short:", line(r, "a"))


class SecondDropTest(_Fresh):
    def test_a_second_hand_turns_into_the_first_ones_belt(self):
        # plastic-cell's fuel: a chest two tiles under a port, 4/s by two hands. The first
        # drops onto the one belt into the port; the second's belt comes round and turns into
        # that belt (nothing behind it but the hand: a curve), where the old engine was asked
        with open(os.path.join(EXAMPLES, "plastic-cell.fk"), encoding="utf-8") as fh:
            _flat, r = routed(fh.read())
        self.assertEqual(r.failed, {})
        self.assertIn("lane search", line(r, "fuel"))
        self.assertEqual(laid(r, "fuel")["inserters"], 2)
        self.assertNotIn("short:", line(r, "fuel"))


class DriverLineTest(_Fresh):
    def test_a_driver_left_short_names_what_holds_its_rings(self):
        # bus4ribs' feed chest stands on the plot's west edge: three of its four sides take a
        # hand, and the line says where the fourth went
        with open(os.path.join(EXAMPLES, "bus4ribs.fk"), encoding="utf-8") as fh:
            _flat, r = routed(fh.read(), bounds=(0, 0, 100, 40))
        text = line(r, "in1")
        self.assertIn("short: feed/c0 puts on 7.50/s of 8.00/s by 3 fast-inserter; "
                      "4 fast-inserter would meet it; blocked: the next hand has no way out; "
                      "of its 4 near tiles 3 by this net's own belt and hands, 1 outside the "
                      "unit's frame", text)


if __name__ == "__main__":
    unittest.main()
