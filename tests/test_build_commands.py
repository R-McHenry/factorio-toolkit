"""The build command and its neighbours: a build ends with one verdict line (SPEC J5), stops by
itself on nothing but ``malformed`` (SPEC J6), has its design files as an input read beside the
route step's core (SPEC U2), and every command is a function that returns data (SPEC B7)."""
import contextlib
import io
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fkcore import buildrun, commands, design, routestep, steps  # noqa: E402
from fkcore import build as bd  # noqa: E402
from fkcore.__main__ import main  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402

CAT = Catalog.load()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EX = os.path.join(ROOT, "agent", "docs", "examples")

#: a build script with no judge step; STOP_ON, when the test writes one, is added after
#: read_surface
SCRIPT = """\
import sys

from fkcore.build import *

STOP_ON = ()


def build(game):
    d = read_surface(game, "nauvis",
                     unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
    d = stop_on(d, *STOP_ON)
    d = read_terrain(d, "none")
    d = elaborate(d)
    d = size(d)
    d = place(d)
    d = route(d, only="stale", ug="yellow")
    return write_layout(d)


if __name__ == "__main__":
    build(sys.argv[1])
"""


def game(test, script_text=SCRIPT):
    d = tempfile.mkdtemp(prefix="fkcmd-")
    test.addCleanup(shutil.rmtree, d, True)
    for f in os.listdir(EX):
        if f.endswith((".fk", ".json")):
            shutil.copy(os.path.join(EX, f), d)
    for name, text in (("nauvis.surface", "surface nauvis\nterrain none\n"
                                          "place smelting = smelting origin 0,0 rot 0 box 0,0 25,25\n"),
                       ("nauvis.build.py", script_text)):
        with open(os.path.join(d, name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    return d, os.path.join(d, "nauvis.build.py")


def files_under(folder):
    return sorted(os.path.join(base, f) for base, _d, fs in os.walk(folder) for f in fs)


class EveryBuildEndsWithAVerdict(unittest.TestCase):
    def test_a_script_with_no_judge_step_is_judged_at_its_end(self):
        """SPEC J5: the toolkit judges a build whose script never did, and the verdict line is
        the last line the build says."""
        _d, path = game(self)
        said = []
        got = buildrun.build(path, echo=said.append, resume=False)
        self.assertEqual(got.code, 0, said)
        self.assertEqual(got.run.saved[-1][0], "judge")
        self.assertTrue(got.verdict.startswith("verdict: "), got.verdict)
        self.assertEqual(said[-1], got.verdict)
        self.assertEqual(got.lines()[-1], got.verdict)

    def test_a_build_that_stops_says_no_verdict(self):
        """SPEC J5: a build that stops before a judge says so in its verdict line."""
        d, path = game(self)
        with open(os.path.join(d, "smelting.fk"), "a", encoding="utf-8") as fh:
            fh.write("\nthis line does not parse (\n")
        said = []
        got = buildrun.build(path, echo=said.append, resume=False)
        self.assertEqual(got.code, 1)
        self.assertEqual(said[-1], "verdict: none (the build stopped at elaborate, before a judge)")


class OnlyMalformedStops(unittest.TestCase):
    def test_a_finding_stops_no_build_unless_the_script_says_so(self):
        """SPEC J6: a build stops by itself on ``malformed`` alone; a script names any other
        code with ``stop_on``."""
        _d, path = game(self)
        got = buildrun.build(path, echo=lambda _l: None, resume=False)
        self.assertEqual(set(got.load("write_layout").stops), {"malformed"})
        codes = {c.code for c in got.findings}
        self.assertTrue(codes, "the plot has findings, and the build ran to its end")
        self.assertEqual(got.code, 0)
        # the same build with one of its findings' codes in stop_on stops there
        code = sorted(codes)[0]
        _d2, path2 = game(self, SCRIPT.replace("STOP_ON = ()", f"STOP_ON = ({code!r},)"))
        got = buildrun.build(path2, echo=lambda _l: None, resume=False)
        self.assertEqual(got.code, 1)


class TheDesignIsAnInput(unittest.TestCase):
    def test_the_route_core_reads_no_file_and_writes_none(self):
        """SPEC U2: ``read_design`` reads the design files, ``route_factory`` routes from data
        to data, and ``write_design`` writes what it returned."""
        d, _path = game(self)
        b = bd.read_surface(d, "nauvis", cat=CAT, force=steps.Force(),
                            unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
        b = bd.place(bd.size(bd.elaborate(bd.read_terrain(b))))
        flat, lay = b.flats["smelting"], b.layouts["smelting"]
        with buildrun._env(b):
            s, _lines = routestep.settings(b, {"ug": "yellow"})
            got = routestep.read_design(b.out, d, "smelting")
            self.assertEqual((got.records, got.last), ({}, None))
            before = files_under(d)
            r = routestep.route_factory(flat, lay, got.records, s, None, steps.Force(),
                                        cat=CAT, factory="smelting")
        self.assertEqual(files_under(d), before)
        self.assertEqual(sorted(net for net, _kw in r.nets), sorted(flat.nets))
        self.assertGreater(len(r.layout.entities), len(lay.entities))
        routestep.write_design(b.out, "smelting", r)
        self.assertEqual(sorted(design.read_all(b.out, "smelting")), sorted(flat.nets))

    def test_the_last_route_is_newer_by_the_design_files_never_their_times(self):
        """SPEC U2, U4: which layout is the newer, the last route step's or the committed one, is
        read from the design files (a sequence and a hash), never from file times."""
        d, path = game(self)
        self.assertEqual(buildrun.build(path, echo=lambda _l: None, resume=False).code, 0)
        out, fkp = os.path.join(d, "out"), os.path.join(d, "smelting.fkp")
        base = os.path.join(design.folder(out, "smelting"), "base.fkp")
        os.utime(base, (4e9, 4e9))               # the base far newer than the committed .fkp
        self.assertIsNone(routestep.read_design(out, d, "smelting").last)
        # a route step that ran after the committed .fkp was written, and no write after it
        design.write_base(out, "smelting", design.layout(out, "smelting"), committed=fkp)
        os.utime(fkp, (4e9 + 10, 4e9 + 10))      # the committed .fkp newer by its time
        self.assertIsNotNone(routestep.read_design(out, d, "smelting").last)
        # the committed .fkp changed since that route step began: it is the newer
        with open(fkp, "a", encoding="utf-8") as fh:
            fh.write("\n")
        self.assertIsNone(routestep.read_design(out, d, "smelting").last)

    def test_the_compile_store_is_read_before_and_written_after(self):
        """SPEC U2: the compile store goes to the route core read, and what the router stores
        is returned for ``write_design``: nothing is written while it runs."""
        from fkcore import compiled
        d = tempfile.mkdtemp(prefix="fkstore-")
        self.addCleanup(shutil.rmtree, d, True)
        folder = os.path.join(d, "out", "compiled")
        compiled.Store(folder).save("Gears", "k0", "g", {"fe": []})
        st = routestep.read_inputs(os.path.join(d, "out"), {}, store=folder,
                                   avail=routestep.availmod.Snapshot()).store
        st.read(["Gears"])
        before = files_under(d)
        self.assertEqual(st.load("Gears", "k0"), {"fe": []})
        self.assertEqual(st.save("Gears", "k1", "g", {"fe": []}), 1)
        self.assertEqual(st.current("Gears"), "k1")
        self.assertEqual(files_under(d), before)
        writes, points = st.take()
        compiled.write(folder, writes, points)
        self.assertEqual(compiled.current(os.path.join(d, "out"), "Gears"), "k1")
        self.assertIsNotNone(compiled.Store(folder).load("Gears", "k1"))


class CommandsReturnData(unittest.TestCase):
    """SPEC B7: a command is a function that returns data, with ``lines()`` beside it for the
    command line to print."""

    def test_the_build_and_the_design_commands(self):
        d, path = game(self)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            got = buildrun.build(path, echo=lambda _l: None, resume=False)
            st = design.status(d)
            net = sorted(st.factories["smelting"])[0]
            held = design.hold(d, net)
            source = design.seeds(d, net)
            back = design.unhold(d, net)
        self.assertEqual(out.getvalue(), "")                       # nothing printed
        self.assertIsInstance(got, buildrun.BuildRun)
        self.assertEqual((got.code, got.error), (0, None))
        self.assertEqual(set(st.factories), {"smelting"})
        self.assertEqual([(f, n, s) for f, n, s, _k in held.rows], [("smelting", net, "held")])
        self.assertTrue(held.lines()[0].startswith(f"smelting net {net}: held"))
        (factory, lines), = source
        self.assertEqual(factory, "smelting")
        self.assertTrue(lines and all(isinstance(ln, str) for ln in lines), lines)
        self.assertNotEqual(back.rows[0][2], "held")
        with self.assertRaises(design.DesignError):
            design.hold(d, "no-such-net")

    def test_the_file_commands(self):
        path = os.path.join(EX, "smelting.fk")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            checked = commands.check(path, cat=CAT)
            rated = commands.rates_of(path, cat=CAT)
        self.assertEqual(out.getvalue(), "")
        self.assertEqual(checked.flat.name, "smelting")
        self.assertTrue(checked.lines()[0].startswith("check smelting: "))
        self.assertTrue(rated.lines())

    def test_the_command_line_prints_what_the_function_returned(self):
        d, path = game(self)
        buildrun.build(path, echo=lambda _l: None, resume=False)
        net = sorted(design.status(d).factories["smelting"])[0]
        want = [ln for _f, lines in design.seeds(d, net) for ln in lines]
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main(["seeds", d, net]), 0)
        for ln in want:
            self.assertIn(ln, out.getvalue())


class WhatIsNotACommand(unittest.TestCase):
    def test_the_words_that_are_gone_name_what_to_use(self):
        """SPEC B17, B2, part 10: ``fk build`` has no ``--from``, ``--to``, ``--with`` or
        ``--reroute`` and pastes nothing; it runs a Python script, never a ``.fkb``; ``fk
        step``, ``fk compile``, ``fk to-python`` and ``fk script`` are no commands; ``fk apply``
        runs no script's game lines. Each says what to use instead."""
        d, path = game(self)
        old = os.path.join(d, "nauvis.build.fkb")
        with open(old, "w", encoding="utf-8") as fh:
            fh.write("read_surface nauvis\n")
        for argv, want in ((["build", path, "--from", "route"], "taken from the saved ones"),
                           (["build", path, "--to", "route"], "--to is not an option"),
                           (["build", path, "--confirm"], "fk apply LAYOUT --confirm"),
                           (["build", path, "--with", "route --effort high"],
                            "route(d, avoid="),
                           (["build", path, "--reroute", "fe"], "route(d, again=['NET'])"),
                           (["build", old], "default_build.py"),
                           (["apply", d, "--script", "nauvis.build.py"], "--diff-first"),
                           (["step", path, "route"], "route(d, again=['NET'])"),
                           (["compile", path, "Row"], "route_compile(d, 'MODULE')"),
                           (["to-python", old], "fkcore.build"),
                           (["script"], "fkcore.build")):
            err = io.StringIO()
            with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(argv), 2, argv)
            self.assertIn(want, err.getvalue(), argv)
            self.assertEqual(len(err.getvalue().strip().splitlines()), 1, argv)


if __name__ == "__main__":
    unittest.main()
