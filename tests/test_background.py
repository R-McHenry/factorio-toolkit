"""A build that runs on its own, says where it is and stops when asked (fkcore.background).

SPEC B6. Offline; sized at about ten seconds: ``games/nauvis`` built fresh (15 nets, under a
second a build), in this process and twice as a process of its own."""
import contextlib
import importlib.util
import io
import os
import shutil
import subprocess
import tempfile
import time
import unittest
from unittest import mock

from fkcore import background, buildrun, route
from fkcore.__main__ import main
from fkcore.catalog import Catalog

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAT = Catalog.load()


def game(case, first=False):
    """A copy of games/nauvis; ``first``: with no layout committed, as before its first build."""
    d = tempfile.mkdtemp(prefix="fk-bg-")
    case.addCleanup(shutil.rmtree, d, True)
    root = os.path.join(d, "nauvis")
    # games/nauvis as committed: a build run there leaves out/, which is not the copy's
    shutil.copytree(os.path.join(ROOT, "games", "nauvis"), root,
                    ignore=shutil.ignore_patterns("out"))
    for name in os.listdir(root) if first else ():
        if name.endswith(".fkp"):
            os.remove(os.path.join(root, name))
    return root, os.path.join(root, "nauvis.build.py")


def read(root, name):
    with open(os.path.join(root, "out", name), encoding="utf-8") as fh:
        return fh.read()


def build(path, watch, fresh=False):
    """The game's script run under ``watch``. -> (exit code, the ``BuildRun``)."""
    with watch:
        got = buildrun.run(path, argv=["--fresh"] if fresh else [], echo=watch.echo,
                           watch=watch)
        watch.done(got.code)
    return got.code, got


class StopAt(background.Watch):
    """A watch that asks for its own build's stop: after the step ``step``, or when the router
    says its ``net``-th net line."""

    def __init__(self, root, step=None, net=None):
        super().__init__(root, echo=lambda line: self.said.append(line))
        self.said, self.step, self.net = [], step, net

    def ask(self):
        with open(os.path.join(self.root, "out", background.STOP), "w") as fh:
            fh.write("now\n")

    def after(self, name, label, summary, took):
        super().after(name, label, summary, took)
        if name == self.step:
            self.ask()

    def echo(self, line):
        if self.net and background._NET.match(line) and self.st["nets"] + 1 == self.net:
            self.ask()
        super().echo(line)


class ProgressTest(unittest.TestCase):
    """SPEC B6: progress from every step and every net."""

    def test_a_line_for_every_step_and_every_net(self):
        root, fkb = game(self)
        said = []
        every = route.PROGRESS_EVERY
        code, ctx = build(fkb, background.Watch(root, echo=said.append), fresh=True)
        self.assertEqual(code, 0)
        self.assertEqual(route.PROGRESS_EVERY, every)           # the throttle is put back
        lines = read(root, background.PROGRESS).splitlines()
        steps = [ln for ln in lines if " step [" in ln]
        nets = [ln for ln in lines if " net  " in ln]
        self.assertEqual(len(steps), len(ctx.log))          # the script's steps and the judge
        named = {ln.rsplit("(", 1)[-1].rstrip(")") for ln in nets}
        want = {n for flat in ctx.load().flats.values() for n in flat.nets}
        self.assertEqual(want - named, set())                   # every net was said as reached
        self.assertTrue(lines[-1].endswith("done, exit 0"))
        st = background.state(root)
        self.assertEqual((st["state"], st["exit"], st["steps"]), ("done", 0, len(ctx.log)))
        self.assertEqual(st["nets"], len(nets))
        # the same lines went to the build's echo (a background build's log)
        self.assertEqual(len([s for s in said if background._NET.match(s)]), len(nets))

    def test_status_says_the_build(self):
        root, fkb = game(self)
        build(fkb, background.Watch(root, echo=lambda s: None, label="nauvis.build.py"))
        self.assertIn("build nauvis.build.py: done, exit 0", background.status_lines(root)[0])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main(["status", root]), 0)
        self.assertIn("build nauvis.build.py: done, exit 0", out.getvalue().splitlines()[0])
        self.assertIn("main: 12 nets", out.getvalue())           # and the nets, as before


class StopTest(unittest.TestCase):
    """SPEC B6: a stop request is honoured between steps and between nets."""

    def test_a_stop_is_taken_before_the_next_step(self):
        root, fkb = game(self)
        self.assertEqual(build(fkb, background.Watch(root, echo=lambda s: None))[0], 0)
        w = StopAt(root, step="place")
        code, ctx = build(fkb, w, fresh=True)
        self.assertEqual(code, buildrun.STOPPED)
        self.assertIn("stopped on request: before route", w.said[-2])
        self.assertTrue(w.said[-1].startswith("verdict: none (the build stopped at route"))
        self.assertIn("] place(", ctx.log[-1])                  # place ran, route did not
        # the reports the build before left for the steps this one did not reach say so
        self.assertIn("not run: the build stopped on request at route", read(root, "route.txt"))
        self.assertIn("not run: the build stopped on request", read(root, "write_layout.txt"))
        st = background.state(root)
        self.assertEqual((st["state"], st["exit"]), ("done", buildrun.STOPPED))
        self.assertFalse(os.path.exists(os.path.join(root, "out", background.STOP)))

    def test_a_stop_is_taken_between_two_nets(self):
        root, fkb = game(self, first=True)
        w = StopAt(root, net=11)            # boot's three nets say eight lines (two passes)
        code, ctx = build(fkb, w)
        self.assertEqual(code, buildrun.STOPPED)
        self.assertIn("stopped on request: between nets (main: route:", w.said[-2])
        self.assertEqual(background.state(root)["nets"], 11)
        # the nets routed before the stop keep their files; the layout was not written
        self.assertEqual(len(os.listdir(os.path.join(root, "out", "design", "boot", "nets"))), 3)
        # nothing of an earlier build's reports stands as this one's (none was run here)
        self.assertFalse(os.path.exists(os.path.join(root, "out", "write_layout.txt")))
        self.assertFalse(os.path.exists(os.path.join(root, "main.fkp")))
        # the build after it keeps those nets and routes the rest, and lays what an unbroken
        # build lays (SPEC B17, B9: since the 5.0 router; at 4.3 main's layout differed)
        code, ctx = build(fkb, background.Watch(root, echo=lambda s: None))
        self.assertEqual(code, 0)
        self.assertIn("boot: 0 routed, 3 kept", read(root, "route.txt"))
        self.assertEqual([str(c) for _s, c in ctx.found if c.code == "no-route"], [])
        whole, _fkb = game(self, first=True)
        self.assertEqual(build(_fkb, background.Watch(whole, echo=lambda s: None))[0], 0)
        for name in ("boot.fkp", "main.fkp", "plant.fkp"):
            with open(os.path.join(root, name), encoding="utf-8") as a, \
                    open(os.path.join(whole, name), encoding="utf-8") as b:
                self.assertEqual(sorted(a.read().splitlines()), sorted(b.read().splitlines()),
                                 name)

    def test_the_build_after_a_stopped_fresh_one_is_fresh_too(self):
        """A stopped ``--fresh`` build leaves its nets' files and the older committed layout
        side by side; the next build reads neither."""
        root, fkb = game(self)
        w = StopAt(root, net=6)
        w.label = w.st["label"] = "nauvis.build.py --fresh"
        code, _ctx = build(fkb, w, fresh=True)
        self.assertEqual(code, buildrun.STOPPED)
        self.assertTrue(background.stopped_fresh(root))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(["build", fkb])
        self.assertEqual(code, 0)
        self.assertIn("this one is --fresh too", out.getvalue())
        self.assertIn("fresh (fk build --fresh)", read(root, "route.txt"))
        self.assertFalse(background.stopped_fresh(root))          # that build reached its end

    def test_a_request_left_over_is_not_the_next_builds(self):
        root, fkb = game(self)
        os.makedirs(os.path.join(root, "out"))
        with open(os.path.join(root, "out", background.STOP), "w") as fh:
            fh.write("old\n")
        code, _ctx = build(fkb, background.Watch(root, echo=lambda s: None))
        self.assertEqual(code, 0)


class ProcessTest(unittest.TestCase):
    """SPEC B6: ``fk build`` runs a script in the background."""

    def tearDown(self):
        # a build started here is ended and waited for before the test's folder goes
        for p in background._started:
            if isinstance(p, subprocess.Popen) and p.poll() is None:
                try:
                    p.wait(timeout=900)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()
        del background._started[:]

    def quiet(self, argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(argv)
        return code, out.getvalue()

    def test_a_build_of_its_own_waited_for(self):
        root, fkb = game(self)
        code, said = self.quiet(["build", fkb, "--fresh", "--background", "--wait", "--max", "900"])
        self.assertEqual(code, 0, said)
        self.assertIn("started in the background (pid ", said)
        self.assertIn("fk build: done, exit 0", said)
        log = read(root, background.LOG)
        self.assertIn("== fk build nauvis.build.py --fresh", log)
        self.assertIn("] write_layout()", log)
        self.assertIn("main: route:", log)                      # the nets, in the log too
        st = background.state(root)
        self.assertNotEqual(st["pid"], os.getpid())
        # the build writes its exit before its process is gone: on a loaded machine (the suite
        # a process per module) that takes a moment
        t0 = time.time()
        while background.alive(st["pid"]) and time.time() - t0 < 10:
            time.sleep(0.1)
        self.assertFalse(background.alive(st["pid"]))
        self.assertIsNone(background.running(root))
        # waiting again gives the same answer; a stop has nothing to stop
        self.assertEqual(self.quiet(["build", fkb, "--wait"])[0], 0)
        code, said = self.quiet(["build", fkb, "--stop"])
        self.assertEqual((code, said.strip()), (1, "fk build --stop: no build runs here"))

    def test_a_script_of_its_own_with_its_own_arguments_in_the_background(self):
        """B1: how a script is structured is the player's; ``fk build SCRIPT -- ARGS`` gives
        it its own arguments, in the background too."""
        root, _fkb = game(self)
        py = os.path.join(root, "mine.py")
        with open(py, "w", encoding="utf-8") as fh:
            fh.write("import sys\nfrom fkcore.build import *\n\n"
                     "d = read_surface(sys.argv[1], 'nauvis', unread={'hand': 'inserter', 'pole': 'small-electric-pole'})\n"
                     "say('my arguments: ' + ' '.join(sys.argv[2:]))\n"
                     "d = place(size(elaborate(d)))\n")
        code, said = self.quiet(["build", py, "--background", "--wait", "--max", "900", "--",
                                 "--fast", "x"])
        self.assertEqual(code, 0, said)
        self.assertIn("my arguments: --fast x", read(root, background.LOG))
        self.assertIn("place()", read(root, background.PROGRESS))
        self.assertEqual(background.state(root)["exit"], 0)

    def test_no_window_and_one_build_at_a_time(self):
        root, fkb = game(self)
        seen = {}

        class P:
            pid = os.getpid()                                   # a process that lives

        def popen(argv, **kw):
            seen.update(kw, argv=argv)
            return P()
        with mock.patch.object(subprocess, "Popen", popen):
            code, pid = background.start(fkb, ["--fresh"], echo=lambda s: None)
        self.assertEqual((code, pid), (0, os.getpid()))
        self.assertEqual(seen["argv"][1:5], ["-u", "-m", "fkcore", "build"])
        if os.name == "nt":
            self.assertTrue(seen["creationflags"] & background.CREATE_NO_WINDOW)
        self.assertEqual(background.state(root)["state"], "starting")
        # while it starts, a second one is refused and a stop can be asked
        said = []
        with mock.patch.object(subprocess, "Popen", popen):
            self.assertEqual(background.start(fkb, echo=said.append)[0], 2)
        self.assertIn("a build already runs here", said[0])
        self.assertEqual(background.request_stop(root, echo=said.append), 0)
        self.assertIn("a stop is asked for", background.status_lines(root)[-1])

    def test_a_build_that_died_is_said(self):
        root, _fkb = game(self)
        background._write_state(root, {"state": "running", "pid": 0, "began": 0, "step": "route",
                                       "label": "x"})
        said = []
        self.assertEqual(background.wait(root, 5, echo=said.append), 2)
        self.assertIn("is gone and did not say how it ended; its last step was route", said[-1])
        self.assertIn("gone", background.status_lines(root)[0])


class AgentTest(unittest.TestCase):
    """SPEC B6: the run's ``fk build --stop`` is the toolkit's."""

    def test_fk_build_stop_calls_the_toolkit(self):
        spec = importlib.util.spec_from_file_location("fk_agent_bg",
                                                      os.path.join(ROOT, "agent", "fk.py"))
        fk = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fk)
        calls = []
        with mock.patch.object(fk, "_config", lambda: {"host": "local"}), \
                mock.patch.object(fk, "STAMP", __file__), \
                mock.patch.object(fk, "_script", lambda: "nauvis.build.py"), \
                mock.patch.object(fk, "local", lambda cfg, args, link=False: calls.append(args) or 1):
            self.assertEqual(fk.main(["build", "--stop"]), 1)
        self.assertEqual(calls, [["build", "nauvis.build.py", "--stop"]])


if __name__ == "__main__":
    unittest.main()
