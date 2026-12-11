"""4.0.35 (fkcore.balance): the net modes (reach / balance, belt / lane), their judge over the lane
graph, and the Balancer piece (templates the router laid, a chain through one)."""
import collections
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fkcore import balance, centres, connect, expand, lanes, lang, literal, route  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402
from fkcore.elaborate import ElabError, Check, elaborate  # noqa: E402

CAT = Catalog.load()
_D = {"N": 0, "E": 4, "S": 8, "W": 12}
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "t.fk")


def ents(rows):
    out = []
    for i, r in enumerate(rows):
        name, x, y, d = r[:4]
        attrs = dict(r[4]) if len(r) > 4 else {}
        out.append(centres.Entity(f"e/{i}", name, x, y, _D[d], attrs))
    return out


def flat_of(text):
    f = lang.parse(text, HERE)
    return elaborate(f, dict(f.modules), CAT, "t")


def routed(text, bounds=(-4, -4, 80, 60)):
    flat = flat_of(text)
    lay, _notes = expand.expand_factory(flat, CAT)
    r = route.route_layout(flat, centres.enter(lay, CAT), CAT, bounds=bounds)
    rep = connect.connect(r.layout, CAT, connect.endpoints(flat), flat._port_edges)
    return flat, r, rep


def chests(n, width, mode, piece=None):
    lines = []
    for i in range(n):
        lines.append(f"d{i} = Chest<requester, item=iron-plate, rate=3/s> @(2, {2 + 3 * i})")
        lines.append(f"k{i} = Chest<provider> @(70, {2 + 3 * i})")
    ds = ", ".join(f"d{i}" for i in range(n))
    ks = ", ".join(f"k{i}" for i in range(n))
    if piece:
        lines.append(f"bal = {piece} @(24, 4)")
        lines.append(f"net plates width {width} {mode}: {ds} -> bal -> {ks}")
    else:
        lines.append(f"net plates width {width} {mode}: {ds} -> {ks}")
    return "\n".join(lines) + "\n"


def codes(rep, net="plates"):
    return [c.code for c in rep.checks if c.where == f"net {net}"]


class WordsTest(unittest.TestCase):
    def test_the_four_modes_read(self):
        """SPEC N3: the reach mode is a word the designer writes on the net; width does not change it."""
        f = lang.parse("net a reach: x -> y\nnet b reach lane: x -> y\nnet c balance: x -> y\n"
                       "net d width 8 balance lane: x -> y\nnet e: x -> y\n", "t.fk")
        got = {n.name: (n.width, n.mode, n.level) for n in f.body.nets}
        self.assertEqual(got, {"a": (1, "reach", "belt"), "b": (1, "reach", "lane"),
                               "c": (1, "balance", "belt"), "d": (8, "balance", "lane"),
                               "e": (1, None, "belt")})

    def test_any_with_a_mode_is_refused(self):
        with self.assertRaises(lang.FkSyntaxError) as cm:
            lang.parse("net a balance any: x -> y\n", "t.fk")
        self.assertIn("any relaxes reach", str(cm.exception))

    def test_a_plain_reach_belt_net_is_judged_as_before(self):
        flat = flat_of("a = Chest<requester, item=iron-plate, rate=1/s> @(0, 0)\n"
                       "b = Chest<provider> @(8, 0)\nnet p reach: a -> b\n")
        self.assertEqual(connect.endpoints(flat).modes, {})


class JudgeTest(unittest.TestCase):
    """The judge on hand-laid belts, heading east: what passes each end, per lane."""

    def split(self, rows, ins, outs):
        lg = lanes.build(ents(rows), CAT)
        return lg, balance.split_matrix(lg, [f"e/{i}" for i in ins], [f"e/{o}" for o in outs])

    def test_one_splitter_halves_each_lane_and_keeps_it(self):
        lg, m = self.split([("transport-belt", 0.5, 0.5, "E"), ("splitter", 1.5, 1.0, "E"),
                            ("transport-belt", 2.5, 0.5, "E"), ("transport-belt", 2.5, 1.5, "E")],
                           [0], [2, 3])
        self.assertAlmostEqual(m[("e/0", "L")][("e/2", "L")], 0.5)
        self.assertAlmostEqual(m[("e/0", "L")][("e/3", "L")], 0.5)
        self.assertEqual(m[("e/0", "L")][("e/2", "R")], 0.0)

    def test_the_mixer_puts_each_lane_on_both(self):
        X, Y = 0, 0
        rows = [("transport-belt", X + 0.5, Y + 0.5, "E"), ("splitter", X + 1.5, Y + 1.0, "E"),
                ("transport-belt", X + 2.5, Y + 0.5, "E"), ("transport-belt", X + 3.5, Y + 0.5, "S"),
                ("transport-belt", X + 2.5, Y + 1.5, "S"), ("transport-belt", X + 2.5, Y + 2.5, "E"),
                ("transport-belt", X + 3.5, Y + 2.5, "N"), ("transport-belt", X + 3.5, Y + 1.5, "E"),
                ("transport-belt", X + 4.5, Y + 1.5, "E")]
        _lg, m = self.split(rows, [0], [8])
        for lane in "LR":
            self.assertAlmostEqual(m[("e/0", lane)][("e/8", "L")], 0.5)
            self.assertAlmostEqual(m[("e/0", lane)][("e/8", "R")], 0.5)

    def test_a_loop_back_is_followed(self):
        # a 2-belt splitter whose second output turns back into its second input: everything
        # ends on the first output
        rows = [("transport-belt", 0.5, 0.5, "E"), ("transport-belt", 0.5, 1.5, "E"),
                ("splitter", 1.5, 1.0, "E"), ("transport-belt", 2.5, 0.5, "E"),
                ("transport-belt", 2.5, 1.5, "S"), ("transport-belt", 2.5, 2.5, "W"),
                ("transport-belt", 1.5, 2.5, "W"), ("transport-belt", 0.5, 2.5, "W"),
                ("transport-belt", -0.5, 2.5, "N"), ("transport-belt", -0.5, 1.5, "E")]
        lg = lanes.build(ents(rows), CAT)
        got = balance._spread_from(lg, {("e/0", "L"): 1.0})
        self.assertAlmostEqual(got[("e/3", "L")] + got.get(("e/3", "R"), 0.0), 1.0, places=6)


class TemplateTest(unittest.TestCase):
    def check(self, n, mix=False, small=False, tu=True):
        path = balance.template_path(n, mix, small)
        cells, _size, _o = literal.import_entities(path, "b", CAT, None, [])
        names = literal.names_of(path, cells, None)
        es = [centres.entity_in(CAT, e, e.node) for e in cells]
        lg = lanes.build(es, CAT)
        ins = [names[f"i{i}"] for i in range(n)]
        outs = [names[f"o{i}"] for i in range(n)]
        m = balance.split_matrix(lg, ins, outs)
        for i in ins:
            for a in "LR":
                belt = [sum(m[(i, a)][(o, b)] for b in "LR") for o in outs]
                for v in belt:
                    self.assertAlmostEqual(v, 1 / n, msg=f"{os.path.basename(path)} {i}{a}")
                if mix:
                    for o in outs:
                        for b in "LR":
                            self.assertAlmostEqual(m[(i, a)][(o, b)], 1 / (2 * n))
        if tu:
            ok, short = balance.unlimited(lg, ins, outs)
            self.assertEqual(ok, not small or n == 2, (os.path.basename(path), short[:2]))
        conn = connect.connect(es, CAT)
        self.assertEqual([c for c in conn.checks if c.code.startswith("ug-")], [])

    def test_every_template_is_balanced(self):
        for n in balance.SIZES:
            for mix in (False, True):
                for small in ((False,) if n == 2 else (False, True)):
                    with self.subTest(n=n, mix=mix, small=small):
                        self.check(n, mix, small, tu=n <= 4)

    def test_a_faster_tier_renames_the_belts(self):
        path = balance.template_path(4, tier="red")
        with open(path, encoding="utf-8") as fh:
            words = {line.split()[0] for line in fh if line[:1].isalpha() and " " in line}
        words.discard("positions")
        self.assertEqual(words, {"fast-transport-belt", "fast-underground-belt", "fast-splitter"})

    def test_sizes_and_words_are_checked(self):
        with self.assertRaises(ElabError) as cm:
            flat_of("bal = Balancer<belts=3> @(0, 0)\n")
        self.assertIn("2, 4, 8 belts", str(cm.exception))
        with self.assertRaises(ElabError) as cm:
            flat_of("bal = Balancer<belts=4, wide> @(0, 0)\n")
        self.assertIn("not wide", str(cm.exception))


class PieceTest(unittest.TestCase):
    def test_a_chain_through_a_balancer_balances(self):
        flat, r, rep = routed(chests(8, 8, "balance", "Balancer<belts=4>"))
        self.assertEqual(r.failed, {})
        self.assertEqual(sorted(r.routed), ["plates", "plates@bal.o0", "plates@bal.o1",
                                            "plates@bal.o2", "plates@bal.o3"])
        self.assertEqual([str(c) for c in rep.checks], [])
        # each output drives a quarter of what the drivers make (the rate model's pass-through)
        ends = flat.literal_names["bal"]
        for k in range(4):
            self.assertAlmostEqual(flat.machines[ends[f"o{k}"]].makes["iron-plate"], 6.0)

    def test_an_output_net_is_one_belt_past_its_consumers(self):
        # review 12-07: an output net of two consumers was laid with a splitter after the
        # first consumer's hand (1/8 against 3/8), and with no splitter, its last belt cut back
        # to point into its own trunk (a ring the judge counted 4003/8 round)
        flat, r, rep = routed(chests(8, 8, "balance", "Balancer<belts=4>"))
        outs = [ln for ln in r.lines if ln.startswith("routed") and "@bal.o" in ln]
        self.assertEqual(len(outs), 4)
        self.assertTrue(all(" 0 splitters" in ln for ln in outs), outs)
        lg = lanes.build(r.layout, CAT)
        _rank, comp = balance._order(lg)
        sizes = collections.Counter(comp.values())
        self.assertEqual(max(sizes.values()), 1, "a loop in the lane graph")

    def test_a_ribbon_alone_neither_reaches_nor_balances(self):
        _flat, r, rep = routed(chests(4, 4, "balance"))
        self.assertEqual(r.failed, {})
        self.assertEqual(codes(rep), ["unreached", "unbalanced"])
        text = next(str(c) for c in rep.checks if c.code == "unbalanced")
        self.assertIn("A Balancer piece in its chain lays an even split", text)

    def test_lanes_need_the_mixer(self):
        _flat, _r, rep = routed(chests(8, 8, "balance lane", "Balancer<belts=4>"))
        self.assertEqual(codes(rep), ["unbalanced", "one-lane"])
        _flat, r, rep = routed(chests(8, 8, "balance lane", "Balancer<belts=4, mix>"))
        self.assertEqual(r.failed, {})
        self.assertEqual([str(c) for c in rep.checks], [])

    def test_fewer_consumers_than_outputs_leaves_a_spare(self):
        flat = flat_of(chests(4, 8, "balance", "Balancer<belts=4>").replace(", k3 ", " ")
                       .replace(", k3\n", "\n"))
        self.assertIn("balancer-spare", [c.code for c in flat.checks])
        self.assertNotIn("plates@bal.o3", flat.nets)

    def test_no_branch_lines_through_a_balancer(self):
        text = chests(4, 8, "balance", "Balancer<belts=4>") + "    bal.o0 -> k0\n"
        with self.assertRaises(ElabError):
            flat_of(text)


if __name__ == "__main__":
    unittest.main()
