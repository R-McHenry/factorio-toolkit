"""The oracle on a sushi net (N7, N10; the provisional call in NOTES.md "Third corpus batch"):
each driver is given SUSHI_TRICKLE of each of its items, each consumer's chest or end is drained,
each consumer is read as each item arriving or not, and a net whose drivers back up is a jam when
an ordinary end or a sushi consumer stops with it. No game."""
import json
import math
import unittest
from types import SimpleNamespace
from unittest import mock

from fk.asks.table import AskRow, JOINING, POLICY
from fk.design.model import CONSUMER, DRIVER
from fk.judge.table import JudgeRow
from fk.oracle import oracle as O
from tests import _oracle_fakes as F


def sushi_design():
    nets = {"mix": SimpleNamespace(sushi=True, scope="", connections=()),
            "packs": SimpleNamespace(sushi=False, scope="", connections=())}
    root = SimpleNamespace(name="root")
    root.root = root
    return SimpleNamespace(name="s", root=root, nets=nets, ports={})


def sushi_table():
    return SimpleNamespace(rows=(
        AskRow("mix", "a1.feed", CONSUMER, ("copper-plate", "iron-gear-wheel"), 0.0, JOINING),
        AskRow("mix", "cu.take", DRIVER, ("copper-plate",), 0.0, JOINING),
        AskRow("mix", "end.fill", CONSUMER, ("copper-plate", "iron-gear-wheel"), 0.0, JOINING),
        AskRow("mix", "two.take", DRIVER, ("copper-plate", "iron-gear-wheel"), 0.0, JOINING),
        AskRow("packs", ".red", CONSUMER, ("automation-science-pack",), 0.3, POLICY),
    ))


def conn(port, role, kind, items, **kw):
    return O.Connection(port, port, role, kind, items=tuple(items), key=port, **kw)


def oracle_with(design, table, conns):
    o = O.Oracle(factorio="", research="none")
    p = SimpleNamespace(by_port={(c.port, c.role): [c] for c in conns},
                        connections={c.name: c for c in conns}, resolved=(design, table),
                        findings=(), roles={})
    o.placements = [p]
    return o, p


class SupplySinkTest(unittest.TestCase):
    def setUp(self):
        self.d, self.t = sushi_design(), sushi_table()
        self.cu = conn("cu.take", DRIVER, "chest", ["copper-plate"])
        self.two = conn("two.take", DRIVER, "end", ["copper-plate", "iron-gear-wheel"])
        self.end = conn("end.fill", CONSUMER, "chest", ["copper-plate", "iron-gear-wheel"])
        self.o, self.p = oracle_with(self.d, self.t, [self.cu, self.two, self.end])

    def test_N10_a_sushi_driver_is_metered_at_the_trickle_of_each_item(self):
        with mock.patch.object(O.Oracle, "_supply") as sup:
            self.o.supply(self.d, self.t, "cu.take")
            self.o.supply(self.d, self.t, "two.take")
        rates = [c.args[2] for c in sup.call_args_list]
        self.assertEqual(rates, [O.SUSHI_TRICKLE, 2 * O.SUSHI_TRICKLE])
        self.assertTrue(self.cu.sushi and self.two.sushi)

    def test_N10_a_rate_given_by_the_caller_still_stands(self):
        with mock.patch.object(O.Oracle, "_supply") as sup:
            self.o.supply(self.d, self.t, "cu.take", rate=0.5)
        self.assertEqual(sup.call_args.args[2], 0.5)

    def test_N10_a_sushi_consumers_chest_is_drained_not_padded_to_one_item(self):
        with mock.patch.object(O.Oracle, "_sink") as snk:
            self.o.sink(self.d, self.t, "end.fill")
        _p, _c, cap, intermittent, _item = snk.call_args.args
        self.assertTrue(math.isinf(cap))
        self.assertFalse(intermittent)
        self.assertTrue(self.end.sushi)

    def test_N10_an_ordinary_net_at_figure_0_is_still_intermittent(self):
        d, t = sushi_design(), F.table(F.ask("c0", figure=0.0, net="packs"))
        c = conn("c0", CONSUMER, "chest", ["iron-plate"])
        o, _p = oracle_with(d, t, [c])
        with mock.patch.object(O.Oracle, "_sink") as snk:
            o.sink(d, t, "c0")
        self.assertTrue(snk.call_args.args[3])

    def test_N10_the_nets_read_as_sushi_are_the_designs(self):
        self.assertEqual(O.sushi_nets(self.d, self.t), ("mix",))
        self.assertEqual(O.sushi_nets(F.design(["c0"]), F.table(F.ask("c0"))), ())


class ReadTest(unittest.TestCase):
    """``_sushi_read`` and ``_arrivals`` over one window of 60 s."""
    SECS = 60.0

    def setUp(self):
        self.d, self.t = sushi_design(), sushi_table()

    def read(self, conns, rows=None, recipe=None):
        o, p = oracle_with(self.d, self.t, conns)
        rows = list(rows or [JudgeRow(r.net, r.port, r.role, r.figure, None, 0.0, True, False,
                                      False) for r in self.t.rows])
        findings = []
        rec = {"ingredients": recipe or [], "products": []}
        with mock.patch.object(O.Oracle, "_send", return_value=json.dumps(rec)):
            arrived, jams, lines = o._sushi_read(p, self.d, self.t, rows, self.SECS, {}, findings)
        return arrived, jams, lines, rows, findings

    def chest_conns(self, *, cu_out=60, two_out=(60, 60), end_in=(30, 30)):
        cu = conn("cu.take", DRIVER, "chest", ["copper-plate"], mode="meter",
                  acc={"copper-plate": cu_out})
        two = conn("two.take", DRIVER, "end", ["copper-plate", "iron-gear-wheel"], mode="meter",
                   acc={"copper-plate": two_out[0], "iron-gear-wheel": two_out[1]})
        end = conn("end.fill", CONSUMER, "chest", ["copper-plate", "iron-gear-wheel"],
                   mode="drain", acc={"copper-plate": end_in[0], "iron-gear-wheel": end_in[1]})
        return [cu, two, end]

    def test_N10_a_consumers_line_names_each_item_arrived_or_not(self):
        _a, _j, lines, rows, _f = self.read(self.chest_conns(end_in=(30, 0)))
        i = [r.port for r in self.t.rows].index("end.fill")
        self.assertEqual(lines[i], "end.fill (consumer): sushi net mix, copper-plate arrived, "
                                   "iron-gear-wheel not arrived")
        self.assertFalse(rows[i].met)
        self.assertTrue(rows[i].joined)

    def test_N10_every_item_arriving_is_met_and_nothing_jams(self):
        arrived, jams, _l, rows, findings = self.read(self.chest_conns())
        i = [r.port for r in self.t.rows].index("end.fill")
        self.assertTrue(rows[i].met)
        self.assertEqual(jams, ())
        self.assertEqual(findings, [])
        self.assertIn(("mix", "end.fill", CONSUMER, "iron-gear-wheel", True), arrived)

    def test_N10_a_drivers_line_says_its_trickle_and_what_the_belt_took(self):
        _a, _j, lines, _r, _f = self.read(self.chest_conns())
        i = [r.port for r in self.t.rows].index("cu.take")
        self.assertEqual(lines[i], "cu.take (driver): sushi net mix, given 1/s of each item, "
                                   "the belt took copper-plate 1.000/s")

    def test_N10_backed_up_drivers_with_every_end_fed_are_a_full_belt_warning(self):
        _a, jams, _l, _r, findings = self.read(self.chest_conns(cu_out=18))
        self.assertEqual(jams, ())
        self.assertEqual([(f.code, f.warning) for f in findings], [("sushi-full", True)])

    def test_N10_backed_up_drivers_with_an_ordinary_end_short_are_a_jam_not_a_route_fault(self):
        rows = [JudgeRow(r.net, r.port, r.role, r.figure, None,
                         0.0 if r.port == ".red" else 1.0, r.port != ".red", True, False)
                for r in self.t.rows]
        _a, jams, _l, _r, findings = self.read(self.chest_conns(cu_out=0, two_out=(0, 0),
                                                                 end_in=(0, 0)), rows=rows)
        self.assertEqual(jams, ("mix",))
        (f,) = findings
        self.assertEqual((f.code, f.where, f.warning), ("sushi-jam", "mix", False))
        self.assertIn(".red 0.000/s of 0.300/s (the jam, not a route fault)", f.msg)
        self.assertIn("copper-plate at end.fill", f.msg)

    def test_N10_a_machine_consumers_inflow_is_its_slots_change_and_what_its_cycles_took(self):
        a1 = conn("a1.feed", CONSUMER, "machine", ["copper-plate", "iron-gear-wheel"],
                  acc={"recipe": "automation-science-pack", "cycles": 3.0},
                  inp={"copper-plate": 2, "iron-gear-wheel": 0},
                  inp0={"copper-plate": 1, "iron-gear-wheel": 3})
        got = dict((it, ok) for _n, port, _r, it, ok in self.read(
            [a1], recipe=[["copper-plate", 1], ["iron-gear-wheel", 1]])[0] if port == "a1.feed")
        # copper: 2 - 1 + 3 = 4 in; gears: 0 - 3 + 3 = 0 in (it ran on what it held)
        self.assertEqual(got, {"copper-plate": True, "iron-gear-wheel": False})

    def test_N10_a_machine_that_ran_nothing_is_read_as_nothing_arriving(self):
        a1 = conn("a1.feed", CONSUMER, "machine", ["copper-plate", "iron-gear-wheel"])
        arrived = self.read([a1])[0]
        self.assertEqual({ok for *_x, ok in arrived}, {False})


class HeadLineTest(unittest.TestCase):
    def test_N10_the_head_says_how_the_oracle_drives_sushi_nets(self):
        from tests.test_oracle_report import FakeOracle, win
        FakeOracle.seq = [win(1.0)] * 3
        d = sushi_design()
        t = F.table(F.ask("c0", net="mix"))
        with mock.patch.object(O, "Oracle", FakeOracle):
            m = O.measure(d, None, t, research="none")
        self.assertEqual(m.lines[3], O.sushi_line(("mix",)))
        self.assertIn(f"{O.SUSHI_TRICKLE:g} of each of its items a second", m.lines[3])

    def test_N10_no_sushi_net_no_head_line(self):
        from tests.test_oracle_report import FakeOracle, win
        FakeOracle.seq = [win(1.0)] * 3
        with mock.patch.object(O, "Oracle", FakeOracle):
            m = O.measure(F.design(["c0"]), None, F.table(F.ask("c0")), research="none")
        self.assertFalse(any(x.startswith("sushi:") for x in m.lines))


if __name__ == "__main__":
    unittest.main()
