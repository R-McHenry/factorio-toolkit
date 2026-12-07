"""5.0: what one build leaves behind for the next one in the same process, or the same folder.

``test_compile_once``'s two twin tests failed after other test modules, by two leaks that met:

- **the availability snapshot** (``fkcore.avail._snapshot``, a module global): ``flow.run`` reads
  its root's ``out/avail.json`` into it and left it standing, and ``test_hands``' codebases
  installed theirs and did not put the old one back. A bare ``route_layout`` afterwards sized its
  links in the last build's hands (a plain inserter where a fast one is the default), so the same
  module got another compile key and other routes;
- **the hulls on disk** (``out/frames.json``): a Flat parsed from text under a made-up name
  (``t.fk``) recorded its units' hulls under the process's working directory, and every later
  build there that named an instance alike read them. A hull from the other hands' routes does not
  hold the default routes, and ``seal_checks`` said they cross the frame, in the next process too.

Each is closed where the state is set: ``flow.run`` puts the snapshot back, ``test_hands``'
codebase puts back what it installs, and a Flat whose design is no file has no ``out`` folder
(``hull._design_of``).
"""
import io
import json
import os
import tempfile
import unittest

from fkcore import avail, hull, route
from tests.test_compile_once import CAT, THREE, carriers, placed
from tests.test_hands import GEARS, Codebase, row


def twin_build():
    """``test_compile_once``'s three twins, routed bare: -> (ga's compile key, ga's carriers)."""
    flat, lay = placed(THREE)
    r = route.route_layout(flat, lay, CAT)
    return r.compiled["ga"]["key"], carriers(r.layout, "ga/"), route.seal_checks(flat, r.layout, CAT)


class AvailSnapshotTest(unittest.TestCase):
    def setUp(self):
        saved = (avail._snapshot, avail._notes)
        avail._snapshot, avail._notes = avail.Snapshot(), []
        self.addCleanup(lambda: (setattr(avail, "_snapshot", saved[0]),
                                 setattr(avail, "_notes", saved[1])))

    def test_a_build_puts_the_callers_snapshot_back(self):
        key, laid, _checks = twin_build()
        # a codebase whose stock read has no fast inserter: its build sizes in plain hands
        code = Codebase(self, GEARS.format(extra=""),
                        (row("inserter", 60), row("fast-inserter", 0, enabled=False)))
        mine = avail._snapshot = avail.Snapshot()        # the caller's own: nothing read
        rc, _ctx = code.run()
        self.assertEqual(rc, 0)
        self.assertIs(avail.snapshot(), mine)
        self.assertEqual(twin_build()[:2], (key, laid))

    def test_the_hand_modules_leave_the_twins_their_routes(self):
        # the pair in one process: the modules that build with a stock read, then the twins
        key, laid, _checks = twin_build()
        suite = unittest.defaultTestLoader.loadTestsFromNames(
            ["tests.test_hands", "tests.test_bob_inserters"])
        res = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
        self.assertTrue(res.wasSuccessful())
        self.assertIsNone(avail.snapshot().sup)
        got = twin_build()
        self.assertEqual(got[:2], (key, laid))
        self.assertEqual(got[2], [])


class FramesFileTest(unittest.TestCase):
    def setUp(self):
        here = os.getcwd()
        self.dir = tempfile.mkdtemp(prefix="fkleak-")
        self.addCleanup(__import__("shutil").rmtree, self.dir, True)
        os.chdir(self.dir)
        self.addCleanup(os.chdir, here)

    def test_a_design_that_is_no_file_reads_and_writes_no_frames_json(self):
        flat, lay = placed(THREE)                        # parsed as "t.fk": no such file
        # the hulls another build of an instance named alike left here: one tile each
        stale = {"design": "t.fk", "hulls": {
            u: {"module": "Gears", "inside": hull.inside_sha(flat, u), "at": [0, 0, 0],
                "box": [0, 0, 1, 1], "area": 1, "runs": [[0, 0, 1]]} for u in ("ga", "gb", "gc")}}
        os.makedirs("out")
        path = os.path.join("out", "frames.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(stale, fh)
        self.assertIsNone(hull.achieved(flat, "ga"))
        with tempfile.TemporaryDirectory() as store:
            r = route.route_layout(flat, lay, CAT, store=store)
        self.assertEqual(r.failed, {})
        self.assertEqual(route.seal_checks(flat, r.layout, CAT), [])
        self.assertEqual([ln for ln in r.lines if ln.startswith("hull")], [])
        with open(path, encoding="utf-8") as fh:
            self.assertEqual(json.load(fh), stale)       # not written either

    def test_a_design_file_still_gets_its_hulls(self):
        with open("t.fk", "w", encoding="utf-8") as fh:
            fh.write(THREE)
        flat, lay = placed(THREE)
        with tempfile.TemporaryDirectory() as store:
            r = route.route_layout(flat, lay, CAT, store=store)
        self.assertIn("3 sealed modules in out/frames.json", " ".join(r.lines))
        self.assertEqual(sorted(hull.read_frames("t.fk")), ["ga", "gb", "gc"])


if __name__ == "__main__":
    unittest.main()
