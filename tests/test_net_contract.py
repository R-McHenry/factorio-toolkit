"""The net-file contract (PLAN-ROUTER, 2026-12-06, step 6): findings of the 4.3.0 code review,
each settled by a test that runs in seconds.

1. A hand edit to a net file is read, even after a build that wrote the committed ``.fkp``.
2. ``_repair`` re-routes a sealed unit's net inside that unit's frames.
3. Every status is judged: a held, seeded, manual or kept route that does not connect is reported.
4. The router reads a net's ``reach|balance`` mode while it searches.
"""
import os
import shutil
import tempfile
import time
import unittest
from unittest import mock

from fkcore import design, fkp, flow, route
from fkcore.catalog import Catalog

CAT = Catalog.load()
GAME = os.path.join(os.path.dirname(__file__), "..", "games", "redgreen")


class _Game(unittest.TestCase):
    """The redgreen game in a temp folder: 12 nets, a build to route takes about 2 s."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fkcontract-")
        for name in ("main.fk", "nauvis.surface", "nauvis.build.fkb"):
            shutil.copy(os.path.join(GAME, name), self.dir)
        self.script = os.path.join(self.dir, "nauvis.build.fkb")
        self.out = os.path.join(self.dir, "out")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def build(self, **kw):
        return flow.run(self.script, cat=CAT, echo=lambda _line: None, **kw)

    def read(self, name):
        with open(os.path.join(self.dir, name), encoding="utf-8") as fh:
            return fh.read()

    def edit(self, net, status, ents, seed=()):
        """A hand edit of a net file, a second after everything else on disk."""
        design.write_net(self.out, "main", net, status, ents, seed=seed)
        later = time.time() + 1
        os.utime(design.net_path(self.out, "main", net), (later, later))


class HandEditTest(_Game):
    """Finding 1: ``flow._with_last_routes`` reads the net files only when ``base.fkp`` is newer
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

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp(prefix="fkcontract-")
        for name in ("main.fk", "nauvis.surface", "nauvis.build.fkb"):
            shutil.copy(os.path.join(GAME, name), cls.dir)
        cls.script = os.path.join(cls.dir, "nauvis.build.fkb")
        cls.out = os.path.join(cls.dir, "out")
        flow.run(cls.script, cat=CAT, echo=lambda _l: None, to="route")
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
        flow.run(cls.script, cat=CAT, echo=lambda _l: None, to="report_checks")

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
    can't mend is still reported failed (``PlantedKeptUnmendedTest``)."""
    status = "kept"

    def test_the_route_step_judges_a_kept_route(self):
        self.assertNotRegex(self.route_txt, r"\n\s*kept\s+gear:", self.route_txt)
        self.assertRegex(self.route_txt, r"patched\s+gear: .* carriers taken up", self.route_txt)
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
        far = [fkp.Entity("~gear/p0", "transport-belt", 0.5, 0.5, 0, {"net": "gear"})]
        design.write_net(cls.out, "main", "gear", "seeded", far, seed=["~gear/p0"])

    def test_the_route_step_judges_a_seeded_route(self):
        self.assert_route_step_reports()
        self.assertEqual(self.rec["seed"], ["~gear/p0"])        # the seed stays

    def test_report_checks_judges_a_seeded_route(self):
        self.assert_report_checks_reports()


class PlantedHeldTest(_Planted):
    """4.3.0: the route step stands a held route unjudged and counts it kept (route.txt: "12
    kept ... 0 failed", "kept gear"); only report_checks' connect finds it partly connected."""
    status = "held"

    def test_a_held_route_stands_as_held(self):
        self.assertEqual((self.rec["status"], len(self.rec["ents"])), ("held", len(self.planted)))

    def test_report_checks_judges_a_held_route(self):
        self.assert_report_checks_reports()

    @unittest.expectedFailure
    def test_the_route_step_judges_a_held_route(self):
        # PLAN-ROUTER step 6, "every status is judged": the rework changes this code
        self.assert_route_step_reports()


class PlantedManualTest(_Planted):
    """4.3.0: ``route --skip gear`` (manual): the file's carriers are never put on the layout
    (``design.layout`` and ``_held_nets`` read other statuses), and ``_write_nets`` deletes the
    file, since gear has no carriers, is not failed and is not held. report_checks then judges an
    empty net: it says unrouted, but of nothing the player planted."""
    status = "manual"

    @classmethod
    def plant(cls):
        super().plant()
        with open(cls.script, encoding="utf-8") as fh:
            s = fh.read()
        with open(cls.script, "w", encoding="utf-8") as fh:
            fh.write(s.replace("--hand any", "--hand any --skip gear"))

    def test_the_route_step_leaves_a_manual_net_to_you(self):
        self.assertIn("manual    gear: the build script leaves it to you", self.route_txt)

    def test_report_checks_does_not_count_a_manual_net_connected(self):
        self.assertIn("main: 12 nets: 11 connected", self.checks_txt)

    @unittest.expectedFailure
    def test_a_manual_net_file_and_its_carriers_survive_the_build(self):
        # PLAN-ROUTER step 6: the carriers in a net file are holds the build keeps and judges
        self.assertIsNotNone(self.rec, "gear's manual net file was deleted by the build")
        self.assertEqual(len(self.rec["ents"]), len(self.planted))

    @unittest.expectedFailure
    def test_report_checks_judges_the_planted_manual_route(self):
        # PLAN-ROUTER step 6: the planted route is on the layout, so the judge sees it partly
        # connected rather than not there at all
        self.assertRegex(self.checks_txt, r"partly-connected main net gear:")


# tests/test_route_units.py's thin sealed module: its belt down its own 1x10 frame, a world net beside
EDGE = """
module Edge size 1x10 {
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
    return flat, expand.expand_factory(flat, CAT)[0]


def _net_tiles(lay, net):
    return {t for e in lay.entities.values() if e.key.startswith(f"~{net}/")
            for t in fkp.tiles_of(CAT, e)}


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
                made.append(1)            # once: the judge sends m/e back, a tile at fault
                got = dict(got)
                got["m/e"] = ("leaks (made by the test)", {sorted(_net_tiles(new, "m/e"))[4]})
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

    @unittest.expectedFailure
    def test_the_router_searches_for_what_the_mode_asks(self):
        # PLAN-ROUTER step 6 (and section 2: correct is "every source reaches every sink the net's
        # reach mode asks for"): the search lays a balanced route, or says it found none
        r, _carriers, codes = self.got["balance"]
        self.assertTrue("plates" in r.failed or "unbalanced" not in codes, (r.failed, codes))


if __name__ == "__main__":
    unittest.main()
