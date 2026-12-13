"""The admission rule of part 12 as rewritten, through the corpus run itself (``fk.corpus.run._one``
and ``run``), on fakes: the router, the judge, Lua mode and the oracle are scripted, so no game
runs (C1, C2, C4, C7).

``tests/test_corpus_admit.py`` holds ``admit`` (one entry measured for admission); these hold the
run's own reading of the same rule: what ``DesignResult.admitted``, ``mark``, ``steady`` and the
report lines say for each case:

- routed against Lua mode, not against the ask and not on the judge's verdict (C1, C2);
- no complete round: measured and admitted on the last round's layout (C2, C6);
- an end where Lua mode makes nothing admits nothing (C2);
- the second tolerance marks, reported only (C7);
- a measurement that did not settle admits nothing (C2).
"""
import unittest
from types import SimpleNamespace
from unittest import mock

from fk import config
from fk.corpus import run as R
from fk.corpus.rounds import ROUNDS
from fk.design.model import DRIVER
from tests import _oracle_fakes as F
from tests._marks import xfail

ONE = R._one                    # the run's own call, kept: some tests stand a fake in R._one


class Scripted:
    """The calls ``_one`` makes, scripted. ``complete_at``: the round the judge first calls
    complete (None: none). ``own``: Lua mode's figures {port: rate}. ``rows``: the oracle's rows.
    ``steady``: the measurement's ``steady``. ``connected``: the judge's connection test."""

    def __init__(self, ports, asks, own, rows, *, complete_at=1, steady=True,
                 connected=True, measure_findings=()):
        self.design = F.design(ports)
        self.table = F.table(*asks)
        self.own = own
        self.rows = rows
        self.complete_at = complete_at
        self.steady = steady
        self.connected = connected
        self.measure_findings = tuple(measure_findings)
        self.routed = 0
        self.measured_on = []
        self.lua_calls = 0

    def route(self, design, standing, table, options=None):
        self.routed += 1
        return SimpleNamespace(layout=f"layout of round {self.routed}")

    def judge(self, design, layout, table, routed=None, options=None):
        j = F.judged(("n", self.connected))
        j.findings = ()
        j.verdict.complete = self.complete_at is not None and self.routed >= self.complete_at
        return j

    def lua_mode(self, design, table, factorio=None):
        self.lua_calls += 1
        return dict(self.own)

    def measure(self, design, layout, table, factorio=None):
        self.measured_on.append(layout)
        m = F.measurement(*self.rows, findings=self.measure_findings)
        return m.__class__(**{**m.__dict__, "steady": self.steady})

    def run_one(self, entry_own=()):
        e = SimpleNamespace(name="e", source="e.fk", script=None, research="none",
                            own=tuple(entry_own), round=None)
        with mock.patch("fk.api.force", lambda **kw: None), \
                mock.patch("fk.api.elaborate", lambda src: self.design), \
                mock.patch("fk.api.asks", lambda d: self.table), \
                mock.patch("fk.api.standing_layout", lambda d, lay=None: "standing"), \
                mock.patch("fk.api.route", self.route), \
                mock.patch("fk.api.judge", self.judge), \
                mock.patch("fk.api.lua_mode", self.lua_mode), \
                mock.patch("fk.api.measure", self.measure):
            return ONE(e, True, None)


def one(own, rows, *, asks=None, ports=None, **kw):
    asks = asks or [F.ask(r.port, r.role, r.asked, intermittent=r.intermittent) for r in rows]
    s = Scripted(ports if ports is not None else [a.port for a in asks], asks, own, rows, **kw)
    return s, s.run_one()


class RoutedAgainstLuaMode(unittest.TestCase):
    def test_C1_C2_the_run_admits_a_route_that_matches_lua_mode(self):
        s, (d, findings, version) = one({"c0": 1.0, "c1": 2.0},
                                        [F.row("c0", 0.97), F.row("c1", 2.05)])
        self.assertTrue(d.admitted, [f.text() for f in findings])
        self.assertEqual(d.steady, True)
        self.assertFalse(d.mark)
        self.assertEqual(s.lua_calls, 1)                    # the design's own figure, Lua mode

    def test_C1_C2_a_route_short_of_lua_mode_is_not_admitted_though_it_meets_its_ask(self):
        # asked 0.5/s, Lua mode makes 1/s: a route at 0.6/s meets the ask, not Lua mode
        _s, (d, _f, _v) = one({"c0": 1.0}, [F.row("c0", 0.6, asked=0.5)],
                              asks=[F.ask("c0", figure=0.5)])
        self.assertFalse(d.admitted)
        self.assertEqual(d.shares, (("c0", 0.6),))          # the share is of Lua mode, not the ask

    def test_C1_the_share_is_the_route_over_lua_mode_not_over_the_ask(self):
        # Lua mode makes 7 of an ask of 7.5; the route carries 7: share 1.0
        _s, (d, findings, _v) = one({"c0": 7.0}, [F.row("c0", 7.0, asked=7.5)],
                                    asks=[F.ask("c0", figure=7.5)])
        self.assertEqual(d.shares, (("c0", 1.0),))
        self.assertTrue(d.admitted, [f.text() for f in findings])

    def test_C4_short_by_design_is_reported_as_a_warning_and_admits(self):
        _s, (d, findings, _v) = one({"c0": 7.0}, [F.row("c0", 7.0, asked=7.5)],
                                    asks=[F.ask("c0", figure=7.5)])
        sbd = [f for f in findings if f.code == "short-by-design"]
        self.assertEqual(len(sbd), 1)
        self.assertTrue(sbd[0].warning)
        self.assertTrue(d.admitted)

    def test_C1_C2_the_judges_verdict_is_no_condition_in_the_run(self):
        # not complete at any round, the route matches Lua mode: admitted
        _s, (d, findings, _v) = one({"c0": 1.0}, [F.row("c0", 1.0)], complete_at=None)
        self.assertFalse(d.complete)
        self.assertTrue(d.admitted, [f.text() for f in findings])
        self.assertIn("not-complete", [f.code for f in findings])

    def test_C2_the_judges_connection_test_is_a_condition_in_the_run(self):
        _s, (d, _f, _v) = one({"c0": 1.0}, [F.row("c0", 1.0)], connected=False)
        self.assertFalse(d.admitted)

    def test_C2_an_intermittent_connection_must_carry_its_rate_in_the_run(self):
        ok = one({"c0": 1.0}, [F.row("c0", 1.0), F.row("i0", 0.5, asked=0.5,
                                                       intermittent=True)])[1][0]
        self.assertTrue(ok.admitted)
        short = one({"c0": 1.0}, [F.row("c0", 1.0), F.row("i0", 0.3, asked=0.5,
                                                          intermittent=True)])[1][0]
        self.assertFalse(short.admitted)

    def test_C2_drivers_are_not_measured_for_admission_in_the_run(self):
        _s, (d, _f, _v) = one({"c0": 1.0, "s0": 1.0},
                              [F.row("s0", 0.1, role=DRIVER), F.row("c0", 1.0)])
        self.assertTrue(d.admitted)

    def test_C2_the_entrys_own_figures_stand_in_for_lua_mode(self):
        s = Scripted(["c0"], [F.ask("c0")], {"c0": 99.0}, [F.row("c0", 1.0)])
        d, _f, _v = s.run_one(entry_own=(("c0", 1.0),))
        self.assertEqual(s.lua_calls, 0)
        self.assertTrue(d.admitted)

    @xfail("C2: the run's admitted reads only the oracle's rows: a consumer end the oracle gave "
           "no row for is not counted (admit() refuses it, run._one admits)")
    def test_C2_a_consumer_end_the_oracle_measured_no_row_for_is_not_admitted_in_the_run(self):
        _s, (d, _f, _v) = one({"c0": 1.0, "c1": 1.0}, [F.row("c0", 1.0)],
                              asks=[F.ask("c0"), F.ask("c1")])
        self.assertFalse(d.admitted)


class NoCompleteRound(unittest.TestCase):
    def test_C2_C6_no_complete_round_is_measured_on_the_last_rounds_layout(self):
        s, (d, _f, _v) = one({"c0": 1.0}, [F.row("c0", 1.0)], complete_at=None)
        self.assertEqual(s.routed, len(ROUNDS))
        self.assertEqual(s.measured_on, [f"layout of round {len(ROUNDS)}"])
        self.assertIsNone(d.round)
        self.assertTrue(d.admitted)

    def test_C2_C6_a_complete_round_is_measured_on_that_rounds_layout(self):
        s, (d, _f, _v) = one({"c0": 1.0}, [F.row("c0", 1.0)], complete_at=2)
        self.assertEqual(s.measured_on, ["layout of round 2"])
        self.assertEqual(d.round, 2)

    def test_C1_C2_the_report_line_says_the_last_rounds_layout_and_part_12(self):
        s = Scripted(["c0"], [F.ask("c0")], {"c0": 1.0}, [F.row("c0", 1.0)], complete_at=None)
        entry = SimpleNamespace(name="e", script=None)

        def fake_one(e, oracle, factorio, research=None):
            return s.run_one()
        with mock.patch.object(R._entry, "entries", lambda root=None: (entry,)), \
                mock.patch.object(R, "_one", fake_one):
            res = R.run()
        self.assertEqual(res.lines[0], f"e: not complete (measured on round {len(ROUNDS)}'s "
                                       "layout), least share 100%, meets part 12")


class MakesNothing(unittest.TestCase):
    def test_C2_an_end_where_lua_mode_makes_nothing_admits_nothing(self):
        _s, (d, _f, _v) = one({"out": 0.0}, [F.row("out", 0.0, asked=0.95)],
                              asks=[F.ask("out", figure=0.95)])
        self.assertFalse(d.admitted)

    def test_C2_one_end_making_nothing_refuses_though_the_other_matches(self):
        _s, (d, _f, _v) = one({"a": 1.0, "b": 0.0},
                              [F.row("a", 1.0), F.row("b", 0.0)])
        self.assertFalse(d.admitted)

    def test_C2_a_route_that_carries_something_where_lua_mode_makes_nothing_admits_nothing(self):
        _s, (d, _f, _v) = one({"out": 0.0}, [F.row("out", 0.3, asked=0.95)],
                              asks=[F.ask("out", figure=0.95)])
        self.assertFalse(d.admitted)


class ReportMark(unittest.TestCase):
    def test_C7_an_entry_inside_the_mark_but_not_the_oracle_tolerance_is_marked_not_admitted(self):
        _s, (d, _f, _v) = one({"c0": 1.0}, [F.row("c0", 0.944)])
        self.assertTrue(d.mark)
        self.assertFalse(d.admitted)

    def test_C7_inside_the_oracle_tolerance_is_admitted_and_not_marked(self):
        _s, (d, _f, _v) = one({"c0": 1.0}, [F.row("c0", 0.96)])
        self.assertFalse(d.mark)
        self.assertTrue(d.admitted)

    def test_C7_outside_the_mark_is_neither(self):
        _s, (d, _f, _v) = one({"c0": 1.0}, [F.row("c0", 0.85)])
        self.assertFalse(d.mark)
        self.assertFalse(d.admitted)

    def test_C7_the_mark_is_said_in_the_report_line_as_report_only(self):
        s = Scripted(["c0"], [F.ask("c0")], {"c0": 1.0}, [F.row("c0", 0.944)])
        entry = SimpleNamespace(name="e", script=None)
        with mock.patch.object(R._entry, "entries", lambda root=None: (entry,)), \
                mock.patch.object(R, "_one", lambda *a, **k: s.run_one()):
            res = R.run()
        self.assertIn("does not meet part 12", res.lines[0])
        self.assertIn("within 90% but not 95% (report mark only)", res.lines[0])

    def test_C7_the_tolerances_are_configuration_the_run_reads(self):
        with mock.patch.object(config, "ORACLE", 0.10), \
                mock.patch.object(config, "ORACLE_MARK", 0.20):
            _s, (d, _f, _v) = one({"c0": 1.0}, [F.row("c0", 0.944)])
        self.assertTrue(d.admitted)
        self.assertFalse(d.mark)

    def test_C7_the_judge_tolerance_is_configuration_the_run_reads(self):
        rows = [F.row("c0", 1.0)]

        def judged_with_row(self_, design, layout, table, routed=None, options=None):
            j = F.judged(("n", True))
            j.findings = ()
            j.rows = (SimpleNamespace(net="n", port="c0", got=0.93),)
            return j
        for share, ok in ((0.05, False), (0.10, True)):
            s = Scripted(["c0"], [F.ask("c0")], {"c0": 1.0}, rows)
            s.judge = judged_with_row.__get__(s)
            with mock.patch.object(config, "JUDGE", share):
                d, findings, _v = s.run_one()
            self.assertEqual(d.judge_gaps, (("c0", 0.93, 1.0, ok),))
            self.assertEqual("judge-fault" in [f.code for f in findings], not ok)


class Unsettled(unittest.TestCase):
    def test_C2_a_measurement_that_did_not_settle_admits_nothing(self):
        _s, (d, findings, _v) = one({"c0": 1.0}, [F.row("c0", 1.0)], steady=False)
        self.assertIs(d.steady, False)
        self.assertFalse(d.admitted)
        self.assertFalse(d.mark)
        self.assertIn("not-steady", [f.code for f in findings])

    def test_C2_a_not_steady_finding_alone_also_refuses(self):
        from fk.report import Finding
        _s, (d, _f, _v) = one({"c0": 1.0}, [F.row("c0", 1.0)], steady=None,
                              measure_findings=(Finding("not-steady", "oracle", "x"),))
        self.assertFalse(d.admitted)

    def test_C5_an_unsettled_measurement_grades_no_judge_gap(self):
        _s, (d, _f, _v) = one({"c0": 1.0}, [F.row("c0", 1.0)], steady=False)
        self.assertEqual(d.judge_gaps, ())

    def test_C2_the_report_line_says_not_steady(self):
        s = Scripted(["c0"], [F.ask("c0")], {"c0": 1.0}, [F.row("c0", 1.0)], steady=False)
        entry = SimpleNamespace(name="e", script=None)
        with mock.patch.object(R._entry, "entries", lambda root=None: (entry,)), \
                mock.patch.object(R, "_one", lambda *a, **k: s.run_one()):
            res = R.run()
        self.assertIn("NOT STEADY (no admission on it)", res.lines[0])
        self.assertIn("does not meet part 12", res.lines[0])


if __name__ == "__main__":
    unittest.main()
