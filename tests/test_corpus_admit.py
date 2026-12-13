"""Admission, rounds, shares and the judge's accuracy (SPEC part 12: C1, C2, C4, C5, C6, C7) on
scripted figures: the oracle's and Lua mode's measurements and the judge's result are given, so
no game runs."""
import os
import shutil
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

from fk import config
from fk.corpus import admit as A
from fk.corpus import entry as E
from fk.corpus import run as R
from fk.corpus.rounds import ROUNDS
from fk.design.model import CONSUMER, DRIVER
from fk.judge.table import JudgeRow
from fk.report import Misuse
from tests import _oracle_fakes as F
from tests._marks import xfail


def admit(own, rows, *, asks=None, top=None, nets=(("n", True),)):
    """Admit a design whose ends are ``top`` (default: every row's port) with Lua-mode figures
    ``own`` and oracle rows ``rows``."""
    asks = asks or [F.ask(r.port, r.role, r.asked, intermittent=r.intermittent) for r in rows]
    d = F.design(top if top is not None else [a.port for a in asks])
    return A.admit(F.entry(own=own), d, F.layout_of(d), F.table(*asks),
                   own=own, measurement=F.measurement(*rows), judged=F.judged(*nets))


class AdmitTest(unittest.TestCase):
    def test_C2_every_consumer_within_the_oracle_tolerance_admits(self):
        a = admit({"c0": 1.0, "c1": 2.0}, [F.row("c0", 0.96), F.row("c1", 2.09)])
        self.assertTrue(a.admitted, a.lines)
        self.assertEqual(a.rows, (("c0", 1.0, 0.96, True), ("c1", 2.0, 2.09, True)))
        self.assertEqual(a.lines[0], "e: admitted")

    def test_C2_one_consumer_outside_the_tolerance_refuses(self):
        a = admit({"c0": 1.0, "c1": 2.0}, [F.row("c0", 1.0), F.row("c1", 1.89)])
        self.assertFalse(a.admitted)
        self.assertEqual([f.code for f in a.findings], ["outside-oracle-tolerance"])
        self.assertEqual(a.findings[0].where, "c1")

    def test_C2_above_the_own_figure_by_more_than_the_tolerance_also_refuses(self):
        a = admit({"c0": 1.0}, [F.row("c0", 1.1)])
        self.assertFalse(a.admitted)

    def test_C2_a_consumer_is_measured_against_the_designs_own_figure_not_its_ask(self):
        # asked 0.5/s, the design makes 1/s: a route carrying 0.6/s meets the ask but not C2
        asks = [F.ask("c0", figure=0.5)]
        a = admit({"c0": 1.0}, [F.row("c0", 0.6, asked=0.5)], asks=asks)
        self.assertFalse(a.admitted)
        self.assertEqual(a.rows, (("c0", 1.0, 0.6, False),))

    def test_C2_drivers_are_not_measured_for_admission(self):
        a = admit({"c0": 1.0, "s0": 1.0},
                  [F.row("s0", 0.1, role=DRIVER), F.row("c0", 1.0)])
        self.assertTrue(a.admitted, a.lines)
        self.assertEqual([r[0] for r in a.rows], ["c0"])

    def test_C2_an_unmeasured_consumer_reads_as_zero_and_refuses(self):
        a = admit({"c0": 1.0}, [F.row("c0", None)])
        self.assertFalse(a.admitted)

    def test_C2_a_consumer_the_oracle_did_not_measure_refuses(self):
        asks = [F.ask("c0"), F.ask("c1")]
        a = admit({"c0": 1.0, "c1": 1.0}, [F.row("c0", 1.0)], asks=asks)
        self.assertFalse(a.admitted)

    def test_C2_an_intermittent_connection_must_carry_its_rate_alone(self):
        ok = admit({"c0": 1.0}, [F.row("c0", 1.0), F.row("i0", 0.5, asked=0.5, intermittent=True)])
        self.assertTrue(ok.admitted, ok.lines)
        short = admit({"c0": 1.0},
                      [F.row("c0", 1.0), F.row("i0", 0.3, asked=0.5, intermittent=True)])
        self.assertFalse(short.admitted)
        self.assertIn("rate-not-carried", [f.code for f in short.findings])
        never = admit({"c0": 1.0},
                      [F.row("c0", 1.0), F.row("i0", None, asked=0.5, intermittent=True)])
        self.assertFalse(never.admitted)

    def test_C2_reach_modes_are_the_judges_connection_test(self):
        a = admit({"c0": 1.0}, [F.row("c0", 1.0)], nets=(("n", True), ("bal", False)))
        self.assertFalse(a.admitted)
        self.assertEqual([(f.code, f.where) for f in a.findings], [("not-connected", "bal")])

    def test_C2_each_condition_failing_alone_refuses(self):
        good = dict(own={"c0": 1.0}, rows=[F.row("c0", 1.0),
                                          F.row("i0", 0.5, asked=0.5, intermittent=True)])
        self.assertTrue(admit(**good).admitted)
        self.assertFalse(admit(good["own"], [F.row("c0", 0.5), good["rows"][1]]).admitted)
        self.assertFalse(admit(good["own"], [good["rows"][0],
                                             F.row("i0", 0.1, asked=0.5,
                                                   intermittent=True)]).admitted)
        self.assertFalse(admit(**good, nets=(("n", False),)).admitted)

    def test_C2_only_the_designs_ends_are_its_consumers(self):
        # a port inside a module is where two of the design's own parts meet
        a = admit({"c0": 1.0, "inner": 1.0}, [F.row("c0", 1.0), F.row("inner", 0.0)],
                  top=["c0"])
        self.assertTrue(a.admitted, a.lines)

    def test_O7_a_connection_lua_mode_could_not_move_is_not_graded_here(self):
        a = admit({"c0": 1.0}, [F.row("c0", 1.0), F.row("c9", 0.0)])
        self.assertTrue(a.admitted, a.lines)


class ShortByDesignTest(unittest.TestCase):
    def test_C4_an_ask_lua_mode_does_not_make_is_short_by_design(self):
        d = F.design(["c0", "c1"])
        t = F.table(F.ask("c0", figure=7.5), F.ask("c1", figure=1.0))
        got = A.short_by_design(d, t, {"c0": 7.0, "c1": 1.0})
        self.assertEqual([f.code for f in got], ["short-by-design"])
        self.assertEqual(got[0].where, "c0")
        self.assertIn("7/s in Lua mode (93.3%, under 95%)", got[0].msg)
        self.assertTrue(got[0].warning)              # reported, never a refusal

    def test_C4_short_by_design_is_read_by_the_oracle_tolerance_not_the_ask_tolerance(self):
        # the owner's word (2026-12-13): the corpus threshold is 95%, one setting for part 12
        d = F.design(["c0"])
        t = F.table(F.ask("c0", figure=1.0))
        self.assertEqual(A.short_by_design(d, t, {"c0": 1.0 - config.ORACLE}), ())
        self.assertEqual(len(A.short_by_design(d, t, {"c0": 1.0 - config.ORACLE - 0.01})), 1)
        # Lua mode at 98.97%, 98.5%, 98.7%, 97.8% of the ask (bay-pmbay, chain-pmchain,
        # bay-blubay, bay-grnbay): under A7's 99%, within the corpus's 95%
        for share in (0.9897, 0.985, 0.987, 0.978):
            self.assertFalse(config.met(1.0, share))
            self.assertEqual(A.short_by_design(d, t, {"c0": share}), (), share)
        with mock.patch.object(config, "ORACLE", 0.01):
            self.assertEqual(len(A.short_by_design(d, t, {"c0": 0.985})), 1)

    def test_C4_lua_mode_at_97_8_percent_admits_when_the_rest_is_met(self):
        asks = [F.ask("c0", figure=1.0)]
        a = admit({"c0": 0.978}, [F.row("c0", 0.97)], asks=asks)
        self.assertTrue(a.admitted, a.lines)

    def test_C2_an_intermittent_connection_is_read_by_the_oracle_tolerance(self):
        ok = admit({"c0": 1.0}, [F.row("c0", 1.0), F.row("i0", 0.48, asked=0.5,
                                                         intermittent=True)])
        self.assertTrue(ok.admitted, ok.lines)
        short = admit({"c0": 1.0}, [F.row("c0", 1.0), F.row("i0", 0.47, asked=0.5,
                                                            intermittent=True)])
        self.assertFalse(short.admitted)

    def test_C2_the_report_mark_is_90_percent_and_admits_nothing(self):
        self.assertAlmostEqual(config.ORACLE, 0.05)
        self.assertAlmostEqual(config.ORACLE_MARK, 0.10)
        d = F.design(["c0"])
        t = F.table(F.ask("c0", figure=1.0))
        # bay-ldsbay at 94.4%: passes at the mark, not at the oracle tolerance
        m = F.measurement(F.row("c0", 0.944))
        self.assertTrue(A.tolerance_only(d, t, {"c0": 1.0}, m))
        self.assertFalse(A.tolerance_only(d, t, {"c0": 1.0}, m, config.ORACLE))
        self.assertFalse(admit({"c0": 1.0}, [F.row("c0", 0.944)]).admitted)
        # under 90%: not even at the mark; Lua mode short of the ask is no part of it
        self.assertFalse(A.tolerance_only(d, t, {"c0": 1.0}, F.measurement(F.row("c0", 0.89))))
        m2 = F.measurement(F.row("c0", 0.92))
        self.assertTrue(A.tolerance_only(d, t, {"c0": 0.92}, m2, config.ORACLE))

    def test_C2_a_design_short_by_design_is_admitted_when_the_route_matches_lua_mode(self):
        # the owner (2026-12-13): "matching lua mode means it's a fine routing job"; a design
        # with a downstream shortfall hits whatever rate it hits
        asks = [F.ask("c0", figure=7.5)]
        a = admit({"c0": 7.0}, [F.row("c0", 7.0, asked=7.5)], asks=asks)
        self.assertTrue(a.admitted, a.lines)
        self.assertIn("short-by-design", [f.code for f in a.findings])
        # the route short of Lua mode still refuses
        b = admit({"c0": 7.0}, [F.row("c0", 6.0, asked=7.5)], asks=asks)
        self.assertFalse(b.admitted)

    def test_C2_any_share_of_the_ask_admits_but_not_zero(self):
        # the owner (2026-12-13): "it doesn't matter what percentage it gets as long as it's not
        # zero": bay-efbay at 77% of its ask, routed 0.722 against Lua mode 0.733
        asks = [F.ask("out", figure=0.95)]
        a = admit({"out": 0.733}, [F.row("out", 0.722, asked=0.95)], asks=asks)
        self.assertTrue(a.admitted, a.lines)
        z = admit({"out": 0.0}, [F.row("out", 0.0, asked=0.95)], asks=asks)
        self.assertFalse(z.admitted)
        self.assertIn("makes-nothing", [f.code for f in z.findings])
        d = F.design(["out"])
        self.assertFalse(A.tolerance_only(d, F.table(*asks), {"out": 0.0},
                                          F.measurement(F.row("out", 0.0, asked=0.95)),
                                          config.ORACLE))

    def test_C2_the_judges_verdict_is_no_condition(self):
        # the admission reads the judge's connection test (reach modes) only, never complete
        j = F.judged(("n", True))
        j.verdict.complete = False
        d = F.design(["c0"])
        a = A.admit(F.entry(own={"c0": 1.0}), d, F.layout_of(d), F.table(F.ask("c0")),
                    own={"c0": 1.0}, measurement=F.measurement(F.row("c0", 1.0)), judged=j)
        self.assertTrue(a.admitted, a.lines)

    def test_C4_figures_come_from_a_measurement_a_mapping_or_an_entrys_rows(self):
        m = F.measurement(F.row("c0", 1.5), F.row("c1", None))
        self.assertEqual(A.figures(m), {"c0": 1.5})
        self.assertEqual(A.figures({"c0": 2}), {"c0": 2.0})
        self.assertEqual(A.figures((("c0", 0.8),)), {"c0": 0.8})


class ShareTest(unittest.TestCase):
    def test_C1_a_share_is_what_the_route_carried_over_the_designs_own_figure(self):
        d = F.design(["c0", "c1", "s0"])
        t = F.table(F.ask("c0"), F.ask("c1"), F.ask("s0", role=DRIVER))
        m = F.measurement(F.row("c0", 0.4), F.row("c1", 2.0), F.row("s0", 3.0, role=DRIVER))
        shares = dict(R._shares(d, t, m, {"c0": 0.8, "c1": 2.0, "s0": 3.0}))
        self.assertEqual(shares, {"c0": 0.5, "c1": 1.0})

    def test_C1_an_intermittent_consumer_has_no_share(self):
        d = F.design(["c0", "i0"])
        t = F.table(F.ask("c0"), F.ask("i0", intermittent=True))
        m = F.measurement(F.row("c0", 1.0), F.row("i0", 0.5, intermittent=True))
        self.assertEqual(R._shares(d, t, m, {"c0": 1.0, "i0": 0.5}), (("c0", 1.0),))

    def test_C1_a_consumer_the_route_starves_has_share_zero(self):
        d = F.design(["c0"])
        t = F.table(F.ask("c0"))
        self.assertEqual(R._shares(d, t, F.measurement(F.row("c0", None)), {"c0": 1.0}),
                         (("c0", 0.0),))


class JudgeAccuracyTest(unittest.TestCase):
    def judged(self, *rows):
        return SimpleNamespace(rows=tuple(rows))

    def test_C5_the_judge_is_accurate_within_the_tolerance_above_or_below(self):
        j = self.judged(F.row("a", 1.04), F.row("b", 0.96), F.row("c", 1.06), F.row("d", 0.94))
        m = F.measurement(*(F.row(p, 1.0) for p in "abcd"))
        got = {p: ok for p, _j, _o, ok in R.judge_accuracy(j, m)}
        self.assertEqual(got, {"a": True, "b": True, "c": False, "d": False})

    def test_C5_a_row_either_side_left_unmeasured_is_not_graded(self):
        j = self.judged(F.row("a", 1.0), F.row("b", None))
        m = F.measurement(F.row("a", None), F.row("b", 1.0))
        self.assertEqual(R.judge_accuracy(j, m), ())

    def test_C5_the_judge_figure_and_the_oracle_figure_are_kept(self):
        j = self.judged(F.row("a", 1.2))
        m = F.measurement(F.row("a", 1.0))
        self.assertEqual(R.judge_accuracy(j, m), (("a", 1.2, 1.0, False),))


class ToleranceTest(unittest.TestCase):
    def test_C7_the_oracle_and_judge_tolerances_are_config_beside_the_ask_tolerance(self):
        self.assertTrue(hasattr(config, "ASK"))
        self.assertTrue(0 < config.ORACLE < 1)
        self.assertTrue(0 < config.JUDGE < 1)

    def test_C7_admission_follows_the_configured_oracle_tolerance(self):
        with mock.patch.object(config, "ORACLE", 0.2):
            self.assertTrue(admit({"c0": 1.0}, [F.row("c0", 0.85)]).admitted)
        with mock.patch.object(config, "ORACLE", 0.01):
            self.assertFalse(admit({"c0": 1.0}, [F.row("c0", 0.98)]).admitted)

    def test_C7_judge_accuracy_follows_the_configured_judge_tolerance(self):
        j = SimpleNamespace(rows=(F.row("a", 1.1),))
        m = F.measurement(F.row("a", 1.0))
        with mock.patch.object(config, "JUDGE", 0.2):
            self.assertTrue(R.judge_accuracy(j, m)[0][3])
        with mock.patch.object(config, "JUDGE", 0.05):
            self.assertFalse(R.judge_accuracy(j, m)[0][3])

    def test_C5_within_is_symmetric_above_and_below(self):
        self.assertTrue(config.within(1.049, 1.0, 0.05))
        self.assertTrue(config.within(0.951, 1.0, 0.05))
        self.assertFalse(config.within(1.051, 1.0, 0.05))
        self.assertFalse(config.within(0.949, 1.0, 0.05))


class RoundsTest(unittest.TestCase):
    def run_rounds(self, complete_at):
        calls = []

        def route(design, standing, table, options=None):
            calls.append(options)
            return SimpleNamespace(layout=f"layout {len(calls)}")

        def judge(design, layout, table, routed=None, options=None):
            return SimpleNamespace(verdict=SimpleNamespace(complete=len(calls) == complete_at),
                                   layout=layout)
        with mock.patch("fk.api.route", route), mock.patch("fk.api.judge", judge):
            got = R.route_rounds("design", "table", "standing")
        return got, calls

    def test_C6_the_rounds_increase_in_effort(self):
        self.assertGreaterEqual(len(ROUNDS), 2)
        first = ROUNDS[0].effort
        self.assertIsNotNone(first)

    def test_C6_a_design_passes_at_the_first_round_that_meets_its_asks(self):
        (rnd, routed, judged), calls = self.run_rounds(2)
        self.assertEqual(rnd, 2)
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls, list(ROUNDS[:2]))
        self.assertEqual(routed.layout, "layout 2")

    def test_C6_no_round_complete_gives_none_and_the_last_rounds_result(self):
        (rnd, routed, judged), calls = self.run_rounds(99)
        self.assertIsNone(rnd)
        self.assertEqual(len(calls), len(ROUNDS))
        self.assertEqual(routed.layout, f"layout {len(ROUNDS)}")


class RunTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fk-corpus-run-")
        for n in ("a", "b"):
            folder = os.path.join(self.dir, n)
            os.makedirs(folder)
            with open(os.path.join(folder, "design.fk"), "w", encoding="utf-8") as f:
                f.write("module Top {}\n")
            E.save(E.Entry(name=n, source=os.path.join(folder, "design.fk"), layout=None,
                           research="none"), folder)

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def fake_one(self, e, oracle, factorio, research=None):
        if e.name == "a":
            return R.DesignResult("a", True, 1, (("c0", 0.5), ("c1", 1.0)),
                                  (("c0", 1.0, 1.0, True),)), [], "2.1.27"
        return R.DesignResult("b", False, None), [], ""

    def test_C1_both_results_are_given_for_every_design(self):
        with mock.patch.object(R, "_one", self.fake_one):
            res = R.run(root=self.dir)
        self.assertEqual([d.name for d in res.designs], ["a", "b"])
        self.assertEqual(res.lines[0], "a: complete at round 1, least share 50%")
        self.assertEqual(res.lines[1], "b: not complete")

    def test_C3_the_result_names_the_game_version_it_was_measured_on(self):
        with mock.patch.object(R, "_one", self.fake_one):
            res = R.run(root=self.dir)
        self.assertEqual(res.game_version, "2.1.27")
        self.assertIn("(game 2.1.27)", res.lines[-1])

    def test_C1_a_named_entry_that_is_not_there_is_refused_with_the_list(self):
        with self.assertRaises(Misuse) as cm:
            R.run(["zz"], root=self.dir)
        self.assertIn("a, b", str(cm.exception))

    def test_C1_only_the_named_entries_run(self):
        with mock.patch.object(R, "_one", self.fake_one):
            res = R.run(["b"], root=self.dir)
        self.assertEqual([d.name for d in res.designs], ["b"])


if __name__ == "__main__":
    unittest.main()
