"""5.0, template frames (Rory 12-06, "the blocking on template frame"): a template's frame is not
an obstacle, only the tiles its entities stand on are, so its free tiles are ground for any net of
the enclosing frame. A sealed module keeps its frame: the designer's boundary, crossed at ports.

The ground: a SmelterRow of six furnaces lays its feed belt, inserters and furnaces in the top four
rows of its 12x6 frame and leaves the bottom two free. A net from a chest left of the row to one
right of it, bounded to the row's height, can only cross on those two rows."""
import unittest

from fkcore import centres, connect, expand, lang, route
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate

CAT = Catalog.load()

ROW = """
ore = Chest<requester, item=iron-ore, rate=5/s> @(0, 0)
row = SmelterRow<n=6, recipe=iron-plate, fuel=coal> @(2, 0)
a = Chest<requester, item=copper-plate, rate=2/s> @(0, 4)
b = Chest<provider> @(21, 4)
net feed: ore -> row
net p items copper-plate: a -> b
"""

#: the same ground, the row's frame now a sealed module's (12x6, a chest inside, nothing free of
#: it but its frame): the net may not cross
SEALED = """
module Wall box (0,0) (11,5) {
  c = Chest<provider> @(1, 1)
}
w = Wall @(2, 0)
a = Chest<requester, item=copper-plate, rate=2/s> @(0, 4)
b = Chest<provider> @(21, 4)
net p items copper-plate: a -> b
"""

#: the row inside a sealed module: the module's own net crosses its template's free tiles too
INSIDE = """
module Works box (0,0) (21,5) {
  ore = Chest<requester, item=iron-ore, rate=5/s> @(0, 0)
  row = SmelterRow<n=6, recipe=iron-plate, fuel=coal> @(2, 0)
  a = Chest<requester, item=copper-plate, rate=2/s> @(0, 4)
  b = Chest<provider> @(21, 4)
  net feed: ore -> row
  net p items copper-plate: a -> b
}
works = Works @(0, 0)
"""

BOUNDS = (0, 0, 22, 6)


def build(text):
    f = lang.parse(text, "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    return flat, expand.expand_factory(flat, CAT)[0]


def tiles(r, owner):
    out = set()
    for e in r.layout.entities.values():
        if e.owner == owner:
            out |= set(centres.tiles_of(CAT, e))
    return out


#: an AsmRow's feed belt runs east along the row's top, its first hand on its first tile; the
#: iron chest stands above the row, east of the belt's west end
FEED = """
fe    = Chest<requester, item=iron-plate, rate=2/s> @(9, 0)
gears = AsmRow<n=3, recipe=iron-gear-wheel> @(4, 4)
box   = Chest<provider> @(22, 8)
net fe_: fe -> gears
net out: gears -> box
"""


class TemplateFrameTest(unittest.TestCase):
    def test_a_net_crosses_a_templates_free_tiles(self):
        flat, lay = build(ROW)
        frame = expand.frame_shape_of(flat, lay, "row", CAT)
        r = route.route_layout(flat, centres.enter(lay, CAT), CAT, bounds=BOUNDS)
        self.assertEqual(r.failed, {}, r.lines)
        laid = tiles(r, "~p")
        self.assertTrue(laid & set(frame.tiles()), "p went round the row")
        taken = set()
        for e in lay.entities.values():                  # the row's own entities stay clear
            taken |= lay.cells(CAT, e)
        self.assertFalse(laid & taken)
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
        self.assertEqual(rep.nets["p"].status, "connected")
        self.assertEqual(route.seal_checks(flat, r.layout, CAT), [])

    def test_a_sealed_frame_still_blocks(self):
        flat, lay = build(SEALED)
        frame = set(expand.frame_shape_of(flat, lay, "w", CAT).tiles())
        r = route.route_layout(flat, centres.enter(lay, CAT), CAT, bounds=BOUNDS)
        self.assertIn("p", r.failed)                     # no way round, and none across
        self.assertFalse(tiles(r, "~p") & frame)

    def test_a_sealed_modules_net_crosses_its_templates_free_tiles(self):
        flat, lay = build(INSIDE)
        frame = expand.frame_shape_of(flat, lay, "works/row", CAT)
        r = route.route_layout(flat, centres.enter(lay, CAT), CAT)
        self.assertEqual(r.failed, {}, r.lines)
        self.assertTrue(tiles(r, "~works/p") & set(frame.tiles()))
        self.assertEqual(route.seal_checks(flat, r.layout, CAT), [])

    def test_a_feed_belt_is_entered_upstream_of_its_hands(self):
        # router 5.0, the finish's W11: a template's belt of the net's own is the net's (a
        # host with nothing foreign on it), not only the tile behind its first belt: the net
        # joins it from the side on the first tile a hand picks from, so every hand of the row
        # is downstream of where it comes on, and it lays no belt round to the row's west end
        flat, lay = build(FEED)
        r = route.route_layout(flat, centres.enter(lay, CAT), CAT)
        self.assertEqual(r.failed, {}, r.lines)
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
        self.assertEqual({n: x.status for n, x in rep.nets.items()},
                         {"fe_": "connected", "out": "connected"}, rep.lines())
        self.assertEqual(rep.leaks, [])
        feed = sorted(lay.xy(e) for e in lay.entities.values()
                      if e.key.startswith("gears/in1b"))
        first = feed[0]
        picks = sorted(lay.xy(e)[0] for e in lay.entities.values() if e.key.startswith("gears/f"))
        self.assertEqual(first[0], picks[0])        # the row's first hand picks its first tile
        mine = [e for e in r.layout.entities.values() if e.owner == "~fe_"
                and e.name == "transport-belt"]
        # its last belt stands above that tile and points down into it
        into = [(int(e.x), int(e.y) + 1) for e in mine if e.dir == 8]
        self.assertIn(first, into, [(e.x, e.y, e.dir) for e in mine])
        self.assertFalse([e for e in mine if int(e.x) < first[0]], "no belt west of the row")
        self.assertTrue([ln for ln in r.lines if ln.startswith("shared    fe_: joins gears's")],
                        r.lines)
        # the template's belts are the template's: nothing is written on them
        self.assertEqual({e.attrs.get("net") for e in r.layout.entities.values()
                          if e.key.startswith("gears/in1b")}, {"fe_"})


if __name__ == "__main__":
    unittest.main()
