"""Make-script promises no test named before (tests pass 26): B2 (a compile reads source files
only and makes no game call), T1 (a core promise holds whatever the script does), M15 (which
modules are routed and stored as one is the script's choice) and B14 (a patch is applied again
on every compile and names its target by its module cell and the kind it expects).
"""
import builtins
import os
import shutil
import socket
import subprocess
import tempfile
import unittest
from unittest import mock

from tests import _compilekit as K

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class _Watch:
    """Every way a compile could reach a game, watched: a socket connection, a process started,
    a file opened. A connection or a process raises; the files are listed."""

    def __init__(self):
        self.connects, self.processes, self.opened = [], [], []

    def __enter__(self):
        real_open = builtins.open
        watch = self

        def connect(sock, addr, *a, **k):
            watch.connects.append(addr)
            raise AssertionError(f"B2: a compile connected to {addr}")

        def popen(*a, **k):
            watch.processes.append(a[0] if a else k.get("args"))
            raise AssertionError(f"B2: a compile started {a[0] if a else k.get('args')}")

        def opener(file, mode="r", *a, **k):
            if isinstance(file, (str, bytes, os.PathLike)):
                watch.opened.append((os.path.abspath(os.fsdecode(file)), mode))
            return real_open(file, mode, *a, **k)

        self._p = [mock.patch.object(socket.socket, "connect", connect),
                   mock.patch.object(socket.socket, "connect_ex", connect),
                   mock.patch.object(socket, "create_connection",
                                     lambda addr, *a, **k: connect(None, addr)),
                   mock.patch.object(subprocess, "Popen", popen),
                   mock.patch.object(os, "startfile", popen, create=True),
                   mock.patch.object(builtins, "open", opener)]
        for p in self._p:
            p.start()
        return self

    def __exit__(self, *exc):
        for p in reversed(self._p):
            p.stop()
        return False


GAME_PLACES = (os.path.join(ROOT, ".game"), os.path.expandvars(r"%APPDATA%\Factorio"),
               r"C:\Program Files (x86)\Steam")


class CompileMakesNoGameCall(unittest.TestCase):
    """B2: a make script reads source files only; it never reads or writes a real game."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fk-b2-")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def check_reads(self, watch):
        for path, mode in watch.opened:
            low = path.lower()
            self.assertFalse(any(low.startswith(g.lower()) for g in GAME_PLACES if g),
                             f"B2: the compile opened {path}")
            self.assertFalse(low.endswith((".zip", ".dat")), f"B2: the compile opened {path}")
            if "r" in mode and "+" not in mode and not any(c in mode for c in "wa"):
                # what it reads: its source, the shipped library and facts, its own store
                ok = (low.startswith(self.dir.lower()) or low.startswith(os.path.join(
                    ROOT, "fk").lower()) or low.endswith((".py", ".pyc")))
                self.assertTrue(ok, f"B2: the compile read {path}")

    def test_B2_a_script_compile_makes_no_game_call_and_reads_only_source(self):
        with _Watch() as w:
            res, _lines = K.run(self.dir, K.FULL)
        self.assertEqual((w.connects, w.processes), ([], []))
        self.assertTrue(res.written)
        self.assertIsNotNone(res.verdict)
        self.check_reads(w)

    def test_B2_the_default_compile_makes_no_game_call(self):
        from fk.compile import context
        src = K.write(self.dir, "f.fk", K.SRC)
        with _Watch() as w:
            res = context.run_script(src, os.path.join(self.dir, "out"), echo=lambda _l: None,
                                     research="none")
        self.assertEqual((w.connects, w.processes), ([], []))
        self.assertTrue(res.written)
        self.assertTrue(res.verdict.complete, res.verdict.line())
        self.check_reads(w)

    def test_B2_a_compile_runs_with_no_game_installed(self):
        """With no game on the path and none named, a compile completes as before."""
        env = {k: v for k, v in os.environ.items() if k not in ("FK_FACTORIO", "FK_LIVE")}
        with mock.patch.dict(os.environ, env, clear=True), \
                mock.patch("fk.game.server.STEAM_EXE", os.path.join(self.dir, "none.exe")):
            res, _lines = K.run(self.dir, K.FULL)
        self.assertTrue(res.verdict.complete)

    def test_B2_the_sweep_sees_a_game_call_where_there_is_one(self):
        with _Watch() as w:
            with self.assertRaises(AssertionError):
                socket.create_connection(("127.0.0.1", 9))
        self.assertEqual(len(w.connects), 1)


#: a design whose ask cannot be met by the hands between two chests: the judge says short
SHORT = K.SRC.replace("rate=0.5/s -> b.fill rate=0.5/s", "rate=90/s -> b.fill rate=90/s")


class CorePromisesHoldWhateverTheScriptDoes(unittest.TestCase):
    """T1: a script that tries to break a core promise still gets the finding."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fk-t1-")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def findings_text(self, res):
        return K.read(self.dir, "out", "findings.txt")

    def test_T1_J5_a_script_that_calls_its_own_judge_still_ends_short(self):
        """The script never calls the toolkit's judge and prints its own "complete": the compile
        is judged at the end, and the verdict is short."""
        body = '''
from fk.api import *
force(research="none")
def judge(*a, **k):
    say("my judge: complete")
    return None
d = elaborate(SRC)
t = asks(d)
r = route(d, standing_layout(d), t)
judge(d, r.layout, t)
'''
        res, lines = K.run(self.dir, body, src=SHORT)
        self.assertFalse(res.verdict.complete)
        self.assertTrue(lines[-1].startswith("verdict: short"), lines[-1])

    def test_T1_J1_a_script_that_drops_the_judges_findings_does_not_hide_them(self):
        body = '''
from fk.api import *
force(research="none")
d = elaborate(SRC)
t = asks(d)
r = route(d, standing_layout(d), t)
j = judge(d, r.layout, t, routed=r)
kept = [f for f in j.findings if f.cls is None]     # the script throws the shortfall away
'''
        res, _lines = K.run(self.dir, body, src=SHORT)
        self.assertFalse(res.verdict.complete)
        short = [f for f in res.findings if f.cls]
        self.assertTrue(short)
        text = self.findings_text(res)
        for f in short:
            self.assertIn(f.text(), text)

    def test_T1_J5_a_script_that_judges_a_good_layout_then_writes_a_short_one_ends_short(self):
        """The script judges one layout and writes another with a route piece taken out: the
        written layout is short, and that is what the written report says (a later judge step
        replaces the verdict)."""
        body = '''
import os
from fk.api import *
force(research="none")
d = elaborate(SRC)
t = asks(d)
r = route(d, standing_layout(d), t)
judge(d, r.layout, t, routed=r)
cut = r.layout.with_entities(remove=[e.key for e in r.layout.route_of("n")][:1])
j2 = judge(d, cut, t)
write_layout(cut, os.path.join(out_dir(OUTD), "cut.fkp"))
'''
        res, _lines = K.run(self.dir, body)
        self.assertFalse(res.verdict.complete)

    def test_T1_I1_a_script_that_stacks_two_entities_on_one_cell_is_refused_by_the_writer(self):
        from fk.layout import InvariantError
        body = '''
import os
from fk.api import *
force(research="none")
d = elaborate(SRC)
t = asks(d)
r = route(d, standing_layout(d), t)
b = r.layout.route_of("n")[0]
x, y = r.layout.xy(b)
extra = r.layout.entity("a/extra", "iron-chest", x, y)
write_layout(r.layout.with_entities(add=[extra]), os.path.join(out_dir(OUTD), "bad.fkp"))
'''
        with self.assertRaises(InvariantError):
            K.run(self.dir, body)
        self.assertFalse(os.path.exists(os.path.join(self.dir, "out", "bad.fkp")))

    def test_T1_G1_a_script_that_places_a_piece_at_a_half_cell_is_refused(self):
        body = '''
from fk.api import *
force(research="none")
d = elaborate(SRC)
t = asks(d)
r = route(d, standing_layout(d), t)
r.layout.entity("a/half", "iron-chest", 2.5, 3)
'''
        with self.assertRaises(ValueError) as cm:
            K.run(self.dir, body)
        self.assertIn("whole", str(cm.exception))

    def test_T1_B15_a_script_that_ignores_a_missed_patch_is_still_told(self):
        body = '''
from fk.api import *
force(research="none")
d = elaborate(SRC)
t = asks(d)
r = route(d, standing_layout(d), t)
patch(r.layout, d, "mine", module="", cell=(50, 50), expect="transport-belt")   # result dropped
'''
        res, lines = K.run(self.dir, body)
        self.assertIn("patch-miss", [f.code for f in res.findings])
        self.assertIn("patch mine: missed its target", lines)

    def test_T1_S3_a_script_cannot_make_the_toolkit_move_a_players_piece(self):
        """The script places its own belt where the router's would go; the toolkit routes round
        it and the piece stands where the player put it, unchanged (S3)."""
        body = '''
import os
from fk.api import *
force(research="none")
d = elaborate(SRC)
t = asks(d)
s = standing_layout(d)
mine = s.entity("~n/mine", "transport-belt", 4, 0, 4, {"own": "player", "net": "n"})
r = route(d, s.with_entities(add=[mine]), t)
write_layout(r.layout, os.path.join(out_dir(OUTD), "lay.fkp"))
'''
        res, _lines = K.run(self.dir, body)
        from fk.layout import text
        from tests._judgekit import cat
        lay = text.load(res.written[-1])
        e = lay.entities.get("~n/mine")
        self.assertIsNotNone(e)
        self.assertEqual((tuple(lay.xy(e)), e.name, lay.dir(e)), ((4, 0), "transport-belt", 4))


class UnitsAreTheScriptsChoice(unittest.TestCase):
    """M15: which modules are routed and stored as one is the make script's choice."""

    SRC = '''
module U box (0, 0) (8, 0) {
  a = Src<item=iron-plate> @(0, 0)
  b = Dst<item=iron-plate> @(8, 0)
  net n: a.take rate=0.5/s -> b.fill rate=0.5/s
}
u = U @(0, 0)
v = U @(0, 6)
c = Src<item=copper-plate> @(0, 3)
e = Dst<item=copper-plate> @(8, 3)
net m: c.take rate=1/s -> e.fill rate=1/s
'''

    @classmethod
    def setUpClass(cls):
        from fk import force
        force.force("none")
        from tests._judgekit import asks, design
        cls.d = design(cls.SRC)
        cls.t = asks(cls.d)

    @classmethod
    def tearDownClass(cls):
        from fk import force
        force.clear()

    def route(self, units, store=None):
        from tests._judgekit import route
        return route(self.d, table=self.t, units=units, store=store)

    def test_M15_no_unit_chosen_routes_everything_as_the_top_level(self):
        r = self.route(())
        self.assertEqual([u.path for u in r.units], [""])
        self.assertEqual({x.unit for x in r.routes}, {""})

    def test_M15_the_modules_the_script_names_are_the_units(self):
        r = self.route(("u",))
        self.assertEqual([u.path for u in r.units], ["u", ""])
        self.assertEqual(r.of("u/n").unit, "u")
        self.assertEqual(r.of("v/n").unit, "")          # v was not chosen: routed with the top

    def test_M15_both_instances_named_are_two_units(self):
        r = self.route(("u", "v"))
        self.assertEqual([u.path for u in r.units], ["u", "v", ""])
        self.assertEqual(r.of("v/n").unit, "v")
        uk = {u.path: u for u in r.units}
        self.assertEqual(uk["u"].nets, ("u/n",))

    def test_M15_a_chosen_unit_is_stored_as_one_and_taken_from_the_store(self):
        from fk.compile.store import Store

        class Counting(Store):
            def __init__(self, root):
                super().__init__(root)
                self.puts, self.hits = [], []

            def put(self, kind, key, value, *a, **k):
                self.puts.append(key)
                return super().put(kind, key, value, *a, **k)

            def get(self, kind, key, *a, **k):
                got = super().get(kind, key, *a, **k)
                if got is not None:
                    self.hits.append(key)
                return got
        for units, n in (((), 1), (("u",), 2), (("u", "v"), 3)):
            with tempfile.TemporaryDirectory() as d:
                st = Counting(d)
                first = self.route(units, store=st)
                self.assertEqual(len(set(st.puts)), n, units)          # one stored result a unit
                self.assertEqual(st.hits, [])
                again = self.route(units, store=st)
                self.assertEqual(len(st.hits), n, units)               # each taken back whole
                self.assertEqual(len(set(st.puts)), n, units)
            self.assertEqual([(u.path, u.key, u.hull) for u in first.units],
                             [(u.path, u.key, u.hull) for u in again.units])
            from tests._judgekit import dump
            self.assertEqual(dump(first.layout), dump(again.layout))

    def test_M15_the_choice_does_not_change_whether_the_design_routes_complete(self):
        from tests._judgekit import judge
        for units in ((), ("u",), ("u", "v")):
            r = self.route(units)
            self.assertTrue(judge(self.d, r.layout, self.t, routed=r).verdict.complete, units)


class PatchesOnEveryCompile(unittest.TestCase):
    """B14: a patch is script code placed after a named step, applied again on every compile. It
    names its target by its cell relative to the enclosing module, with the kind it expects."""

    SRC = K.SRC.replace("a = Src<item=iron-plate> @(0, 0)\nb = Dst<item=iron-plate> @(8, 0)\n"
                        "net n: a.take rate=0.5/s -> b.fill rate=0.5/s\n", '''
module U box (0, 0) (8, 0) {
  a = Src<item=iron-plate> @(0, 0)
  b = Dst<item=iron-plate> @(8, 0)
  net n: a.take rate=0.5/s -> b.fill rate=0.5/s
}
u = U @(10, 4)
''')

    BODY = '''
import os
from fk.api import *
force(research="none")
d = elaborate(SRC)
t = asks(d)
r = route(d, standing_layout(d), t)
lay = r.layout
belt = [e for e in lay.route_of("u/n") if e.name == "transport-belt"][0]
x, y = lay.xy(belt)
p = patch(lay, d, "faster", module="u", cell=(x - 10, y - 4), expect=EXPECT,
          replace="fast-transport-belt")
write_layout(p.layout, os.path.join(out_dir(OUTD), "lay.fkp"))
'''

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fk-b14-")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def compile(self, expect="transport-belt", **kw):
        from fk.layout import text
        res, lines = K.run(self.dir, f"EXPECT = {expect!r}\n" + self.BODY, src=self.SRC, **kw)
        return res, lines, text.load(res.written[-1])

    def patched(self, lay):
        return [(tuple(lay.xy(e)), e.name) for e in lay.entities.values()
                if e.attr("patch") == "faster"]

    def test_B14_the_target_is_its_cell_in_the_enclosing_module(self):
        res, _l, lay = self.compile()
        got = self.patched(lay)
        self.assertEqual(len(got), 1)
        (x, y), name = got[0]
        self.assertEqual(name, "fast-transport-belt")
        self.assertNotIn("patch-miss", [f.code for f in res.findings])

    def test_B14_the_same_cell_read_in_the_top_level_is_another_cell(self):
        """The cell is the module's: given as the top level's (module "") it names a cell 10
        east, 4 north of the belt, where no belt of the module stands."""
        body = self.BODY.replace('module="u"', 'module=""')
        res, _lines = K.run(self.dir, "EXPECT = 'transport-belt'\n" + body, src=self.SRC)
        self.assertIn("patch-miss", [f.code for f in res.findings])

    def test_B14_the_patch_may_expect_the_kind_by_type(self):
        _res, _l, lay = self.compile(expect="transport-belt")
        self.assertEqual(len(self.patched(lay)), 1)
        res, _lines = K.run(self.dir, "EXPECT = 'underground-belt'\n" + self.BODY, src=self.SRC)
        self.assertIn("patch-miss", [f.code for f in res.findings])

    def test_B14_the_patch_is_applied_again_on_every_compile(self):
        _r1, _l1, first = self.compile()
        r2, _l2, second = self.compile()                 # the same out folder: the store is warm
        self.assertEqual(self.patched(first), self.patched(second))
        self.assertTrue(self.patched(second))
        self.assertIn("patch", [s[0] for s in r2.steps])
        r3, _l3, third = self.compile(fresh=True)        # and from nothing
        self.assertEqual(self.patched(third), self.patched(first))


if __name__ == "__main__":
    unittest.main()
