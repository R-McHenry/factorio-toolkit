"""Circuits (SPEC part 19: Y1-Y13).

Signals and wires are checked through ``fk.design.elaborate`` on small sources written in a
temporary folder, and through the ``fk.circuits`` modules themselves; the wire step and the
copper wires run on layouts built directly with ``fk.layout``.
"""
import ast
import json
import os
import tempfile
import unittest
from types import SimpleNamespace

from fk.circuits import signals as SG, settings as ST, wires as WI, copper as CU
from fk.circuits.lay import lay_wires
from fk.design import elaborate, WireNet, WireEnd
from fk.facts.catalog import Catalog
from fk.geom import Node
from fk.geom import reach as R
from fk.covers import areas as A
from fk.lang import syntax as S
from fk.layout import Layout, WireRec
from fk.report import Misuse
from tests._marks import xfail

CAT = Catalog.load()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PAIR_ENT = """\
a: constant-combinator 0,0
b: small-lamp 3,0
d: decider-combinator 6,0
"""

GOOD = """\
signal x
signal y = signal-Y
module Pair box (0, -1) (7, 1) {
  c = Literal<file="pair.ent"> @(0, 0)
  wire w red: a.out -> b.in
  wire v green: a.out, d.out -> d.in
  set d: decider_conditions = {conditions: [{first_signal: x, comparator: ">", constant: 3}]}
  set a: never_seen_field = {deep: [y, 7, "text"], flag: true}
  port ctl: wire b.in
}
p = Pair @(0, 0)
q = Pair @(20, 0)
"""

CLASH = """\
signal y = signal-Y
signal z = signal-Y
signal k
module One box (0, -1) (7, 1) {
  c = Literal<file="pair.ent"> @(0, 0)
  wire w red: a.out -> b.in
  wire u red: a.out -> d.in
}
p = One @(0, 0)
"""

THROUGH_PORTS = """\
module Pair box (0, -1) (7, 1) {
  c = Literal<file="pair.ent"> @(0, 0)
  port ctl: wire b.in
  port src: wire a.out
}
p = Pair @(0, 0)
q = Pair @(20, 0)
wire link red: p.src -> q.ctl
"""

INTO = """\
module Pair box (0, -1) (7, 1) {
  c = Literal<file="pair.ent"> @(0, 0)
}
p = Pair @(0, 0)
q = Pair @(20, 0)
wire bad red: p.a -> q.b
"""


def setUpModule():
    global TMP, DESIGNS
    TMP = tempfile.TemporaryDirectory()
    with open(os.path.join(TMP.name, "pair.ent"), "w") as f:
        f.write(PAIR_ENT)
    DESIGNS = {}
    for name, text in (("good", GOOD), ("clash", CLASH), ("ports", THROUGH_PORTS),
                       ("into", INTO)):
        path = os.path.join(TMP.name, name + ".fk")
        with open(path, "w") as f:
            f.write(text)
        DESIGNS[name] = elaborate(path, catalog=CAT)


def tearDownModule():
    TMP.cleanup()


def found(design, code):
    return [f for f in design.findings if f.code == code]


def layout(*rows, wires=()):
    base = Layout(name="t", node=Node("t"))
    ents = []
    for r in rows:
        key, name, x, y = r[:4]
        attrs = r[4] if len(r) > 4 else {}
        ents.append(base.entity(key, name, x, y, None, attrs))
    return base.with_entities(add=ents)._replace(wires=tuple(wires))


def net(path, colour, drivers, readers):
    return WireNet(path, colour, tuple(WireEnd(*d) for d in drivers),
                   tuple(WireEnd(*r) for r in readers))


def design_of(*nets):
    return SimpleNamespace(wires={n.path: n for n in nets})


# -- signals ----------------------------------------------------------------------------------

class Signals(unittest.TestCase):

    def test_Y1_a_declared_signal_is_assigned_and_a_pinned_one_kept(self):
        """Y1: `signal x` is assigned by the build; `signal y = signal-Y` is pinned to signal-Y."""
        d = DESIGNS["good"]
        self.assertEqual(d.signals["y"].game, "signal-Y")
        self.assertTrue(d.signals["y"].pinned)
        self.assertFalse(d.signals["x"].pinned)
        self.assertIn(d.signals["x"].game, SG.default_pool(CAT))
        self.assertNotEqual(d.signals["x"].game, "signal-Y")

    def test_Y2_a_second_claim_on_one_game_signal_is_refused(self):
        """Y2: one authority refuses a second claim on the same game signal."""
        d = DESIGNS["clash"]
        f = found(d, "signal")
        self.assertEqual([x.where for x in f], ["z"])
        self.assertIn("signal-Y", f[0].msg)
        self.assertEqual(d.signals["y"].game, "signal-Y")
        games = [s.game for s in d.signals.values()]
        self.assertEqual(len(games), len(set(games)))

    def test_Y2_every_build_reports_the_map_of_names(self):
        """Y2: the build reports the map of signal names to game signals."""
        d = DESIGNS["good"]
        for n, s in d.signals.items():
            self.assertIn(f"  signal {n} = {s.game}", d.lines)

    def test_Y2_the_authority_assigns_from_its_claims_alone(self):
        """Y2 U4: assignment is a function of the claims: pinned signals are skipped, names go in order."""
        a = SG.Authority(["signal-A", "signal-B", "signal-C"])
        a.declare("q")
        a.pin("p", "signal-A")
        a.declare("b")
        self.assertEqual(a.assign(), {"p": "signal-A", "b": "signal-B", "q": "signal-C"})
        self.assertEqual(a.findings, [])
        a2 = SG.Authority(["signal-A", "signal-B", "signal-C"])
        a2.declare("b")
        a2.pin("p", "signal-A")
        a2.declare("q")
        self.assertEqual(a2.assign(), a.assign())

    def test_Y2_pinning_one_name_twice_and_running_out_are_findings(self):
        """Y2: a name pinned to two signals, and a name no free signal is left for, are each reported."""
        a = SG.Authority(["signal-A"])
        a.pin("p", "signal-A")
        a.pin("p", "signal-B")
        a.declare("q")
        got = a.assign()
        self.assertEqual(got, {"p": "signal-A"})
        self.assertEqual([f.where for f in a.findings], ["p", "q"])

    def test_Y1_the_default_pool_holds_no_special_signal(self):
        """Y1: the build assigns letters and digits, never everything, anything or each."""
        pool = SG.default_pool(CAT)
        self.assertEqual(len(pool), len(set(pool)))
        for special in ("signal-everything", "signal-anything", "signal-each"):
            self.assertNotIn(special, pool)


# -- wires ------------------------------------------------------------------------------------

class Wires(unittest.TestCase):

    def test_Y3_a_wire_is_one_network_of_one_colour(self):
        """Y3: `wire NAME red|green: drivers -> readers` is one wire network of one colour, its ends resolved."""
        d = DESIGNS["good"]
        w = d.wires["p/w"]
        self.assertEqual(w.colour, "red")
        self.assertEqual([(e.entity, e.connector) for e in w.drivers], [("p/c/a", "out")])
        self.assertEqual([(e.entity, e.connector) for e in w.readers], [("p/c/b", "in")])
        v = d.wires["q/v"]
        self.assertEqual(v.colour, "green")
        self.assertEqual([(e.entity, e.connector) for e in v.drivers],
                         [("q/c/a", "out"), ("q/c/d", "out")])

    def test_Y4_a_wire_end_inside_another_module_is_refused(self):
        """Y4: a wire end naming an entity inside another module (not its wire port) is refused."""
        d = DESIGNS["into"]
        f = found(d, "wire-end")
        self.assertEqual(sorted(x.where for x in f), ["p", "q"])
        self.assertIn("Y4", f[0].msg)

    @xfail("Y4: a wire end naming a child's wire port (p.src, q.ctl) is refused as wire-end; "
           "fk/circuits/wires.py:_end looks up the port '.p' and never 'p.src'")
    def test_Y4_M18_a_wire_reaches_into_a_module_through_its_wire_port(self):
        """Y4 M18: a wire written to another module's wire port ends on the connector the port names."""
        d = DESIGNS["ports"]
        self.assertEqual(found(d, "wire-end"), [])
        w = d.wires["link"]
        self.assertEqual([(e.entity, e.connector) for e in w.drivers], [("p/c/a", "out")])
        self.assertEqual([(e.entity, e.connector) for e in w.readers], [("q/c/b", "in")])

    def test_Y6_a_wire_with_several_drivers_is_noted(self):
        """Y6: the build says which wires have more than one driver (a note, not a fault)."""
        d = DESIGNS["good"]
        f = found(d, "wire-drivers")
        self.assertEqual(sorted(x.where for x in f), ["p/v", "q/v"])
        self.assertTrue(all(x.warning for x in f))

    def test_Y7_two_wires_of_one_colour_on_one_connector_are_reported(self):
        """Y7: two wires of one colour on one connector are reported."""
        d = DESIGNS["clash"]
        f = found(d, "wire-twice")
        self.assertEqual(len(f), 1)
        self.assertIn("p/c/a", f[0].msg)

    def test_Y7_no_driver_no_reader_and_a_shared_connector_each_reported(self):
        """Y7: a wire with no driver, one with no reader, and two of one colour on a connector are each reported."""
        wires = {
            "nod": net("nod", "red", [], [("e/b", "in")]),
            "nor": net("nor", "green", [("e/a", "out")], []),
            "r1": net("r1", "red", [("e/c", "out")], [("e/d", "in")]),
            "r2": net("r2", "red", [("e/c", "out")], [("e/f", "in")]),
            "g1": net("g1", "green", [("e/c", "out")], [("e/g", "in")]),
        }
        got = sorted((f.code, f.where) for f in WI.checks(wires))
        self.assertEqual(got, [("wire-no-driver", "nod"), ("wire-no-reader", "nor"),
                               ("wire-twice", "r2")])

    def test_Y6_one_driver_each_is_no_note(self):
        """Y6 Y7: a plain wire with one driver and one reader raises nothing."""
        self.assertEqual(WI.checks({"w": net("w", "red", [("e/a", "out")], [("e/b", "in")])}), ())

    def test_Y5_the_core_adds_no_wire(self):
        """Y5: the design's wires are exactly the written ones; laying them puts no other entity on a wire."""
        d = DESIGNS["good"]
        self.assertEqual(set(d.wires), {"p/w", "p/v", "q/w", "q/v"})
        out = lay_wires(d, d.layout, catalog=CAT)
        self.assertEqual(out.failed, ())
        ends = {}
        for row in out.layout.wires:
            self.assertIn(row.net, d.wires)
            ends.setdefault(row.net, set()).update((row.a, row.b))
        for path, w in d.wires.items():
            want = {f"{e.entity}.{e.connector}" for e in w.drivers + w.readers}
            self.assertEqual(ends[path], want, path)


# -- settings ---------------------------------------------------------------------------------

class Settings(unittest.TestCase):

    def test_Y8_a_set_puts_in_signal_names_and_nothing_else(self):
        """Y8 M28: a `set` field is written as the blueprint has it, with signal names put in."""
        d = DESIGNS["good"]
        e = d.layout.entities["p/c/d"]
        got = json.loads(e.attr("decider_conditions"))
        self.assertEqual(got, {"conditions": [{"first_signal": d.signals["x"].game,
                                               "comparator": ">", "constant": 3}]})

    def test_Y8_a_field_never_seen_passes_through(self):
        """Y8: a field the toolkit has never seen passes through as written, only signal names put in."""
        d = DESIGNS["good"]
        got = json.loads(d.layout.entities["q/c/a"].attr("never_seen_field"))
        self.assertEqual(got, {"deep": ["signal-Y", 7, "text"], "flag": True})

    def test_Y8_fill_replaces_signal_words_all_through_a_structure(self):
        """Y8: fill replaces each bare word naming a signal, at any depth, and leaves every other value."""
        raw = S.Raw({"a": [S.Word("x"), S.Word("iron-plate"), 3, "x"], "b": {"c": S.Word("x")}})
        got = ST.fill(raw, {"x": "signal-A"})
        self.assertIsInstance(got, S.Raw)
        self.assertEqual(got.value["a"], ["signal-A", S.Word("iron-plate"), 3, "x"])
        self.assertEqual(got.value["b"], {"c": "signal-A"})

    def test_Y8_text_of_is_compact_sorted_json(self):
        """Y8: a filled structure is held as compact JSON with sorted keys; a word as itself."""
        self.assertEqual(ST.text_of({"b": 1, "a": [True, "s"]}), '{"a":[true,"s"],"b":1}')
        self.assertEqual(ST.text_of(True), "true")
        self.assertEqual(ST.text_of("signal-A"), "signal-A")

    def test_Y12_a_logistic_condition_needs_logistic_cover_not_a_wire(self):
        """Y12: an entity carrying a condition on the logistic network is known as one."""
        lay = layout(("g/i", "inserter", 0, 0, {"connect_to_logistic_network": "true"}),
                     ("g/j", "inserter", 2, 0, {"connect_to_logistic_network": "false"}),
                     ("g/k", "inserter", 4, 0))
        e = lay.entities
        self.assertTrue(ST.reads_logistic(e["g/i"]))
        self.assertFalse(ST.reads_logistic(e["g/j"]))
        self.assertFalse(ST.reads_logistic(e["g/k"]))


# -- laying wires -----------------------------------------------------------------------------

class LayWires(unittest.TestCase):

    def test_Y9_ends_within_reach_are_one_segment(self):
        """Y9: two connectors within reach get one wire segment and no pole."""
        lay = layout(("e/a", "constant-combinator", 0, 0), ("e/b", "small-lamp", 5, 0))
        out = lay_wires(design_of(net("w", "red", [("e/a", "out")], [("e/b", "in")])), lay,
                        catalog=CAT)
        self.assertEqual(out.laid, ("w",))
        self.assertEqual(out.layout.wires, (WireRec("w", "red", "e/a.out", "e/b.in"),))
        self.assertEqual(set(out.layout.entities), set(lay.entities))

    def test_Y9_a_long_wire_is_carried_along_poles_within_reach(self):
        """Y9 Q9: a wire too long for one segment goes along poles, each segment within the game's reach."""
        lay = layout(("e/a", "constant-combinator", 0, 0), ("e/b", "small-lamp", 25, 0))
        out = lay_wires(design_of(net("w", "red", [("e/a", "out")], [("e/b", "in")])), lay,
                        catalog=CAT)
        self.assertEqual(out.failed, ())
        new = [k for k in out.layout.entities if k not in lay.entities]
        self.assertTrue(new)
        self.assertTrue(all(k.startswith("=w/") for k in new))
        m = out.layout
        for row in m.wires:
            self.assertEqual((row.net, row.colour), ("w", "red"))
            ka, kb = row.a.split(".")[0], row.b.split(".")[0]
            ea, eb = m.entities[ka], m.entities[kb]
            self.assertTrue(R.within_wire(A.entity_centre2(m, ea, CAT), A.entity_centre2(m, eb, CAT),
                                          CAT.circuit_reach(ea.name), CAT.circuit_reach(eb.name)),
                            row)
        self.assertEqual(len(m.wires), len(new) + 1)

    def test_Y5_a_long_wire_uses_no_pole_that_is_not_its_own(self):
        """Y5 Y9: a pole of another use standing between the ends is not put on the wire."""
        lay = layout(("e/a", "constant-combinator", 0, 0), ("e/b", "small-lamp", 14, 0),
                     ("+power/p0", "small-electric-pole", 7, 0))
        out = lay_wires(design_of(net("w", "red", [("e/a", "out")], [("e/b", "in")])), lay,
                        catalog=CAT)
        self.assertEqual(out.failed, ())
        for row in out.layout.wires:
            self.assertNotIn("+power/p0", (row.a, row.b))

    def test_Y10_a_wire_that_cannot_be_laid_is_reported_and_nothing_laid(self):
        """Y10: a wire no chain of poles can carry is reported once and nothing of it is laid; others are."""
        wall = frozenset((x, y) for x in range(3, 30) for y in range(-20, 21))
        lay = layout(("e/a", "constant-combinator", 0, 0), ("e/b", "small-lamp", 32, 0),
                     ("e/c", "constant-combinator", 0, 3), ("e/d", "small-lamp", 2, 3))
        d = design_of(net("far", "red", [("e/a", "out")], [("e/b", "in")]),
                      net("near", "green", [("e/c", "out")], [("e/d", "in")]))
        out = lay_wires(d, lay, keep_off=wall, catalog=CAT)
        self.assertEqual(out.failed, ("far",))
        self.assertEqual(out.laid, ("near",))
        self.assertEqual([(f.code, f.where) for f in out.findings], [("wire-too-far", "far")])
        self.assertEqual({r.net for r in out.layout.wires}, {"near"})
        self.assertEqual(set(out.layout.entities), set(lay.entities))

    def test_Y10_an_end_that_is_no_entity_is_reported(self):
        """Y10: a wire whose end is no entity of the layout is reported and not laid."""
        lay = layout(("e/a", "constant-combinator", 0, 0))
        out = lay_wires(design_of(net("w", "red", [("e/a", "out")], [("e/gone", "in")])), lay,
                        catalog=CAT)
        self.assertEqual(out.failed, ("w",))
        self.assertEqual([f.code for f in out.findings], ["wire-no-entity"])
        self.assertEqual(out.layout.wires, ())

    def test_Y9_laying_again_gives_the_same_layout(self):
        """Y9: the step replaces its own rows and poles: laying on its own output changes nothing."""
        lay = layout(("e/a", "constant-combinator", 0, 0), ("e/b", "small-lamp", 25, 0))
        d = design_of(net("w", "red", [("e/a", "out")], [("e/b", "in")]))
        once = lay_wires(d, lay, catalog=CAT).layout
        twice = lay_wires(d, once, catalog=CAT).layout
        self.assertEqual(twice.wires, once.wires)
        self.assertEqual({k: (e.name, twice.xy(e)) for k, e in twice.entities.items()},
                         {k: (e.name, once.xy(e)) for k, e in once.entities.items()})

    def test_Y9_copper_rows_are_kept(self):
        """Y9 Y13: laying circuit wires keeps the layout's copper wires as they were."""
        cu = WireRec("0", "copper", "+power/p0", "+power/p1")
        lay = layout(("e/a", "constant-combinator", 0, 0), ("e/b", "small-lamp", 3, 0),
                     ("+power/p0", "small-electric-pole", 0, 5),
                     ("+power/p1", "small-electric-pole", 5, 5), wires=[cu])
        out = lay_wires(design_of(net("w", "red", [("e/a", "out")], [("e/b", "in")])), lay,
                        catalog=CAT)
        self.assertIn(cu, out.layout.wires)

    @xfail("Y9: the library's PowerSwitch names its wire port `sw.circuit`, and lay_wires refuses "
           "'circuit' as a connector word (fk/circuits/lay.py:_lay_one checks layout.text._PORTS)")
    def test_Y9_a_wire_to_the_library_switch_connector_is_laid(self):
        """Y9 M18: a wire to the connector the library's PowerSwitch names for its wire port is laid."""
        lay = layout(("e/a", "constant-combinator", 0, 0), ("sw/sw", "power-switch", 4, 0))
        out = lay_wires(design_of(net("w", "red", [("e/a", "out")], [("sw/sw", "circuit")])),
                        lay, catalog=CAT)
        self.assertEqual(out.failed, ())
        self.assertEqual(len(out.layout.wires), 1)

    def test_Y9_the_carrying_pole_must_be_a_pole(self):
        """Y9: the pole a long wire is carried on is an electric pole; anything else is a misuse."""
        with self.assertRaises(Misuse):
            lay_wires(design_of(), layout(), pole="wooden-chest", catalog=CAT)


# -- copper wires -----------------------------------------------------------------------------

class Copper(unittest.TestCase):

    def test_Y13_poles_of_one_id_are_joined_and_of_two_never(self):
        """Y13 M26: the copper wires join poles of one power net id within reach, and never poles of two."""
        lay = layout(("+power/a0", "small-electric-pole", 0, 0, {"power": "A"}),
                     ("+power/a1", "small-electric-pole", 6, 0, {"power": "A"}),
                     ("+power/b0", "small-electric-pole", 3, 2, {"power": "B"}),
                     ("+power/b1", "small-electric-pole", 9, 2, {"power": "B"}))
        rows = CU.wires_of(lay, CAT)
        pairs = {(r.net, r.a, r.b) for r in rows}
        self.assertEqual(pairs, {("A", "+power/a0", "+power/a1"), ("B", "+power/b0", "+power/b1")})

    def test_Y13_a_written_row_across_ids_is_dropped(self):
        """Y13: a copper row between poles of different ids is not kept; a row to a switch side is."""
        lay = layout(("+power/a0", "small-electric-pole", 0, 0, {"power": "A"}),
                     ("+power/b0", "small-electric-pole", 3, 0, {"power": "B"}),
                     ("sw/sw", "power-switch", 6, 3),
                     wires=[WireRec("A", "copper", "+power/a0", "+power/b0"),
                            WireRec("B", "copper", "+power/b0", "sw/sw.right")])
        rows = CU.wires_of(lay, CAT)
        self.assertNotIn(WireRec("A", "copper", "+power/a0", "+power/b0"), rows)
        self.assertIn(WireRec("B", "copper", "+power/b0", "sw/sw.right"), rows)

    def test_Y13_a_pole_laid_for_a_wire_carries_no_copper(self):
        """Y13 Y9: a pole laid to carry a circuit wire gets no copper wire."""
        lay = layout(("+power/p0", "small-electric-pole", 0, 0),
                     ("=w/p1", "small-electric-pole", 3, 0),
                     ("+power/p1", "small-electric-pole", 6, 0))
        rows = CU.wires_of(lay, CAT)
        self.assertEqual([(r.a, r.b) for r in rows], [("+power/p0", "+power/p1")])

    def test_Y13_poles_out_of_reach_stay_apart(self):
        """Y13 Q6: two poles of one id beyond reach get no copper wire."""
        lay = layout(("+power/p0", "small-electric-pole", 0, 0),
                     ("+power/p1", "small-electric-pole", 8, 0))
        self.assertEqual(CU.wires_of(lay, CAT), ())


# -- what circuits are not part of -------------------------------------------------------------

class NotPartOf(unittest.TestCase):

    def test_Y11_no_judge_ask_or_oracle_module_imports_circuits(self):
        """Y11: circuits are not part of the rate model, the judge or the oracle."""
        for pkg in ("judge", "asks", "oracle"):
            folder = os.path.join(ROOT, "fk", pkg)
            for dirpath, _dirs, files in os.walk(folder):
                for fn in files:
                    if not fn.endswith(".py"):
                        continue
                    path = os.path.join(dirpath, fn)
                    with open(path, encoding="utf-8") as f:
                        tree = ast.parse(f.read(), path)
                    for node in ast.walk(tree):
                        names = []
                        if isinstance(node, ast.Import):
                            names = [a.name for a in node.names]
                        elif isinstance(node, ast.ImportFrom):
                            names = [("." * node.level) + (node.module or "")]
                            names += [n + "." + a.name for n in names for a in node.names]
                        for n in names:
                            self.assertNotIn("circuits", n, f"{path} imports {n}")


if __name__ == "__main__":
    unittest.main()
