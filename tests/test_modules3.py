"""2.0.36 (PLAN-MODULES phase 3): a sealed module's ports are tiles the router can meet, it routes
inside its frame, and crosses-frame reports a crossing that is not at a port.
"""
import unittest

from fkcore import centres, connect, expand, fkp as fkpmod, lang, route
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate

CAT = Catalog.load()

RIB = """
module GearRib box (0,0) (11,7) {
  port iron : in iron-plate @w
  port gear : out iron-gear-wheel @e
  g = AsmRow<n=1, recipe=iron-gear-wheel> @(1, 1)
  net fe: iron -> g
  net g: g -> gear
}
feed = Chest<requester, item=iron-plate, rate=4> @(0, 0)
rib = GearRib @(40, 0)
box = Chest<provider, limit=8> @(60, 0)
net fg: feed -> rib.iron
net out: rib.gear -> box
"""

DESIGN = """
module GearRib box (0,0) (15,9) {
  port iron : in iron-plate @w
  port gear : out iron-gear-wheel @e
  g = AsmRow<n=1, recipe=iron-gear-wheel> @(2, 1)
  net fe: iron -> g
  net g: g -> gear
}
feed = Chest<requester, item=iron-plate, rate=4> @(0, 10)
bus = Bus<belts=2, item=iron-plate>(in1: feed, fg: rib.iron) @(20, 10)
rib = GearRib @(40, 10)
box = Chest<provider, limit=8> @(60, 10)
net out: rib.gear -> box
"""

PLAIN = """
module GearRib {
  c = Chest<requester, item=iron-plate, rate=2> @(0, 0)
  g = AsmRow<n=1, recipe=iron-gear-wheel> @(4, 0)
  b = Chest<provider, limit=8> @(20, 0)
  net fe: c -> g
  net g: g -> b
}
rib = GearRib @(40, 0)
"""


def flat_of(text):
    f = lang.parse(text, "t.fk")
    return elaborate(f, dict(f.modules), CAT, "t")


def lay_of(text):
    flat = flat_of(text)
    return flat, expand.expand_factory(flat, CAT)[0]


def routed(text):
    """(flat, ``route.Routed``) on the router's side: its layout is the router's (centres)."""
    flat = flat_of(text)
    lay, _notes = expand.expand_factory(flat, CAT)
    return flat, route.route_layout(flat, centres.enter(lay, CAT), CAT)


class PortTileTest(unittest.TestCase):
    def test_each_port_is_an_edge_with_two_roles(self):
        # 2.0.48: a port is an edge of the frame and lays nothing. Its inside role is attached at
        # the tile just outside the edge (the virtual belt across it), its outside role at the
        # tile just inside, both facing the way the items cross
        flat = flat_of(RIB)
        frag, binding = expand.fragment_of(flat, "rib", CAT)
        self.assertEqual(sorted(frag.roles), ["gear", "gear!", "iron", "iron!"])
        self.assertEqual(frag.entities, [])
        self.assertEqual(frag.roles["iron"].attach, [(-1, 4, 4)])   # west edge: outside, in (east)
        self.assertEqual(frag.roles["iron!"].attach, [(0, 4, 4)])   # inside
        self.assertEqual(frag.roles["gear"].attach, [(12, 4, 4)])   # east edge: outside, out (east)
        self.assertEqual(frag.roles["gear!"].attach, [(11, 4, 4)])
        self.assertEqual(frag.roles["iron"].side, "out")                # the module net's driver
        self.assertEqual(frag.roles["iron!"].side, "in")                # the parent net's consumer
        self.assertEqual(frag.roles["gear"].side, "in")
        self.assertEqual(frag.roles["gear!"].side, "out")
        self.assertEqual(binding["iron"], "rib/fe")
        self.assertEqual(binding["iron!"], "fg")
        self.assertEqual(binding["gear"], "rib/g")
        self.assertEqual(binding["gear!"], "out")

    def test_the_layout_records_the_module_and_its_port_edges(self):
        flat, lay = lay_of(RIB)
        self.assertIn("rib", lay.insts)
        self.assertFalse([k for k in lay.entities if "/port_" in k])    # 2.0.48: no carrier
        # 2.0.41: an unpinned port's tile faces its partner (the feed west, the box east), not
        # the middle of its side, and the tile is recorded in the module's own frame
        edges = expand.port_edges(flat, lay, CAT)
        self.assertEqual((edges["rib/iron"].outside, edges["rib/iron"].inside), ((39, 0), (40, 0)))
        self.assertEqual((edges["rib/iron"].src, edges["rib/iron"].dst), ((39, 0), (40, 0)))
        self.assertEqual((edges["rib/gear"].inside, edges["rib/gear"].outside), ((51, 0), (52, 0)))
        self.assertEqual((edges["rib/gear"].src, edges["rib/gear"].dst), ((51, 0), (52, 0)))
        self.assertEqual(lay.ports["rib.iron"],
                         fkpmod.PortRec("rib.iron", 0, 0, 4, "R", "iron-plate"))
        self.assertEqual(lay.ports["rib.gear"],
                         fkpmod.PortRec("rib.gear", 11, 0, 4, "R", "iron-gear-wheel"))

    def test_a_module_without_a_frame_stays_out_of_the_layout(self):
        _flat, lay = lay_of(PLAIN)
        self.assertNotIn("rib", lay.insts)


class SealTest(unittest.TestCase):
    def test_a_sealed_module_routes_inside_its_frame(self):
        flat, r = routed(DESIGN)
        self.assertEqual(r.failed, {})
        self.assertFalse([ln for ln in r.lines if ln.startswith("crosses-frame")], r.lines)
        x0, y0, x1, y1 = expand.frame_of(flat, r.layout, "rib", CAT)
        self.assertEqual((x0, y0, x1, y1), (40, 10, 55, 19))      # first and last cells
        for net in ("rib/fe", "rib/g"):
            keys = [k for k, e in r.layout.entities.items() if e.attrs.get("net") == net]
            self.assertTrue(keys, net)
            for k in keys:
                for t in centres.tiles_of(CAT, r.layout.entities[k]):
                    self.assertTrue(x0 <= t[0] <= x1 and y0 <= t[1] <= y1, (k, t))
        for net in ("fg", "in1", "out"):
            keys = [k for k, e in r.layout.entities.items() if e.attrs.get("net") == net]
            self.assertTrue(keys, net)
            for k in keys:
                for t in centres.tiles_of(CAT, r.layout.entities[k]):
                    self.assertFalse(x0 <= t[0] <= x1 and y0 <= t[1] <= y1, (k, t))

    def test_the_routes_meet_across_the_port_edge(self):
        # 2.0.48: the parent's belt stands just outside the west edge pointing in, the module's
        # first belt just inside it: the belt crosses the edge, and connect calls it a joint
        flat, r = routed(DESIGN)
        pe = flat._port_edges["rib/iron"]
        self.assertEqual((pe.outside, pe.inside), ((39, 10), (40, 10)))
        kinds = ("transport-belt", "underground-belt", "splitter")
        last = [e for e in r.layout.entities.values()
                if e.attrs.get("net") == "fg" and e.name in kinds and (e.x, e.y) == (39.5, 10.5)]
        self.assertEqual(len(last), 1)                         # the parent's, outside the edge
        self.assertEqual(last[0].dir, 4)                       # pointing across it
        first = [e for e in r.layout.entities.values()
                 if e.attrs.get("net") == "rib/fe" and e.name in kinds
                 and (e.x, e.y) == (40.5, 10.5)]
        self.assertEqual(len(first), 1)                        # the module's own, inside it
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat), flat._port_edges)
        self.assertEqual(rep.leaks, [])
        self.assertTrue(rep.nets["fg"].connected and rep.nets["rib/fe"].connected)

    def test_a_portless_module_routes_as_one_block(self):
        _flat, r = routed(PLAIN)
        self.assertEqual(r.failed, {})
        self.assertFalse([ln for ln in r.lines if ln.startswith("crosses-frame")])
        self.assertIn("rib/g", r.routed)

    def test_seal_reports_a_crossing_outside_a_port(self):
        flat, r = routed(DESIGN)
        stray = centres.Entity("rib/stray", "transport-belt", 42.5, 12.5, 4, {"net": "fg"})
        r.layout.entities[stray.key] = stray
        lines = route.seal_checks(flat, r.layout, CAT)
        self.assertEqual(len(lines), 1)
        self.assertIn("rib/stray (fg) stands inside sealed module rib", lines[0])


    def test_a_ribs_internal_route_is_the_same_after_a_parent_move(self):
        moved = DESIGN.replace("rib = GearRib @(40, 10)", "rib = GearRib @(40, 60)")
        moved = moved.replace("box = Chest<provider, limit=8> @(60, 10)", "box = Chest<provider, limit=8> @(60, 60)")
        _f1, a = routed(DESIGN)
        _f2, b = routed(moved)

        def inside(r, ox, oy):
            out = []
            for k, e in r.layout.entities.items():
                if e.attrs.get("net") in ("rib/fe", "rib/g") and k.startswith("~"):
                    out.append((k.rsplit("/", 1)[-1], round(e.x - ox, 3), round(e.y - oy, 3), e.dir))
            return sorted(out)
        self.assertEqual(inside(a, 40, 10), inside(b, 40, 60))
        self.assertEqual(b.failed, {})

    def test_a_port_whose_inside_tile_is_taken_is_a_port_line(self):
        # the port pinned where the row's assembler stands against the west edge: 2.0.48's port
        # is an edge, so the tile its route needs is the one just inside it
        tight = DESIGN.replace("box (0,0) (15,9)", "box (0,0) (11,7)").replace("@(2, 1)", "@(0, 1)") \
                       .replace("iron-plate @w", "iron-plate @(0, 4, w)")
        _flat, r = routed(tight)
        lines = " ".join(ln for ln in r.lines if ln.startswith("port"))
        self.assertIn("rib.iron", lines)
        self.assertIn("rib/g/m0", lines)


# 2.0.40: a sealed Outer holds a sealed rib; Outer's own net `through` runs from its west port to a
# chest east of the rib, so the short way is straight across the rib's frame.
NESTED = """
module GearRib box (0,0) (15,9) {
  port iron : in iron-plate @w
  port gear : out iron-gear-wheel @e
  g = AsmRow<n=1, recipe=iron-gear-wheel> @(2, 1)
  net fe: iron -> g
  net g: g -> gear
}
module Outer box (0,0) (59,29) {
  port iron : in iron-plate @w
  port gear : out iron-gear-wheel @e
  rib = GearRib @(20, 10)
  box = Chest<provider, limit=8> @(50, 14)
  feedo = Chest<requester, item=iron-plate, rate=1> @(4, 14)
  net through: iron -> box
  net fr: feedo -> rib.iron
  net go: rib.gear -> gear
}
feed = Chest<requester, item=iron-plate, rate=4> @(0, 14)
sink = Chest<provider> @(80, 14)
o = Outer @(10, 0)
net fo: feed -> o.iron
net so: o.gear -> sink
"""


class FixesTest(unittest.TestCase):
    """2.0.40: the quick fixes of the plan review (assessment-20261025\\PLAN-GLOBAL.md)."""

    def test_a_parent_net_routes_around_a_sealed_child(self):
        # SPEC U1: the child's frame a parent net keeps out of is the hull the child laid in this
        # build (route.settle_hull), on a first build as on any other; its tiles, not its box
        flat, r = routed(NESTED)
        self.assertEqual(r.failed, {})
        hull = expand.frame_shape_of(flat, r.layout, "o/rib", CAT)
        across = [k for k, e in r.layout.entities.items() if e.attrs.get("net") == "o/through"
                  and any(t in hull for t in centres.tiles_of(CAT, e))]
        self.assertEqual(across, [])
        self.assertEqual([ln for ln in r.lines if ln.startswith(("crosses-frame", "FRAME"))], [])

    def test_size_alone_seals_a_module(self):
        text = """
module Plot box (0,0) (19,9) {
  c = Chest<requester, item=iron-plate, rate=1> @(1, 1)
  a = Assembler<recipe=iron-gear-wheel> @(9, 2)
  b = Chest<provider> @(16, 1)
  net fe: c -> a
  net g: a -> b
}
p = Plot @(10, 10)
"""
        flat = flat_of(text)
        self.assertIn("p", flat.sealed)
        with self.assertRaises(Exception) as cm:
            flat_of(text + "box = Chest<provider> @(0, 0)\nnet x: p.a -> box\n")
        self.assertIn("sealed", str(cm.exception))
        _flat, r = routed(text)
        self.assertEqual(r.failed, {})
        self.assertEqual([ln for ln in r.lines if ln.startswith(("crosses-frame", "FRAME"))], [])

    def test_a_module_without_size_or_ports_stays_transparent(self):
        self.assertEqual(flat_of(PLAIN).sealed, set())

    def test_contents_past_the_declared_size_is_a_frame_line(self):
        short = DESIGN.replace("box (0,0) (15,9)", "box (0,0) (15,5)")
        _flat, r = routed(short)
        lines = [ln for ln in r.lines if ln.startswith("FRAME")]
        self.assertTrue(lines)
        self.assertIn("sealed module rib", lines[0])


if __name__ == "__main__":
    unittest.main()
