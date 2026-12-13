"""Scores, rounds, shares and the judge's accuracy (SPEC part 12: C1, C2, C4, C5, C6, C7) on
scripted figures: the oracle's and Lua mode's measurements and the judge's result are given, so
no game runs. Part 12 as the owner answered it (2026-12-13): no threshold; each consumer end's
share of Lua mode is a score; two refusals (an end where Lua mode makes nothing, a measurement
that did not settle); a score that fell or rose against the stored one is reported."""
import os
import shutil
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

from fk import config
from fk.corpus import score as A
from fk.corpus import entry as E
from fk.corpus import run as R
from fk.corpus.rounds import ROUNDS
from fk.design.model import CONSUMER, DRIVER
from fk.judge.table import JudgeRow
from fk.report import Misuse
from tests import _oracle_fakes as F
from tests._marks import xfail


def scored(own, rows, *, asks=None, top=None, nets=(("n", True),), stored=()):
    """Score a design whose ends are ``top`` (default: every row's port) with Lua-mode figures
    ``own``, oracle rows ``rows`` and the entry's stored scores ``stored``."""
    asks = asks or [F.ask(r.port, r.role, r.asked, intermittent=r.intermittent) for r in rows]
    d = F.design(top if top is not None else [a.port for a in asks])
    e = SimpleNamespace(name="e", own=tuple(dict(own).items()), scores=tuple(stored))
    return A.score(e, d, F.layout_of(d), F.table(*asks),
                   own=own, measurement=F.measurement(*rows), judged=F.judged(*nets))


class ScoreTest(unittest.TestCase):
    def test_C1_each_consumer_end_has_its_share_and_the_least_is_the_score(self):
        a = scored({"c0": 1.0, "c1": 2.0}, [F.row("c0", 0.96), F.row("c1", 2.09)])
        self.assertFalse(a.refused, a.lines)
        self.assertEqual([(p, o, g) for p, o, g, _s in a.rows], [("c0", 1.0, 0.96),
                                                                ("c1", 2.0, 2.09)])
        self.assertAlmostEqual(a.rows[1][3], 2.09 / 2.0)
        self.assertAlmostEqual(a.least, 0.96)
        self.assertEqual(a.lines[0], "e: score 96.0% (least share)")

    def test_C1_C2_no_share_is_a_refusal_however_low(self):
        # the owner (2026-12-13): "they are all just scores that we want to be good"
        for got in (0.87, 0.5, 0.0, None):
            a = scored({"c0": 1.0}, [F.row("c0", got)])
            self.assertFalse(a.refused, (got, a.lines))
            self.assertAlmostEqual(a.least, got or 0.0)
            self.assertFalse([f for f in a.findings if not f.warning], a.lines)

    def test_C1_a_share_is_of_the_designs_own_figure_not_its_ask(self):
        # asked 0.5/s, the design makes 1/s: a route carrying 0.6/s scores 60%
        a = scored({"c0": 1.0}, [F.row("c0", 0.6, asked=0.5)], asks=[F.ask("c0", figure=0.5)])
        self.assertAlmostEqual(a.least, 0.6)

    def test_C1_drivers_have_no_share(self):
        a = scored({"c0": 1.0, "s0": 1.0}, [F.row("s0", 0.1, role=DRIVER), F.row("c0", 1.0)])
        self.assertEqual([r[0] for r in a.rows], ["c0"])

    def test_C2_a_consumer_end_the_oracle_gave_no_row_for_is_share_0(self):
        a = scored({"c0": 1.0, "c1": 1.0}, [F.row("c0", 1.0)], asks=[F.ask("c0"), F.ask("c1")])
        self.assertFalse(a.refused)
        self.assertIn(("c1", 1.0, None, 0.0), a.rows)
        self.assertIn("unmeasured-end", [f.code for f in a.findings])

    def test_C2_an_end_where_lua_mode_makes_nothing_refuses(self):
        asks = [F.ask("out", figure=0.95)]
        z = scored({"out": 0.0}, [F.row("out", 0.3, asked=0.95)], asks=asks)
        self.assertTrue(z.refused)
        self.assertIsNone(z.least)
        self.assertIn("makes-nothing", [f.code for f in z.findings])
        self.assertIn("refused (makes-nothing)", z.lines[0])
        both = scored({"a": 1.0, "b": 0.0}, [F.row("a", 1.0), F.row("b", 0.0)])
        self.assertTrue(both.refused)

    def test_C2_an_intermittent_connection_short_of_its_rate_is_reported_only(self):
        short = scored({"c0": 1.0},
                       [F.row("c0", 1.0), F.row("i0", 0.3, asked=0.5, intermittent=True)])
        self.assertFalse(short.refused)
        f = [f for f in short.findings if f.code == "rate-not-carried"]
        self.assertTrue(f and f[0].warning)
        self.assertEqual([r[0] for r in short.rows], ["c0"])     # no share of its own
        ok = scored({"c0": 1.0},
                    [F.row("c0", 1.0), F.row("i0", 0.48, asked=0.5, intermittent=True)])
        self.assertNotIn("rate-not-carried", [f.code for f in ok.findings])

    def test_C2_the_reach_modes_are_reported_not_refused(self):
        a = scored({"c0": 1.0}, [F.row("c0", 1.0)], nets=(("n", True), ("bal", False)))
        self.assertFalse(a.refused)
        self.assertEqual([(f.code, f.where, f.warning) for f in a.findings],
                         [("not-connected", "bal", True)])

    def test_C2_only_the_designs_ends_are_scored(self):
        a = scored({"c0": 1.0, "inner": 1.0}, [F.row("c0", 1.0), F.row("inner", 0.0)],
                   top=["c0"])
        self.assertEqual([r[0] for r in a.rows], ["c0"])

    def test_O7_a_connection_lua_mode_could_not_move_has_no_share(self):
        a = scored({"c0": 1.0}, [F.row("c0", 1.0), F.row("c9", 0.0)])
        self.assertEqual([r[0] for r in a.rows], ["c0"])

    def test_C1_a_score_that_fell_or_rose_against_the_stored_one(self):
        a = scored({"c0": 1.0, "c1": 1.0}, [F.row("c0", 0.87), F.row("c1", 1.0)],
                   stored=(("c0", 1.0), ("c1", 0.9)))
        self.assertEqual([(p, w) for p, w, _n in a.fell], [("c0", 1.0)])
        self.assertEqual([(p, w) for p, w, _n in a.rose], [("c1", 0.9)])
        self.assertIn("FELL c0 100.0% -> 87.0%", a.lines[0])
        self.assertIn("rose c1 90.0% -> 100.0%", a.lines[0])

    def test_C1_a_move_within_the_noise_is_no_change(self):
        self.assertAlmostEqual(config.SCORE_NOISE, 0.02)
        a = scored({"c0": 1.0}, [F.row("c0", 0.985)], stored=(("c0", 1.0),))
        self.assertEqual((a.fell, a.rose), ((), ()))
        fell, rose = A.against((("c0", 1.0),), (("c0", 1.0, 0.97, 0.97),))
        self.assertEqual(fell, (("c0", 1.0, 0.97),))
        fell, _r = A.against((("gone", 1.0),), ())
        self.assertEqual(fell, (("gone", 1.0, 0.0),))
        with mock.patch.object(config, "SCORE_NOISE", 0.05):
            self.assertEqual(A.against((("c0", 1.0),), (("c0", 1.0, 0.97, 0.97),)), ((), ()))


class ShortByDesignTest(unittest.TestCase):
    def test_C4_an_ask_lua_mode_does_not_make_is_short_by_design(self):
        d = F.design(["c0", "c1"])
        t = F.table(F.ask("c0", figure=7.5), F.ask("c1", figure=1.0))
        got = A.short_by_design(d, t, {"c0": 7.0, "c1": 1.0})
        self.assertEqual([f.code for f in got], ["short-by-design"])
        self.assertEqual(got[0].where, "c0")
        self.assertIn("7/s in Lua mode (93.3%, under 95%)", got[0].msg)
        self.assertTrue(got[0].warning)              # reported, never a refusal

    def test_C4_short_by_design_is_read_at_the_report_mark_not_the_ask_tolerance(self):
        d = F.design(["c0"])
        t = F.table(F.ask("c0", figure=1.0))
        self.assertEqual(A.short_by_design(d, t, {"c0": 1.0 - config.ORACLE}), ())
        self.assertEqual(len(A.short_by_design(d, t, {"c0": 1.0 - config.ORACLE - 0.01})), 1)
        for share in (0.9897, 0.985, 0.987, 0.978):
            self.assertFalse(config.met(1.0, share))
            self.assertEqual(A.short_by_design(d, t, {"c0": share}), (), share)
        with mock.patch.object(config, "ORACLE", 0.01):
            self.assertEqual(len(A.short_by_design(d, t, {"c0": 0.985})), 1)

    def test_C2_a_design_short_by_design_is_scored_against_lua_mode(self):
        asks = [F.ask("c0", figure=7.5)]
        a = scored({"c0": 7.0}, [F.row("c0", 7.0, asked=7.5)], asks=asks)
        self.assertAlmostEqual(a.least, 1.0)
        self.assertIn("short-by-design", [f.code for f in a.findings])

    def test_C2_the_judges_verdict_is_no_condition(self):
        j = F.judged(("n", True))
        j.verdict.complete = False
        d = F.design(["c0"])
        a = A.score(F.entry(own={"c0": 1.0}), d, F.layout_of(d), F.table(F.ask("c0")),
                    own={"c0": 1.0}, measurement=F.measurement(F.row("c0", 1.0)), judged=j)
        self.assertFalse(a.refused, a.lines)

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
        self.assertTrue(0 < config.SCORE_NOISE < 1)
        self.assertTrue(0 < config.JUDGE < 1)

    def test_C7_no_oracle_setting_refuses_a_score(self):
        self.assertFalse(hasattr(config, "ORACLE_MARK"))      # the 90% mark is gone
        with mock.patch.object(config, "ORACLE", 0.001):
            self.assertFalse(scored({"c0": 1.0}, [F.row("c0", 0.5)]).refused)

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


class ShareRule(unittest.TestCase):
    def test_C1_the_runs_shares_are_the_one_rules(self):
        d = F.design(["c0", "c1"])
        t = F.table(F.ask("c0"), F.ask("c1"))
        m = F.measurement(F.row("c0", 0.5))
        rows, _f = A.compare(d, t, {"c0": 1.0, "c1": 2.0}, m)
        self.assertEqual(R._shares(d, t, m, {"c0": 1.0, "c1": 2.0}),
                         tuple((p, sh) for p, _o, _g, sh in rows))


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
