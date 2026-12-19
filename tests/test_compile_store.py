"""Saving and reuse: the content key, the store, and the step wrapper's reuse
(SPEC 9 and 10: U1-U6, B17, B20, NOTES "Design.files is in no key")."""
import os
import subprocess
import sys
import tempfile
import unittest
from dataclasses import dataclass, field

from fk import api
from fk import force as F
from fk.compile import content, context
from fk.compile.store import MemoryStore, Store, nodes_of
from fk.report import Finding, Result
from tests import _compilekit as K
from tests._marks import xfail


@dataclass(frozen=True)
class Out(Result):
    v: int = 0
    finished: bool = True


@dataclass(frozen=True)
class Keyed:
    a: int = 0
    note: str = field(default="", metadata={"key": False})


class Base(unittest.TestCase):
    def setUp(self):
        F.clear()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = tmp.name

    def tearDown(self):
        F.clear()

    def out(self, *parts):
        return os.path.join(self.d, "out", *parts)

    def in_run(self, out=None, store=None, force=None):
        """A Run made current for the test (and ended with it)."""
        run = context.Run(out or self.out(), store=store, echo=lambda l: None)
        run.force = force
        tok = context._current.set(run)
        self.addCleanup(context._current.reset, tok)
        return run


class Keys(Base):
    def test_U2_equal_data_gives_equal_keys(self):
        a = ("x", 1, 2.5, {"p": [1, 2], "q": {3, 1, 2}}, Keyed(a=1))
        b = ("x", 1, 2.5, {"q": {2, 3, 1}, "p": [1, 2]}, Keyed(a=1))
        self.assertEqual(content.key(*a), content.key(*b))

    def test_U2_unequal_data_gives_unequal_keys(self):
        base = content.key("x", 1, 2.5, {"p": [1, 2]})
        for other in (("y", 1, 2.5, {"p": [1, 2]}), ("x", 2, 2.5, {"p": [1, 2]}),
                      ("x", 1, 2.50001, {"p": [1, 2]}), ("x", 1, 2.5, {"p": [2, 1]}),
                      ("x", 1, 2.5, {"p": [1, 2], "z": 0})):
            self.assertNotEqual(base, content.key(*other))

    def test_U2_types_are_told_apart(self):
        self.assertNotEqual(content.key(1), content.key("1"))
        self.assertNotEqual(content.key(1), content.key(1.0))
        self.assertNotEqual(content.key((1, 2)), content.key([[1], 2]))
        self.assertNotEqual(content.key(b"ab"), content.key("ab"))

    def test_M30_a_field_marked_out_of_the_key_changes_no_key(self):
        self.assertEqual(content.key(Keyed(a=1, note="one")), content.key(Keyed(a=1, note="two")))
        self.assertNotEqual(content.key(Keyed(a=1)), content.key(Keyed(a=2)))

    def test_U2_a_key_is_the_same_in_another_process(self):
        here = content.key("x", 1, 2.5, {"p": [1, 2], "q": {3, 1, 2}}, Keyed(a=1), b"\0")
        code = ("from fk.compile import content\n"
                "from tests.test_compile_store import Keyed\n"
                "print(content.key('x', 1, 2.5, {'p': [1, 2], 'q': {3, 1, 2}}, Keyed(a=1), b'\\0'))")
        r = subprocess.run([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))), capture_output=True, text=True, timeout=60)
        self.assertEqual(r.stdout.strip(), here, r.stderr)

    def test_B19_step_data_is_values_not_objects(self):
        with self.assertRaises(TypeError):
            content.key(object())

    def test_U1_a_script_function_is_keyed_on_its_source(self):
        def one(x):
            return x + 1

        def two(x):
            return x + 2
        self.assertEqual(content.key(one), content.key(one))
        self.assertNotEqual(content.key(one), content.key(two))

    def test_U4_no_key_holds_a_clock_the_key_of_a_design_is_the_same_on_each_call(self):
        sp = K.write(self.d, "s.fk", K.SRC)
        a, b = api.elaborate(sp), api.elaborate(sp)
        self.assertEqual(content.key(a), content.key(b))

    def test_U2_the_key_of_the_design_follows_its_content(self):
        sp = K.write(self.d, "s.fk", K.SRC)
        a = api.elaborate(sp)
        K.write(self.d, "s.fk", K.SRC.replace("0.5/s", "0.25/s"))
        self.assertNotEqual(content.key(a), content.key(api.elaborate(sp)))

    def test_M30_Design_files_is_in_no_key(self):
        # the same source with a trailing comment: its files differ, its fields do not
        sp = K.write(self.d, "s.fk", K.SRC)
        a = api.elaborate(sp)
        K.write(self.d, "s.fk", K.SRC + "\n# a trailing comment\n")
        b = api.elaborate(sp)
        self.assertNotEqual(a.files, b.files)
        self.assertEqual(content.key(a), content.key(b))

    def test_U1_file_key_is_the_content_of_a_file(self):
        a = K.write(self.d, "a.txt", "same")
        b = K.write(self.d, "b.txt", "same")
        c = K.write(self.d, "c.txt", "other")
        self.assertEqual(content.file_key(a), content.file_key(b))
        self.assertNotEqual(content.file_key(a), content.file_key(c))

    def test_U1_the_same_source_in_another_folder_is_the_same_design(self):
        os.makedirs(os.path.join(self.d, "a"))
        os.makedirs(os.path.join(self.d, "b"))
        a = api.elaborate(K.write(os.path.join(self.d, "a"), "s.fk", K.SRC))
        b = api.elaborate(K.write(os.path.join(self.d, "b"), "s.fk", K.SRC))
        self.assertEqual(content.key(a), content.key(b))

    def test_U1_two_sources_in_one_folder_are_two_designs(self):
        pa = K.write(self.d, "one.fk", K.SRC)
        pb = K.write(self.d, "two.fk", K.SRC + 'import Chest from "machines.fk"\n'
                     'zz = Chest @(40, 40)\n')
        run = self.in_run()
        F.force("none")
        a, b = api.elaborate(pa), api.elaborate(pb)
        self.assertFalse(run.steps[1][3])           # not the first one's saved result
        self.assertNotEqual(content.key(a), content.key(b))

    def test_U1_a_saved_elaboration_is_found_for_the_same_content_at_another_path(self):
        os.makedirs(os.path.join(self.d, "a"))
        os.makedirs(os.path.join(self.d, "b"))
        pa = K.write(os.path.join(self.d, "a"), "s.fk", K.SRC)
        pb = K.write(os.path.join(self.d, "b"), "s.fk", K.SRC)
        run = self.in_run()
        F.force("none")
        api.elaborate(pa)
        api.elaborate(pb)
        self.assertTrue(run.steps[1][3])


class StoreFiles(Base):
    def test_B17_a_result_is_saved_and_found_again(self):
        st = Store(os.path.join(self.d, "st"))
        self.assertIsNone(st.get("step", "abcdef"))
        v = Out(v=3, findings=(Finding("c", "w", "m"),), lines=("l",))
        st.put("step", "abcdef", v)
        self.assertEqual(st.get("step", "abcdef"), v)
        self.assertIsNone(st.get("other", "abcdef"))

    def test_B17_a_stop_mid_write_leaves_no_half_result(self):
        st = Store(os.path.join(self.d, "st"))
        st.put("step", "abcdef", Out(v=1))
        leftovers = [f for _, _, fs in os.walk(st.root) for f in fs if not f.endswith(".pkl")]
        self.assertEqual(leftovers, [])

    def test_U1_a_cleared_store_is_a_fresh_store(self):
        st = Store(os.path.join(self.d, "st"))
        st.put("step", "abcdef", Out(v=1))
        st.clear()
        self.assertIsNone(st.get("step", "abcdef"))
        st.clear()                          # clearing nothing is fine

    def test_B17_a_memory_store_has_the_same_calls(self):
        st = MemoryStore()
        self.assertIsNone(st.get("step", "k"))
        st.put("step", "k", Out(v=1))
        self.assertEqual(st.get("step", "k"), Out(v=1))
        st.clear()
        self.assertIsNone(st.get("step", "k"))

    def test_B17_a_node_of_the_caller_is_saved_as_a_name_and_comes_back_as_the_callers(self):
        F.force("none")
        sp = K.write(self.d, "s.fk", K.SRC)
        d1 = api.elaborate(sp)
        d2 = api.elaborate(sp)
        st = Store(os.path.join(self.d, "st"))
        st.put("step", "abcdef", (d1.root,), nodes_of(d1))
        got = st.get("step", "abcdef", nodes_of(d2))
        self.assertIs(got[0], d2.root)

    def test_B17_a_result_standing_in_a_system_the_caller_lacks_is_not_given_back(self):
        import pickle
        F.force("none")
        d1 = api.elaborate(K.write(self.d, "s.fk", K.SRC))
        st = Store(os.path.join(self.d, "st"))
        st.put("step", "abcdef", (d1.root,), nodes_of(d1))
        with self.assertRaises(pickle.UnpicklingError):
            st.get("step", "abcdef", {})


class Wrapper(Base):
    """The step wrapper's reuse, on small steps of the test's own (no routing)."""

    def make(self, name="probe"):
        calls = []

        @context.step(name)
        def probe(x, *, plus=0):
            calls.append((x, plus))
            return Out(v=x * 2 + plus, findings=(Finding("c", "w", "m%d" % x),),
                       lines=("probe %d" % x,))
        return probe, calls

    def test_U2_B20_inputs_as_they_were_give_back_the_saved_result(self):
        run = self.in_run()
        probe, calls = self.make()
        a = probe(2)
        b = probe(2)
        self.assertEqual(calls, [(2, 0)])
        self.assertEqual(a, b)
        self.assertEqual([s[3] for s in run.steps], [False, True])
        self.assertEqual(run.steps[0][1], run.steps[1][1])          # the same key

    def test_U1_a_reused_result_is_reported_as_the_fresh_one_is(self):
        run = self.in_run()
        probe, calls = self.make()
        probe(2)
        fresh = (list(run.findings), K.read(self.d, "out", "probe.txt"))
        probe(2)
        self.assertEqual(run.findings, fresh[0] * 2)                # its findings again (B10)
        self.assertEqual(K.read(self.d, "out", "probe.txt"), fresh[1])

    def test_U3_a_changed_input_runs_the_step_again_an_unchanged_one_does_not(self):
        self.in_run()
        probe, calls = self.make()
        probe(1)
        probe(2)
        probe(1)
        probe(2)
        self.assertEqual(calls, [(1, 0), (2, 0)])

    def test_U2_an_option_is_part_of_the_key(self):
        self.in_run()
        probe, calls = self.make()
        probe(1)
        probe(1, plus=1)
        probe(1, plus=1)
        self.assertEqual(calls, [(1, 0), (1, 1)])

    def test_F2_the_force_is_part_of_every_steps_key(self):
        st = MemoryStore()
        probe, calls = self.make()
        keys = []
        for force in (F.force_of("none"), F.force_of("none"), F.force_of("all")):
            run = self.in_run(store=st, force=force)
            probe(1)
            keys.append(run.steps[-1][1])
        self.assertEqual(len(calls), 2)                              # none (once), all
        self.assertEqual(keys[0], keys[1])
        self.assertNotEqual(keys[0], keys[2])

    def test_U2_a_step_under_another_run_with_the_same_store_finds_the_result(self):
        st = Store(os.path.join(self.d, "st"))
        probe, calls = self.make()
        self.in_run(out=self.out("a"), store=st)
        probe(5)
        run2 = self.in_run(out=self.out("b"), store=st)
        probe(5)
        self.assertEqual(calls, [(5, 0)])
        self.assertTrue(run2.steps[0][3])

    def test_U1_fresh_empties_the_store(self):
        probe, calls = self.make()
        run = context.Run(self.out(), echo=lambda l: None)
        tok = context._current.set(run)
        try:
            probe(5)
        finally:
            context._current.reset(tok)
        run2 = context.Run(self.out(), fresh=True, echo=lambda l: None)
        tok = context._current.set(run2)
        try:
            probe(5)
        finally:
            context._current.reset(tok)
        self.assertEqual(calls, [(5, 0), (5, 0)])

    def test_U5_a_step_that_did_not_finish_is_never_saved(self):
        calls = []

        @context.step("limited")
        def limited(x):
            calls.append(x)
            return Out(v=1, finished=False)
        self.in_run()
        limited(1)
        limited(1)
        self.assertEqual(calls, [1, 1])

    def test_U5_a_finished_result_made_after_an_unfinished_one_is_saved(self):
        state = {"n": 0}

        @context.step("limited2")
        def limited(x):
            state["n"] += 1
            return Out(v=1, finished=state["n"] > 1)
        self.in_run()
        limited(1)
        limited(1)
        limited(1)
        self.assertEqual(state["n"], 2)

    def test_B19_data_that_is_not_step_data_runs_the_step_and_saves_nothing(self):
        calls = []

        @context.step("odd")
        def odd(x):
            calls.append(1)
            return Out(v=1)
        run = self.in_run()
        odd(object())
        odd(object())
        self.assertEqual(len(calls), 2)
        self.assertEqual([s[1] for s in run.steps], [None, None])

    def test_B17_a_step_that_is_not_saved_by_choice_is_run_every_time_and_kept_for_the_compile(self):
        calls = []

        @context.step("writes", save=False)
        def writes(x):
            calls.append(x)
            return Out(v=x)
        run = self.in_run()
        writes(1)
        writes(1)
        self.assertEqual(calls, [1, 1])
        self.assertEqual([n for n, _ in run.results], ["writes", "writes"])
        self.assertEqual(os.listdir(os.path.join(run.store.root, "step")) if
                         os.path.exists(os.path.join(run.store.root, "step")) else [], [])

    def test_B17_a_result_is_saved_when_the_step_returns(self):
        # the step's own run is over before the next step starts: a failure there loses nothing
        st = Store(os.path.join(self.d, "st"))
        probe, calls = self.make()
        self.in_run(store=st)
        probe(1)
        files = [f for _, _, fs in os.walk(st.root) for f in fs]
        self.assertEqual(len(files), 1)

    def test_U6_a_reused_step_still_says_its_line(self):
        runs = []
        probe, _ = self.make()
        run = self.in_run()
        lines = []
        run.echo = lines.append
        probe(1)
        probe(1)
        self.assertNotIn("(saved)", lines[0])
        self.assertIn("(saved)", lines[1])


class Compiles(Base):
    """Whole compiles through run_script."""

    def compile(self, body, out="out", src=K.SRC, name="s.fk", folder=None, **kw):
        return K.run(folder or self.d, body, out=out, src=src, name=name, **kw)

    def reused(self, res):
        return [(n, r) for n, k, s, r in res.steps]

    def test_B17_a_script_that_fails_loses_nothing_and_resumes_from_what_was_saved(self):
        flag = os.path.join(self.d, "flag")
        body = ('import os\n' + K.NOJUDGE +
                f'if os.path.exists({flag!r}):\n    raise RuntimeError("boom")\n')
        open(flag, "w").close()
        with self.assertRaises(RuntimeError):
            self.compile(body)
        os.remove(flag)
        res, lines = self.compile(body)
        self.assertEqual(self.reused(res), [("elaborate", True), ("asks", True), ("route", True)])
        self.assertEqual(lines[-1], "verdict: complete")

    def test_B17_a_script_that_stops_resumes_from_what_was_saved(self):
        body = ('import os\nfrom fk.api import *\nforce(research="none")\n'
                'd = elaborate(SRC)\nt = asks(d)\n'
                'if os.path.exists(os.path.join(os.path.dirname(SRC), "halt")):\n'
                '    os.makedirs(out_dir(), exist_ok=True)\n'
                '    open(os.path.join(out_dir(), "stop"), "w").close()\n'
                'r = route(d, standing_layout(d), t)\n')
        halt = os.path.join(self.d, "halt")
        K.write(self.d, "halt", "")
        res, _ = self.compile(body)
        self.assertTrue(res.stopped)
        self.assertEqual([n for n, _, _, _ in res.steps], ["elaborate", "asks"])
        os.remove(halt)
        res, _ = self.compile(body)
        self.assertEqual(self.reused(res), [("elaborate", True), ("asks", True), ("route", False)])

    def test_U1_a_normal_compile_and_a_fresh_compile_write_equal_files(self):
        self.compile(K.FULL)
        first = {n: K.read(self.d, "out", n) for n in os.listdir(self.out())
                 if n.endswith((".txt", ".fkp")) and n != "progress.txt"}
        res, lines = self.compile(K.FULL)                  # taken from the store
        self.assertTrue(all(r for n, r in self.reused(res) if n != "write_layout"))
        again = {n: K.read(self.d, "out", n) for n in first}
        self.assertEqual(first, again)
        res, _ = self.compile(K.FULL, fresh=True)
        self.assertFalse(any(r for _, r in self.reused(res)))
        fresh = {n: K.read(self.d, "out", n) for n in first}
        self.assertEqual(first, fresh)
        # and an empty store somewhere else
        self.compile(K.FULL, out="other")
        other = {n: K.read(self.d, "other", n) for n in first if n != "write_layout.txt"}
        self.assertEqual({n: first[n] for n in other}, other)

    def test_U1_a_result_from_the_store_equals_a_fresh_one(self):
        F.force("none")
        sp = K.write(self.d, "s.fk", K.SRC)
        st = Store(os.path.join(self.d, "st"))
        got = []
        for _ in range(2):
            run = self.in_run(store=st, force=F.force_of("none"))
            d = api.elaborate(sp)
            t = api.asks(d)
            r = api.route(d, api.standing_layout(d), t)
            got.append((run, d, t, r))
        self.assertEqual([s[3] for s in got[1][0].steps], [True, True, True])
        (_, d1, t1, r1), (_, d2, t2, r2) = got
        self.assertEqual(content.key(d1), content.key(d2))
        self.assertEqual(t1, t2)
        self.assertEqual([(x.net, x.state) for x in r1.routes], [(x.net, x.state) for x in r2.routes])
        from fk.facts.catalog import Catalog
        from fk.layout import text
        cat = Catalog.load()
        self.assertEqual(text.dumps(r1.layout, cat), text.dumps(r2.layout, cat))
        self.assertEqual(r1.findings, r2.findings)

    def test_U3_a_change_re_runs_only_the_steps_whose_inputs_changed(self):
        body = ('from fk.api import *\nforce(research="none")\n'
                'import os\nhere = os.path.dirname(SRC)\n'
                'dA = elaborate(os.path.join(here, "a", "s.fk")); tA = asks(dA)\n'
                'dB = elaborate(os.path.join(here, "b", "s.fk")); tB = asks(dB)\n')
        # two sources of different content (the same content at another path is one entry, U1)
        for sub, rate in (("a", "0.5/s"), ("b", "0.4/s")):
            os.makedirs(os.path.join(self.d, sub))
            K.write(os.path.join(self.d, sub), "s.fk", K.SRC.replace("0.5/s", rate))
        res, _ = self.compile(body)
        self.assertFalse(any(r for _, r in self.reused(res)))
        res, _ = self.compile(body)
        self.assertTrue(all(r for _, r in self.reused(res)))
        K.write(os.path.join(self.d, "b"), "s.fk", K.SRC.replace("0.5/s", "0.25/s"))
        res, _ = self.compile(body)
        self.assertEqual(self.reused(res), [("elaborate", True), ("asks", True),
                                            ("elaborate", False), ("asks", False)])

    def test_U3_a_change_that_changes_no_field_re_runs_nothing_after_the_elaboration(self):
        body = ('from fk.api import *\nforce(research="none")\n'
                'd = elaborate(SRC); t = asks(d)\n')
        self.compile(body)
        K.write(self.d, "s.fk", K.SRC + "\n# only a comment, at the end\n")
        lines = []
        res = context.run_script(os.path.join(self.d, "make_s.py"), self.out(), echo=lines.append)
        self.assertEqual(self.reused(res), [("elaborate", False), ("asks", True)])

    def test_U1_an_elaboration_is_keyed_on_a_file_it_imported(self):
        parts = ('import Chest from "machines.fk"\n'
                 'module Z box (0, 0) (0, 0) {\n  c = Chest @(%d, 0)\n}\n')
        K.write(self.d, "parts.fk", parts % 0)
        src = 'import Z from "parts.fk"\nz = Z @(0, 0)\n'
        body = 'from fk.api import *\nforce(research="none")\nd = elaborate(SRC)\n'
        self.compile(body, src=src)
        res, _ = self.compile(body, src=src)
        self.assertEqual(self.reused(res), [("elaborate", True)])
        K.write(self.d, "parts.fk", parts % 1)          # the source itself is as it was
        res, _ = self.compile(body, src=src)
        self.assertEqual(self.reused(res), [("elaborate", False)])

    def test_U1_an_entity_list_it_read_is_part_of_the_elaboration_key(self):
        digest = api._read_by
        self.assertEqual(digest(K.write(self.d, "s.fk", K.SRC)), digest(os.path.join(self.d, "s.fk")))
        before = digest(os.path.join(self.d, "s.fk"))
        K.write(self.d, "x.ent", "anything\n")
        self.assertNotEqual(before, digest(os.path.join(self.d, "s.fk")))

    def test_U3_the_stated_force_re_runs_the_steps_that_read_it(self):
        body = K.NOJUDGE.replace('force(research="none")\n', "")
        res, _ = self.compile(body, research="none")
        res, _ = self.compile(body, research="none")
        self.assertTrue(all(r for _, r in self.reused(res)))
        res, _ = self.compile(body, research="all")
        self.assertFalse(any(r for _, r in self.reused(res)))

    def test_U4_two_compiles_of_the_same_inputs_write_byte_equal_layouts(self):
        self.compile(K.FULL, out="x")
        self.compile(K.FULL, out="y")
        self.assertEqual(K.read(self.d, "x", "lay.fkp"), K.read(self.d, "y", "lay.fkp"))

    def test_U5_U6_the_time_of_a_step_is_reported_and_is_never_in_what_is_saved(self):
        res, _ = self.compile(K.NOJUDGE)
        res2, _ = self.compile(K.NOJUDGE)
        for (n, k1, s1, _), (_, k2, s2, _) in zip(res.steps, res2.steps):
            self.assertEqual(k1, k2)
            self.assertIsInstance(s1, float)


if __name__ == "__main__":
    unittest.main()
