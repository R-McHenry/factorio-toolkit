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

5.0 step 7 (``RouteSettingsTest``): the router's own settings (the hands, the sizing, the
prices, the ribbon tiers, the pipe names, the soft ground) were module globals one function set
and another's ``finally`` put back (docs/notes-50-globals.md). They are one ``ladder.RouteCtx``
made by ``route_layout`` and handed down, so there is nothing to leave behind: no global holds
them, and the modules' defaults are never written.
"""
import io
import json
import os
import tempfile
import unittest

from fkcore import avail, centres, expand, fluid_route, hull, routesettings, lanesearch, lang, ribbons, route
from fkcore import steiner
from fkcore.elaborate import elaborate
from tests.test_compile_once import CAT, THREE, carriers, placed
from tests.test_hands import GEARS, Codebase, row


def twin_build():
    """``test_compile_once``'s three twins, routed bare: -> (ga's compile key, ga's carriers)."""
    flat, lay = placed(THREE)
    r = route.route_layout(flat, lay, CAT)
    return r.compiled["ga"]["key"], carriers(r.layout, "ga/"), route.seal_checks(flat, r.layout, CAT)


#: the per-build globals of the survey, by module: none of them exists any more
GONE = {route: ("_HANDS", "_PINNED", "_HAND_SIZE", "_ARMS", "_TAPS", "_NEED", "_HAND", "_M2M",
                "SETTINGS", "COSTS", "_prices", "_restore_sizing"),
        ribbons: ("_UG",), steiner: ("_SOFT", "soft_ground"),
        fluid_route: ("_LAY", "_STANDING")}


class RouteSettingsTest(unittest.TestCase):
    def test_no_module_global_holds_a_builds_settings(self):
        for mod, names in GONE.items():
            for name in names:
                self.assertFalse(hasattr(mod, name), f"{mod.__name__}.{name}")

    def test_a_build_with_every_setting_leaves_the_defaults_as_they_were(self):
        before = dict(steiner.COSTS), dict(lanesearch.COSTS)
        key, laid, _checks = twin_build()
        flat, lay = placed(THREE)
        hands = routesettings.Settings(far=routesettings.Choice("off"))
        r = route.route_layout(flat, lay, CAT, hand="inserter", hand_size=(2, 3),
                               costs={"belt": 2, "tap": 3}, ug="red",
                               net_settings={"": routesettings.NetSettings(hands=hands)})
        self.assertNotEqual(r.compiled["ga"]["key"], key)       # the settings are in the key
        self.assertEqual((dict(steiner.COSTS), dict(lanesearch.COSTS)), before)
        self.assertEqual(twin_build()[:2], (key, laid))         # and the next build has none

    def test_a_build_that_raises_leaves_nothing_behind(self):
        # the survey's gap: settings set before the ``try`` stayed when what followed raised
        before = dict(steiner.COSTS), dict(lanesearch.COSTS)
        key, laid, _checks = twin_build()
        flat, lay = placed(THREE)
        with self.assertRaises(ValueError):
            route.route_layout(flat, lay, CAT, hand="long-handed-inserter", costs={"belt": 9})
        with self.assertRaises(Exception):
            route.route_layout(flat, lay, CAT, costs={"belt": 9}, ug="no-such-tier")
        self.assertEqual((dict(steiner.COSTS), dict(lanesearch.COSTS)), before)
        self.assertEqual(twin_build()[:2], (key, laid))

    def test_two_contexts_share_nothing(self):
        a, b = route.route_ctx(CAT, costs={"belt": 2}), route.route_ctx(CAT)
        self.assertEqual((a.costs["belt"], b.costs["belt"]), (2.0, steiner.COSTS["belt"]))
        a.need[("n", "m", "in")] = 3.0
        a.net_settings["n"] = routesettings.NetSettings(share=routesettings.Choice("off"))
        self.assertEqual((b.need, sorted(b.net_settings)), ({}, [""]))
        # a derived context is a copy: the caller's own is untouched
        soft = a.softened({(1, 1): 2.0})
        self.assertEqual((a.soft, soft.soft, a.need, soft.need),
                         (None, {(1, 1): 2.0}, {("n", "m", "in"): 3.0}, {("n", "m", "in"): 3.0}))

    def test_the_settings_of_a_net_are_its_own_then_its_modules_then_the_builds(self):
        build_, mod, net = routesettings.NetSettings(), routesettings.NetSettings(share=routesettings.Choice("off")), routesettings.NetSettings(ground=routesettings.Choice("off"))
        ctx = route.RouteCtx(net_settings={"": build_, "a/b": mod, "a/b/n": net})
        self.assertIs(ctx.settings_of("a/b/n"), net)
        self.assertIs(ctx.settings_of("a/b/m"), mod)
        self.assertIs(ctx.settings_of("a/bc/m"), build_)
        self.assertIs(ctx.settings_of(), build_)
        # the store key names the unit's own settings (".") when it is not the default, and the
        # scopes inside the unit by their names from it (W15: so twins key alike)
        self.assertEqual(route.RouteCtx().key_part("a"), ())
        self.assertEqual([s for s, _t in ctx.key_part("a/b")], [".", "n"])
        self.assertEqual([s for s, _t in ctx.key_part("a")], ["b", "b/n"])
        self.assertEqual(ctx.key_part("z"), ())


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

    def test_a_build_drains_its_notes_and_they_stay_drained(self):
        # the notes go into the build's report once: a list put back on return said them again
        # in every later build's report
        code = Codebase(self, GEARS.format(extra=""),
                        (row("inserter", 60), row("fast-inserter", 0, enabled=False)))
        avail._notes = ["a note from before the build"]
        rc, _ctx = code.run()
        self.assertEqual(rc, 0)
        self.assertEqual(avail._notes, [])
        said = sum(code.text(s[:-4]).count("a note from before the build")
                   for s in os.listdir(os.path.join(code.dir, "out")) if s.endswith(".txt"))
        self.assertEqual(said, 1)

    def test_the_hand_modules_leave_the_twins_their_routes(self):
        # the pair in one process: the module the report named, the modules that build with a
        # stock read, then the twins
        key, laid, _checks = twin_build()
        suite = unittest.defaultTestLoader.loadTestsFromNames(
            ["tests.test_circuit_stack", "tests.test_hands", "tests.test_bob_inserters"])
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
        stale = {"design": "t.fk", "form": hull.FORM, "hulls": {
            u: {"module": "Gears", "inside": hull.inside_sha(flat, u), "origin": [0, 0, 0],
                "box": [0, 0, 0, 0], "area": 1, "runs": [[0, 0, 0]]} for u in ("ga", "gb", "gc")}}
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

    def test_a_unit_laid_anew_is_judged_by_its_claim_not_the_last_builds_hull(self):
        # a real design folder: build 1 where only plain inserters can be built (30 carriers a
        # unit), build 2 with the default hands (15, on other tiles). The inside has not
        # changed, so build 2 reads build 1's hulls: its own carriers stand in the unit's claim
        # and were 15 false crosses-frame lines for that one build
        from tests.test_hands import supply_of
        saved = avail._snapshot
        self.addCleanup(setattr, avail, "_snapshot", saved)
        with open("t.fk", "w", encoding="utf-8") as fh:
            fh.write(THREE)
        store = os.path.join(self.dir, "store")

        def build():
            f = lang.parse(THREE, os.path.join(self.dir, "t.fk"))
            flat = elaborate(f, dict(f.modules), CAT, "t")
            lay = centres.enter(expand.expand_factory(flat, CAT)[0], CAT)
            r = route.route_layout(flat, lay, CAT, store=store)
            return r, route.seal_checks(flat, r.layout, CAT), flat

        avail.install(supply_of(row("inserter", 60), row("fast-inserter", 0, enabled=False)))
        r1, checks1, _flat = build()
        avail._snapshot = avail.Snapshot()
        r2, checks2, flat2 = build()
        self.assertNotEqual(r1.compiled["ga"]["key"], r2.compiled["ga"]["key"])
        self.assertNotEqual(carriers(r1.layout, "ga/"), carriers(r2.layout, "ga/"))
        self.assertEqual(checks1, [])
        self.assertEqual(checks2, [])
        # the check still has its teeth: a carrier of ga's net outside ga's claim is a line
        key = next(k for k in r2.layout.entities if k.startswith("~ga/"))
        r2.layout.entities[key].x += 100
        self.assertEqual(len([c for c in route.seal_checks(flat2, r2.layout, CAT)
                              if "belongs to sealed module ga but stands outside" in c]), 1)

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
