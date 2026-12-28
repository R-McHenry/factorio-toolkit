"""Sushi nets, buffers, set names and quality names (SPEC part 4 N7-N13, part 6 J8, part 17
M32-M35).

Designs are written inline and elaborated from a temporary folder; the library's Buffer
(buffer.fk) and machines are imported by name. The routed cases route one small design.
"""
import os
import tempfile
import unittest

from fk.asks import step as asks_step
from fk.asks import nominal
from fk.design import elaborate
from fk.facts import sets
from fk.facts.catalog import Catalog
from fk.lang.parser import FkSyntaxError, parse
from fk.lang.unparse import text_of

_CAT = []


def setUpModule():
    """F2: these tests read inserter hands, so the force is stated (research none)."""
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


def cat():
    if not _CAT:
        _CAT.append(Catalog.load())
    return _CAT[0]


def compile(src):
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "t.fk")
        with open(p, "w", encoding="utf-8") as f:
            f.write(src)
        return elaborate(p, catalog=cat())


def codes(design, code):
    return [f for f in design.findings if f.code == code]


HEAD = '''
import Chest, Assembler, Furnace from "machines.fk"
import Buffer from "buffer.fk"
module Source<item> box (0, 0) (0, 0) {
  c = Chest<entity=requester-chest> @(0, 0)
  port take: out $item @cells (0, 0)
}
module Mixed box (0, 0) (0, 0) {
  c = Chest<entity=requester-chest> @(0, 0)
  port take: out iron-gear-wheel, iron-plate @cells (0, 0)
}
module Paired box (0, 0) (0, 0) {
  c = Chest<entity=requester-chest> @(0, 0)
  port take_g, take_p: out iron-gear-wheel | iron-plate @(0, 0, e)
}
g = Source<item=iron-gear-wheel> @(0, 0)
p = Source<item=iron-plate> @(0, 2)
a1 = Assembler<recipe=transport-belt> @(8, -3)
a2 = Assembler<recipe=transport-belt> @(12, -3)
'''

SUSHI = HEAD + '''
end = Buffer @(18, 1)
net mix limited "requesters hold 50": g.take, p.take -> a1.feed, a2.feed, end.fill
'''


def route_and_judge(d):
    from fk.judge import calls as judge
    from fk.router import Options
    from fk.router import calls as router
    from fk.router.standing import standing_layout
    t = asks_step.asks(d, catalog=cat())
    r = router.route(d, standing_layout(d), t, catalog=cat())
    return t, r, judge.judge(d, r.layout, t, routed=r, options=Options(), catalog=cat())


class Language(unittest.TestCase):
    def test_N8_limited_keeps_its_text(self):
        f = parse('net s limited "chests hold 50": a.out -> b.in\n')
        self.assertEqual(f.top.body[0].limit, "chests hold 50")
        self.assertTrue(f.top.body[0].limited)
        bare = parse('net s limited: a.out -> b.in\n').top.body[0]
        self.assertTrue(bare.limited)
        self.assertIsNone(bare.limit)

    def test_M32_module_buffer_parses_and_round_trips(self):
        for src in ("module B buffer {\n}\n", "module B<x = 1> buffer box (0, 0) (0, 0) {\n}\n",
                    "module B box (0, 0) (0, 0) buffer {\n}\n"):
            f = parse(src)
            self.assertTrue(f.modules[0].buffer, src)
            self.assertEqual(parse(text_of(f)), f)
        self.assertFalse(parse("module B {\n}\n").modules[0].buffer)

    def test_N12_set_names_parse_in_a_port_list(self):
        f = parse("module B {\n  port f: in all@rare..legendary, fuel chemical@rare | fuel @w\n"
                  "  port g: in all, all@normal @w\n}\n")
        lanes = [[i.text for i in lane] for lane in f.modules[0].body[0].items]
        self.assertEqual(lanes, [["all@rare..legendary", "fuel chemical@rare"], ["fuel"]])
        self.assertEqual([i.text for i in f.modules[0].body[1].items[0]], ["all", "all@normal"])
        self.assertEqual(parse(text_of(f)), f)
        with self.assertRaises(FkSyntaxError):
            parse("module B {\n  port f: in all@legendary..rare @w\n}\n")

    def test_M35_a_quality_is_part_of_the_item_name(self):
        f = parse("module B {\n  port f: in iron-plate@rare, iron-plate@normal @w\n}\n")
        self.assertEqual([i.text for i in f.modules[0].body[0].items[0]],
                         ["iron-plate@rare", "iron-plate"])


class SetNames(unittest.TestCase):
    def test_N12_set_names_and_their_qualities(self):
        self.assertEqual(sets.parse("all"), ("all", None, None))
        self.assertEqual(sets.parse("fuel chemical@rare"), ("fuel", "chemical", ("rare",)))
        self.assertEqual(sets.parse("all@rare..legendary"),
                         ("all", None, ("rare", "epic", "legendary")))
        for bad in ("all@nothing", "all@legendary..rare", "all chemical"):
            with self.assertRaises(ValueError):
                sets.parse(bad)

    def test_N13_a_set_name_covers_items_by_name_and_quality(self):
        c = cat()
        self.assertTrue(sets.covers("all", "iron-plate", c))
        self.assertTrue(sets.covers("all", "iron-plate@rare", c))      # confirmed by the owner
        self.assertTrue(sets.covers("all@normal", "iron-plate", c))
        self.assertFalse(sets.covers("all@normal", "iron-plate@rare", c))
        self.assertFalse(sets.covers("all", "water", c))
        self.assertTrue(sets.covers("fuel", "coal") and sets.covers("fuel", "wood"))
        self.assertFalse(sets.covers("fuel", "iron-ore"))
        self.assertTrue(sets.covers("fuel chemical@rare", "coal@rare"))
        self.assertFalse(sets.covers("fuel chemical@rare", "coal"))
        self.assertFalse(sets.covers("fuel nuclear", "coal"))
        self.assertIn("wood", sets.expand("fuel chemical"))

    def test_M35_an_item_at_another_quality_is_another_item(self):
        self.assertFalse(sets.covers("iron-plate", "iron-plate@rare"))
        self.assertTrue(sets.covers("iron-plate@normal", "iron-plate"))


class Sushi(unittest.TestCase):
    def test_N7_a_net_with_two_items_on_a_lane_is_sushi(self):
        d = compile(SUSHI)
        self.assertTrue(d.nets["mix"].sushi)
        one = compile(HEAD + "k = Chest @(18, 1)\nnet plates: p.take -> k.fill\n")
        self.assertFalse(one.nets["plates"].sushi)

    def test_N7_items_split_by_a_bar_are_one_lane_each_and_not_sushi(self):
        """N7, G14 (pass 37): a belt's two lanes are two ports, so its two nets are two nets,
        neither sushi."""
        d = compile(HEAD + "m = Paired @(0, 5)\nk = Chest @(18, 1)\n"
                  "module In box (0, 0) (0, 0) {\n  c = Chest @(0, 0)\n"
                  "  port fill_g, fill_p: in iron-gear-wheel | iron-plate @(0, 0, w)\n}\n"
                  "b = In @(9, 5)\nnet two: m.take_g -> b.fill_g\nnet too: m.take_p -> b.fill_p\n")
        self.assertFalse(d.nets["two"].sushi or d.nets["too"].sushi)
        self.assertNotEqual(d.nets["two"].joined, d.nets["too"].joined)
        mixed = compile(HEAD + "m = Mixed @(0, 5)\nend = Buffer @(18, 1)\n"
                      'net mix limited "x": m.take -> end.fill\n')
        self.assertTrue(mixed.nets["mix"].sushi)

    def test_N8_a_sushi_net_without_limited_is_a_finding(self):
        d = compile(SUSHI.replace(' limited "requesters hold 50"', ""))
        got = codes(d, "unlimited")
        self.assertEqual([f.where for f in got], ["mix"])
        self.assertIn("so it fills", got[0].msg)
        self.assertFalse(codes(compile(SUSHI), "unlimited"))

    def test_N8_a_bare_limited_on_a_sushi_net_is_an_error_and_optional_elsewhere(self):
        d = compile(SUSHI.replace(' limited "requesters hold 50"', " limited"))
        self.assertEqual([f.where for f in codes(d, "limited-text")], ["mix"])
        one = compile(HEAD + "k = Chest @(18, 1)\nnet plates limited: p.take -> k.fill\n")
        self.assertFalse(codes(one, "limited-text") + codes(one, "unlimited"))

    def test_N9_an_end_that_is_no_buffer_names_the_items_with_nowhere_to_go(self):
        d = compile(SUSHI.replace("end = Buffer @(18, 1)", "end = Chest @(18, 1)"))
        got = codes(d, "sushi-end")
        self.assertEqual(len(got), 1)
        self.assertIn("iron-gear-wheel, iron-plate", got[0].msg)
        self.assertFalse(codes(compile(SUSHI), "sushi-end"))

    def test_N9_N13_a_buffer_that_does_not_take_every_item(self):
        src = HEAD + '''
module RareBox buffer box (0, 0) (0, 0) {
  m = Literal<file="ents/single.ent", entity=steel-chest> @(0, 0)
  port fill: in all@rare @cells (0, 0)
  port read: wire m.circuit
}
r = Source<item=iron-plate@rare> @(0, 6)
end = RareBox @(10, 6)
net rare limited "x": r.take, g.take -> end.fill
'''
        got = codes(compile(src), "sushi-end")
        self.assertEqual(len(got), 1)
        self.assertIn("iron-gear-wheel has nowhere", got[0].msg)
        clean = compile(src.replace("r.take, g.take", "r.take, rr.take")
                      .replace("end = RareBox", "rr = Source<item=iron-gear-wheel@rare> @(0, 8)"
                               "\nend = RareBox"))
        self.assertFalse(codes(clean, "sushi-end"))

    def test_N9_a_consumer_at_a_modules_edge_port_is_not_an_end(self):
        # the owner (2026-12-13): the end is read on the flattened topology, where hands pull
        # from the belt's end into a machine; at an edge port the belt goes on into the module
        src = HEAD + ("module In box (0, 0) (0, 0) {\n  c = Chest @(0, 0)\n"
                      "  port fill: in iron-gear-wheel, iron-plate @(0, 0, w)\n}\n"
                      "b = In @(18, 1)\n"
                      'net mix limited "x": g.take, p.take -> a1.feed, b.fill\n')
        d = compile(src)
        self.assertTrue(d.nets["mix"].sushi)
        self.assertFalse(codes(d, "sushi-end"))

    def test_N9_routed_a_belt_ending_at_a_hand_into_a_machine_is_a_finding(self):
        # N9 on the flat design: the judge reads where the routed belt ends (E1)
        d = compile(SUSHI.replace("end = Buffer @(18, 1)\n", "").replace(", end.fill", ""))
        _t, _r, j = route_and_judge(d)
        got = [f for f in j.findings if f.code == "sushi-end"]
        self.assertEqual(len(got), 1, j.findings)
        self.assertIn("no buffer", got[0].msg)
        self.assertTrue(j.verdict.complete)             # a finding, not a verdict (J1)
        _t, _r, j2 = route_and_judge(compile(SUSHI))
        self.assertFalse([f for f in j2.findings if f.code == "sushi-end"], j2.findings)

    def test_N7_a_net_with_no_stated_lanes_is_one_lane(self):
        # confirmed by the owner: g and p each give one item, no `|`: one mixed lane, sushi
        d = compile(SUSHI)
        self.assertTrue(all(len(d.ports[c.port].items) <= 1 for c in d.nets["mix"].connections))
        self.assertTrue(d.nets["mix"].sushi)

    def test_N9_a_mid_belt_consumer_need_not_be_a_buffer(self):
        # a1 and a2 take from the belt by hand (cell ports): only the end must be a buffer
        self.assertFalse(codes(compile(SUSHI), "sushi-end"))

    def test_N10_a_sushi_nets_rates_are_not_asked(self):
        t = asks_step.asks(compile(SUSHI), catalog=cat())
        self.assertTrue(all(r.figure == 0.0 and r.source == "joining" for r in t.rows_of("mix")))
        self.assertEqual(t.net("mix").total, 0.0)
        self.assertTrue(any("joining only" in ln and 'limited "requesters hold 50"' in ln
                            for ln in t.lines))

    def test_N10_a_burner_on_mixed_fuel_is_a_consumer_of_each_fuel_with_no_rate(self):
        src = HEAD.replace("a1 = Assembler", "#").replace("a2 = Assembler", "#") + '''
o = Source<item=iron-ore> @(0, 4)
w = Source<item=wood> @(0, 6)
c = Source<item=coal> @(0, 8)
f1 = Furnace<recipe=iron-plate, fuel=fuel> @(6, -2)
end = Buffer @(18, 1)
net mix limited "requesters hold 50": o.take, w.take, c.take -> f1.feed, end.fill
'''
        d = compile(src)
        self.assertTrue(d.nets["mix"].sushi)
        feed = next(c for c in d.nets["mix"].connections if c.port == "f1.feed")
        self.assertEqual(set(feed.items), {"iron-ore", "coal", "wood"})
        self.assertIn("fuel chemical", d.ports["f1.feed"].items[0])     # as written (N13)
        e = d.layout.entities["f1/m/m"]
        rates = nominal.machine_rates(d.layout, e, cat())
        self.assertNotIn("coal", rates)
        self.assertLess(rates["iron-ore"], 0)
        coal = e.with_attrs(fuel="coal")
        self.assertAlmostEqual(-nominal.machine_rates(d.layout, coal, cat())["coal"], 0.0225)
        with self.assertRaises(ValueError):                 # no fuel: stops, listing them
            nominal.machine_rates(d.layout, e.with_attrs(fuel=""), cat())
        with self.assertRaises(ValueError):
            nominal.machine_rates(d.layout, e.with_attrs(fuel="fuel nuclear"), cat())

    def test_N10_N8_routed_the_judge_owes_joining_only_and_says_so(self):
        d = compile(SUSHI)
        _t, r, j = route_and_judge(d)
        jn = j.of("mix")
        self.assertTrue(jn.connected and jn.met and jn.sushi, j.lines)
        line = next(ln for ln in j.lines if ln.startswith("net mix"))
        self.assertIn("joining only", line)
        self.assertIn('limited "requesters hold 50"', line)
        self.assertTrue(j.verdict.complete)

    def test_N10_an_item_no_consumer_takes_is_not_joined(self):
        from fk.judge import reach
        from fk.judge.flat import FlatConn, FlatNet
        fn = FlatNet("n", ("n",), (FlatConn("n", "a.out", "driver", ("x",)),
                                   FlatConn("n", "b.in", "consumer", ("y",))),
                     None, 0.0, sushi=True)

        class LG:
            canon = {}

        import fk.judge.lanes as lanes
        old = lanes.nodes_of, lanes.reach, lanes.usable
        try:
            lanes.nodes_of = lambda lg, c: ((c.port, ""),)
            lanes.reach = lambda lg, start, ok=None: set(start)
            lanes.usable = lambda lg, net: set()
            ok, missing = reach.connected(LG(), fn)
        finally:
            lanes.nodes_of, lanes.reach, lanes.usable = old
        self.assertFalse(ok)
        self.assertEqual(missing, [("a.out", "*", "no consumer takes x")])

    def test_N11_a_loop_is_judged_from_the_buffers_out_port_to_its_in_port(self):
        d = compile(SUSHI.replace("g.take, p.take ->", "g.take, p.take, end.take ->"))
        self.assertEqual(len(d.nets), 1)
        roles = {c.port: c.role for c in d.nets["mix"].connections}
        self.assertEqual((roles["end.take"], roles["end.fill"]), ("driver", "consumer"))
        self.assertFalse(codes(d, "sushi-end"))
        _t, _r, j = route_and_judge(d)
        self.assertTrue(j.of("mix").connected, j.lines)


class Buffers(unittest.TestCase):
    INSIDE = HEAD + '''
module Store buffer box (0, 0) (1, 0) {
  m = Literal<file="ents/single.ent", entity=iron-chest> @(1, 0)
  port fill: in iron-plate @(0, 0, w)
  port hold: in @cells (1, 0)
  port read: wire m.circuit
  net inside: fill -> hold
}
s = Store @(10, 8)
net feed: p.take -> s.fill
'''

    def test_M32_the_flow_is_cut_at_a_buffers_ports(self):
        d = compile(self.INSIDE)
        self.assertEqual(d.buffer_of("s.fill"), "s")
        self.assertIsNone(d.buffer_of("p.take"))
        self.assertEqual(d.nets["feed"].joined, "feed")
        self.assertEqual(d.nets["s/inside"].joined, "s/inside")

    def test_M33_a_buffer_without_a_wire_port_is_an_error(self):
        d = compile(self.INSIDE.replace("  port read: wire m.circuit\n", ""))
        got = codes(d, "buffer-wire")
        self.assertEqual([f.where for f in got], ["s"])
        self.assertFalse(got[0].warning)
        self.assertFalse(codes(compile(self.INSIDE), "buffer-wire"))

    def test_M34_no_ask_passes_through_a_buffer(self):
        t = asks_step.asks(compile(self.INSIDE), catalog=cat())
        # outside: the buffer's in port is a sink with no rate of its own, so the lone sink is
        # owed the source's supply; inside, its in port is a supply with no rate
        feed = t.of("feed", "s.fill")
        self.assertIsNone(feed.own)
        inside = t.net("s/inside")
        self.assertIsNone(inside.supply)
        plain = asks_step.asks(compile(self.INSIDE.replace(" buffer box", " box")
                                     .replace("  port read: wire m.circuit\n", "")),
                               catalog=cat())
        self.assertEqual(plain.net("s/inside").supply, plain.net("feed").supply)

    def test_M35_asks_read_a_machines_rate_by_the_items_full_name(self):
        d = compile(HEAD + "k = Chest @(18, 1)\nnet belts: a1.take -> k.fill\n")
        t = asks_step.asks(d, catalog=cat())
        self.assertGreater(t.of("belts", "a1.take").figure, 0)
        e = d.layout.entities["a1/m/m"].with_attrs(recipe="transport-belt@rare")
        rates = nominal.machine_rates(d.layout, e, cat())
        self.assertIn("transport-belt@rare", rates)
        self.assertNotIn("transport-belt", rates)


class Circuits(unittest.TestCase):
    def test_J8_the_judge_reads_no_circuit(self):
        """J8: no name the judge's code uses (a module, an attribute, a variable) is a wire, a
        signal, a circuit or a condition: a limit, a condition or a signal never changes a
        verdict. ``unwired`` alone looks whether a wire is there (J12), a warning; that it
        changes no verdict is ``tests/test_judge_unwired.py``."""
        import ast
        import fk.judge as judge
        root = os.path.dirname(judge.__file__)
        for name in sorted(os.listdir(root)):
            if not name.endswith(".py") or name == "unwired.py":
                continue
            with open(os.path.join(root, name), encoding="utf-8") as f:
                tree = ast.parse(f.read())
            names = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Name):
                    names.add(node.id)
                elif isinstance(node, ast.Attribute):
                    names.add(node.attr)
                elif isinstance(node, (ast.Import, ast.ImportFrom)):
                    names |= {a.name for a in node.names} | {getattr(node, "module", "") or ""}
            for n in names - ({"unwired", "unwiredmod"} if name == "calls.py" else set()):
                for word in ("circuit", "signal", "wire", "control", "condition"):
                    self.assertNotIn(word, n.lower(), f"{name} uses {n}")

if __name__ == "__main__":
    unittest.main()
