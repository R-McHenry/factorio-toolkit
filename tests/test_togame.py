"""A build reads and writes no game; diff and apply are commands on the layout it wrote
(fkcore.togame).

SPEC B2, B3. Offline: the game is a fake link (as ``tests/test_apply.py``'s) for the diff, and
the paste itself (``fkcore.apply.apply``, held by ``tests/test_apply.py``) is replaced by a
recorder, so what is held here is what the commands hand to it. Nothing here was run against a
live game. About five seconds."""
import contextlib
import dataclasses
import importlib.util
import io
import os
import shutil
import tempfile
import unittest
from unittest import mock

from fkcore import apply as applymod, buildrun, link, sense, togame
from fkcore import togame as togamemod
from fkcore.__main__ import main
from fkcore.catalog import Catalog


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


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAT = Catalog.load()


class NoGame:
    """A link that fails the test when anything is asked of it."""

    def lua(self, body):
        raise AssertionError(f"the build talked to the game: {body[:60]}")

    close = lua


class FakeGame:
    """A game with nothing built: every read answers empty."""

    def __init__(self):
        self.calls = []

    def lua(self, body):
        self.calls.append(body)
        return "2 3" if "inserter_stack_size_bonus" in body else "0"

    def close(self):
        raise AssertionError("a lent link is not closed")


def empty_world():
    def snap(r, surface_name, area, tag="snap", keep=True):
        return {"tick": 7, "area": list(area), "things": []}
    return (mock.patch.object(link, "snapshot", snap),
            mock.patch.object(link, "read_output", lambda *a, **k: {}))


def game(case, lines=None):
    """games/nauvis copied, its build script ``nauvis.build.py`` with ``lines`` ({old: new})
    changed. -> (the game folder, the script)."""
    d = tempfile.mkdtemp(prefix="fk-game-")
    case.addCleanup(shutil.rmtree, d, True)
    root = os.path.join(d, "nauvis")
    shutil.copytree(os.path.join(ROOT, "games", "nauvis"), root,
                    ignore=shutil.ignore_patterns("out"))
    py = os.path.join(root, "nauvis.build.py")
    if lines:
        with open(py, encoding="utf-8") as fh:
            text = fh.read()
        for old, new in lines.items():
            assert old in text, old
            text = text.replace(old, new)
        with open(py, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    return root, py


def build(py, *argv, **kw):
    """The build script ``py`` run as ``fk build`` runs it (``buildrun.run``). -> BuildRun"""
    kw.setdefault("echo", lambda s: None)
    kw.setdefault("resume", False)
    return buildrun.run(py, argv=argv, **kw)


def rows(composed):
    def row(e):
        d = {f.name: getattr(e, f.name) for f in dataclasses.fields(e)}
        d["attrs"] = sorted(d.get("attrs", {}).items())
        return repr(sorted(d.items()))
    return sorted((k, row(e)) for k, e in composed.entities.items())


class Recorder:
    """In place of ``fkcore.apply.apply``: keeps what it was handed, pastes nothing."""

    def __init__(self):
        self.calls = []

    def __call__(self, r, s, cat, area=None, **kw):
        self.calls.append((r, s, area, kw))
        return applymod.ApplyReport(s.name, kw.get("force"), bool(kw.get("free")), (0, 0, 0, 0),
                                    design=len(s.entities), present=len(s.entities))


class BuildReadsNoGameTest(unittest.TestCase):
    """SPEC B2: a build script reads source files only; it never reads or writes a real game."""

    def test_a_build_asks_nothing_of_the_game(self):
        root, py = game(self)
        with mock.patch.object(link, "enabled", lambda: True), \
                mock.patch.object(link, "open_from_env",
                                  side_effect=AssertionError("a build opens no link")):
            got = build(py)
        self.assertEqual(got.code, 0, got.lines())
        self.assertTrue(os.path.exists(os.path.join(root, "out", togamemod.LAYOUT_FILE)))
        # the live stock is fk diff --stock's: a build that asks for it is refused, saying so
        root, py = game(self, {"report_bom(d)": "report_bom(d, stock='live')"})
        got = build(py)
        self.assertEqual(got.code, 2)
        self.assertIn("fk diff --stock", got.error)

    def test_fk_build_opens_no_game_link_and_pastes_nothing(self):
        """SPEC B2, B3: ``fk build`` reads source files and writes layouts; with a game link
        on it opens none, and its script's game lines say they are left to ``fk diff`` and
        ``fk apply``."""
        root, py = game(self)
        out = io.StringIO()
        with mock.patch.object(link, "enabled", lambda: True), \
                mock.patch.object(link, "open_from_env",
                                  side_effect=AssertionError("a build opens no link")), \
                contextlib.redirect_stdout(out):
            self.assertEqual(main(["build", py]), 0)
        self.assertNotIn("[game]", out.getvalue())
        self.assertFalse(os.path.exists(os.path.join(root, "out", "apply.txt")))

    def test_no_terrain_file_is_open_ground(self):
        # B2: with no terrain file the build designs for open ground
        root, py = game(self)
        got = build(py, resume=True)
        d = got.load()
        self.assertEqual((got.code, d.ground, set(d.terrain)), (0, None, set()))


class WrittenLayoutTest(unittest.TestCase):
    """SPEC B3: applying a layout to a real game is a separate command, on what the build
    wrote."""

    @classmethod
    def setUpClass(cls):
        cls.root, cls.py = game(cls)
        got = build(cls.py, "--fresh")
        cls.code, cls.built = got.code, got.load("write_layout")

    @classmethod
    def addCleanup(cls, fn, *args):                       # game() on the class
        cls.addClassCleanup(fn, *args)

    def test_the_written_layout_is_the_design_the_build_held(self):
        got = togame.read(self.root, CAT)
        self.assertEqual(rows(got.composed), rows(self.built.composed))
        self.assertEqual(got.net_items, togamemod._net_items(togame.Game(
            self.root, self.py, CAT, self.built.out, flats=self.built.flats)))
        self.assertEqual((got.surface.name, got.surface.force_name),
                         (self.built.surface.name, self.built.surface.force_name))
        # any file of the layout names it, and so does the floorplan step's checkpoint
        for layout in (os.path.join(self.root, "nauvis.fkp"),
                       os.path.join(self.root, "out", "floorplan")):
            self.assertEqual(rows(togame.read(layout, CAT).composed), rows(self.built.composed))

    def test_diff_reads_the_game_against_it(self):
        r = FakeGame()
        a, b = empty_world()
        said = []
        with a, b:
            code, ctx = togame.diff(self.root, cat=CAT, link=r, echo=said.append)
        self.assertEqual(code, 0)
        self.assertTrue(r.calls)
        n = len(self.built.composed.entities)
        self.assertEqual(sum(1 for v in ctx.last_diff.verdicts if v.verdict == "not-placed"),
                         sum(1 for e in self.built.composed.entities.values()
                             if not e.attrs.get("dnp")))
        self.assertLessEqual(len(ctx.last_diff.verdicts), n)
        self.assertIn("[game] diff", said[-1])
        with open(os.path.join(self.root, "out", "diff.txt"), encoding="utf-8") as fh:
            self.assertIn("(fk diff nauvis.fkp)", fh.readline())

    def test_apply_pastes_the_written_layout(self):
        rec, r = Recorder(), FakeGame()
        with mock.patch.object(applymod, "apply", rec):
            code, _ctx = togame.apply(self.root, cat=CAT, link=r, echo=lambda s: None, hold=True)
        self.assertEqual(code, 0)
        (got_r, s, area, kw), = rec.calls
        self.assertIs(got_r, r)
        self.assertEqual(rows(s), rows(self.built.composed))
        self.assertEqual(kw["net_items"], togamemod._net_items(togame.Game(
            self.root, self.py, CAT, self.built.out, flats=self.built.flats)))
        self.assertEqual((kw["hold"], kw["confirm"], kw["seed"]), (True, False, True))

    def test_game_lines_run_in_their_order_and_a_stop_on_holds_the_paste(self):
        # what a script's game lines were: diff then apply, stopped by a by-hand finding
        todo = [togame.line("diff", scope="stale"), togame.line("apply", scope="stale")]
        rec, r = Recorder(), FakeGame()
        a, b = empty_world()
        said = []
        with a, b, mock.patch.object(applymod, "apply", rec):
            code, _ctx = togame.lines(self.root, todo, stop_on=("by-hand",), cat=CAT, link=r,
                                      echo=said.append)
        self.assertEqual(code, 0)
        self.assertEqual([s.split()[1] for s in said if s.startswith("[game]")], ["diff", "apply"])
        self.assertEqual(len(rec.calls), 1)
        # a hand edit the diff finds stops there: nothing is pasted
        rec, said = Recorder(), []
        a, b = empty_world()
        with a, b, mock.patch.object(applymod, "apply", rec), \
                mock.patch.object(sense, "hand_edits", lambda rep, held=(): ["Rory placed a pump"]):
            code, _ctx = togame.lines(self.root, todo, stop_on=("by-hand",), cat=CAT, link=r,
                                      echo=said.append)
        self.assertEqual((code, rec.calls), (1, []))
        self.assertTrue(any("by-hand: Rory placed a pump" in s for s in said))
        # and the apply line alone is the paste alone
        with mock.patch.object(applymod, "apply", rec):
            code, _ctx = togame.lines(self.root, todo[1:], cat=CAT, link=r, echo=lambda s: None)
        self.assertEqual((code, len(rec.calls)), (0, 1))

    def test_diff_first_holds_the_paste_on_a_hand_edit_and_pastes_what_is_stale(self):
        rec, r = Recorder(), FakeGame()
        a, b = empty_world()
        said = []
        with a, b, mock.patch.object(applymod, "apply", rec):
            code, _ctx = togame.run("apply", self.root, diff_first=True, cat=CAT, link=r,
                                    echo=said.append)
        self.assertEqual(code, 0)
        self.assertEqual([s.split()[1] for s in said if s.startswith("[game]")],
                         ["diff", "report_bom", "apply"])
        self.assertEqual(len(rec.calls), 1)
        for yes, want in ((False, (1, 0)), (True, (0, 1))):
            rec, said = Recorder(), []
            a, b = empty_world()
            with a, b, mock.patch.object(applymod, "apply", rec), \
                    mock.patch.object(sense, "hand_edits",
                                      lambda rep, held=(): ["Rory placed a pump"]):
                code, _ctx = togame.run("apply", self.root, diff_first=True, yes=yes, cat=CAT,
                                        link=r, echo=said.append)
            self.assertEqual((code, len(rec.calls)), want)

    def test_fk_apply_pastes_what_the_build_wrote(self):
        root, py = game(self)
        rec, r = Recorder(), FakeGame()
        r.close = lambda: None
        a, b = empty_world()
        out = io.StringIO()
        with a, b, mock.patch.object(applymod, "apply", rec), \
                mock.patch.object(link, "enabled", lambda: True), \
                mock.patch.object(link, "open_from_env", lambda: (r, None)), \
                contextlib.redirect_stdout(out):
            self.assertEqual(main(["build", py, "--fresh"]), 0)
            self.assertEqual(rec.calls, [])                       # the build pastes nothing
            self.assertEqual(main(["apply", root, "--diff-first"]), 0)
        said = out.getvalue().splitlines()
        order = [s.split()[1] for s in said if s.startswith("[game]")]
        self.assertEqual(order[-3:], ["diff", "report_bom", "apply"])
        (_r, s, _area, _kw), = rec.calls
        written = togame.read(root, CAT)
        self.assertEqual(rows(s), rows(written.composed))

    def test_a_dry_run_compares_the_layout_it_did_not_write(self):
        root, py = game(self)
        with open(os.path.join(root, "main.fkp"), encoding="utf-8") as fh:
            before = fh.read()
        r = FakeGame()
        r.close = lambda: None
        a, b = empty_world()
        out = io.StringIO()
        with a, b, mock.patch.object(link, "enabled", lambda: True), \
                mock.patch.object(link, "open_from_env", lambda: (r, None)), \
                contextlib.redirect_stdout(out):
            got = build(py, "--fresh", until="report_checks")
            self.assertEqual(got.code, 0, got.lines())
            code = main(["diff", os.path.join(root, "out", "floorplan")])
        self.assertEqual(code, 0, out.getvalue())
        with open(os.path.join(root, "main.fkp"), encoding="utf-8") as fh:
            self.assertEqual(fh.read(), before)
        self.assertIn("[game] diff", out.getvalue())

    def test_the_commands_without_a_game_or_a_layout(self):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.dict(os.environ, {"FK_LINK": "off"}), contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(err):
            self.assertEqual(main(["apply", self.root]), 2)
            self.assertEqual(main(["diff", self.root]), 2)
            self.assertEqual(main(["apply", os.path.join(self.root, "nowhere")]), 2)
        self.assertIn("apply: skipped, no game link", out.getvalue())
        self.assertIn("no layout", err.getvalue())


class AgentTest(unittest.TestCase):
    """SPEC B3: a run's ``fk build`` is the build here and pastes nothing; ``fk apply`` is the
    paste where the game is."""

    def setUp(self):
        spec = importlib.util.spec_from_file_location("fk_agent_game",
                                                      os.path.join(ROOT, "agent", "fk.py"))
        self.fk = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.fk)
        self.root, _py = game(self)
        self.calls = []

    def build(self, args, local_code=0):
        fk = self.fk
        log = self.calls
        with mock.patch.object(fk, "GAME", self.root), \
                mock.patch.object(fk, "_script", lambda: "nauvis.build.py"), \
                mock.patch.object(fk, "_avail_first", lambda cfg: None), \
                mock.patch.object(fk, "push", lambda cfg: log.append("push")), \
                mock.patch.object(fk, "pull", lambda cfg, stats=False: log.append("pull")), \
                mock.patch.object(fk, "local", lambda cfg, a, link=False:
                                  log.append(("here", a)) or local_code), \
                mock.patch.object(fk, "remote", lambda cfg, a, footer=True, data=None:
                                  log.append(("host", a)) or 0), \
                contextlib.redirect_stdout(io.StringIO()):
            return fk.build({"host": "x"}, args)

    def test_the_build_is_here_and_pastes_nothing(self):
        self.assertEqual(self.build([]), 0)
        self.assertEqual(self.calls, [("here", ["build", "nauvis.build.py"]), "push"])
        for gone in ("--from", "--to", "--no-game", "--yes", "--confirm", "--with", "--reroute"):
            with self.assertRaises(SystemExit):
                self.build([gone, "route"] if gone in ("--from", "--to", "--with", "--reroute")
                           else [gone])

    def test_a_python_build_runs_here(self):
        """game\\<surface>.build.py is the run's script: fk build runs it here."""
        with open(os.path.join(self.root, "nauvis.build.py"), "w", encoding="utf-8") as fh:
            fh.write("def build(game):\n    pass\n")
        fk = self.fk
        log = self.calls
        with mock.patch.object(fk, "GAME", self.root), \
                mock.patch.object(fk, "_avail_first", lambda cfg: None), \
                mock.patch.object(fk, "push", lambda cfg: log.append("push")), \
                mock.patch.object(fk, "local", lambda cfg, a, link=False:
                                  log.append(("here", a)) or 0), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(fk._script(), "nauvis.build.py")
            self.assertEqual(fk.build({"host": "x"}, []), 0)
            self.assertEqual(self.calls, [("here", ["build", "nauvis.build.py"]), "push"])
            with self.assertRaises(SystemExit):              # it runs whole: no --with
                fk.build({"host": "x"}, ["--with", "route --effort high"])

    def apply(self, args):
        fk = self.fk
        log = self.calls
        with mock.patch.object(fk, "RUN", self.root), mock.patch.object(fk, "STAMP", self.root), \
                mock.patch.object(fk, "GAME", self.root), \
                mock.patch.object(fk, "_config", lambda: {"host": "x"}), \
                mock.patch.object(fk, "_script", lambda: "nauvis.build.py"), \
                mock.patch.object(fk, "push", lambda cfg: log.append("push")), \
                mock.patch.object(fk, "pull", lambda cfg, stats=False: log.append("pull")), \
                mock.patch.object(fk, "remote", lambda cfg, a, footer=True, data=None:
                                  log.append(("host", a)) or 0):
            return fk.main(["apply"] + args)

    def test_fk_apply_is_the_paste(self):
        """``fk apply`` pastes the layout the last build wrote: the diff first, the live stock,
        and what is stale (``fk apply . --diff-first`` on the host)."""
        self.assertEqual(self.apply(["--yes"]), 0)
        self.assertEqual(self.calls, ["push", ("host", ["apply", ".", "--diff-first", "--yes"]),
                                      "pull"])
        del self.calls[:]
        self.assertEqual(self.apply(["--area", "0,0,9,9"]), 0)
        self.assertEqual(self.calls, ["push", ("host", ["apply", ".", "--diff-first", "--area",
                                                         "0,0,9,9"]), "pull"])

    def test_fk_place_and_fk_report_are_not_commands(self):
        for cmd in (["place"], ["report", "checks"]):
            with mock.patch.object(self.fk, "_config", lambda: {"host": "local"}), \
                    contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(self.fk.main(cmd), 2)
            self.assertIn("unknown command", err.getvalue())

    def test_fk_route_is_a_build(self):
        """``fk route NET`` drops the nets' routes (``unroute``) and builds; the route step's
        other words, and ``fk compile``, are the build script's."""
        fk = self.fk
        log = self.calls
        with mock.patch.object(fk, "RUN", self.root), mock.patch.object(fk, "GAME", self.root), \
                mock.patch.object(fk, "_config", lambda: {"host": "x"}), \
                mock.patch.object(fk, "_script", lambda: "nauvis.build.py"), \
                mock.patch.object(fk, "push", lambda cfg: log.append("push")), \
                mock.patch.object(fk, "pull", lambda cfg, stats=False: None), \
                mock.patch.object(fk, "footer", lambda cfg: None), \
                mock.patch.object(fk, "local", lambda cfg, a, link=False:
                                  log.append(("here", a)) or 0), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(fk.main(["route", "coal,iron"]), 0)
            self.assertEqual(self.calls, [("here", ["unroute", ".", "coal"]),
                                          ("here", ["unroute", ".", "iron"]),
                                          ("here", ["build", "nauvis.build.py"]), "push"])
            for words in (["route", "coal,iron", "--within", "north-lane"],
                          ["route", "--try", "1,2", "9,2"], ["compile", "Gears"]):
                with self.assertRaises(SystemExit, msg=words):
                    fk.main(words)

if __name__ == "__main__":
    unittest.main()
