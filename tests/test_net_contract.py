"""The net-file contract (PLAN-ROUTER, 2026-12-06, step 6): findings of the 4.3.0 code review,
each settled by a test that runs in seconds.

1. A hand edit to a net file is read, even after a build that wrote the committed ``.fkp``.
2. ``_repair`` re-routes a sealed unit's net inside that unit's frames.
3. Every status is judged: a held, seeded, manual or kept route that does not connect is reported.
4. The router reads a net's ``reach|balance`` mode while it searches.

5.0 step 6 built 1 to 3 (finding 4 is step 5's and stays an expected failure), and added: the
hand edit is found by the hash of the file's carriers (``# sum:``), not by file times; a manual
net file's carriers are laid, judged and never deleted; ``hold`` and ``straight`` on a net line.

W15 added the ladder's part of the file (``LadderFileTest``): a ``# ladder:`` line written by
hand is read on the next build and kept by every write, the file records the ladder its route
was laid under (``used``), and a net whose ladder lays differently is routed again. And a held
ribbon (``HeldRibbonTest``): kept and judged like any net.
"""
import os
import re
import shutil
import tempfile
import time
import unittest
from unittest import mock

from fkcore import centres, design, fkp, route
from fkcore import build as fb, buildrun, routestep
from fkcore.catalog import Catalog

CAT = Catalog.load()
GAME = os.path.join(os.path.dirname(__file__), "..", "games", "redgreen")


def redgreen_build(game, fresh=False, skip=()):
    """games/redgreen's build (its nauvis.build.py); ``skip``: the route step's nets left to the
    player."""
    d = fb.read_surface(game, "nauvis", fresh=fresh, cat=CAT,
                        unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
    d = fb.stop_on(d, "invariant")
    d = fb.read_terrain(d, "none")
    d = fb.run_models(d)
    d = fb.elaborate(d)
    d = fb.size(d)
    d = fb.report_rates(d)
    d = fb.place(d)
    d = fb.route(d, only="stale", retry_failed="changed", failed="keep", effort="normal",
                 group_budget=10, hand="any", ug="yellow", skip=skip)
    d = fb.hands(d, "minimize", allow=["inserter", "fast-inserter", "bulk-inserter"])
    d = fb.tier(d, "minimize", allow=["yellow"])
    d = fb.cover_power(d, pole="medium-electric-pole")
    d = fb.cover_robots(d, "logistic")
    d = fb.floorplan(d)
    d = fb.checks(d)
    d = fb.report_bom(d)
    d = fb.write_layout(d)
    fb.report_rates(d, later=True)
    return d


def run_build(root, to=None, fresh=False, skip=()):
    """``redgreen_build`` on ``root`` under a run, ending once the step ``to`` returned."""
    return buildrun.call(redgreen_build, root, fresh, skip, echo=lambda _line: None,
                         resume=False, until=to)


class _Game(unittest.TestCase):
    """The redgreen game in a temp folder: 12 nets, a build to route takes about 2 s."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fkcontract-")
        for name in ("main.fk", "nauvis.surface"):
            shutil.copy(os.path.join(GAME, name), self.dir)
        self.out = os.path.join(self.dir, "out")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def build(self, **kw):
        return run_build(self.dir, **kw)

    def read(self, name):
        with open(os.path.join(self.dir, name), encoding="utf-8") as fh:
            return fh.read()

    def edit(self, net, status, ents, seed=()):
        """A hand edit of a net file, a second after everything else on disk."""
        design.write_net(self.out, "main", net, status, ents, seed=seed)
        later = time.time() + 1
        os.utime(design.net_path(self.out, "main", net), (later, later))


class HandEditTest(_Game):
    """Finding 1: ``routestep._with_last_routes`` reads the net files only when ``base.fkp`` is newer
    than the committed ``.fkp``. A build that ran to ``write_layout`` writes the committed file
    after ``base.fkp``, so after it the files of routed nets were not read at all."""

    def test_a_hand_edited_net_file_is_read_after_a_committed_build(self):
        self.build(to="write_layout")
        self.assertTrue(os.path.exists(os.path.join(self.dir, "main.fkp")))
        gear = design.read_all(self.out, "main")["gear"]
        belts = [e for e in gear["ents"] if e.name == "transport-belt"]
        self.assertGreater(len(belts), 2)
        gone = belts[len(belts) // 2]
        # the player takes one belt out of gear's route by hand
        self.edit("gear", "routed", [e for e in gear["ents"] if e.key != gone.key])
        self.build(to="route")
        route_txt = self.read("out/route.txt")
        after = design.read_all(self.out, "main")["gear"]
        # read: gear's route is the edited one, with a hole, so it is not kept as it stood
        self.assertNotRegex(route_txt, r"\n\s*kept\s+gear:", route_txt)
        self.assertNotEqual(after["status"], "kept", route_txt)
        # judged as a route that stands: patched, routed again, or reported (route --failed keep)
        self.assertIn(after["status"], ("patched", "routed", "unrouted"), route_txt)
        self.assertRegex(route_txt, r"(patched|routed|FAILED)\s+gear:", route_txt)
        # the other eleven still stand as the committed build left them
        self.assertIn(" 11 kept", route_txt)

    def test_the_edit_is_found_by_content_not_by_file_time(self):
        # the same edit made in a text editor, with the file's time set back to before the
        # committed .fkp: the times say nothing was edited, the carriers' hash says one was
        self.build(to="write_layout")
        path = design.net_path(self.out, "main", "gear")
        before = design.read_net(path)
        self.assertFalse(before["edited"])
        self.assertTrue(before["sum"])
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
        belts = [k for k, ln in enumerate(lines) if "transport-belt" in ln]
        del lines[belts[len(belts) // 2]]
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(lines) + "\n")
        old = os.path.getmtime(os.path.join(self.dir, "main.fkp")) - 60
        os.utime(path, (old, old))
        self.assertTrue(design.read_net(path)["edited"])
        self.build(to="route")
        route_txt = self.read("out/route.txt")
        self.assertNotRegex(route_txt, r"\n\s*kept\s+gear:", route_txt)
        self.assertRegex(route_txt, r"(patched|routed|FAILED)\s+gear:", route_txt)
        self.assertIn(" 11 kept", route_txt)
        # the route step wrote the file again: its carriers are the ones it laid
        self.assertFalse(design.read_net(path)["edited"])

    def test_a_touch_without_a_change_is_not_an_edit(self):
        # every net file gets a time after the committed .fkp and a comment line, no carrier
        # changes: the committed routes stand, and the net files are not read in their place
        self.build(to="write_layout")
        later = time.time() + 5
        for rec in design.read_all(self.out, "main").values():
            path = design.net_path(self.out, "main", rec["net"])
            with open(path, "a", encoding="utf-8", newline="\n") as fh:
                fh.write("# looked at, changed nothing\n")
            os.utime(path, (later, later))
            self.assertFalse(design.read_net(path)["edited"], rec["net"])
        self.build(to="route")
        route_txt = self.read("out/route.txt")
        self.assertIn("0 routed, 12 kept (12 pinned from the committed .fkp)", route_txt)
        self.assertNotIn("from the last route step's net files", route_txt)

    def test_an_untouched_design_keeps_the_committed_routes(self):
        # the gate still holds when nothing was edited: the committed routes are what stand
        self.build(to="write_layout")
        self.build(to="route")
        self.assertIn("0 routed, 12 kept (12 pinned from the committed .fkp)",
                      self.read("out/route.txt"))


class _Planted(unittest.TestCase):
    """Finding 3: one build to route, then gear's file gets a route that does not connect its
    sources to its sinks (one belt out of the middle, or for a seed a lone belt far from its
    ends) under the status the class names, and one build to ``report_checks``. Built once per
    class: the tests read what that build said."""
    status = None
    #: the nets the build's route step leaves to the player (``route(skip=...)``)
    skip = ()

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp(prefix="fkcontract-")
        for name in ("main.fk", "nauvis.surface"):
            shutil.copy(os.path.join(GAME, name), cls.dir)
        cls.out = os.path.join(cls.dir, "out")
        run_build(cls.dir, to="route")
        gear = design.read_all(cls.out, "main")["gear"]
        belts = [e for e in gear["ents"] if e.name == "transport-belt"]
        gone = belts[len(belts) // 2].key
        cls.planted = [e for e in gear["ents"] if e.key != gone]
        cls.plant()
        cls.rebuild()
        cls.route_txt = cls.text("out/route.txt")
        cls.checks_txt = cls.text("out/report_checks.txt")
        cls.rec = design.read_all(cls.out, "main").get("gear")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    @classmethod
    def text(cls, name):
        with open(os.path.join(cls.dir, name), encoding="utf-8") as fh:
            return fh.read()

    @classmethod
    def plant(cls):
        design.write_net(cls.out, "main", "gear", cls.status, cls.planted)

    @classmethod
    def rebuild(cls):
        run_build(cls.dir, to="report_checks", skip=cls.skip)

    def assert_route_step_reports(self):
        """The route step counts gear as failed: its route.txt line and its net file say so."""
        self.assertRegex(self.route_txt, r"FAILED\s+gear:", self.route_txt)
        self.assertRegex(self.route_txt, r"main: \d+ routed, \d+ kept .*, 1 failed", self.route_txt)
        self.assertIsNotNone(self.rec, "gear's net file is gone")
        self.assertTrue(self.rec["why"], self.rec)

    def assert_report_checks_reports(self):
        """The judge over the whole layout (connect) does not count gear as connected."""
        self.assertIn("main: 12 nets: 11 connected", self.checks_txt)
        self.assertRegex(self.checks_txt, r"(no-route|partly-connected) main net gear:")


class PlantedKeptTest(_Planted):
    """5.0 step 3: a kept route with a hole is judged and no longer stands as kept; the net's
    own lane job grows it again from what its driver still reaches (the patcher held those 7
    carriers and failed the net: ``no branch from the standing route reaches ins.in2``), so the
    route step says ``patched`` and the judge counts it connected. A kept route the router
    can't mend is still reported failed (``PlantedKeptUnmendedTest``).

    The finish, W9: the piece of the route past the hole still leads to its ends, so it stays
    and is joined again: the one-belt hole is mended by one belt (step 3 laid everything past
    the hole again and took 61 of the 68 carriers up)."""
    status = "kept"

    def test_the_route_step_judges_a_kept_route(self):
        self.assertNotRegex(self.route_txt, r"\n\s*kept\s+gear:", self.route_txt)
        m = re.search(r"patched\s+gear: .* extended, 1 belt; 1 piece of the route past a hole "
                      r"joined again \(\d+ carriers\); (\d+) of (\d+) carriers kept",
                      self.route_txt)
        self.assertTrue(m, self.route_txt)
        self.assertEqual(m.group(1), m.group(2))          # every carrier that stood stays:
        self.assertEqual(int(m.group(1)), len(self.planted))    # all of gear but the hole
        self.assertIsNotNone(self.rec, "gear's net file is gone")
        self.assertEqual(self.rec["status"], "patched", self.rec)

    def test_report_checks_judges_a_kept_route(self):
        self.assertIn("main: 12 nets: 12 connected", self.checks_txt)


class PlantedKeptUnmendedTest(_Planted):
    """A kept route with a hole that the router cannot mend (the lane job over what stands
    finds no way) is reported: FAILED with a reason in route.txt and the net file, and the
    judge counts 11 of 12 connected (what ``PlantedKeptTest`` asserted before growth mended
    its case)."""
    status = "kept"

    @classmethod
    def rebuild(cls):
        real = route._lane_job

        def no_growth(*a, **k):
            return (None, "no way") if k.get("standing") else real(*a, **k)
        with mock.patch.object(route, "_lane_job", side_effect=no_growth):
            super().rebuild()

    def test_the_route_step_reports_a_kept_route_it_cannot_mend(self):
        self.assert_route_step_reports()
        self.assertNotRegex(self.route_txt, r"\n\s*(kept|patched)\s+gear:", self.route_txt)

    def test_report_checks_reports_a_kept_route_it_cannot_mend(self):
        self.assert_report_checks_reports()


class PlantedSeededTest(_Planted):
    status = "seeded"

    @classmethod
    def plant(cls):
        # a lone belt in the corner, far from gear's ends, pointing nowhere useful
        far = [fkp.Layout("factory", "main").entity("~gear/p0", "transport-belt", 0, 0, 0,
                                                      {"net": "gear"})]
        design.write_net(cls.out, "main", "gear", "seeded", far, seed=["~gear/p0"])

    def test_the_route_step_judges_a_seeded_route(self):
        self.assert_route_step_reports()
        self.assertEqual(self.rec["seed"], ["~gear/p0"])        # the seed stays

    def test_report_checks_judges_a_seeded_route(self):
        self.assert_report_checks_reports()


class PlantedHeldTest(_Planted):
    """SPEC S5, S3: ``hold`` seeds the net's whole current route. 4.3.0 stood a held route
    unjudged and counted it kept; 5.0 step 6 judged it and failed the net. Now the route step
    judges it, finds it does not connect, and completes it around the planted pieces, which
    stand as planted; the file stays held with every carrier the player planted (the
    designer's), and the whole layout's judge counts the net connected."""
    status = "held"

    def test_a_held_route_stands_as_held(self):
        self.assertEqual((self.rec["status"], len(self.rec["ents"])), ("held", len(self.planted)))

    def test_report_checks_judges_a_held_route(self):
        self.assertIn("main: 12 nets: 12 connected", self.checks_txt)

    def test_the_route_step_judges_a_held_route(self):
        # PLAN-ROUTER step 6, "every status is judged": and a held route that does not connect
        # is completed around its pieces
        self.assertRegex(self.route_txt, r"held\s+gear: its route does not connect .*: the "
                                         r"router completed it around your \d+ pieces")
        self.assertRegex(self.route_txt, r"main: \d+ routed, 11 kept .*, 0 failed")
        lay = fkp.load(os.path.join(self.out, "route", "main.fkp"))
        laid = {_at(e) for e in lay.entities.values() if e.owner == "~gear"}
        self.assertTrue({_at(e) for e in self.planted} < laid)


class PlantedManualTest(_Planted):
    """4.3.0: ``route --skip gear`` (manual): the file's carriers were never put on the layout
    (``design.layout`` and ``_held_nets`` read other statuses), and ``_write_nets`` deleted the
    file, since gear had no carriers, was not failed and was not held. report_checks then judged
    an empty net: unrouted, but of nothing the player planted. 5.0 step 6: the carriers are laid
    as they are and judged, and the file stays the player's."""
    status = "manual"

    @classmethod
    def plant(cls):
        super().plant()
        cls.skip = ("gear",)

    def test_the_route_step_leaves_a_manual_net_to_you(self):
        self.assertIn("manual    gear: the build script leaves it to you", self.route_txt)

    def test_report_checks_does_not_count_a_manual_net_connected(self):
        self.assertIn("main: 12 nets: 11 connected", self.checks_txt)

    def test_a_manual_net_file_and_its_carriers_survive_the_build(self):
        # PLAN-ROUTER step 6: the carriers in a net file are holds the build keeps and judges
        self.assertIsNotNone(self.rec, "gear's manual net file was deleted by the build")
        self.assertEqual(len(self.rec["ents"]), len(self.planted))
        self.assertEqual(self.rec["status"], "manual")

    def test_the_route_step_judges_a_planted_manual_route(self):
        # one line for the net, as for any: manual, and what the judge found of the carriers
        self.assertRegex(self.route_txt, r"manual    gear: .*FAILED: its route does not connect")
        self.assertRegex(self.route_txt, r"main: \d+ routed, \d+ kept .*, 1 failed")
        self.assertIn("does not connect", self.rec["why"])

    def test_report_checks_judges_the_planted_manual_route(self):
        # PLAN-ROUTER step 6: the planted route is on the layout, so the judge sees it partly
        # connected rather than not there at all
        self.assertRegex(self.checks_txt, r"partly-connected main net gear:")


class PlantedManualWholeTest(_Planted):
    """A manual net whose planted carriers are a whole route (the router's own, taken as the
    player's): laid as they are, judged, connected, and no failure."""
    status = "manual"

    @classmethod
    def plant(cls):
        gear = design.read_all(cls.out, "main")["gear"]
        cls.planted = list(gear["ents"])
        design.write_net(cls.out, "main", "gear", "manual", cls.planted)
        cls.skip = ("gear",)

    def test_a_whole_manual_route_stands_and_counts(self):
        self.assertIn("manual    gear: the build script leaves it to you (route(skip=...)); your "
                      "carriers stand and join its connections", self.route_txt)
        self.assertRegex(self.route_txt, r"main: \d+ routed, \d+ kept .*, 0 failed")
        self.assertIn("main: 12 nets: 12 connected", self.checks_txt)
        self.assertEqual((self.rec["status"], len(self.rec["ents"])),
                         ("manual", len(self.planted)))


def _at(e):
    """A carrier by kind, origin cell and direction, read in its own layout's node (net files
    and the route step's layout are each their own layout, all in the factory's frame)."""
    return (e.name, e.xy(e.node), e.d(e.node))


def _side_load(out, net, onto):
    """One more belt for ``net`` on a free tile, pointing into the side of a belt of ``onto``'s
    route: the leak a hand edit makes. -> the belt (key ``~net/zz9``)."""
    recs = design.read_all(out, "main")
    lay = design.layout(out, "main")
    taken = {t for e in lay.entities.values() for t in lay.cells(CAT, e)}
    like = next(e for e in recs[net]["ents"] if e.name == "transport-belt")
    step = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}
    for b in recs[onto]["ents"]:
        if b.name != "transport-belt":
            continue
        fx, fy = step[b.d(b.node)]
        bx, by = b.xy(b.node)
        for d, (dx, dy) in step.items():
            tile = (bx - dx, by - dy)
            if (dx, dy) in ((fx, fy), (-fx, -fy)) or tile in taken:
                continue
            return recs[net]["lay"].entity(f"~{net}/zz9", like.name, tile[0], tile[1], d,
                                           dict(like.attrs))
    raise AssertionError(f"no free tile beside a belt of {onto}")


class PlantedHeldLeakTest(_Planted):
    """A held route that is whole and has one belt more, side-loading net belt's route: the leak
    is the held net's fault. Before the fix the route step failed net belt (its committed route
    "would SPILL", routed again and refused, its file unrouted) and counted gear as standing."""
    status = "held"

    @classmethod
    def plant(cls):
        gear = design.read_all(cls.out, "main")["gear"]
        cls.planted = list(gear["ents"]) + [_side_load(cls.out, "gear", "belt")]
        design.write_net(cls.out, "main", "gear", cls.status, cls.planted)

    def test_the_leak_is_the_planted_nets_fault(self):
        self.assert_route_step_reports()
        self.assertRegex(self.route_txt, r"FAILED\s+gear: its route would SPILL: ~gear/zz9")
        self.assertIn("would SPILL", self.rec["why"])
        self.assertEqual((self.rec["status"], len(self.rec["ents"])),
                         (self.status, len(self.planted)))

    def test_the_net_it_leaks_into_stands(self):
        self.assertRegex(self.route_txt, r"kept\s+belt:")
        self.assertNotRegex(self.route_txt, r"(FAILED|stale|standing)\s+belt:")
        self.assertIn(" 11 kept", self.route_txt)
        belt = design.read_all(self.out, "main")["belt"]
        self.assertEqual((belt["status"], belt["why"]), ("kept", ""))

    def test_report_checks_names_the_same_net(self):
        self.assertRegex(self.checks_txt, r"SPILL main net gear: ~gear/zz9")


class PlantedManualLeakTest(PlantedHeldLeakTest):
    """The same leak from a manual net file (no ``--skip``): the net's one line says FAILED."""
    status = "manual"

    def test_the_leak_is_the_planted_nets_fault(self):
        self.assertRegex(self.route_txt,
                         r"manual    gear: its net file leaves it to you \(status: manual\); "
                         r"FAILED: its route would SPILL: ~gear/zz9")
        self.assertNotIn("your carriers stand and join its connections", self.route_txt)
        self.assertRegex(self.route_txt, r"main: \d+ routed, \d+ kept .*, 1 failed")
        self.assertIn("would SPILL", self.rec["why"])
        self.assertEqual((self.rec["status"], len(self.rec["ents"])),
                         (self.status, len(self.planted)))


class ManualFileTest(_Game):
    """A net file that says ``manual`` leaves its net to the player whether it has carriers yet
    or not, with no ``route --skip`` in the build script: nothing is searched for the net, and
    the file stays as it is (it was ignored, the net routed and the file rewritten ``routed``)."""

    def test_a_manual_file_with_no_carriers_leaves_the_net_to_you(self):
        self.build(to="write_layout")
        self.edit("gear", "manual", [])
        self.build(to="report_checks")
        route_txt = self.read("out/route.txt")
        self.assertIn("manual    gear: its net file leaves it to you (status: manual)", route_txt)
        self.assertIn("0 routed, 11 kept", route_txt)
        rec = design.read_all(self.out, "main").get("gear")
        self.assertIsNotNone(rec, "gear's manual net file was deleted by the build")
        self.assertEqual((rec["status"], rec["ents"]), ("manual", []))
        self.assertRegex(self.read("out/report_checks.txt"), r"no-route main net gear:|"
                         r"main: 12 nets: 11 connected, \d+ open, 1 unrouted")
        # and the next build still leaves it
        self.build(to="route")
        self.assertEqual(design.read_all(self.out, "main")["gear"]["status"], "manual")


class StraightStandingTest(_Game):
    """``straight`` on the line of a net whose route already stands: the word is judged on the
    carriers that stand, not only where the net is searched. It was reported kept, bent."""

    def say(self, words):
        path = os.path.join(self.dir, "main.fk")
        text = self.read("main.fk")
        self.assertIn("net gear:   gears", text)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text.replace("net gear:   gears", f"net gear {words}: gears"))

    def bent(self):
        return len({e.d(e.node) for e in design.read_all(self.out, "main")["gear"]["ents"]
                    if e.name in ("transport-belt", "underground-belt", "splitter")}) > 1

    def test_a_kept_route_with_a_turn_is_not_kept(self):
        self.build(to="write_layout")
        self.assertTrue(self.bent())
        self.say("straight")
        self.build(to="route")
        route_txt = self.read("out/route.txt")
        self.assertNotRegex(route_txt, r"\n\s*kept\s+gear:", route_txt)
        self.assertRegex(route_txt, r"stale\s+gear: routed again: its committed route: has a "
                         r"turn \(net gear straight\)", route_txt)
        # gear's ends are not on one line here: no straight route, and the net fails
        self.assertRegex(route_txt, r"FAILED\s+gear: .*no straight route \(net gear straight\)")
        self.assertIn(" 11 kept", route_txt)

    def test_a_held_route_with_a_turn_fails(self):
        self.build(to="write_layout")
        gear = design.read_all(self.out, "main")["gear"]
        self.edit("gear", "held", gear["ents"])
        self.say("straight")
        self.build(to="route")
        route_txt = self.read("out/route.txt")
        self.assertRegex(route_txt, r"FAILED\s+gear: its route has a turn \(net gear straight\)")
        self.assertIn(", 1 failed", route_txt)
        after = design.read_all(self.out, "main")["gear"]
        self.assertEqual((after["status"], len(after["ents"])), ("held", len(gear["ents"])))
        self.assertIn("has a turn", after["why"])


class HoldWordTest(_Game):
    """Decision D3: ``hold`` on the net's line in the .fk source. The word travels with the
    design; the carriers stay in the net file under out\\design."""

    def source(self, old, new):
        path = os.path.join(self.dir, "main.fk")
        with open(path, encoding="utf-8") as fh:
            s = fh.read()
        self.assertIn(old, s)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(s.replace(old, new))

    def gear(self):
        return design.read_all(self.out, "main")["gear"]

    def test_the_word_holds_the_net_from_its_first_route_on(self):
        self.source("net gear:   gears", "net gear hold: gears")
        self.build(to="route")
        first = self.gear()
        self.assertEqual((first["status"], first["pin"]), ("held", "source"))
        self.assertTrue(first["ents"])
        self.assertIn("main: held gear: the source holds it", self.read("out/route.txt"))
        # the player takes a belt out of the held route: its pieces stand as edited, it is
        # judged, and (SPEC S5: the hold seeds the whole route) completed around them
        belts = [e for e in first["ents"] if e.name == "transport-belt"]
        gone = belts[len(belts) // 2].key
        planted = [e for e in first["ents"] if e.key != gone]
        design.write_net(self.out, "main", "gear", "held", planted, pin="source")
        self.build(to="route")
        route_txt = self.read("out/route.txt")
        again = self.gear()
        self.assertRegex(route_txt, r"held\s+gear: its route does not connect .*: the router "
                                    r"completed it around your", route_txt)
        self.assertEqual((again["status"], again["pin"], len(again["ents"])),
                         ("held", "source", len(planted)))
        # the player mends it, and the word comes off the line: the route is the router's
        # again, a kept route like any other
        design.write_net(self.out, "main", "gear", "held", first["ents"], pin="source")
        self.source("net gear hold: gears", "net gear:   gears")
        self.build(to="route")
        route_txt = self.read("out/route.txt")
        free = self.gear()
        self.assertEqual((free["status"], free["pin"]), ("kept", None), route_txt)
        self.assertRegex(route_txt, r"kept\s+gear:", route_txt)
        self.assertRegex(route_txt, r"main: 0 routed, 12 kept .*, 0 failed", route_txt)

    def test_fk_hold_stays_when_the_source_never_said_it(self):
        # a hold by the net file alone (fk hold) is not the word's to take away
        self.build(to="route")
        design.set_status(self.out, "main", "gear", "held")
        self.build(to="route")
        rec = self.gear()
        self.assertEqual((rec["status"], rec["pin"]), ("held", None))
        self.assertFalse(rec["edited"])


def _ladder_line(path, text):
    """A hand edit: ``# ladder: TEXT`` into the net file at ``path`` (taking out the one it
    has), every other line as it is."""
    with open(path, encoding="utf-8") as fh:
        lines = [ln for ln in fh.read().splitlines() if not ln.startswith("# ladder:")]
    if text:
        lines.insert(2, f"# ladder: {text}")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")


class LadderFileTest(_Game):
    """W15: the per-net design file is the third place a setting is written (after the build
    script and the source): the designer writes ``# ladder: accept far`` into the file, and the
    next build routes the net under it, whatever the file times say."""

    def build_ctx(self):
        """A build to route -> (the RouteCtx the router ran with, route.txt)."""
        got = []
        real = route.route_ctx

        def made(*a, **k):
            got.append(real(*a, **k))
            return got[-1]
        with mock.patch.object(route, "route_ctx", made):
            self.build(to="route")
        return got[-1], self.read("out/route.txt")

    def test_accept_written_by_hand_is_the_nets_setting_on_the_next_build(self):
        self.build(to="write_layout")
        path = design.net_path(self.out, "main", "gear")
        before = design.read_net(path)
        self.assertEqual((before["ladder"], before["used"]), ("", ""))
        _ladder_line(path, "accept far")
        old = os.path.getmtime(os.path.join(self.dir, "main.fkp")) - 60
        os.utime(path, (old, old))                # the file times say nothing was edited
        ctx, route_txt = self.build_ctx()
        self.assertTrue(ctx.settings_of("gear").hands.far.accept)
        self.assertFalse(ctx.settings_of("iron").hands.far.accept)
        self.assertIn("main: settings gear: far accept (its net file)", route_txt)
        # an accept lays nothing otherwise: every route stands, gear's too
        self.assertIn("0 routed, 12 kept", route_txt)
        after = design.read_net(path)
        self.assertEqual((after["ladder"], after["used"], after["status"]),
                         ("accept far", "far accept", "kept"))
        self.assertEqual(design.read_all(self.out, "main")["iron"]["used"], "")
        # a line written before 12-08 with the climb's words still reads, those passed over
        _ladder_line(path, "accept tier far, width auto")
        ctx, route_txt = self.build_ctx()
        self.assertTrue(ctx.settings_of("gear").hands.far.accept)
        self.assertIn("0 routed, 12 kept", route_txt)

    def test_a_ladder_that_lays_differently_routes_the_net_again(self):
        self.build(to="route")
        path = design.net_path(self.out, "main", "gear")
        _ladder_line(path, "far off, accept share")
        ctx, route_txt = self.build_ctx()
        self.assertEqual((ctx.settings_of("gear").hands.far.mode, ctx.settings_of("gear").share.accept,
                          ctx.settings_of("iron").hands.far.mode), ("off", True, "last"))
        self.assertRegex(route_txt, r"stale\s+gear: routed again: its settings changed "
                         r"\(laid under: the default; now: far off, share accept\)", route_txt)
        self.assertRegex(route_txt, r"main: 1 routed, 11 kept", route_txt)
        rec = design.read_net(path)
        self.assertEqual((rec["ladder"], rec["used"]), ("far off, accept share",
                                                        "far off, share accept"))
        self.assertNotIn("long-handed-inserter", {e.name for e in rec["ents"]})
        # a fresh build (fk build --fresh) reads no earlier route, and still the designer's line
        got = []
        real = route.route_ctx
        with mock.patch.object(route, "route_ctx",
                               lambda *a, **k: got.append(real(*a, **k)) or got[-1]):
            self.build(to="route", fresh=True)
        self.assertEqual(got[-1].settings_of("gear").hands.far.mode, "off")
        self.assertEqual(design.read_net(path)["used"], "far off, share accept")
        # unchanged: it stands; fk hold and fk unroute keep the designer's line
        _ctx, route_txt = self.build_ctx()
        self.assertIn("0 routed, 12 kept", route_txt)
        design.set_status(self.out, "main", "gear", "held")
        self.assertEqual(design.read_net(path)["ladder"], "far off, accept share")
        design.set_status(self.out, "main", "gear", "unrouted", design.UNROUTED_BY_YOU)
        self.assertEqual(design.read_net(path)["ladder"], "far off, accept share")
        # the line taken out again: the net's ladder is the build's, and it is routed again
        self.build(to="route")
        _ladder_line(path, "")
        ctx, route_txt = self.build_ctx()
        self.assertEqual(ctx.settings_of("gear"), ctx.settings_of("iron"))
        self.assertRegex(route_txt, r"gear: routed again: its settings changed \(laid under: "
                         r"far off, share accept; now: the default\)", route_txt)

    def test_a_line_that_does_not_read_is_said_and_left_out(self):
        self.build(to="route")
        _ladder_line(design.net_path(self.out, "main", "gear"), "far maybe")
        ctx, route_txt = self.build_ctx()
        self.assertIn("main: settings gear: its net file's ladder line is not read: far maybe: "
                      "far takes auto, off or last", route_txt)
        self.assertEqual(ctx.settings_of("gear"), ctx.settings_of("iron"))
        self.assertIn("0 routed, 12 kept", route_txt)
        # the line is the designer's: still there for them to mend
        self.assertEqual(design.read_all(self.out, "main")["gear"]["ladder"], "far maybe")


class HeldRibbonTest(_Game):
    """W15: a held ribbon (a wide net, ``width 4``: two belts side by side) is kept and judged
    like any net."""

    def setUp(self):
        super().setUp()
        with open(os.path.join(self.dir, "main.fk"), "w", encoding="utf-8") as fh:
            fh.write(_chests("hold"))

    def test_a_held_ribbon_stands_and_is_judged(self):
        self.build(to="route")
        first = design.read_all(self.out, "main")["plates"]
        self.assertEqual((first["status"], first["pin"]), ("held", "source"))
        self.assertIn("ribbon    plates: 2 belts side by side", self.read("out/route.txt"))
        # the next build searches nothing: the ribbon stands as held
        self.build(to="route")
        route_txt = self.read("out/route.txt")
        self.assertRegex(route_txt, r"main: 0 routed, 1 kept .*, 0 failed", route_txt)
        again = design.read_all(self.out, "main")["plates"]
        self.assertEqual(sorted(e.key for e in again["ents"]),
                         sorted(e.key for e in first["ents"]))
        # a belt taken out of the held ribbon: it stands as edited, judged, and failed
        belts = sorted((e for e in first["ents"] if e.name == "transport-belt"),
                       key=lambda e: e.xy(e.node)[::-1])
        gone = belts[len(belts) // 4].key
        planted = [e for e in first["ents"] if e.key != gone]
        design.write_net(self.out, "main", "plates", "held", planted, pin="source")
        self.build(to="route")
        route_txt = self.read("out/route.txt")
        self.assertRegex(route_txt, r"FAILED\s+plates:", route_txt)
        cut = design.read_all(self.out, "main")["plates"]
        self.assertEqual((cut["status"], cut["pin"], len(cut["ents"])),
                         ("held", "source", len(planted)))


class PinWordsTest(unittest.TestCase):
    """``hold`` and ``straight`` as words of the net line (fkcore.lang), and ``straight`` as a
    constraint the search honours (``route.NetJob.straight``)."""

    def test_the_words_parse_in_either_order(self):
        from fkcore import lang
        for words, want in (("hold", (True, False)), ("straight", (False, True)),
                            ("hold straight", (True, True)), ("straight hold", (True, True)),
                            ("any hold", (True, False)), ("", (False, False))):
            f = lang.parse(f"a = Chest<requester, item=iron-plate, rate=1> @(0, 0)\n"
                           f"b = Chest<provider> @(0, 9)\nnet e {words}: a -> b\n", "t.fk")
            net = f.body.nets[0]
            self.assertEqual((net.hold, net.straight), want, words)
        # a net may still be named hold or straight
        f = lang.parse("a = Chest<requester, item=iron-plate, rate=1> @(0, 0)\n"
                       "b = Chest<provider> @(0, 9)\nnet hold: a -> b\n", "t.fk")
        net = f.body.nets[0]
        self.assertEqual((net.name, net.hold), ("hold", False))
        for bad in ("net e hold hold: a -> b", "net e width 2 straight: a -> b",
                    "net e straight split: a -> b"):
            with self.assertRaises(lang.FkSyntaxError, msg=bad):
                lang.parse(bad + "\n", "t.fk")

    def test_the_words_reach_the_flat_netlist(self):
        flat, _lay = _placed(STRAIGHT.format(words="straight hold", x=1))
        self.assertTrue(flat.nets["top"].hold and flat.nets["top"].straight)

    def test_a_straight_net_is_laid_without_a_turn(self):
        from fkcore import route
        flat, lay = _placed(STRAIGHT.format(words="straight", x=1))
        r = route.route_layout(flat, lay, CAT)
        self.assertFalse(r.failed, r.lines)
        dirs = {e.dir for e in r.layout.entities.values() if e.key.startswith("~top/")
                and e.name in ("transport-belt", "underground-belt")}
        self.assertEqual(len(dirs), 1, r.lines)

    def test_a_straight_net_with_no_straight_route_fails(self):
        from fkcore import route
        # the two chests thirteen columns and nine rows apart: no one line passes both, even
        # with a long hand at each end
        flat, lay = _placed(STRAIGHT.format(words="straight", x=14))
        r = route.route_layout(flat, lay, CAT)
        self.assertIn("top", r.failed, r.lines)
        self.assertIn("no straight route (net top straight)", r.failed["top"])
        self.assertFalse(_net_tiles(r.layout, "top"))
        # without the word the same net routes, with a turn
        flat, lay = _placed(STRAIGHT.format(words="", x=14))
        r = route.route_layout(flat, lay, CAT)
        self.assertFalse(r.failed, r.lines)

    def test_a_straight_net_whose_carriers_stand_bent_fails(self):
        from fkcore import route
        # carriers no straight search laid (here: on the layout before the route step, as a held
        # or manual file's are): the judge reads the word, and a route with a turn is at fault
        flat, lay = _placed(STRAIGHT.format(words="", x=14))
        bent = [e for e in route.route_layout(flat, lay, CAT).layout.entities.values()
                if e.key.startswith("~top/")]
        self.assertGreater(len(route._turns(bent)), 1)
        self.assertEqual(route._turns([e for e in bent if e.dir == bent[0].dir]), [])
        flat, lay = _placed(STRAIGHT.format(words="straight", x=14))
        for e in bent:
            lay.add(e)
        r = route.route_layout(flat, lay, CAT)
        self.assertIn("its route has a turn (net top straight)", r.failed.get("top", ""), r.lines)


STRAIGHT = """
s = Chest<requester, item=copper-plate, rate=1> @(1, 0)
t = Chest<provider> @({x}, 9)
net top {words}: s -> t
"""


# tests/test_route_units.py's thin sealed module: its belt down its own 1x10 frame, a world net beside
EDGE = """
module Edge box (0,0) (0,9) {
  c = Chest<requester, item=iron-plate, rate=1> @(0, 0)
  b = Chest<provider> @(0, 9)
  net e: c -> b
}
m = Edge @(0, 0)
s = Chest<requester, item=copper-plate, rate=1> @(1, 0)
t = Chest<provider> @(1, 9)
net top: s -> t
"""


def _placed(text):
    from fkcore import expand, lang
    from fkcore.elaborate import elaborate
    f = lang.parse(text, "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    return flat, centres.enter(expand.expand_factory(flat, CAT)[0], CAT)


def _net_tiles(lay, net):
    return {t for e in lay.entities.values() if e.key.startswith(f"~{net}/")
            for t in centres.tiles_of(CAT, e)}


class RepairFrameTest(unittest.TestCase):
    """Finding 2: ``route._repair`` passed the top level's ``frames, box`` to ``_route_one``. At
    the top level every sealed frame is blocked, the sealed unit's own included, so a net inside
    a sealed unit that the judge sent back was searched with its own frame walled off."""

    def test_a_sealed_units_net_is_repaired_inside_its_own_frame(self):
        from unittest import mock
        from fkcore import route
        flat, lay = _placed(EDGE)
        r0 = route.route_layout(flat, lay, CAT)
        self.assertFalse(r0.failed, r0.lines)
        first = _net_tiles(r0.layout, "m/e")
        self.assertTrue(first)
        real = route._judge
        made = []

        def judge(flat_, new, cat, mine, js):
            got = real(flat_, new, cat, mine, js)
            if "m/e" in mine and not made:
                made.append(1)            # once: the judge sends m/e back, a tile at fault: its
                got = dict(got)           # middle belt's (the route is long hands and a few
                belts = sorted((e.x, e.y) for e in new.entities.values()   # belts since f652a77)
                               if e.key.startswith("~m/e/") and e.name == "transport-belt")
                x, y = belts[len(belts) // 2]
                got["m/e"] = ("leaks (made by the test)", {(int(x), int(y))})
            return got
        with mock.patch.object(route, "_judge", judge):
            r = route.route_layout(flat, lay, CAT)
        self.assertTrue(made, "the judge never saw m/e: no repair ran")
        self.assertNotIn("m/e", r.failed, r.failed)
        laid = _net_tiles(r.layout, "m/e")
        self.assertTrue(laid, r.lines)
        outside = {(x, y) for x, y in laid if not (0 <= x < 1 and 0 <= y < 10)}
        self.assertFalse(outside, f"m/e laid outside its unit: {sorted(outside)}")


def _chests(mode):
    """tests/test_balance.py's four requester chests to four providers, one wide net (4 lanes)."""
    lines = []
    for i in range(4):
        lines.append(f"d{i} = Chest<requester, item=iron-plate, rate=3/s> @(2, {2 + 3 * i})")
        lines.append(f"k{i} = Chest<provider> @(70, {2 + 3 * i})")
    lines.append(f"net plates width 4 {mode}: d0, d1, d2, d3 -> k0, k1, k2, k3")
    return "\n".join(lines) + "\n"


class ModeBlindTest(unittest.TestCase):
    """Finding 4: a net's mode (``reach|balance``, ``belt|lane``; ``Net.mode``, ``Net.level``) is
    read by the judge (``connect`` -> ``balance.checks``) and by nothing that searches:
    ``route``, ``lanesearch``, ``pairs``, ``ribbons``, ``m2m`` and ``native/fkroute`` have no
    read of either (lang.py says so too: "they are judged, not laid", except through a Balancer
    piece in the chain)."""

    @classmethod
    def setUpClass(cls):
        from fkcore import connect, expand, route
        cls.got = {}
        for mode in ("", "balance"):
            flat, lay = _placed(_chests(mode))
            r = route.route_layout(flat, lay, CAT, bounds=(-4, -4, 80, 60))
            rep = connect.connect(r.layout, CAT, connect.endpoints(flat), flat._port_edges)
            carriers = sorted((e.name, e.x, e.y, e.dir) for e in r.layout.entities.values()
                              if e.key.startswith("~"))
            cls.got[mode] = (r, carriers,
                             [c.code for c in rep.checks if c.where == "net plates"])

    def test_the_router_lays_the_same_route_whatever_the_mode(self):
        (r0, plain, _c0), (r1, balanced, _c1) = self.got[""], self.got["balance"]
        self.assertTrue(plain)
        self.assertEqual(plain, balanced)
        self.assertEqual((r0.failed, r1.failed), ({}, {}))

    def test_only_the_judge_reads_the_mode(self):
        self.assertNotIn("unbalanced", self.got[""][2])
        self.assertIn("unbalanced", self.got["balance"][2])


class SeededRibbonTest(unittest.TestCase):
    """SPEC S4, S7, N2 for a wide net: a seed on a net the ribbon search would lay whole (it takes
    no seed) stands, and the net is grown from it as any seeded net is (``_route_seeded``). 5.0
    laid the ribbon over the seed and said nothing of it."""

    def test_a_seed_on_a_wide_net_stands_and_the_net_is_grown_from_it(self):
        from fkcore import connect
        flat, lay = _placed(_chests(""))
        seed = centres.Entity("~plates/s0", "transport-belt", 36.5, 20.5, 4, {"net": "plates"})
        r = route.route_layout(flat, lay, CAT, bounds=(-4, -4, 80, 60),
                               seeds={"plates": [seed]})
        self.assertEqual(r.failed, {})
        stands = r.layout.entities.get("~plates/s0")
        self.assertEqual((stands.name, stands.x, stands.y, stands.dir),
                         ("transport-belt", 36.5, 20.5, 4))
        self.assertTrue(any("plates: 4 -> 4, through your seed" in ln for ln in r.lines),
                        r.lines)
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat), flat._port_edges)
        self.assertEqual([c.code for c in rep.checks if c.where == "net plates"], [])


if __name__ == "__main__":
    unittest.main()
