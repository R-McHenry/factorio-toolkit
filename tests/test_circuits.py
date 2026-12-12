"""2.0, circuits in the source (Rory, 2026-10-21: "circuit wiring in the source, with all circuit
and logic conditions in the .fk code, inserter limits included"; "Recipe-switch smarts ... belong in
circuits in the game"). The language, the checks on paper, the layout pass (limits, guard, gated
nets, wires), the codec and the re-lay of an entity whose settings changed.
"""
import base64
import copy
import json
import unittest
import zlib
from unittest import mock

from fkcore import (apply as applymod, centres, circuits, codec, connect, expand, fkp, lang, link,
                    own, steps)
from fkcore.catalog import Catalog
from fkcore.elaborate import ElabError, elaborate


def setUpModule():
    # no game answers a read here: a game read (apply's settings and stale-hands reads) fails at
    # once instead of waiting link.FILE_WAIT (180 s since 3.2.1)
    from unittest import mock as _mock
    from fkcore import link as _link
    global _no_wait
    _no_wait = _mock.patch.object(_link, "FILE_WAIT", 0.2)
    _no_wait.start()


def tearDownModule():
    _no_wait.stop()


CAT = Catalog.load()

MALL = """
fein  = Chest<requester, item=iron-plate, rate=2/s>   @(0, 11)
gear  = Assembler<recipe=iron-gear-wheel{gear}>       @(7, 3)
belt  = Assembler<recipe=transport-belt{belt}>        @(14, 3)
ins   = Assembler<recipe=inserter{ins}>               @(21, 11)
pipe  = AsmRow<n=2, recipe=pipe{pipe}>                @(6, 33)
bbox  = Chest<provider>                               @(18, 3)
ibox  = Chest<provider>                               @(25, 11)
pbox  = Chest<provider>                               @(14, 34)
cuin  = Chest<requester, item=copper-plate, rate=1/s> @(0, 26)
cable = Assembler<recipe=copper-cable>                @(7, 26)
circ  = Assembler<recipe=electronic-circuit>          @(14, 19)

net fe:    fein -> gear, circ, belt, ins, pipe
net cu:    cuin -> cable
net gears: gear -> belt, ins
net cab:   cable -> circ
net circs: circ -> ins
net belts: belt -> bbox
net inss:  ins -> ibox
net pipes: pipe -> pbox
"""


def flat_of(src):
    f = lang.parse(src, "t.fk")
    return elaborate(f, dict(f.modules), CAT, "t")


def checks(flat, *codes):
    return sorted((c.code, c.where) for c in flat.checks if not codes or c.code in codes)


def mall(gear="", belt="", ins="", pipe=""):
    return MALL.format(gear=gear, belt=belt, ins=ins, pipe=pipe)


def laid(src):
    """(flat, the routed layout with its circuits, report lines, check lines)."""
    flat = flat_of(src)
    lay, _notes = expand.expand_factory(flat, CAT)
    r = steps.route(flat, lay, CAT)
    out, lines, cks = circuits.lay(flat, r.layout, CAT)
    return flat, out, lines, cks


def with_attr(lay, attr):
    return {k: e.attrs[attr] for k, e in lay.entities.items() if attr in e.attrs}


def bp_entities(text):
    bp = json.loads(zlib.decompress(base64.b64decode(text[1:])))["blueprint"]
    return bp["entities"], bp.get("wires", [])


class LanguageTest(unittest.TestCase):
    def test_the_circuit_statements_parse(self):
        f = lang.parse("""
signal temp = signal-T
signal low
reactor = Reactor<read=temperature, signal=temp>  @(4, 7)
cells   = Chest<requester, item=uranium-fuel-cell, request=20, max=50> @(0, 6)
lamp    = Assembler<recipe=iron-gear-wheel> @(10, 10) when ctl.signal-A != 0
net fuel: cells -> reactor   when fuel_ctl.temp < 550
wire fuel_ctl red: reactor -> fuel
wire ctl green: reactor
behave saver on fuel_ctl {
    state coasting: T >= 550 and not reactor.burning   # a comment
    require 550 > hx.min_temperature
    cycle full_load: burning 200 s, coasting 450 s, cells 1 per 650 s
}
expect spent.fill < 1 within 289 h at full_load
""", "p.fk")
        b = f.body
        self.assertEqual([(s.name, s.game) for s in b.signals], [("temp", "signal-T"),
                                                                 ("low", None)])
        net, = b.nets
        self.assertEqual((str(net.when), net.when.op, net.when.right), ("fuel_ctl.temp < 550",
                                                                         "<", 550))
        self.assertEqual(str(b.insts[2].when), "ctl.signal-A != 0")
        self.assertEqual([(w.name, w.colour, [str(r) for r in w.drivers],
                           [str(r) for r in w.consumers]) for w in b.wires],
                         [("fuel_ctl", "red", ["reactor"], ["fuel"]), ("ctl", "green",
                                                                       ["reactor"], [])])
        bh, = b.behaves
        self.assertEqual((bh.name, bh.wire), ("saver", "fuel_ctl"))
        self.assertEqual(bh.lines[0][:2], ("state", "coasting: T >= 550 and not reactor.burning"))
        self.assertEqual(bh.lines[2][1], "full_load: burning 200 s, coasting 450 s, cells 1 per "
                                         "650 s")
        self.assertEqual(b.expects[0].text, "spent.fill < 1 within 289 h at full_load")

    def test_a_condition_reads_a_wire_the_network_or_an_instance(self):
        with self.assertRaises(lang.FkSyntaxError) as cm:
            lang.parse("net a: x -> y when 5 < 3\n", "t.fk")
        self.assertIn("t.fk:1", str(cm.exception))
        with self.assertRaises(lang.FkSyntaxError) as cm:
            lang.parse("net a: x -> y when ctl < 3\n", "t.fk")
        self.assertIn("W.no-signal, network.ITEM or INSTANCE.no-signal", str(cm.exception))


STOCK = "set belt.out -> bbox: logistic=transport-belt<50\n"


def chained(bbox="(18, 3)", belts="belt -> ug, bbox", limit=STOCK):
    """MALL with an underground-belt maker fed by the belt maker, as malls chain, and the belt
    maker's stock limit written on its path into the chest."""
    return (mall()
            .replace("net fe:    fein -> gear, circ, belt, ins, pipe",
                     "net fe:    fein -> gear, circ, belt, ins, pipe, ug")
            .replace("net belts: belt -> bbox", f"net belts: {belts}")
            .replace("@(18, 3)", f"@{bbox}")
            + "ug = Assembler<recipe=underground-belt> @(21, 3)\n"
              "ubox = Chest<provider> @(26, 0)\nnet ugs: ug -> ubox\n" + limit)


class StockLimitTest(unittest.TestCase):
    """90-keep (Rory, 2026-11-22): "It should be easy and obvious that the inserter -> stock path
    is the one that gets a limit and the inserter -> fast inserter path does not." keep= is
    retired (in the lab Mall1's belt maker, keep=200, had transport-belt<200 on both out hands
    and starved the underground and splitter makers at 200 belts); the limit is written on the
    path, `set MAKER.out -> CHEST: logistic=ITEM<N`."""

    def hands(self, flat, lay):
        L = circuits._Layer(flat, lay, CAT)
        return {k: L.drop(k) for k, e in lay.entities.items()
                if e.attrs.get("net") == "belts" and "inserter" in e.name}

    def test_keep_is_refused_with_the_line_to_write_for_this_machine_and_its_chest(self):
        with self.assertRaises(ElabError) as cm:
            flat_of(mall(belt=", keep=50"))
        msg = str(cm.exception)
        self.assertIn("t.fk:4", msg)
        self.assertIn("belt: keep= is retired", msg)
        self.assertIn("set belt.out -> bbox: logistic=transport-belt<50", msg)
        with self.assertRaises(ElabError) as cm:                  # no chest on its nets
            flat_of(mall(gear=", keep=50"))
        self.assertIn("set gear.out -> CHEST: logistic=iron-gear-wheel<50", str(cm.exception))
        self.assertIn("name the chest that stocks it", str(cm.exception))

    def test_direct_into_the_chest_only_that_hand_waits_and_the_one_to_a_maker_runs_free(self):
        flat, lay, lines, cks = laid(chained())
        hands = self.hands(flat, lay)
        chest_hand, = [k for k, to in hands.items() if to == "bbox/c0"]
        self.assertGreaterEqual(len(hands), 2, hands)       # the chest's, and the way to ug
        self.assertEqual(with_attr(lay, "logistic"), {chest_hand: "transport-belt<50"})
        self.assertIn(f"set belt.out -> bbox: logistic=transport-belt<50 on 1 hand ({chest_hand} "
                      "-> bbox (stock))", lines)
        self.assertEqual(cks, [])

    def test_a_chest_filled_from_the_shared_belt_has_the_limit_on_its_loader(self):
        flat, lay, _lines, cks = laid(chained(bbox="(26, 8)"))
        hands = self.hands(flat, lay)
        out, = [k for k, _to in circuits._Layer(flat, lay, CAT).hops_out("belt/m0")]
        self.assertNotEqual(hands[out], "bbox/c0")          # the maker's own hand feeds the belt
        loader, = [k for k, to in hands.items() if to == "bbox/c0"]
        self.assertEqual(with_attr(lay, "logistic"), {loader: "transport-belt<50"})
        self.assertEqual(cks, [])

    def test_no_hand_of_its_own_into_the_chest_is_loud_and_limits_nothing(self):
        # ubox is on ug's net, not on one the belt maker drives: no hand carries belts into it
        flat, lay, _lines, cks = laid(chained(
            limit="set belt.out -> ubox: logistic=transport-belt<50\n"))
        self.assertEqual(with_attr(lay, "logistic"), {})
        c, = cks
        self.assertEqual(c.code, "no-match")
        self.assertIn("NOTHING IS LIMITED: no hand of its own carries belt's product into ubox",
                      c.msg)

    def test_a_limit_without_a_chest_names_each_hand_it_lands_on_and_what_each_feeds(self):
        flat, lay, lines, cks = laid(chained(
            limit="set belt.out: logistic=transport-belt<50\n"))
        outs = [k for k, _to in circuits._Layer(flat, lay, CAT).hops_out("belt/m0")]
        self.assertEqual(set(with_attr(lay, "logistic")), set(outs))
        self.assertEqual(len(outs), 2)
        c, = cks
        self.assertEqual((c.code, c.where), ("LIMIT", "set belt.out"))
        self.assertIn("logistic=transport-belt<50 is on every hand out of belt: ", c.msg)
        self.assertIn("-> bbox (stock)", c.msg)
        self.assertIn("-> the belt of net belts to ug, bbox (stock)", c.msg)
        self.assertIn("write set belt.out -> bbox: logistic=transport-belt<50", c.msg)
        # a maker with one consumer, its chest, draws no line (MALL's belt maker)
        _f, _l, _lines, cks = laid(mall() + "set belt.out: logistic=transport-belt<200\n")
        self.assertEqual(cks, [])

    def test_the_review_lines_say_which_path_has_the_limit(self):
        flat, lay, _lines, _cks = laid(chained())
        self.assertEqual(circuits.limit_lines(flat),
                         ["limit belt -> bbox (stock): logistic=transport-belt<50; none on belt "
                          "-> ug"])
        (key, cond, feeds), = circuits.limited_hands(flat, lay, CAT)
        self.assertEqual((cond, feeds), ("logistic=transport-belt<50", "bbox (stock)"))
        flat = flat_of(chained(limit="set belt.out: logistic=transport-belt<50\n"))
        self.assertEqual(circuits.limit_lines(flat),
                         ["limit belt -> every consumer (ug, bbox (stock)): "
                          "logistic=transport-belt<50"])


class SetPropsTest(unittest.TestCase):
    """2.0.27 (Rory, 2026-10-25): a limit is a property of an object the source names, not a macro
    over a maker. keep= and fill= are gone; the error says what to write instead."""

    def test_a_property_goes_on_the_hand_the_selector_names(self):
        _flat, lay, lines, cks = laid(mall(belt="").replace("net belts:", "net belts:")
                                      + "set belt.out: logistic=transport-belt<200\n")
        self.assertEqual(with_attr(lay, "logistic"), {"~belts/i0": "transport-belt<200"})
        self.assertEqual(lay.wires, [])                    # the network counts: no wire
        self.assertIn("set belt.out: logistic=transport-belt<200 on 1 hand (~belts/i0 -> bbox "
                      "(stock))", lines)
        self.assertEqual(cks, [])

    def test_narrowing_to_a_chest_takes_only_that_hand(self):
        _flat, lay, lines, cks = laid(mall(ins="") + "set ins.out -> ibox: if=inserter<50\n")
        self.assertEqual(with_attr(lay, "if"), {"~inss/i0": "inserter<50"})
        self.assertEqual(lay.wirenets, {"ibox.signals": fkp.WireNet("ibox.signals", "red")})
        self.assertIn("set ins.out -> ibox: if=inserter<50 on 1 hand (~inss/i0 -> ibox (stock))",
                      lines)
        self.assertEqual(cks, [])

    def test_a_set_on_the_machine_is_its_own_enable(self):
        _flat, lay, lines, cks = laid(mall(belt="") + "set belt: logistic=transport-belt<200\n")
        self.assertEqual(with_attr(lay, "logistic"), {"belt/m0": "transport-belt<200"})
        self.assertTrue(any("on 1 machine (belt/m0)" in ln for ln in lines))
        self.assertEqual(cks, [])

    def test_a_selector_that_matches_nothing_is_a_check_not_a_silent_no_op(self):
        _flat, _lay, _lines, cks = laid(mall(gear="") + "set gear.out -> bbox: if=x<5\n")
        self.assertEqual([c.code for c in cks], ["no-match"])
        self.assertIn("matches no hand or machine", cks[0].msg)
        self.assertIn("NOTHING IS LIMITED", cks[0].msg)

    def test_an_if_without_a_chest_to_read_is_a_check(self):
        _flat, _lay, _lines, cks = laid(mall(belt="") + "set belt.out: if=transport-belt<20\n")
        self.assertEqual([c.code for c in cks], ["no-match"])
        self.assertIn("if= reads a wire", cks[0].msg)

    def test_a_changed_property_changes_the_layout_and_a_removed_set_clears_it(self):
        src = mall(belt="") + "set belt.out: logistic=transport-belt<200\n"
        flat = flat_of(src)
        lay, _n = expand.expand_factory(flat, CAT)
        routed = steps.route(flat, lay, CAT).layout
        first, _l, _c = circuits.lay(flat, routed, CAT)
        self.assertEqual(with_attr(first, "logistic"), {"~belts/i0": "transport-belt<200"})
        again_src = mall(belt="") + "set belt.out: logistic=transport-belt<50\n"
        again, _l, _c = circuits.lay(flat_of(again_src), first, CAT)
        self.assertEqual(with_attr(again, "logistic"), {"~belts/i0": "transport-belt<50"})
        gone, _l, _c = circuits.lay(flat_of(mall(belt="")), again, CAT)
        self.assertEqual(with_attr(gone, "logistic"), {})

    def test_a_scripts_patch_keeps_its_setting_over_the_source(self):
        """5.0.4 (exp10, P5-NOTES 8; SPEC S3): a row a script patched (patch=) keeps the setting
        the patch gave it when the source's set line is laid again, and a line says so."""
        import dataclasses
        src = mall(belt="") + "set belt.out: logistic=transport-belt<200\n"
        flat = flat_of(src)
        lay, _n = expand.expand_factory(flat, CAT)
        first, _l, _c = circuits.lay(flat, steps.route(flat, lay, CAT).layout, CAT)
        e = first.entities["~belts/i0"]
        first.entities["~belts/i0"] = dataclasses.replace(
            e, attrs=dict(e.attrs, logistic="inserter<10", patch="cap"))
        again, lines, _c = circuits.lay(flat, first, CAT)
        self.assertEqual(with_attr(again, "logistic"), {"~belts/i0": "inserter<10"})
        self.assertTrue(any("the script's patch keeps" in ln for ln in lines), lines)

    def test_fill_is_a_shorthand_that_lowers_to_the_same_properties(self):
        """fill= is the chest hand's if= plus the machine's input hands on the same wire, a
        shortening of `set` (keep= is retired: StockLimitTest)."""
        _flat, lay, lines, cks = laid(mall(ins=", fill=50"))
        # the chest hand and every hand that feeds the machine, all on the chest's wire (3.9.5:
        # a link may take more than one hand; 5.0: one hand may carry two nets, "fe+gears", so
        # the feeding hands are read from the layout's graph, and between them they carry every
        # net into the machine)
        self.assertIn("~inss/i0", with_attr(lay, "if"))
        g = connect.graph(centres.enter(lay, CAT), CAT)      # the router's side: centres
        m = next(k for k, e in lay.entities.items()
                 if k.startswith("ins/") and e.name.startswith("assembling-machine"))
        feeding = {k for k, how in g.pred.get(m, ()) if how == "drop"}
        self.assertEqual(set(with_attr(lay, "if")), feeding | {"~inss/i0"})
        self.assertEqual({n for k in feeding for n in lay.entities[k].attrs["net"].split("+")},
                         {"fe", "circs", "gears"})
        self.assertEqual(set(with_attr(lay, "if").values()), {"inserter<50"})
        self.assertEqual(set(lay.wirenets), {"ibox.signals"})
        self.assertTrue(any(ln.startswith("set ins.out -> ibox: if=inserter<50")
                            for ln in lines))
        self.assertTrue(any(ln.startswith("set ins.in: if=inserter<50") for ln in lines))
        self.assertEqual(cks, [])

    def test_an_unknown_property_is_a_check(self):
        _flat, _lay, _lines, cks = laid(mall(belt="") + "set belt.out: colour=red\n")
        self.assertEqual([c.code for c in cks], ["no-match"])
        self.assertIn("unknown property colour", cks[0].msg)

    def test_a_set_limit_does_not_silence_clog(self):
        src = """
a   = Assembler<recipe=iron-gear-wheel> @(3, 3)
b   = Assembler<recipe=iron-stick>      @(3, 9)
box = Chest<provider>                   @(10, 5)
net out: a, b -> box
set a.out: logistic=iron-gear-wheel<50
set b.out: logistic=iron-stick<50
"""
        self.assertIn(("CLOG", "net out"), checks(flat_of(src), "CLOG"))
        self.assertNotIn(("CLOG", "net out"),
                         checks(flat_of(src.replace("net out:", "net out limited:")), "CLOG"))


class GuardTest(unittest.TestCase):
    def test_a_guarded_crafter_sets_its_input_inserters_filters_from_its_ingredients(self):
        _flat, lay, lines, cks = laid(mall(gear=", guard"))
        self.assertEqual(with_attr(lay, "read"), {"gear/m0": "ingredients"})
        hands = with_attr(lay, "filter")
        self.assertEqual(set(hands.values()), {"circuit"})
        self.assertEqual({w.net for w in lay.wires}, {"gear.signals"})
        self.assertEqual({w.b for w in lay.wires} | {w.a for w in lay.wires},
                         {"gear/m0"} | set(hands))
        self.assertTrue(any(line.startswith("gear guard: ") and "input inserter" in line
                            and line.endswith("(filters from its ingredients)")
                            for line in lines), lines)
        self.assertEqual(cks, [])

    def test_a_plain_inserter_takes_the_guards_filter(self):
        # every inserter filters (2.x, Rory 11-14): a guard on plain hands is wired like any other
        flat = flat_of(mall(gear=", guard"))
        lay, _n = expand.expand_factory(flat, CAT)
        r = steps.route(flat, lay, CAT, hand="inserter")
        out, _lines, cks = circuits.lay(flat, r.layout, CAT)
        self.assertEqual(cks, [])
        hands = {k: e.name for k, e in out.entities.items() if e.attrs.get("filter") == "circuit"}
        self.assertTrue(hands)
        # the pinned short hand, or a long one where the search priced it cheaper (5.0 target 3,
        # f652a77: the gear machine's one input hand is long here): no fast or bulk hand
        self.assertLessEqual(set(hands.values()), {"inserter", "long-handed-inserter"})

    def test_a_hand_with_no_filter_slots_says_so(self):
        # only a catalog row with no filter slots (a pack's) can't take it
        from unittest import mock
        flat = flat_of(mall(gear=", guard"))
        lay, _n = expand.expand_factory(flat, CAT)
        r = steps.route(flat, lay, CAT, hand="inserter")
        with mock.patch.object(type(CAT), "filter_slots", lambda self, name: 0):
            _out, _lines, cks = circuits.lay(flat, r.layout, CAT)
        self.assertEqual([c.code for c in cks], ["cannot-filter"])
        self.assertIn("no filter slots", cks[0].msg)


class WireTest(unittest.TestCase):
    SRC = """
signal stop = signal-S
k    = Constant<signals="stop=1, iron-plate=5">           @(0, 0)
gate = Assembler<recipe=iron-gear-wheel>                  @(4, 1) when ctl.stop > 0
wire ctl red: k -> gate
"""

    def test_a_machine_enabled_by_a_wire_from_a_constant_combinator(self):
        _flat, lay, lines, cks = laid(self.SRC)
        self.assertEqual(lay.entities["k/m0"].attrs["signals"], "signal-S:1|iron-plate:5")
        self.assertEqual(lay.entities["gate/m0"].attrs["if"], "signal-S>0")
        self.assertEqual(lay.wires, [fkp.Wire("ctl", "red", "gate/m0", "k/m0")])
        self.assertIn("wire ctl red: 2 entities, 1 wire", lines)
        self.assertEqual(cks, [])

    def test_a_signal_no_driver_makes_and_an_unknown_one(self):
        flat = flat_of(self.SRC.replace("ctl.stop > 0", "ctl.signal-Q > 0"))
        sig, = [c for c in flat.checks if c.code == "no-signal"]
        self.assertIn("no driver on ctl puts signal-Q on it", sig.msg)
        flat = flat_of(self.SRC.replace("ctl.stop > 0", "ctl.nonsense > 0"))
        self.assertIn("nonsense is no declared signal and no game signal",
                      " ".join(c.msg for c in flat.checks if c.code == "no-signal"))

    def test_a_wire_nothing_reads(self):
        flat = flat_of(self.SRC.replace(" when ctl.stop > 0", "").replace("k -> gate", "k"))
        self.assertEqual(checks(flat, "no-wire"), [("no-wire", "wire ctl")])

    def test_auto_signals_come_from_the_pool(self):
        flat = flat_of("signal a\nsignal b = down-arrow\n" + self.SRC)
        self.assertEqual(flat.circuit.autos, {"a": circuits.auto_pool()[1]})

    def test_a_wire_too_long_hops_along_poles_it_adds(self):
        """2.1: a wire longer than the reach hops along poles, new ones where there is a gap."""
        _flat, lay, lines, cks = laid(self.SRC.replace("@(4, 1)", "@(31, 1)"))
        self.assertEqual(cks, [])
        poles = sorted(k for k in lay.entities if k.startswith("circuit-poles/"))
        self.assertEqual(poles, ["circuit-poles/p1", "circuit-poles/p2", "circuit-poles/p3"])
        self.assertEqual(lay.covers["circuit-poles"].kind, "wires")
        self.assertEqual(len(lay.wires), 4)
        for w in lay.wires:
            a, b = lay.entities[w.a], lay.entities[w.b]
            self.assertLessEqual(circuits._distance(CAT, lay.node, a, b), 9.0)
        self.assertIn("on poles: gate/m0 to k/m0 31.0 tiles over 3 poles (3 added)", lines[-1])
        self.assertEqual(fkp.invariants(lay, CAT), [])
        # laid again from the same layout: the same poles, no more
        flat = flat_of(self.SRC.replace("@(4, 1)", "@(31, 1)"))
        again, _l, _c = circuits.lay(flat, lay, CAT)
        self.assertEqual(sorted(k for k in again.entities if k.startswith("circuit-poles/")),
                         poles)
        self.assertEqual(again.wires, lay.wires)

    def test_a_long_wire_uses_the_poles_that_stand(self):
        src = self.SRC.replace("@(4, 1)", "@(31, 1)") + \
            "p1 = Pole<pole=medium-electric-pole> @(8, 2)\np2 = Pole<pole=medium-electric-pole> " \
            "@(16, 2)\np3 = Pole<pole=medium-electric-pole> @(24, 2)\n"
        _flat, lay, lines, cks = laid(src)
        self.assertEqual(cks, [])
        self.assertFalse([k for k in lay.entities if k.startswith("circuit-poles/")])
        ends = {k for w in lay.wires for k in (w.a, w.b)}
        self.assertEqual(ends, {"gate/m0", "k/m0", "p1/m0", "p2/m0", "p3/m0"})

    def test_a_long_wire_with_no_room_for_a_pole_is_a_wire_reach_line(self):
        flat = flat_of(self.SRC.replace("@(4, 1)", "@(31, 1)"))
        lay, _notes = expand.expand_factory(flat, CAT)
        r = steps.route(flat, lay, CAT)
        every = {(x, y) for x in range(-10, 50) for y in range(-10, 20)}
        _out, _lines, cks = circuits.lay(flat, r.layout, CAT, keep_out=every)
        self.assertEqual([c.code for c in cks], ["wire-too-far"])
        self.assertIn("no chain of poles or free tiles joins them", cks[0].msg)

    def test_a_pole_on_another_net_of_the_colour_is_not_used(self):
        src = self.SRC.replace("@(4, 1)", "@(31, 1)") + """
p1 = Pole<pole=medium-electric-pole> @(8, 2)
p2 = Pole<pole=medium-electric-pole> @(16, 2)
p3 = Pole<pole=medium-electric-pole> @(24, 2)
k2 = Constant<signals="signal-B=1"> @(14, 0)
lamp = Entity<name=small-lamp> @(16, 0)
wire other red: k2 -> p2, lamp
"""
        _flat, lay, _lines, cks = laid(src)
        ctl = {k for w in lay.wires if w.net == "ctl" for k in (w.a, w.b)}
        self.assertNotIn("p2/m0", ctl)
        self.assertNotIn("wires-share", [c.code for c in cks])

    def test_two_red_nets_with_other_drivers_on_one_entity_leak(self):
        src = self.SRC + """
k2   = Constant<signals="signal-B=1"> @(0, 2)
wire ctl2 red: k2 -> gate
"""
        _flat, _lay, _lines, cks = laid(src)
        self.assertIn("wires-share", [c.code for c in cks])

    BELT = """
src  = Chest<requester, item=iron-plate, rate=1/s> @(0, 0)
dst  = Assembler<recipe=iron-gear-wheel>           @(11, 1)
gate = Assembler<recipe=iron-stick>                @(11, 7) when jam.iron-plate > 5
net feed: src -> dst
wire jam red: feed -> gate
"""

    def test_a_net_drives_a_wire_by_a_belt_that_reads_it(self):
        _flat, lay, _lines, cks = laid(self.BELT)
        belt, = [k for k, v in with_attr(lay, "read").items() if v == "hold"]
        self.assertEqual(lay.entities[belt].attrs["net"], "feed")
        self.assertIn(belt, {w.a for w in lay.wires} | {w.b for w in lay.wires})
        self.assertEqual(cks, [])

    def test_a_belt_on_no_wire_keeps_no_reading_in_the_game(self):
        src = self.BELT.replace(" when jam.iron-plate > 5", "").replace("feed -> gate", "feed")
        _flat, _lay, _lines, cks = laid(src)
        self.assertEqual([c.code for c in cks], ["no-wire"])
        self.assertIn("a belt that is on no wire", cks[0].msg)

    def test_a_network_condition_on_a_machine(self):
        _flat, lay, _lines, cks = laid("g = Assembler<recipe=iron-gear-wheel> @(1, 1) "
                                       "when network.iron-gear-wheel < 100\n")
        self.assertEqual(lay.entities["g/m0"].attrs["logistic"], "iron-gear-wheel<100")
        self.assertEqual(lay.wires, [])


class GatedNetTest(unittest.TestCase):
    SRC = """
signal low = signal-L
src  = Chest<requester, item=iron-plate, rate=1/s> @(0, 0)
dst  = Assembler<recipe=iron-gear-wheel>           @(3, 1)
k    = Constant<signals="low=1">                   @(0, 4)
net feed: src -> dst  when ctl.low > 0
wire ctl red: k -> feed
"""

    def test_every_inserter_of_a_gated_net_takes_the_condition_and_joins_the_wire(self):
        flat, lay, lines, cks = laid(self.SRC)
        self.assertEqual(with_attr(lay, "if"), {"~feed/i0": "signal-L>0"})
        self.assertEqual(lay.wires, [fkp.Wire("ctl", "red", "k/m0", "~feed/i0")])
        self.assertIn(("gate-open", "net feed"), checks(flat, "gate-open"))   # no behave cycle
        self.assertEqual(cks, [])

    def test_a_belt_only_route_is_switched_at_one_belt(self):
        # 3.0.2-lab (Rory 11-08: "connect a wire right to a belt and enable or disable flow"):
        # a gated net with no hand or pump on its route gates its first belt past the joins
        src = """
signal low = signal-L
module Pass box (0,0) (11,3) {
  port a : in iron-plate  @(0, 1, w)
  port b : in iron-plate  @(0, 2, w)
  port o : out iron-plate @(11, 1, e)
  k = Constant<signals="low=1"> @(5, 3)
  net t: a, b -> o  when ctl.low > 0
  wire ctl red: k -> t
}
p = Pass @(0, 0)
"""
        flat, lay, lines, cks = laid(src)
        gated = with_attr(lay, "if")
        self.assertEqual(list(gated.values()), ["signal-L>0"], gated)
        (belt,) = gated
        self.assertEqual(lay.entities[belt].name, "transport-belt")
        self.assertIn(belt, {e for w in lay.wires for e in (w.a, w.b)})
        self.assertNotIn(("gate-open", "net p/t"), [c for c in checks(flat) if "ungated" in str(c)])

    def test_a_behave_cycle_on_its_wire_answers_gated(self):
        flat = flat_of(self.SRC + "behave b on ctl {\n  cycle open: 1 s on, 1 s off\n}\n")
        self.assertEqual(checks(flat, "gate-open"), [])

    def test_an_instance_condition_reads_it_on_a_wire_of_its_own(self):
        src = self.SRC.replace("when ctl.low > 0", "when src.iron-plate > 10").replace(
            "wire ctl red: k -> feed", "")
        _flat, lay, _lines, _cks = laid(src)
        self.assertEqual(with_attr(lay, "if"), {"~feed/i0": "iron-plate>10"})
        self.assertEqual({w.net for w in lay.wires}, {"src.signals"})


class CodecTest(unittest.TestCase):
    def test_the_settings_and_wires_go_into_the_blueprint_and_come_back(self):
        text = """fkp 2 factory plant
box 0,0 15,15
wire fuel_ctl red
w fuel_ctl red ~fuel/i0 reactor/m0
e reactor/m0 nuclear-reactor 4,7 read=temperature signal=signal-T
e ~fuel/i0 inserter 1,6 W net=fuel if=signal-T<550
e ~o/i0 fast-inserter 1,9 E net=o filter=circuit logistic=iron-gear-wheel>=100
"""
        lay = fkp.loads(text)
        bp = codec.fkp_to_blueprint(lay, CAT)
        ents, wires = bp_entities(bp)
        by = {e["tags"]["src"]: e for e in ents}
        # the plant's own settings, as plant-w3.json has them
        self.assertEqual(by["~fuel/i0"]["control_behavior"], {
            "circuit_enabled": True, "circuit_condition": {
                "first_signal": {"type": "virtual", "name": "signal-T"}, "constant": 550,
                "comparator": "<"}})
        self.assertEqual(by["reactor/m0"]["control_behavior"], {
            "read_temperature": True, "temperature_signal": {"type": "virtual",
                                                             "name": "signal-T"}})
        self.assertEqual(by["~o/i0"]["control_behavior"]["logistic_condition"]["comparator"], "≥")
        self.assertTrue(by["~o/i0"]["use_filters"])
        self.assertEqual(wires, [[1, 1, 2, 1]])
        self.assertEqual(fkp.dumps(codec.blueprint_to_fkp(bp)), fkp.dumps(lay))

    def test_a_blueprint_without_the_typed_settings_keeps_its_config(self):
        rows = [{"src": "x/i0", "name": "inserter", "x": 0.5, "y": 0.5, "direction": 0,
                 "attrs": {"config": codec.config_text({"control_behavior": {
                     "circuit_enabled": True}})}}]
        back, _desc = codec.read_blueprint(codec.blueprint(rows))
        self.assertIn("control_behavior", back[0]["attrs"]["config"])

    def test_a_belt_reads_by_the_keys_the_game_keeps(self):
        # measured on a laptop test server (2.0.77, the lead engineer, 2026-10-22): read_contents
        # arrived false; these come back as written
        self.assertEqual(codec.control_behavior({"read": "hold"}), {"control_behavior": {
            "circuit_read_hand_contents": True, "circuit_contents_read_mode": 1}})
        self.assertEqual(codec.control_behavior({"read": "pulse"})["control_behavior"]
                         ["circuit_contents_read_mode"], 0)

    def game_export(self, attrs, change=None):
        """A one-entity blueprint as the game exports it: its tags kept, an item signal's type
        dropped (the game's default); ``change`` edits its control_behavior first."""
        lay = fkp.loads("fkp 2 factory f\nbox 0,0 3,3\n")
        lay.put("~n/i0", "fast-inserter", 1, 1, 4, dict({"net": "n"}, **attrs))
        bp = json.loads(zlib.decompress(base64.b64decode(codec.fkp_to_blueprint(lay)[1:])))
        cb = bp["blueprint"]["entities"][0]["control_behavior"]
        for cond in ("logistic_condition", "circuit_condition"):
            if cond in cb:
                cb[cond]["first_signal"].pop("type")
        if change:
            change(cb)
        text = json.dumps(bp, separators=(",", ":"))
        return codec.blueprint_to_fkp("0" + base64.b64encode(zlib.compress(
            text.encode())).decode()).entities["~n/i0"].attrs

    def test_a_game_export_without_the_item_type_reads_back_as_written(self):
        got = self.game_export({"logistic": "iron-plate<100"})
        self.assertEqual(got.get("logistic"), "iron-plate<100")
        self.assertNotIn("config", got)

    def test_settings_changed_in_the_game_win_over_the_tags(self):
        got = self.game_export({"logistic": "iron-plate<100"},
                               lambda cb: cb["logistic_condition"].update(constant=40))
        self.assertNotIn("logistic", got)
        self.assertEqual(json.loads(got["config"])["control_behavior"]["logistic_condition"]
                         ["constant"], 40)

    def test_a_constant_combinator_sends_with_quality(self):
        f = codec.control_behavior({"signals": "signal-A:1|iron-plate:5"})
        rows = f["control_behavior"]["sections"]["sections"][0]["filters"]
        self.assertEqual([(r["type"], r["name"], r["quality"], r["count"]) for r in rows],
                         [("virtual", "signal-A", "normal", 1), ("item", "iron-plate", "normal",
                                                                5)])


class RelayTest(unittest.TestCase):
    """A paste over a standing entity didn't take its new settings in the 2039 run ("a limit
    change is not re-pasted"): the record's signature says what was pasted. 2.0 ordered such an
    entity up so the paste laid it fresh; since 2.1 the codec writes every setting, and the paste
    writes them in place (laid fresh only as a ghost, or a drill)."""

    def setUp(self):
        from tests.test_sense import surface, live_as_designed
        self.s = surface()
        self.rec = own.rows_of(self.s)
        self.live = copy.deepcopy(live_as_designed(self.s))
        self.key = next(k for k, e in sorted(self.s.entities.items())
                        if CAT.kind(e.name) == "inserter")

    def changed(self):
        s = copy.deepcopy(self.s)
        s.entities[self.key].attrs["logistic"] = "iron-plate<100"
        return s

    def test_a_new_limit_is_laid_fresh_and_an_unchanged_design_is_not(self):
        from tests.test_sense import AREA, WATCH
        from fkcore import sense
        rep = sense.sense(self.s, self.live, CAT, AREA, WATCH, own=self.rec)
        self.assertEqual(own.resettled(self.rec, self.s, rep.verdicts), [])
        s = self.changed()
        got = own.resettled(self.rec, s, sense.sense(s, self.live, CAT, AREA, WATCH,
                                                     own=self.rec).verdicts)
        self.assertEqual([v.key for v in got], [self.key])

    def test_a_record_from_before_signatures_lays_nothing_fresh(self):
        old = {k: own.Row(r.key, r.name, r.x, r.y, r.dir, r.net, own.UNKNOWN)
               for k, r in self.rec.items()}
        from tests.test_sense import AREA, WATCH
        from fkcore import sense
        s = self.changed()
        self.assertEqual(own.resettled(old, s, sense.sense(s, self.live, CAT, AREA, WATCH,
                                                           own=old).verdicts), [])

    def test_the_apply_writes_it_in_place(self):
        from tests.test_own import FakeRcon, snapshot_of
        from tests.test_sense import NETS, WATCH
        r = FakeRcon()
        s = self.changed()
        with mock.patch.object(link, "snapshot", snapshot_of(self.live)), \
                mock.patch.object(link, "paste", lambda *a, **k: "0"):
            rep = applymod.apply(r, s, CAT, None, policy=WATCH, net_items=NETS,
                                 own=self.rec)
        e = s.entities[self.key]
        self.assertEqual(r.ordered, [])
        # 68-paste: the fixture's machines stand with no recipe read, so the paste writes
        # theirs too (settings-changed is a settings verdict)
        self.assertEqual(rep.resettled, [])
        self.assertEqual([w for w in rep.written if w[0] == self.key],
                         [(self.key, "the design changed its settings")])
        self.assertIn("written in place 3 (the paste sets them on what stands): mini/gears/i0 ",
                      "\n".join(rep.lines()))
        self.assertIsNotNone(rep.own[own.at(e.name, e.x, e.y)].sig)   # a composed entity's origin

    def test_the_record_keeps_signatures_on_disk(self):
        import os
        import shutil
        import tempfile
        d = tempfile.mkdtemp(prefix="fkcirc-")
        self.addCleanup(shutil.rmtree, d, True)
        rec = own.rows_of(self.changed())
        own.save(d, "nauvis", rec)
        self.assertEqual(own.load(d, "nauvis"), rec)
        with open(own.path(d, "nauvis"), encoding="utf-8") as fh:
            self.assertIn('"sigs": true', fh.read())
        self.assertTrue(os.path.exists(own.path(d, "nauvis")))


class ComposeTest(unittest.TestCase):
    def test_wires_reach_the_surface_and_the_paste(self):
        from fkcore import compose
        fac = fkp.loads("""fkp 2 factory mall
box 0,0 5,1
wire w red
w w red a/c0 ~n/i0
e a/c0 iron-chest 0,0
e ~n/i0 inserter 1,0 E net=n if=iron-plate<5
""")
        surf = fkp.loads("fkp 2 surface nauvis\nplot mall origin 10,10 rot 0 box 0,0 5,1\n")
        s = compose.compose(surf, {"mall": fac}, CAT)
        self.assertEqual(s.wires, [fkp.Wire("mall/w", "red", "nauvis:mall/a/c0",
                                            "nauvis:mall/~n/i0")])
        rows = applymod.scope_rows(s)
        _ents, wires = bp_entities(applymod.paste_blueprint(rows, s, CAT))
        self.assertEqual(wires, [[1, 1, 2, 1]])


if __name__ == "__main__":
    unittest.main()
