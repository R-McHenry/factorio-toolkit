"""Pictures (SPEC part 14: V1-V9).

Without a game: the defaults (V5), the call when the viewer cannot start (V8), what each lane is
painted with (V4), tiling past 16384 pixels with a fake engine (V6), what the viewer is handed
(V3), what the viewer may touch (V2, V7) and that a picture is a report no step takes (V9, V7).

With a game (env ``FK_FACTORIO`` and ``FK_LIVE=1``): real pictures drawn by the viewer, on a
port of their own and with the viewer's folder under ``C:\\fk\\.game`` (``FK_VIEW_PORT``,
``FK_VIEW_FOLDER``), the viewer stopped at the end (V1, V2, V3, V4, V6).
"""
import ast
import os
import shutil
import tempfile
import time
import unittest
from types import SimpleNamespace as NS
from unittest import mock

from fk import force as F
import importlib
from tests import _compilekit as K

P = importlib.import_module("fk.picture.picture")     # the module, not the call
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXE = os.environ.get("FK_FACTORIO")
LIVE = os.environ.get("FK_LIVE") == "1" and bool(EXE) and os.path.exists(EXE or "")
NOWHERE = os.path.join(ROOT, ".game", "no-such-game", "factorio.exe")
_CAT = []


def cat():
    if not _CAT:
        from fk.facts.catalog import Catalog
        _CAT.append(Catalog.load())
    return _CAT[0]


def layout(name="pic", rows=None):
    """A chest, an inserter into a stone furnace, and three belts: one of net ``a``, one with
    ``a`` on its left lane and ``b`` on its right, one of a net ``c`` whose items are not known."""
    from fk.geom import Node
    from fk.layout import InstRec, Layout
    rows = rows if rows is not None else [
        ("s/c", "wooden-chest", 0, 0, None, ()),
        ("s/i", "inserter", 1, 0, 4, ()),
        ("s/f", "stone-furnace", 3, 0, None, ()),
        ("~a/b1", "transport-belt", 0, 3, 4, (("net", "a"),)),
        ("~a/b2", "transport-belt", 1, 3, 4, (("net", "a|b"),)),
        ("~c/b3", "transport-belt", 2, 3, 4, (("net", "c"),)),
    ]
    lay = Layout(name=name, node=Node(name), insts={"s": InstRec("s", "S", 0, 0)},
                 nets=("a", "b", "c"))
    return lay.with_entities(add=[lay.entity(*r) for r in rows])


def design():
    """What :func:`fk.picture.picture.lane_items` reads of a design: its nets' connections'
    items (``a``: iron plate; ``b``: copper plate by its port; ``c``: nothing known)."""
    conn = lambda items=(), port="": NS(items=items, port=port)
    return NS(nets={"a": NS(connections=[conn(("iron-plate",))]),
                    "b": NS(connections=[conn(port="pb")]),
                    "c": NS(connections=[conn()])},
              ports={"pb": NS(items=("copper-plate",))})


def free_port():
    from fk.game.server import free_port as fp
    return fp()


class NoViewer(unittest.TestCase):
    """Every call here runs where no viewer answers (a port of its own) and the game is not at
    the path given, so nothing is started."""

    def setUp(self):
        p = mock.patch.dict(os.environ, {"FK_VIEW_PORT": str(free_port())})
        p.start()
        self.addCleanup(p.stop)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = tmp.name

    def draw(self, lay=None, **kw):
        return P.picture(lay or layout(), os.path.join(self.d, "p.png"), factorio=NOWHERE,
                         catalog=cat(), **kw)

    def test_V8_with_no_game_the_call_says_so_as_data_and_draws_nothing(self):
        """V8, B16: the game is not installed at the path given: no raise, ``drawn`` False, the
        reason in ``why`` and in the lines, no file written."""
        pic = self.draw()
        self.assertFalse(pic.drawn)
        self.assertIn("not installed", pic.why)
        self.assertIn(NOWHERE, pic.why)
        self.assertEqual((pic.path, pic.size), ("", (0, 0)))
        self.assertTrue(any("nothing drawn" in l for l in pic.lines), pic.lines)
        self.assertFalse(os.path.exists(os.path.join(self.d, "p.png")))

    def test_V5_the_defaults_are_the_layouts_box_plus_2_and_64_pixels_a_cell(self):
        """V5: with no box and no zoom the box is the layout's box grown by 2 cells each way and
        the zoom 64."""
        self.assertEqual((P.DEFAULT_ZOOM, P.DEFAULT_MARGIN), (64, 2))
        lay = layout()
        x0, y0, x1, y1 = lay.box(cat())
        pic = self.draw(lay)
        self.assertEqual(pic.box, (x0 - 2, y0 - 2, x1 + 2, y1 + 2))
        self.assertEqual(pic.zoom, 64)

    def test_V5_G5_a_box_and_a_zoom_given_are_kept(self):
        """V5, G5: the player's box (first and last cells) and zoom are what the result says."""
        pic = self.draw(box=(-5, -6, 7, 8), zoom=16)
        self.assertEqual((pic.box, pic.zoom), ((-5, -6, 7, 8), 16))

    def test_V5_G1_a_fractional_box_or_zoom_is_refused(self):
        """V5, G1, G23: a half cell or a fractional zoom is a misuse, never rounded."""
        from fk.report import Misuse
        with self.assertRaises(Misuse):
            self.draw(box=(0, 0, 4.5, 4))
        with self.assertRaises(Misuse):
            self.draw(zoom=32.5)

    def test_V4_carriers_of_an_unknown_net_are_counted(self):
        """V4: belts of a net whose items are not known are drawn empty and counted; asked for
        empty nets, nothing is counted (nothing is painted)."""
        self.assertEqual(self.draw(design=design()).empty_carriers, 1)
        self.assertEqual(self.draw(design=design(), empty=True).empty_carriers, 0)
        self.assertEqual(self.draw(design=None).empty_carriers, 3)   # no design: none known

    def test_V2_V7_B2_the_picture_package_reaches_no_real_game(self):
        """V2, V7, B2: nothing under fk\\picture imports the calls that read or write a real game
        (fk.game's read, write, link, record; fk.planner): the viewer is its own private game."""
        banned = ("game.read", "game.write", "game.link", "game.record", "game.reading", "planner")
        for d, _dirs, files in os.walk(os.path.join(ROOT, "fk", "picture")):
            for fn in files:
                if not fn.endswith(".py"):
                    continue
                p = os.path.join(d, fn)
                with open(p, encoding="utf-8") as f:
                    tree = ast.parse(f.read(), p)
                for node in ast.walk(tree):
                    mods = []
                    if isinstance(node, ast.ImportFrom):
                        base = node.module or ""
                        mods = [base] + [f"{base}.{a.name}" for a in node.names]
                    elif isinstance(node, ast.Import):
                        mods = [a.name for a in node.names]
                    for m in mods:
                        for b in banned:
                            self.assertFalse(m.endswith(b) or f"{b}." in m, f"{p} imports {m}")


class Lanes(unittest.TestCase):
    """V4: each lane is painted with the items the design puts on it."""

    def test_V4_each_lane_holds_its_nets_items(self):
        """V4: ``a`` fills both lanes with iron plate; ``a|b`` puts iron on the left and copper
        (named by b's port) on the right; ``c`` is left out (not known)."""
        got = P.lane_items(layout(), design())
        self.assertEqual(got, {"~a/b1": (("iron-plate",), ("iron-plate",)),
                               "~a/b2": (("iron-plate",), ("copper-plate",))})

    def test_V4_two_nets_on_both_lanes(self):
        """V4: ``a+b`` puts both nets' items on both lanes."""
        lay = layout(rows=[("~a/b1", "transport-belt", 0, 0, 4, (("net", "a+b"),))])
        self.assertEqual(P.lane_items(lay, design()),
                         {"~a/b1": (("iron-plate", "copper-plate"), ("iron-plate", "copper-plate"))})

    def test_V4_no_design_knows_no_items(self):
        """V4: with no design no net's items are known."""
        self.assertEqual(P.lane_items(layout(), None), {})


class Tiles(unittest.TestCase):
    """V6 with a fake engine: the viewer's drawing step, its screenshots written by Pillow."""

    def shots(self, box, zoom):
        from PIL import Image
        from fk.picture.viewer.viewer import Viewer
        tmp = tempfile.mkdtemp(prefix="tests26-tiles-")
        self.addCleanup(shutil.rmtree, tmp, True)
        v = Viewer(tmp, exe=NOWHERE)
        calls = []

        def shot(path, x, y, width, height, scale, surface, **kw):
            calls.append((x, y, width, height, scale))
            Image.new("RGBA", (int(width), int(height)), (len(calls) * 20 % 255, 0, 0, 255)).save(path)
        v.screenshot = shot
        out = os.path.join(tmp, "out.png")
        n = v._draw(out, box, zoom, 1)
        with Image.open(out) as im:
            size = im.size
        return n, calls, size

    def test_V6_a_picture_past_16384_pixels_is_drawn_in_tiles_at_the_asked_zoom(self):
        """V6: 300 by 10 cells at 64 pixels a cell (19200 px wide) is drawn in 3 pieces of whole
        cells, each at scale 64/32 (the zoom never lowered), joined into 19200 x 640."""
        n, calls, size = self.shots((0, 0, 299, 9), 64)
        self.assertEqual(n, 3)
        self.assertEqual(size, (300 * 64, 10 * 64))
        self.assertEqual({c[4] for c in calls}, {2.0})
        self.assertTrue(all(c[2] <= P.MAX_SIDE and c[3] <= P.MAX_SIDE for c in calls))
        self.assertEqual(sum(c[2] for c in calls), 300 * 64)

    def test_V6_a_small_picture_is_one_piece(self):
        """V6: what fits is drawn in one piece."""
        n, calls, size = self.shots((0, 0, 9, 9), 64)
        self.assertEqual((n, size, len(calls)), (1, (640, 640), 1))


class Handed(unittest.TestCase):
    """V3: what the viewer is handed: every entity at its cell and direction; the terrain inside
    the area."""

    def test_V3_the_blueprint_holds_every_entity_at_its_cell_and_direction(self):
        """V3, G19: the blueprint handed to the viewer decodes to the layout's entities, each at
        its origin cell and direction."""
        from fk.layout import blueprint
        lay = layout()
        bp = blueprint.decode(P._blueprint(lay, cat()))
        bp = bp.get("blueprint", bp)
        names = sorted(e["name"] for e in bp["entities"])
        self.assertEqual(names, sorted(e.name for e in lay.entities.values()))
        dirs = sorted((e["name"], e.get("direction", 0)) for e in bp["entities"])
        self.assertEqual(dirs, sorted((e.name, lay.dir(e) or 0) for e in lay.entities.values()))

    def test_V3_the_terrain_is_cut_to_the_area(self):
        """V3: trees, rocks, nests, ore and blocking tiles inside the drawn area are handed over;
        those outside are not."""
        from fk.terrain import Terrain
        t = Terrain("nauvis", (-50, -50, 50, 50), blocked={"water": {(1, 1), (40, 40)}},
                    resources={"iron-ore": {(2, 2): 500, (45, 0): 7}},
                    trees={(3, 3), (-40, 0)}, rocks={"huge-rock": {(4, 4)}},
                    nests={"biter-spawner": {(0, 30)}}, cliffs={(5, 5)})
        got = P._terrain_payload(t, (0, 0, 10, 10))
        self.assertEqual(got["blocked"], {"water": [(1, 1)]})
        self.assertEqual(got["resources"], {"iron-ore": [[2, 2, 500]]})
        self.assertEqual((got["trees"], got["cliffs"]), ([(3, 3)], [(5, 5)]))
        self.assertEqual(got["rocks"], {"huge-rock": [(4, 4)]})
        self.assertEqual(got["nests"], {"biter-spawner": []})
        self.assertIsNone(P._terrain_payload(None, (0, 0, 1, 1)))


class AReport(unittest.TestCase):
    """V9, V7: a picture is a report."""

    def setUp(self):
        F.clear()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = tmp.name
        p = mock.patch.dict(os.environ, {"FK_VIEW_PORT": str(free_port())})
        p.start()
        self.addCleanup(p.stop)

    def tearDown(self):
        F.clear()

    def test_V9_V7_picture_between_steps_is_not_saved_and_changes_no_result(self):
        """V9, V7: a script calling ``picture`` between route and judge: the picture step has no
        key (nothing saved, so no reuse), and the routes and the verdict are those of the same
        script without it."""
        body = K.FULL.replace(
            "j = judge(", f"pic = picture(r.layout, os.path.join(out_dir(OUTD), 'p.png'), "
            f"factorio={NOWHERE!r})\nj = judge(")
        plain, _ = K.run(os.path.join(self.d), K.FULL, out="o1")
        res, _ = K.run(self.d, body, out="o2")
        rows = [s for s in res.steps if s[0] == "picture"]
        self.assertEqual(len(rows), 1)
        self.assertIsNone(rows[0][1])
        self.assertEqual([s[0] for s in res.steps if s[0] != "picture"],
                         [s[0] for s in plain.steps])
        self.assertEqual([s[1] for s in res.steps if s[0] != "picture"],
                         [s[1] for s in plain.steps])
        self.assertEqual(res.verdict, plain.verdict)

    def test_V9_no_step_module_imports_the_picture(self):
        """V9: outside fk\\picture only the script interface (fk.api) and the command line
        (fk.cli) import it, so no step takes a picture as input."""
        users = set()
        for d, _dirs, files in os.walk(os.path.join(ROOT, "fk")):
            if os.path.join("fk", "picture") in d:
                continue
            for fn in files:
                if not fn.endswith(".py"):
                    continue
                p = os.path.join(d, fn)
                with open(p, encoding="utf-8") as f:
                    tree = ast.parse(f.read(), p)
                for node in ast.walk(tree):
                    if isinstance(node, ast.ImportFrom) and "picture" in (node.module or "").split("."):
                        users.add(os.path.relpath(p, ROOT))
                    elif isinstance(node, ast.Import) and any("picture" in a.name.split(".")
                                                              for a in node.names):
                        users.add(os.path.relpath(p, ROOT))
        self.assertLessEqual(users, {os.path.join("fk", "api.py"), os.path.join("fk", "cli.py")},
                             users)


@unittest.skipUnless(LIVE, "a real game: set FK_FACTORIO to factorio.exe and FK_LIVE=1")
class Drawn(unittest.TestCase):
    """Real pictures by the viewer, on its own port and folder under C:\\fk\\.game."""

    @classmethod
    def setUpClass(cls):
        from fk.game.server import game_root
        os.makedirs(game_root(), exist_ok=True)
        cls.folder = tempfile.mkdtemp(prefix="tests26-viewer-", dir=game_root())
        cls.env = mock.patch.dict(os.environ, {"FK_VIEW_PORT": str(free_port()),
                                               "FK_VIEW_FOLDER": cls.folder,
                                               "FK_VIEW_IDLE": "900"})
        cls.env.start()
        cls.out = os.path.join(cls.folder, "pictures")

    @classmethod
    def tearDownClass(cls):
        from fk.game.server import alive
        try:
            pid = P._state(cls.folder).get("pid")
            P.stop()
            for _ in range(60):
                if not alive(pid):
                    break
                time.sleep(0.5)
        finally:
            cls.env.stop()
            for _ in range(20):
                shutil.rmtree(cls.folder, ignore_errors=True)
                if not os.path.exists(cls.folder):
                    break
                time.sleep(0.5)

    def draw(self, name, lay=None, **kw):
        pic = P.picture(lay or layout(), os.path.join(self.out, name), factorio=EXE,
                        catalog=cat(), **kw)
        self.assertTrue(pic.drawn, pic.why)
        return pic

    def test_V1_V3_V4_V5_a_drawn_picture(self):
        """V1, V3, V4, V5: the call returns the file's path, its size in pixels (the box at the
        zoom), the box of cells and the zoom; the file is an image of that size; every entity was
        built, none refused; two belts painted full and one counted empty."""
        from PIL import Image
        lay = layout()
        pic = self.draw("one.png", design=design())
        x0, y0, x1, y1 = lay.box(cat())
        self.assertEqual(pic.box, (x0 - 2, y0 - 2, x1 + 2, y1 + 2))
        self.assertEqual(pic.zoom, 64)
        self.assertEqual(pic.size, ((x1 - x0 + 5) * 64, (y1 - y0 + 5) * 64))
        self.assertEqual(pic.path, os.path.join(self.out, "one.png"))
        with Image.open(pic.path) as im:
            self.assertEqual(im.size, pic.size)
            lo, hi = im.convert("L").getextrema()
        self.assertLess(lo, hi)                                 # something is drawn
        self.assertEqual((pic.entities, pic.built, pic.refused), (6, 6, ()))
        self.assertEqual((pic.painted, pic.empty_carriers), (2, 1))

    def test_V2_V4_the_viewer_keeps_nothing_and_time_stands(self):
        """V2, V4: after a picture the viewer holds no entity and its time is paused."""
        self.draw("two.png", zoom=16)
        st = P.viewer_state()
        self.assertIsNotNone(st)
        self.assertEqual(st["entities"], 0)
        self.assertTrue(st["paused"])

    def test_V3_a_tree_where_the_layout_builds_is_left_out(self):
        """V3: with a terrain file, a tree off the layout is placed and one on a cell the layout
        builds on is left out."""
        from fk.terrain import Terrain
        t = Terrain("nauvis", (-10, -10, 10, 10), blocked={}, resources={},
                    trees={(0, 0), (0, -2)})
        pic = self.draw("tree.png", terrain=t, zoom=16)
        self.assertEqual((pic.nature, pic.nature_cleared), (1, 1))

    def test_V6_a_wide_picture_is_tiled_at_its_zoom(self):
        """V6: 260 cells wide at 64 pixels a cell (16640 px) is drawn in pieces and joined, at
        the zoom asked."""
        from PIL import Image
        pic = self.draw("wide.png", box=(-2, -1, 257, 0))
        self.assertGreater(pic.pieces, 1)
        self.assertEqual((pic.zoom, pic.size), (64, (260 * 64, 2 * 64)))
        with Image.open(pic.path) as im:
            self.assertEqual(im.size, (260 * 64, 128))


if __name__ == "__main__":
    unittest.main()
