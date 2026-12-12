"""4.0.26: a space platform from a ``.fk`` design with no helper scripts. A layout with a
``space-platform-hub`` is a platform: its foundation (a tile under every entity, the hub's pack
standing), a collector's mouth kept empty, enclosed empty tiles filled, and foundation joined to
the hub's by no tile said loudly (``fkcore.platform``), in the build's report and before the
sim's paste; and the sim's paste takes a surface (``paste FILE @X,Y [as NAME] [on SURFACE]``).

The probe these come from: ``reference\\space-platforms\\README.md``, "fk-probe" (2026-11-23): a
solar panel off the rest stayed a ghost with its nine tiles and nothing said so."""
import json
import os
import shutil
import tempfile
import unittest

from fkcore import fkp, platform, sim
from fkcore import script as scriptmod
from fkcore.catalog import Catalog
from fkcore.platform import Row
from tests.test_sim import FakeSim

CAT = Catalog.load()
HUB = Row("hub", "space-platform-hub", 0, 0)                 # tiles -4..3, its pack -5..4


def found(*rows, standing=None):
    return platform.foundation([HUB, *rows], CAT, standing=standing)


class FoundationTest(unittest.TestCase):
    def test_no_hub_is_no_platform(self):
        rows = [Row("p", "solar-panel", 1, 1)]
        self.assertFalse(platform.is_platform(rows))
        self.assertIsNone(platform.foundation(rows, CAT))

    def test_the_hubs_pack_stands_and_a_tile_goes_under_every_entity(self):
        f = found(Row("p", "solar-panel", 6, 0))             # tiles 5..7, touching the pack
        self.assertEqual(len(f.standing), 100)
        self.assertEqual(f.new, {(x, y) for x in (5, 6, 7) for y in (-1, 0, 1)})
        self.assertEqual(f.problems, [])
        self.assertIn("109 tiles: 100 stand, 9 to lay", f.summary())

    def test_a_collectors_mouth_stays_empty(self):
        # facing east at 6,0: its box is 5..7; the two back columns get foundation, its front
        # column and three beyond stay space
        f = found(Row("c", "asteroid-collector", 6, 0, 4))
        self.assertEqual(f.new, {(x, y) for x in (5, 6) for y in (-1, 0, 1)})
        self.assertEqual(set(f.mouth), {(x, y) for x in (7, 8, 9, 10) for y in (-1, 0, 1)})
        self.assertEqual(f.problems, [])
        west = found(Row("c", "asteroid-collector", -8, 0, 12))      # box -9..-7
        self.assertEqual(west.new, {(x, y) for x in (-8, -7) for y in (-1, 0, 1)})
        self.assertEqual(min(x for x, _ in west.mouth), -12)

    def test_foundation_in_a_mouth_is_said(self):
        f = found(Row("c", "asteroid-collector", 6, 0, 4),
                  Row("belt", "transport-belt", 9, 0))
        (code, where, msg), = [p for p in f.problems if p[0] == "platform-mouth"]
        self.assertEqual(where, "c")
        self.assertIn("hold belt (first 9,0)", msg)

    def test_an_enclosed_empty_tile_is_filled(self):
        # a ring of belts round 7,0 beside the pack: the tile in the middle is closed in
        ring = [Row(f"b{i}", "transport-belt", x, y) for i, (x, y) in enumerate(
            [(5, -1), (6, -1), (7, -1), (8, -1), (8, 0), (8, 1), (7, 1), (6, 1), (5, 1), (5, 0),
             (6, 0)])]
        f = found(*ring)
        self.assertEqual(f.fills, [(7, 0)])
        self.assertIn((7, 0), f.new)
        self.assertIn("1 enclosed empty tile filled", f.summary())
        self.assertIn("7,0", f.summary())

    def test_a_closed_in_mouth_is_said_not_filled(self):
        # the collector faces east; a wall of belts closes its mouth in on every side
        wall = [(x, y) for x in range(7, 12) for y in (-2, 2)] + [(11, y) for y in (-1, 0, 1)]
        f = found(Row("c", "asteroid-collector", 6, 0, 4),
                  *[Row(f"w{i}", "transport-belt", x, y)
                    for i, (x, y) in enumerate(wall)])
        self.assertEqual(f.fills, [])
        (code, where, msg), = [p for p in f.problems if p[0] == "platform-mouth"]
        self.assertIn("closed in by foundation", msg)
        self.assertNotIn((8, 0), f.tiles)

    def test_an_island_is_named_with_its_entity_and_its_gap(self):
        f = found(Row("near", "solar-panel", 6, 0), Row("far", "solar-panel", 12, 0))
        self.assertEqual([i[0] for i in f.islands], ["far"])
        (code, where, msg), = f.problems
        self.assertEqual((code, where), ("platform-island", "far"))
        self.assertIn("solar-panel at 12,0", msg)
        self.assertIn("3 empty tiles from 7,", msg)          # near's tiles end at 7, far's start at 11
        self.assertIn("stay ghosts", msg)

    def test_tiles_join_by_their_sides_not_their_corners(self):
        f = found(Row("b", "transport-belt", 5, 5))          # corner to corner with the pack's 4,4
        self.assertEqual([i[0] for i in f.islands], ["b"])
        self.assertEqual(found(Row("b", "transport-belt", 5, 4)).islands, [])

    def test_what_stands_in_the_game_is_what_stands(self):
        pack = {(x, y) for x in range(-5, 5) for y in range(-5, 5)}
        bridge = {(x, 0) for x in range(5, 11)}
        f = found(Row("far", "solar-panel", 12, 0), standing=pack | bridge)
        self.assertEqual(f.islands, [])
        self.assertEqual(len(f.new), 9)

    def test_a_part_never_built_takes_no_foundation(self):
        f = found(Row("far", "solar-panel", 12, 0, 0, {"dnp": 1}))
        self.assertEqual((f.new, f.problems), (set(), []))

    def test_rows_of_a_paste_read_the_same(self):
        rows = [{"src": "x/hub", "name": "space-platform-hub", "x": 0, "y": 0, "direction": None},
                {"src": "x/c", "name": "asteroid-collector", "x": 6.5, "y": 0.5, "direction": 4}]
        self.assertTrue(platform.is_platform(rows))
        self.assertEqual(len(platform.foundation(rows, CAT).new), 6)

    def test_a_layouts_entities_read_by_their_cells(self):
        lay = fkp.Layout("factory", "plat")
        lay.put("hub/c0", "space-platform-hub", 0, 0)
        lay.put("c/m0", "asteroid-collector", 6, 0, 4)
        lay.put("p/m0", "pump", 5, 3, 8, {"net": "x"})          # 1x2 facing south: 5,3..5,4
        f = platform.foundation(lay.entities.values(), CAT)
        self.assertEqual(f.hub, (0, 0))
        self.assertEqual(f.under[(5, 3)], "p/m0")
        self.assertEqual(f.under[(5, 4)], "p/m0")
        self.assertNotIn((5, 2), f.under)


SRC = """hub = Chest<plain, hold, chest=space-platform-hub> @(14, 14)
furn = Machine<entity=electric-furnace, recipe=iron-plate> @(14, 7)
near = Entity<name=solar-panel> @(7, 13)
far = Entity<name=solar-panel> @(23, 11)
net io items iron-ore: hub -> furn
net pl items iron-plate: furn -> hub
"""


class ReportTest(unittest.TestCase):
    """The checks are the design's: they fire in the build's report, with no game."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fkplat-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        for name, text in (
                ("t.fk", SRC),
                ("nauvis.surface", "surface nauvis\nterrain none\nplace t = t origin 0,0 rot 0 box 0,0 39,39\n"),
                ("nauvis.build.fkb", "unread hand=fast-inserter pole=medium-electric-pole\n"
                                     "read_surface nauvis\nread_terrain none\nelaborate\n"
                                     "place --keep pinned\nroute --only stale --ug yellow\n"
                                     "cover power --pole medium-electric-pole\nfloorplan\n"
                                     "report_checks\nwrite_layout\n")):
            with open(os.path.join(self.dir, name), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        code, self.ctx = scriptmod.run_fkb(os.path.join(self.dir, "nauvis.build.fkb"), cat=CAT,
                                  echo=lambda _l: None, resume=False)
        self.assertEqual(code, 0, self.ctx.log)
        with open(os.path.join(self.dir, "out", "report_checks.txt"), encoding="utf-8") as fh:
            self.report = fh.read()

    def test_the_island_is_loud_and_named(self):
        self.assertIn("!! PLATFORM ISLAND: 1 entity of t", self.report)
        line = [ln for ln in self.report.splitlines() if "platform-island t far/" in ln][0]
        self.assertIn("solar-panel at 23,11", line)
        self.assertIn("3 empty tiles", line)
        self.assertNotIn("platform-island t near", self.report)
        self.assertIn("platform-island 1", self.report)

    def test_the_foundation_line(self):
        line, = [ln for ln in self.report.splitlines() if ln.startswith("  platform  t:")]
        self.assertIn("100 stand", line)

    def test_a_platform_gets_no_poles(self):
        lay = fkp.load(os.path.join(self.dir, "t.fkp"))
        self.assertEqual([k for k, e in lay.entities.items() if "pole" in e.name], [])
        with open(os.path.join(self.dir, "out", "cover_power.txt"), encoding="utf-8") as fh:
            self.assertIn("one grid with no poles", fh.read())


class PasteWordsTest(unittest.TestCase):
    def test_on_names_the_surface(self):
        steps = sim.plan_parse("paste a.fkp @1,2 as plat on platform-1\n"
                               "paste a.fkp @1,2 on platform-1 over\n"
                               "place a.fkp @1,2 on platform-1\n"
                               "paste a.fkp @1,2 as plat over\npaste a.fkp @1,2 as plat\n")
        self.assertEqual([s["acts"][0][1] for s in steps["stmts"]],
                         [["a.fkp", (1.0, 2.0), "plat", False, "platform-1"],
                          ["a.fkp", (1.0, 2.0), None, True, "platform-1"],
                          ["a.fkp", (1.0, 2.0), None, False, "platform-1"],
                          ["a.fkp", (1.0, 2.0), "plat", True],
                          ["a.fkp", (1.0, 2.0), "plat"]])            # nauvis: as it was

    def test_other_orders_are_refused(self):
        for line in ("paste a.fkp @1,2 on platform-1 as plat", "paste a.fkp @1,2 on",
                     "paste a.fkp @1,2 over on platform-1"):
            with self.assertRaises(sim.SimError, msg=line):
                sim.plan_parse(line)

    def test_a_play_hands_the_surface_to_the_paste(self):
        d = tempfile.mkdtemp(prefix="fkplat-")
        self.addCleanup(shutil.rmtree, d, True)
        with open(os.path.join(d, "a.fkp"), "w") as fh:
            fh.write("x")
        calls = []

        class Fake(FakeSim):
            def paste(self, path, at, cat, name=None, **kw):
                calls.append((os.path.basename(path), at, name, kw))
                return "sim: paste"

        sim.play(Fake(d), "from tl-x\npaste a.fkp @1,2 as plat on platform-1\n"
                          "paste a.fkp @1,2 as plat\n", None, base_dir=d, say=lambda _l: None)
        self.assertEqual(calls, [("a.fkp", (1.0, 2.0), "plat", {"surface": "platform-1"}),
                                 ("a.fkp", (1.0, 2.0), "plat", {})])


class FakeRcon:
    """A platform surface as the paste reads it: its hub at 0,0, the pack's tiles standing."""

    def __init__(self, platform_name="probe", hub=(0, 0)):
        self.name, self.hub, self.sent = platform_name, hub, []

    def lua(self, text, timeout=30.0):
        self.sent.append(text)
        if "find_tiles_filtered" in text:
            if self.name is None:
                return json.dumps({"platform": False, "tiles": []})
            return json.dumps({"platform": self.name, "hub": list(self.hub), "tiles": [
                [x, y] for x in range(-5, 5) for y in range(-5, 5)]})
        if "tile-ghost" in text:
            return f"{text.count('},{') + 1} 18"
        return "ok"


class PlatformPasteTest(unittest.TestCase):
    """What the sim's paste does before the rows go down on a platform's surface."""

    ROWS = [{"src": "plat/hub/c0", "name": "space-platform-hub", "x": 0.0, "y": 0.0},
            {"src": "plat/near/m0", "name": "solar-panel", "x": 6.5, "y": 0.5},
            {"src": "plat/far/m0", "name": "solar-panel", "x": 12.5, "y": 0.5}]

    def go(self, r, surface="platform-1", rows=None, at=(-24.0, -24.0)):
        s = sim.Sim(tempfile.gettempdir(), exe="none")
        return s._platform(r, surface, rows or self.ROWS, CAT, (-6, -6, 15, 6), at, False, "plat")

    def test_foundation_first_and_the_island_said(self):
        r = FakeRcon()
        rows, lines = self.go(r)
        self.assertEqual([row["name"] for row in rows], ["solar-panel", "solar-panel"])   # no hub
        self.assertIn("sim: foundation on platform-1 (probe): foundation 118 tiles: 100 stand, "
                      "18 to lay", lines[0])
        self.assertIn("18 new tile ghosts, 18 open on the surface", lines[0])
        self.assertTrue(lines[1].startswith("  !! platform-island far/m0: solar-panel at 12,0"))
        self.assertEqual(len(lines), 2)
        self.assertIn("space-platform-foundation", r.sent[-1])

    def test_nauvis_without_a_hub_reads_nothing(self):
        r = FakeRcon()
        rows, lines = self.go(r, "nauvis", self.ROWS[1:])
        self.assertEqual((rows, lines, r.sent), (self.ROWS[1:], [], []))

    def test_a_hub_goes_on_a_platform(self):
        with self.assertRaisesRegex(sim.SimError, "goes on its platform's surface"):
            self.go(FakeRcon(None), "nauvis")

    def test_the_hub_lands_on_the_hub(self):
        with self.assertRaisesRegex(sim.SimError, "would land at 0,0 and the platform's stands "
                                                  "at 2,0: paste it @-22,-24"):
            self.go(FakeRcon(hub=(2, 0)))

    def test_a_piece_without_a_hub_joins_what_stands(self):
        rows, lines = self.go(FakeRcon(), rows=self.ROWS[1:2])
        self.assertEqual(len(rows), 1)
        self.assertIn("109 tiles: 100 stand, 9 to lay", lines[0])
        self.assertEqual(len(lines), 1)


if __name__ == "__main__":
    unittest.main()
