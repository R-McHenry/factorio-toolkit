"""The oracle's offline parts (SPEC part 10: O1, O3, O4, O5, O7; NOTES "Game-side leftovers" O4
warmup and "Oracle, corpus findings" the force line): the steady-window rule on scripted windows,
a measurement's shape and lines, the force line, tick counting, and what a script may send. An
``Oracle`` is built but never started: its game calls are replaced where a test needs them, so
no game runs. Lua mode's own run (groups, moves, the not-moved list of O7) needs a game and is
not tested here; only its pure helpers are."""
import dataclasses
import inspect
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

from fk import config
from fk.design.model import CONSUMER, DRIVER
from fk.game.link import LinkError
from fk.judge.table import JudgeRow
import importlib
LM = importlib.import_module("fk.oracle.lua_mode")
from fk.oracle import oracle as O
from fk.oracle import standin as S
from fk.report import Misuse
from tests import _oracle_fakes as F
from tests._marks import xfail

TICKS = 3600


def setUpModule():
    """F2: these tests read inserter hands, so the force is stated (research none)."""
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


def win(*gots, driver=None):
    """One window's measurement: consumers c0, c1 ... at ``gots``, a driver at ``driver``."""
    rows = [F.row(f"c{i}", g) for i, g in enumerate(gots)]
    if driver is not None:
        rows.append(F.row("s0", driver, role=DRIVER))
    return F.measurement(*rows, ticks=TICKS)


def windows(seq, settle=0.02, max_windows=20):
    o = F.WindowOracle(seq)
    m, n = O._windows(o, F.design(name="demo"), F.table(), TICKS, settle, max_windows)
    return m, n, o


class AgreeTest(unittest.TestCase):
    def test_O4_two_windows_agree_within_two_percent(self):
        self.assertTrue(O._agree(win(10.0), win(10.19), 0.02, TICKS))
        self.assertFalse(O._agree(win(10.0), win(10.3), 0.02, TICKS))

    def test_O4_or_within_two_items_a_window(self):
        # 2 items in a 60 s window is 1/30 per second: a small figure steps by whole items
        self.assertTrue(O._agree(win(0.1), win(0.1 + 2 * 60.0 / TICKS), 0.02, TICKS))
        self.assertFalse(O._agree(win(0.1), win(0.1 + 3 * 60.0 / TICKS), 0.02, TICKS))

    def test_O4_only_the_consumers_are_read_where_there_are_any(self):
        self.assertTrue(O._agree(win(5.0, driver=1.0), win(5.0, driver=9.0), 0.02, TICKS))

    def test_O4_every_figure_where_there_is_no_consumer(self):
        a = F.measurement(F.row("s0", 1.0, role=DRIVER))
        b = F.measurement(F.row("s0", 2.0, role=DRIVER))
        self.assertFalse(O._agree(a, b, 0.02, TICKS))


class WindowsTest(unittest.TestCase):
    def test_O4_counting_is_accepted_once_three_windows_agree(self):
        m, n, o = windows([win(1.0), win(4.0), win(6.0), win(6.05), win(6.02), win(9.9)])
        self.assertEqual(n, 5)
        self.assertEqual(o.advanced, [(TICKS, False)] * 5)
        self.assertAlmostEqual(m.rows[0].got, (6.0 + 6.05 + 6.02) / 3)
        self.assertEqual(m.ticks, 3 * TICKS)
        self.assertNotIn("not-steady", [f.code for f in m.findings])

    def test_O4_a_slow_ramp_is_not_taken_for_steady(self):
        # each window agrees with the one before (1.5%) but not with the one two before
        seq = [win(10.0 * 1.015 ** k) for k in range(8)] + [win(12.0)] * 3
        m, n, _o = windows(seq)
        self.assertEqual(n, 11)
        self.assertAlmostEqual(m.rows[0].got, 12.0)

    def test_O4_never_steady_after_twenty_windows_says_so_and_takes_the_later_half(self):
        seq = [win(10.0 if k % 2 else 12.0) for k in range(25)]
        m, n, o = windows(seq)
        self.assertEqual(n, 20)
        self.assertEqual(len(o.advanced), 20)
        nots = [f for f in m.findings if f.code == "not-steady"]
        self.assertEqual(len(nots), 1)
        self.assertFalse(nots[0].warning)          # an error: no admission on it (C2)
        self.assertIs(m.steady, False)
        self.assertIn("20 windows", nots[0].msg)
        self.assertAlmostEqual(m.rows[0].got, 11.0)        # the mean of the last 10
        self.assertEqual(m.ticks, 10 * TICKS)

    def test_O4_no_settle_takes_the_one_window(self):
        m, n, _o = windows([win(3.0), win(9.0)], settle=None)
        self.assertEqual(n, 1)
        self.assertEqual(m.rows[0].got, 3.0)

    def test_O4_an_intermittent_rows_alone_is_averaged_too(self):
        seq = [F.measurement(F.row("c0", 1.0), F.row("i0", a, intermittent=True))
               for a in (0.5, 0.5, 0.5)]
        m, n, _o = windows(seq)
        self.assertEqual(n, 3)
        self.assertEqual(m.rows[1].alone, 0.5)
        self.assertIsNone(m.rows[1].together)


class FakeOracle:
    """What ``measure`` calls on an ``Oracle``, with scripted windows and no game."""
    seq = []

    def __init__(self, *, factorio=None, research="none", **_kw):
        self.research = research
        self.hands = dict(zip(("hand", "bulk_hand", "belt_stack"),
                              {"none": (1, 1, 1), "all": (4, 12, 4)}[research]))
        self._w = F.WindowOracle(self.seq)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    force_line = O.Oracle.force_line
    power_line = staticmethod(O.Oracle.power_line)

    def place(self, layout, **kw):
        return SimpleNamespace(connections={}, by_port={}, power={"eei": 1}, dark=0)

    def research_for(self, packs):
        return ""

    def _lookup(self, p, port, role):
        return [SimpleNamespace(kind="none")]

    def advance(self, ticks, *, warmup=False):
        self._w.advance(ticks, warmup=warmup)

    def measured(self, design, table, *, placement=None):
        return self._w.measured(design, table)


class MeasureReportTest(unittest.TestCase):
    def measure(self, seq, **kw):
        FakeOracle.seq = seq
        t = F.table(F.ask("c0"))
        with mock.patch.object(O, "Oracle", FakeOracle):
            return O.measure(F.design(["c0"], name="demo"), None, t, **kw)

    def test_O2_the_first_line_names_the_force(self):
        m = self.measure([win(1.0)] * 3)
        self.assertEqual(m.lines[0], "force: research none; inserter hand 1, bulk hand 1, "
                                     "belt stack 1")

    def test_O2_research_all_gives_the_hands_it_researched(self):
        m = self.measure([win(1.0)] * 3, research="all")
        self.assertEqual(m.lines[0], "force: research all; inserter hand 4, bulk hand 12, "
                                     "belt stack 4")

    def test_O4_the_second_line_says_how_many_windows_ran(self):
        m = self.measure([win(0.2), win(1.0), win(1.0), win(1.0)], ticks=TICKS, warmup=600)
        self.assertEqual(m.lines[1], f"oracle: 600 ticks of warmup, then 4 windows of {TICKS} "
                                     "ticks, the last three agreeing")

    def test_O4_a_measurement_that_never_settles_says_so(self):
        m = self.measure([win(10.0 if k % 2 else 12.0) for k in range(20)], max_windows=6)
        self.assertEqual(m.lines[1], "oracle: 1800 ticks of warmup, then 6 windows of 3600 ticks, "
                                     "NOT STEADY: the figures are no steady state")
        self.assertIn("not-steady", [f.code for f in m.findings])

    def test_O2_the_third_line_says_what_power_the_oracle_added(self):
        m = self.measure([win(1.0)] * 3)
        self.assertTrue(m.lines[2].startswith("power: 1 energy interfaces"), m.lines[2])


class ForceTest(unittest.TestCase):
    def test_O2_the_force_line_from_the_hands_the_game_reported(self):
        o = O.Oracle(factorio="", research="none")
        o.hands = {"hand": 1, "bulk_hand": 1, "belt_stack": 1}
        self.assertEqual(o.force_line(), "force: research none; inserter hand 1, bulk hand 1, "
                                         "belt stack 1")

    def test_O2_named_technologies_are_listed_in_the_force_line(self):
        o = O.Oracle(factorio="", research="logistics,automation")
        self.assertEqual(o.research, ("logistics", "automation"))
        o.hands = {"hand": 2, "bulk_hand": 2, "belt_stack": 1}
        self.assertIn("research logistics,automation;", o.force_line())

    def test_O2_no_named_technology_is_research_none(self):
        self.assertEqual(O.Oracle(factorio="", research="").research, "none")
        self.assertEqual(O.Oracle(factorio="", research=()).research, "none")

    def test_F2_C7_the_oracles_forces_hands_are_the_stated_forces(self):
        from fk import force
        self.assertEqual(force.force_of("none").hands, (1, 1))
        self.assertEqual(force.force_of("all").hands, (4, 12))
        self.assertFalse(hasattr(config, "HANDS"))          # no silent default (F2)
        self.assertEqual(O.Oracle(factorio="").research, "none")    # the stated force's

    def test_F2_an_oracle_with_no_force_stated_stops_listing_the_options(self):
        from fk import force
        old = force.stated()
        force.clear()
        try:
            with self.assertRaises(force.NoForce) as e:
                O.Oracle(factorio="")
            self.assertIn("none, all, or named technologies", str(e.exception))
        finally:
            force.force(old.research)

    def test_O2_hands_and_belt_stack_are_checked(self):
        for kw in ({"hands": (0, 1)}, {"hands": (1,)}, {"belt_stack": 0}):
            with self.subTest(kw=kw), self.assertRaises(Misuse):
                O.Oracle(factorio="", **kw)


class OfflineOracle(O.Oracle):
    """An ``Oracle`` whose game is a tick counter: ``_run`` moves it, ``_service`` and
    ``_send`` do nothing."""

    def __init__(self, **kw):
        super().__init__(factorio="", **kw)
        self.now = O.START_TICK
        self.runs = []

    def tick(self):
        return self.now

    def _run(self, n, now):
        assert now == self.now
        self.runs.append(n)
        self.now += n

    def _service(self, dt, now, reset=False):
        pass


class TicksTest(unittest.TestCase):
    def test_O4_time_is_advanced_by_exact_game_ticks_in_chunks(self):
        o = OfflineOracle(chunk=120)
        self.assertEqual(o.advance(250), O.START_TICK + 250)
        self.assertEqual(o.runs, [120, 120, 10])
        self.assertEqual(o._window, 250)

    def test_O4_warmup_ticks_are_run_then_forgotten(self):
        o = OfflineOracle()
        o.advance(100)
        o.advance(500, warmup=True)
        self.assertEqual(o._window, 0)
        self.assertEqual(o.now, O.START_TICK + 600)
        o.advance(60)
        self.assertEqual(o._window, 60)

    def test_O4_negative_ticks_are_refused(self):
        with self.assertRaises(Misuse):
            OfflineOracle().advance(-1)

    def test_O4_a_measurement_with_no_ticks_advanced_is_refused(self):
        o = OfflineOracle()
        o.placements = [SimpleNamespace(resolved=None)]
        d, t = F.design(), F.table()
        o.placements[0].resolved = (d, t)
        with self.assertRaises(Misuse):
            o.measured(d, t)


class MeasuredTest(unittest.TestCase):
    """``Oracle.measured`` over connections whose counts are set by hand (no game)."""

    def setUp(self):
        self.o = OfflineOracle()
        self.d = F.design(["c0", "s0", "i0", "x0"])
        self.t = F.table(F.ask("c0", figure=2.0), F.ask("s0", role=DRIVER, figure=0.0),
                         F.ask("i0", figure=0.5, intermittent=True), F.ask("x0", figure=1.0))

        def conn(port, role, acc, mode):
            return O.Connection(name=port, port=port, role=role, kind="chest",
                                items=("iron-plate",), mode=mode, acc=dict(acc))
        self.p = O.Placement(id=1, name="p", at=(0, 0, 0), box=(0, 0, 0, 0), layout=None,
                             things={}, tile={}, built=0, revived=0)
        self.p.by_port = {("c0", CONSUMER): [conn("c0", CONSUMER, {"iron-plate": 120}, "cap")],
                          ("s0", DRIVER): [conn("s0", DRIVER, {"iron-plate": 180}, "top")],
                          ("i0", CONSUMER): [conn("i0", CONSUMER, {"iron-plate": 1},
                                                  "intermittent")],
                          ("x0", CONSUMER): [O.Connection(name="x0", port="x0", role=CONSUMER,
                                                          kind="none", why="nothing stands")]}
        self.p.connections = {c.name: c for cs in self.p.by_port.values() for c in cs}
        self.p.resolved = (self.d, self.t)
        self.o.placements = [self.p]
        self.o._window = 3600

    def test_O5_a_measurement_is_a_judge_row_for_each_ask_row(self):
        m = self.o.measured(self.d, self.t)
        self.assertEqual([type(r) for r in m.rows], [JudgeRow] * 4)
        self.assertEqual([(r.port, r.role, r.asked) for r in m.rows],
                         [(a.port, a.role, a.figure) for a in self.t.rows])
        self.assertEqual(m.ticks, 3600)

    def test_O5_got_is_the_count_over_the_windows_seconds(self):
        rows = {r.port: r for r in self.o.measured(self.d, self.t).rows}
        self.assertEqual(rows["c0"].together, 2.0)
        self.assertTrue(rows["c0"].met)
        self.assertEqual(rows["s0"].together, 3.0)
        self.assertTrue(rows["s0"].met)                 # a driver with no rate is met

    def test_O2_an_intermittent_connections_figure_is_in_alone(self):
        rows = {r.port: r for r in self.o.measured(self.d, self.t).rows}
        self.assertTrue(rows["i0"].intermittent)
        self.assertIsNone(rows["i0"].together)
        self.assertAlmostEqual(rows["i0"].alone, 1 / 60)
        self.assertTrue(rows["i0"].joined)

    def test_O5_a_connection_nothing_stands_for_comes_back_unmeasured(self):
        rows = {r.port: r for r in self.o.measured(self.d, self.t).rows}
        self.assertIsNone(rows["x0"].got)
        self.assertFalse(rows["x0"].met)

    def test_O5_the_lines_say_asked_against_got(self):
        m = self.o.measured(self.d, self.t)
        self.assertEqual(m.lines, ("c0 (consumer): asked 2.000, got 2.000",
                                   "s0 (driver): asked 0.000, got 3.000",
                                   "i0 (consumer): asked 0.500, got 0.017",
                                   "x0 (consumer): asked 1.000, got -"))

    def test_O4_measuring_opens_a_new_window(self):
        self.o.measured(self.d, self.t)
        self.assertEqual(self.o._window, 0)
        self.assertEqual(self.p.by_port[("c0", CONSUMER)][0].acc, {})


class ScriptTest(unittest.TestCase):
    def test_O3_no_public_call_of_the_oracle_takes_lua_text(self):
        for name, fn in inspect.getmembers(O.Oracle, inspect.isfunction):
            if name.startswith("_"):
                continue
            params = set(inspect.signature(fn).parameters)
            with self.subTest(call=name):
                self.assertFalse(params & {"lua", "code", "body", "script"}, params)

    def test_O3_lua_that_registers_anything_is_refused_before_it_is_sent(self):
        for bad in ("script.on_event(defines.events.on_tick, f)", "commands.add_command('x')",
                    "remote.add_interface('x', {})", "script.on_nth_tick(60, f)"):
            with self.subTest(lua=bad), self.assertRaises(LinkError):
                S.assert_safe(bad)
        self.assertEqual(S.assert_safe("rcon.print(game.tick)"), "rcon.print(game.tick)")

    def test_O1_an_oracle_not_running_sends_nothing(self):
        with self.assertRaises(O.OracleError):
            O.Oracle(factorio="")._send("rcon.print(1)")

    def test_O1_destroy_deletes_everything_the_oracle_wrote(self):
        o = O.Oracle(factorio="")
        o.dir = tempfile.mkdtemp(prefix="fk-oracle-test-")
        with open(os.path.join(o.dir, "x.txt"), "w") as f:
            f.write("x")
        path = o.dir
        o.destroy()
        self.assertFalse(os.path.exists(path))
        self.assertIsNone(o.dir)


class LuaModeHelpersTest(unittest.TestCase):
    """The pure parts of Lua mode's settling and its recipe lines (O7)."""

    def w(self, took, made, per=()):
        return (list(took), [], made, list(per))

    def test_O7_the_settle_test_reads_the_sinks_where_there_are_any(self):
        self.assertEqual(LM._steady(self.w([1.0, 2.0], {"r": {"products": {"a": 9.0}}})),
                         [1.0, 2.0])

    def test_O7_with_no_sink_it_reads_the_recipes(self):
        w = self.w([], {"r": {"machines": 1, "ran": 1, "products": {"b": 2.0, "a": 1.0}}})
        self.assertEqual(LM._steady(w), [1.0, 2.0])

    def test_O7_a_recipe_line_counts_the_most_machines_any_window_read(self):
        a = self.w([1.0], {"smelt": {"machines": 10, "ran": 9, "products": {"p": 1.0}}},
                   [(1.0, 1, "smelt")])
        b = self.w([3.0], {"smelt": {"machines": 11, "ran": 11, "products": {"p": 3.0}}},
                   [(3.0, 3, "smelt")])
        took, gave, made, per = LM._mean([a, b])
        self.assertEqual(took, [2.0])
        self.assertEqual(made["smelt"]["machines"], 11)
        self.assertEqual(made["smelt"]["ran"], 11)
        self.assertEqual(made["smelt"]["products"], {"p": 2.0})
        self.assertEqual(per, [(2.0, 2.0, "smelt")])

    def test_O7_cycles_are_finished_plus_bonus_over_productivity(self):
        self.assertEqual(LM._cycles((10, "r")), 10.0)
        self.assertAlmostEqual(LM._cycles((10, "r", 2.0, 0.2)), 10.0)

    def test_O7_an_empty_lua_array_reads_as_zeros(self):
        self.assertEqual(LM._list({}, 2), [0.0, 0.0])
        self.assertEqual(LM._list({"2": 3}, 2), [0.0, 3.0])
        self.assertEqual(LM._list([1, 2], 2), [1.0, 2.0])


if __name__ == "__main__":
    unittest.main()
