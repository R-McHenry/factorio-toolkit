"""Pictures (SPEC section 14): a layout drawn by the game in the viewer.

The viewer needs the game, its PDB and a graphics device; on a machine without them every
test but V8's is skipped with the viewer's own reason. One viewer serves the whole module.
"""
import glob
import os
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fkcore import apply, codec, fkp, picture, steps, terrain  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402

CAT = Catalog.load()

MINI = """\
fkp 2 factory mini
box 0,0 6,6
e gears/i0 fast-inserter 1,1 S net=iron
e gears/m0 assembling-machine-1 1,3{recipe}
e power/p0 small-electric-pole 3,1
e ~iron/b0 transport-belt 0,0 E net=iron
e ~iron/b1 transport-belt 1,0 E net=iron
e ~iron/b2 transport-belt 2,0 E net=iron
"""


def mini(recipe=True):
    return fkp.loads(MINI.format(recipe=" recipe=iron-gear-wheel" if recipe else ""))


def long_row(n):
    """``n`` belts in a row: wider than one engine drawing at zoom 64 when n > 124."""
    return fkp.loads(f"fkp 2 factory row\nbox 0,0 {n - 1},0\n" + "".join(
        f"e ~b/b{i} transport-belt {i},0 E net=b\n" for i in range(n)))


def png_size(path):
    with open(path, "rb") as fh:
        head = fh.read(24)
    return struct.unpack(">II", head[16:24])


class Viewer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp(prefix="fk-picture-")
        cls.first = picture.picture(mini(), os.path.join(cls.dir, "first.png"), CAT)
        if not cls.first.ok:
            raise unittest.SkipTest(f"viewer unavailable: {cls.first.unavailable}")

    def path(self, name):
        return os.path.join(self.dir, name)

    def test_v1_a_picture_is_a_file_and_says_what_it_shows(self):
        """V1: the call writes the image and returns its path, pixel size, box and zoom; V7: it
        is the script's call ``steps.picture``."""
        pic = steps.picture(mini(), self.path("v1.png"), CAT)
        self.assertTrue(pic.ok, pic.unavailable)
        self.assertEqual(pic.path, os.path.abspath(self.path("v1.png")))
        self.assertEqual(png_size(pic.path), pic.size)
        x0, y0, x1, y1 = pic.box
        self.assertEqual(pic.size, ((x1 - x0 + 1) * pic.zoom, (y1 - y0 + 1) * pic.zoom))
        self.assertEqual((pic.built, pic.entities, pic.refused), (6, 6, []))

    def test_v2_nothing_stays_in_the_viewer(self):
        """V2: after a picture the viewer's surface is empty and its result files are gone."""
        picture.picture(mini(), self.path("v2.png"), CAT)
        self.assertEqual(picture.viewer_state()["entities"], 0)
        left = glob.glob(os.path.join(picture._folder(), "write", "script-output", "fkview", "*"))
        self.assertEqual(left, [])

    def test_v3_the_game_draws_the_attributes(self):
        """V3: the same layout with and without a recipe on its machine draws differently."""
        a = picture.picture(mini(True), self.path("v3a.png"), CAT)
        b = picture.picture(mini(False), self.path("v3b.png"), CAT)
        with open(a.path, "rb") as fa, open(b.path, "rb") as fb:
            self.assertNotEqual(fa.read(), fb.read())

    def test_v3_trees_rocks_and_nests_round_what_is_built(self):
        """V3: a terrain's trees, rocks and nests are laid, those where the layout builds left
        out; the terrain file keeps where the nests stand."""
        t = terrain.Terrain("t", (-2, -2, 14, 9), removable={
            "tree-01": {"type": "tree", "at": [(6.5, 7.5), (1.5, 0.5)]}},   # the second on a belt
            enemies_at={"biter-spawner": [(11.0, 3.0)]})
        self.assertEqual(terrain.from_dict(t.to_dict()).enemies_at, t.enemies_at)
        pic = picture.picture(mini(), self.path("v3t.png"), CAT, box=(-2, -2, 14, 9), terrain=t)
        self.assertEqual((pic.nature, pic.nature_cleared), (2, 1))

    def test_v4_no_time_passes(self):
        """V4: the viewer's game is paused and a picture moves no tick."""
        before = picture.viewer_state()
        picture.picture(mini(), self.path("v4.png"), CAT)
        after = picture.viewer_state()
        self.assertTrue(after["paused"])
        self.assertEqual(before["tick"], after["tick"])

    def test_v4_nets_are_drawn_full_of_their_items(self):
        """V4: a net's belts are drawn full of its items unless empty nets are asked for; a net
        whose items are not known is drawn empty and counted."""
        full = picture.picture(mini(), self.path("v4f.png"), CAT, nets={"iron": ["iron-plate"]})
        self.assertEqual((full.painted, full.unpainted), (3, 0))     # three belts; no hand
        empty = picture.picture(mini(), self.path("v4e.png"), CAT, items="none")
        self.assertEqual(empty.painted, 0)
        with open(full.path, "rb") as fa, open(empty.path, "rb") as fb:
            self.assertNotEqual(fa.read(), fb.read())
        unknown = picture.picture(mini(), self.path("v4u.png"), CAT, nets={})
        self.assertEqual((unknown.painted, unknown.unpainted), (0, 4))

    def test_v5_box_and_zoom(self):
        """V5: the default box is the layout's cells and 2 round them; a box and a zoom given
        are drawn as asked; a fraction is refused (G23)."""
        x0, y0, x1, y1 = apply.scope_area(codec.rows_of(mini(), CAT), CAT, margin=0)
        pic = picture.picture(mini(), self.path("v5a.png"), CAT)
        self.assertEqual(pic.box, (x0 - 2, y0 - 2, x1 + 2, y1 + 2))
        self.assertEqual(pic.zoom, 64)
        pic = picture.picture(mini(), self.path("v5b.png"), CAT, box=(0, 0, 9, 4), zoom=16)
        self.assertEqual((pic.box, png_size(pic.path)), ((0, 0, 9, 4), (160, 80)))
        with self.assertRaises(ValueError):
            picture.picture(mini(), self.path("v5c.png"), CAT, box=(0, 0, 9.5, 4))

    def test_v6_too_large_is_drawn_in_pieces_and_joined(self):
        """V6: a picture wider than one engine drawing is joined from pieces at the asked zoom."""
        pic = picture.picture(long_row(140), self.path("v6.png"), CAT)
        self.assertEqual(pic.zoom, 64)
        self.assertEqual(pic.pieces, 2)
        self.assertEqual(png_size(pic.path), (144 * 64, 5 * 64))


class Unavailable(unittest.TestCase):
    def test_v8_a_viewer_that_cannot_start_is_data(self):
        """V8: with no game installed the call says why and writes nothing; it does not raise."""
        saved = {k: os.environ.get(k) for k in ("FK_LAPTOP_FACTORIO", "FK_VIEW_PORT")}
        os.environ["FK_LAPTOP_FACTORIO"] = os.path.join(tempfile.gettempdir(), "no-game.exe")
        os.environ["FK_VIEW_PORT"] = "7798"
        try:
            out = os.path.join(tempfile.mkdtemp(), "v8.png")
            pic = picture.picture(mini(), out, CAT)
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
        self.assertFalse(pic.ok)
        self.assertIn("not installed", pic.unavailable)
        self.assertFalse(os.path.exists(out))


if __name__ == "__main__":
    unittest.main()
