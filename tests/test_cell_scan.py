"""The source scan sees each thing it is for (the geometry change): a planted line of every kind
is listed, clean cell code is not, and a marked line is counted, not listed."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "tools"))
import cell_scan                                                    # noqa: E402

PLANTED = {
    "half": ["cx = x + 0.5", "mid = (x0 + x1) / 2", "y -= .5"],
    "rounding": ["tx = math.floor(x)", "t = round(e_x)", "fx = x // 1", "n = ceil(w)"],
    "centre": ["p = (e.x, e.y)", "d = e.dir", "ts = fkp.tiles_of(cat, e)",
               "ts = cat.tiles(name, x, y, d)", "t = cat.drop_tile(n, x, y)",
               "b = cat.fluid_boxes_at(n, x, y)", "w = cat.water_tiles(n, x, y)",
               "x = ent.x"],
    "half-open": ["b = cells.half_open(box)", "b = cells.from_half_open(box)"],
    "private": ["x = piece._x", "n = cell._node", "d = p._d"],
}

CLEAN = '''
def f(lay, cat, e):
    """An entity at 0.5 of a cell is an error; e.x is gone."""
    x, y = lay.xy(e)                       # the origin cell, not e.x
    d = lay.dir(e)
    cells_ = lay.cells(cat, e)
    box = cat.box(e.name, (x, y), d)
    rate = 7.5
    return x + 1, y - 1, d, cells_, box, rate, f"{x}.5"
'''


class Scan(unittest.TestCase):
    def test_each_planted_line_is_listed(self):
        for rule, lines in PLANTED.items():
            for line in lines:
                found, _ = cell_scan.scan(line + "\n")
                self.assertIn(rule, [name for _n, name, _s in found], line)

    def test_clean_cell_code_is_not_listed(self):
        found, waived = cell_scan.scan(CLEAN)
        self.assertEqual((found, waived), ([], 0))

    def test_a_marked_line_is_counted_not_listed(self):
        found, waived = cell_scan.scan("px = x * scale + 0.5      # scan: a pixel, not a cell\n")
        self.assertEqual((found, waived), ([], 1))

    def test_a_bare_comment_does_not_mark(self):
        found, _ = cell_scan.scan("cx = x + 0.5      # the centre\n")
        self.assertTrue(found)


if __name__ == "__main__":
    unittest.main()
