"""The run context `fk build` puts around a script (SPEC 10: B5, B6, B10, B20, B21, J5, J6, U6)."""
import ast
import os
import re
import runpy
import tempfile
import unittest
from unittest import mock

from fk import force as F
from fk.build import context, default_build
from fk.build.checks import Checked, stop_on
from fk.report import DESIGN_BOUND, UNRESOLVED, Finding, Result
from tests import _buildkit as K
from tests._marks import xfail


class Base(unittest.TestCase):
    def setUp(self):
        F.clear()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = tmp.name

    def tearDown(self):
        F.clear()

    def run_(self, body, **kw):
        return K.run(self.d, body, **kw)

    def out(self, *parts):
        return os.path.join(self.d, "out", *parts)


class Progress(Base):
    def test_B6_every_step_says_a_line_and_writes_a_report(self):
        res, lines = self.run_(K.FULL)
        for name in ("elaborate", "asks", "route", "judge", "write_layout"):
            self.assertTrue(any(l.startswith(name + ":") for l in lines), name)
            self.assertTrue(os.path.exists(self.out(name + ".txt")), name)
        self.assertEqual([s[0] for s in res.steps],
                         ["elaborate", "asks", "route", "judge", "write_layout"])

    def test_B6_the_lines_are_echoed_and_written_to_progress(self):
        _, lines = self.run_(K.FULL)
        self.assertEqual(K.read(self.d, "out", "progress.txt").splitlines(), lines)

    def test_U6_each_step_reports_its_time(self):
        res, lines = self.run_(K.FULL)
        for l in lines[:-1]:
            self.assertRegex(l, r"\d+\.\ds")
        for name, key, secs, reused in res.steps:
            self.assertIsInstance(secs, float)

    def test_U6_the_time_is_in_no_report_but_progress(self):
        # a report is the step's own text: no clock in it (U4, U6)
        self.run_(K.FULL)
        for n in ("asks", "route", "judge", "elaborate"):
            self.assertNotRegex(K.read(self.d, "out", n + ".txt"), r"\d+\.\ds\b")

    def test_B20_out_dir_is_the_builds_out_and_the_default_without_a_run(self):
        self.assertEqual(context.out_dir("x"), "x")
        self.assertIsNone(context.out_dir())
        res, _ = self.run_(K.FULL)
        self.assertEqual(res.written, (self.out("lay.fkp"),))

    def test_B20_say_is_a_progress_line_and_nothing_without_a_run(self):
        context.say("quiet")                        # no run: nothing happens, nothing raised
        _, lines = self.run_("from fk.api import *\nsay('hello from the script')\n")
        self.assertIn("hello from the script", lines)
        self.assertIn("hello from the script", K.read(self.d, "out", "progress.txt"))


class Stop(Base):
    def test_B6_a_stop_request_is_honoured_before_a_step(self):
        body = ('import os\nfrom fk.api import *\nforce(research="none")\n'
                'd = elaborate(SRC)\n'
                'open(os.path.join(out_dir(), "stop"), "w").close()\n'
                't = asks(d)\nraise AssertionError("a step ran after the stop request")\n')
        res, lines = self.run_(body)
        self.assertTrue(res.stopped)
        self.assertEqual([s[0] for s in res.steps], ["elaborate"])
        self.assertTrue(any(l.startswith("stopped:") for l in lines))

    def test_B6_a_stopped_build_still_ends_with_the_verdict_line(self):
        body = ('import os\nfrom fk.api import *\nforce(research="none")\n'
                'os.makedirs(out_dir(), exist_ok=True)\n'
                'open(os.path.join(out_dir(), "stop"), "w").close()\n'
                'elaborate(SRC)\n')
        res, lines = self.run_(body)
        self.assertTrue(res.stopped)
        self.assertRegex(lines[-1], r"^verdict: ")

    def test_B6_a_stop_request_is_for_the_build_it_was_sent_to(self):
        os.makedirs(self.out())
        open(self.out("stop"), "w").close()         # left over from an earlier build
        res, _ = self.run_(K.FULL)
        self.assertFalse(res.stopped)
        self.assertEqual(len(res.steps), 5)

    def test_B6_stop_requested_is_false_without_a_run(self):
        self.assertFalse(context.stop_requested())

    def test_B6_the_step_after_a_stop_request_is_not_run(self):
        calls = []

        @context.step("probe")
        def probe(x):
            calls.append(x)
            return Result()
        run = context.Run(self.out(), echo=lambda l: None)
        tok = context._current.set(run)
        try:
            probe(1)
            open(run.stop_file, "w").close()
            with self.assertRaises(context.Stopped):
                probe(2)
        finally:
            context._current.reset(tok)
        self.assertEqual(calls, [1])

    @xfail("B6/B20: the run context never asks for a stop between nets; route is not given "
           "`stop=` (api.route is the plain router call)")
    def test_B6_a_stop_request_is_honoured_between_nets(self):
        # elaborate, asks and route each ask once before they run; any later ask is the router's
        body = K.NOJUDGE
        asked = []

        def stop(self):
            asked.append(1)
            return len(asked) > 3
        with mock.patch.object(context.Run, "stop_requested", stop):
            res, _ = self.run_(body, src=K.SRC2)
        self.assertGreater(len(asked), 3, "the router never asked between nets")

    def test_B6_a_stop_between_nets_is_honoured_when_the_script_hands_it_on(self):
        # the router itself does stop between nets when it is given the callable
        body = ('from fk.api import *\nfrom fk.build import context\nforce(research="none")\n'
                'd = elaborate(SRC)\nt = asks(d)\n'
                'r = route(d, standing_layout(d), t, stop=context.stop_requested)\n'
                'say("finished=%s" % r.finished)\n')
        asked = []

        def stop(self):
            asked.append(1)
            return len(asked) > 3
        with mock.patch.object(context.Run, "stop_requested", stop):
            res, lines = self.run_(body, src=K.SRC2)
        self.assertIn("finished=False", lines)

    def test_B6_request_stop_of_a_background_build_needs_a_running_build(self):
        from fk.build import background
        self.assertFalse(background.request_stop(self.out()))
        self.assertFalse(os.path.exists(self.out("stop")))


class Findings(Base):
    def test_J6_a_finding_of_any_code_does_not_stop_the_build(self):
        body = K.FULL.replace("d = elaborate(SRC)", (
            "d = elaborate(SRC)\n"
            "for code in ('unrouted', 'leak', 'short', 'unserved', 'whatever'):\n"
            "    finding(code, 'x', 'a finding', cls='design-bound')\n"))
        res, lines = self.run_(body)
        self.assertFalse(res.stopped)
        self.assertEqual(len(res.steps), 5)
        self.assertEqual(len([f for f in res.findings if f.step == "script"]), 5)
        self.assertRegex(lines[-1], r"^verdict: ")

    def test_J6_stop_on_stops_a_build_the_script_chose_to_stop(self):
        body = ('from fk.api import *\nforce(research="none")\n'
                'checked = Checked(findings=(Finding("my-code", "x", "boo"),))\n'
                'stop_on(checked, "my-code")\n'
                'raise AssertionError("not reached")\n')
        res, lines = self.run_(body)
        self.assertTrue(res.stopped)
        self.assertTrue(any("my-code" in l for l in lines if l.startswith("stopped:")))

    def test_J6_stop_on_other_codes_returns_the_result(self):
        c = Checked(findings=(Finding("a", "x", "m"),))
        self.assertIs(stop_on(c, "b"), c)
        self.assertIs(stop_on(c), c)
        with self.assertRaises(context.Stopped):
            stop_on(c, "b", "a")

    def test_B10_findings_of_every_step_are_gathered_in_order(self):
        fa, fb = Finding("one", "x", "first"), Finding("two", "y", "second")
        body = ('from fk.api import *\nfrom fk.build.context import step\n'
                'from fk.report import Result, Finding\n'
                f'F1 = Finding("one", "x", "first")\nF2 = Finding("two", "y", "second")\n'
                '@step("alpha")\ndef alpha(x):\n    return Result(findings=(F1,), lines=("alpha line",))\n'
                '@step("beta")\ndef beta(x):\n    return Result(findings=(F2,))\n'
                'alpha(1); beta(2)\n')
        res, _ = self.run_(body)
        self.assertEqual([f.code for f in res.findings], ["one", "two"])
        txt = K.read(self.d, "out", "findings.txt")
        self.assertIn("one x: first", txt)
        self.assertLess(txt.index("one x"), txt.index("two y"))
        self.assertEqual(K.read(self.d, "out", "alpha.txt"), "alpha line\n")

    def test_B10_a_scripts_own_finding_is_in_the_findings_report(self):
        body = K.NOJUDGE + 'finding("my-code", "x", "boo")\n'
        res, _ = self.run_(body)
        self.assertIn("my-code x: boo", K.read(self.d, "out", "findings.txt"))
        self.assertIn("my-code", [f.code for f in res.findings])
        self.assertEqual([f.step for f in res.findings if f.code == "my-code"], ["script"])

    def test_B10_a_finding_with_no_run_is_a_value_only(self):
        f = context.finding("c", "w", "m")
        self.assertEqual((f.code, f.where, f.step), ("c", "w", "script"))

    @xfail("B10/J5: a script's own shortfall finding (cls set) is in the report but not in the "
           "verdict: the closing judge's verdict is the only one counted (context.Run.close)")
    def test_B10_a_scripts_own_shortfall_is_counted_by_the_verdict(self):
        body = K.NOJUDGE + 'finding("my-code", "x", "boo", cls="unresolved")\n'
        res, lines = self.run_(body)
        self.assertRegex(lines[-1], r"^verdict: short")
        self.assertIn("1 unresolved", lines[-1])

    @xfail("B10/J5: with the judge called by the script, its script-side findings are still "
           "not counted in the verdict line")
    def test_B10_a_scripts_own_shortfall_is_counted_when_the_script_judged(self):
        body = K.FULL.replace("write_layout", 'finding("my-code", "x", "boo", cls="design-bound")\nwrite_layout')
        res, lines = self.run_(body)
        self.assertRegex(lines[-1], r"^verdict: short")

    def test_B15_a_patch_that_misses_is_reported_by_name_on_every_build(self):
        body = K.NOJUDGE + (
            'from fk.facts.catalog import Catalog\n'
            'patch(r.layout, d, "mypatch", module="", cell=(50, 50), expect="wooden-chest", '
            'catalog=Catalog.load())\n')
        for _ in range(2):
            res, lines = self.run_(body)
            self.assertIn("patch mypatch: missed its target", lines)
            self.assertIn("patch-miss", [f.code for f in res.findings])

    @xfail("B14/B15: patch(layout, design, ...) with no catalog= raises AttributeError "
           "(layout.at(None, ...)) although `_type` accepts catalog=None")
    def test_B15_a_patch_with_no_catalog_still_reports_its_miss(self):
        body = K.NOJUDGE + ('patch(r.layout, d, "mypatch", module="", cell=(50, 50), '
                            'expect="wooden-chest")\n')
        res, lines = self.run_(body)
        self.assertIn("patch mypatch: missed its target", lines)


class Verdict(Base):
    def test_J5_a_build_ends_with_one_verdict_line(self):
        res, lines = self.run_(K.FULL)
        self.assertEqual(lines[-1], "verdict: complete")
        self.assertEqual(len([l for l in lines if l.startswith("verdict:")]), 1)
        self.assertTrue(res.verdict.complete)

    def test_J5_a_script_that_never_judges_is_judged_at_the_end(self):
        res, lines = self.run_(K.NOJUDGE)
        self.assertEqual(lines[-1], "verdict: complete")
        self.assertNotIn("judge", [s[0] for s in res.steps])     # it was the context that judged
        self.assertTrue(os.path.exists(self.out("judge.txt")))

    def test_J5_the_closing_judge_says_what_the_scripts_own_judge_says(self):
        self.run_(K.FULL, out="a")
        self.run_(K.NOJUDGE, out="b", name="t.fk")
        for rep in ("judge.txt",):
            self.assertEqual(K.read(self.d, "a", rep), K.read(self.d, "b", rep))

    def test_J5_a_short_design_ends_short_with_counts(self):
        src = K.SRC.replace("0.5/s", "500/s")
        res, lines = self.run_(K.NOJUDGE, src=src)
        self.assertEqual(
            lines[-1],
            "verdict: short (0 not routed, 0 leaking, 1 design-bound, 0 limited by setting, "
            "0 unresolved)")
        self.assertFalse(res.verdict.complete)
        res2, lines2 = self.run_(K.FULL, src=src, out="out2", name="t.fk")
        self.assertEqual(lines2[-1], lines[-1])

    def test_J5_the_closing_judge_reads_the_stated_force(self):
        # the force is stated by `fk build --research` here, not by the script (F2)
        body = K.NOJUDGE.replace('force(research="none")\n', "")
        res, lines = self.run_(body, research="none")
        self.assertEqual(lines[-1], "verdict: complete")

    def test_J5_a_build_with_no_step_ends_with_a_verdict_line(self):
        res, lines = self.run_("x = 1\n")
        self.assertEqual(lines[-1], "verdict: complete")
        self.assertEqual(res.steps, ())

    def test_B20_the_findings_report_is_written_for_every_build(self):
        self.run_("x = 1\n")
        self.assertEqual(K.read(self.d, "out", "findings.txt"), "")

    def test_B20_run_script_stops_with_the_stated_force_missing(self):
        body = "from fk.api import *\nd = elaborate(SRC)\nt = asks(d)\nroute(d, standing_layout(d), t)\n"
        with self.assertRaises(F.NoForce):
            self.run_(body)
        res, _ = self.run_(body, research="none")
        self.assertEqual(len(res.steps), 3)


class Bare(Base):
    """B21: a script run without the context gets the same results; nothing saved or reported."""

    def test_B21_a_script_run_without_the_context_writes_the_same_layout(self):
        sp = K.script(self.d, K.FULL)
        res = context.run_script(sp, self.out(), echo=lambda l: None)
        with_ctx = K.read(self.d, "out", "lay.fkp")
        F.clear()
        bare_dir = os.path.join(self.d, "bare")
        os.makedirs(bare_dir)
        sp2 = K.script(bare_dir, K.FULL)
        self.assertIsNone(context.current())
        runpy.run_path(sp2, run_name="__main__")
        self.assertEqual(K.read(bare_dir, "o", "lay.fkp"), with_ctx)

    def test_B21_a_script_run_without_the_context_saves_and_reports_nothing(self):
        sp = K.script(self.d, K.FULL)
        runpy.run_path(sp, run_name="__main__")
        self.assertEqual(sorted(os.listdir(os.path.join(self.d, "o"))), ["lay.fkp"])
        self.assertFalse(os.path.exists(self.out()))

    def test_B21_the_step_wrapper_with_no_run_returns_the_plain_value(self):
        seen = []

        @context.step("probe")
        def probe(x):
            seen.append(x)
            return Result(findings=(Finding("c", "w", "m"),))
        a = probe(1)
        b = probe(1)
        self.assertEqual(seen, [1, 1])                  # nothing was taken from anywhere
        self.assertEqual(a, b)
        self.assertEqual(probe.plain(2), Result(findings=(Finding("c", "w", "m"),)))

    def test_B21_the_run_is_over_when_run_script_returns(self):
        self.run_(K.FULL)
        self.assertIsNone(context.current())

    def test_B21_the_results_the_script_computes_are_the_same_in_a_run(self):
        # a script's own record of what it got, once under the context and once bare
        body = K.NOJUDGE + ('import json, os\n'
                            'rec = {"routes": [(x.net, x.state) for x in r.routes], '
                            '"entities": len(r.layout.entities), "asks": len(t.rows)}\n'
                            'with open(os.path.join(os.path.dirname(SRC), "rec.json"), "w") as fh:\n'
                            '    json.dump(rec, fh)\n')
        sp = K.script(self.d, body)
        context.run_script(sp, self.out(), echo=lambda l: None)
        a = K.read(self.d, "rec.json")
        F.clear()
        os.remove(os.path.join(self.d, "rec.json"))
        runpy.run_path(sp, run_name="__main__")
        self.assertEqual(a, K.read(self.d, "rec.json"))

    @xfail("B21: Run keeps the design, ask table, layout and routes the steps returned "
           "(Run.seen, Run.last, Run.results) although the context 'holds no build data'")
    def test_B21_the_run_context_holds_no_build_data(self):
        from fk.design.model import Design
        from fk.layout import Layout
        run = context.Run(self.out(), echo=lambda l: None)
        tok = context._current.set(run)
        try:
            F.force("none")
            from fk import api
            sp = K.write(self.d, "s.fk", K.SRC)
            d = api.elaborate(sp)
        finally:
            context._current.reset(tok)

        def holds(v, depth=0):
            if isinstance(v, (Design, Layout)):
                return True
            if depth < 3 and isinstance(v, dict):
                return any(holds(x, depth + 1) for x in v.values())
            if depth < 3 and isinstance(v, (list, tuple)):
                return any(holds(x, depth + 1) for x in v)
            return False
        self.assertFalse(any(holds(v) for v in vars(run).values()))


class DefaultBuild(Base):
    def test_B5_with_no_force_stated_the_default_build_stops_naming_research(self):
        sp = K.write(self.d, "s.fk", K.SRC)
        with self.assertRaises(F.NoForce) as e:
            context.run_script(sp, self.out(), echo=lambda l: None)
        self.assertIn("--research", str(e.exception))

    def test_B5_with_the_force_the_default_build_writes_the_layout_and_judges(self):
        sp = K.write(self.d, "s.fk", K.SRC)
        lines = []
        res = context.run_script(sp, self.out(), echo=lines.append, research="none")
        self.assertEqual(res.written, (self.out("s.fkp"),))
        self.assertEqual(lines[-1], "verdict: complete")
        names = [s[0] for s in res.steps]
        for n in ("elaborate", "asks", "route", "judge", "lay_wires", "cover_robots",
                  "cover_power", "checks", "write_layout"):
            self.assertIn(n, names)

    def test_B5_a_source_path_is_given_to_the_default_build_not_run_as_python(self):
        sp = K.write(self.d, "s.fk", K.SRC)
        res = context.run_script(sp, self.out(), echo=lambda l: None, research="none")
        self.assertTrue(res.verdict.complete)
        self.assertEqual(len(res.written), 1)

    def test_B5_the_default_build_is_short_enough_to_read_and_copy(self):
        with open(default_build.__file__, encoding="utf-8") as f:
            src = f.read()
        code = [l for l in src.splitlines() if l.strip() and not l.strip().startswith("#")]
        self.assertLess(len(code), 60)
        tree = ast.parse(src)
        self.assertIn("build", [n.name for n in tree.body if isinstance(n, ast.FunctionDef)])

    def test_B5_the_default_build_is_an_ordinary_script_that_runs_as_one(self):
        # copied beside the source and run as plain Python (B1, B21): no run context needed
        import shutil
        import sys
        sp = K.write(self.d, "s.fk", K.SRC)
        copy = os.path.join(self.d, "mybuild.py")
        shutil.copy(default_build.__file__, copy)
        F.force("none")
        old = sys.argv
        sys.argv = [copy, sp]
        try:
            runpy.run_path(copy, run_name="__main__")
        finally:
            sys.argv = old
        self.assertTrue(os.path.exists(os.path.join(self.d, "out", "s.fkp")))
        self.assertFalse(os.path.exists(os.path.join(self.d, "out", "progress.txt")))

    def test_B5_the_default_build_writes_into_the_builds_out(self):
        sp = K.write(self.d, "s.fk", K.SRC)
        other = os.path.join(self.d, "elsewhere")
        res = context.run_script(sp, other, echo=lambda l: None, research="none")
        self.assertEqual(res.written, (os.path.join(other, "s.fkp"),))
        self.assertFalse(os.path.exists(os.path.join(self.d, "out")))


if __name__ == "__main__":
    unittest.main()
