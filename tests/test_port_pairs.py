"""2.1.3: two nets into a cell's paired port (``f_in : in iron-ore | coal``), one per lane.

The runs fed SmelterPair's ``f_in`` and ChemCell's ``ea_in`` from two nets whose drivers were
module ports, and route failed: ``expand`` bound the one-item driver port to the pair itself, so
the route took it for a belt already paired. And the module's own ``lanes`` line is enough: two
nets meeting at a paired port share a belt without a top-level ``lanes`` line."""
import os
import shutil
import tempfile
import unittest

from fkcore import centres, connect, expand, route
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate_file

CAT = Catalog.load()
ROOT = os.path.join(os.path.dirname(__file__), "..")
CELLS = os.path.join(ROOT, "kickoff", "template", "game", "cells.fk")

BOXES = """
import SmelterPair from "cells.fk"
module OreBox box (0,0) (2,2) {
  port o_out : out iron-ore @(1, 2, s)
  c = Chest<requester, item=iron-ore, rate=2/s> @(1, 0)
  net o: c -> o_out
}
module CoalBox box (0,0) (2,2) {
  port c_out : out coal @(1, 2, s)
  c = Chest<requester, item=coal, rate=0.5/s> @(1, 0)
  net k: c -> c_out
}
col = Stack<cell=SmelterPair, n=6> @(10, 18)
box = Chest<provider> @(16, 30)
net p: col.pw_out, col.pe_out -> box
src = OreBox @(4, 0)
"""

CASES = {
    # the 10-31 run: a module port drives one lane, a chest the other, with a top-level pair
    "port_and_chest": BOXES + """
coal = Chest<requester, item=coal, rate=0.5/s> @(14, 2)
net ore_: src.o_out -> col.f_in
net fuel: coal -> col.f_in
lanes ore_ | fuel
""",
    # the same with no top-level lanes line: the port's own lanes pair them
    "no_lanes_line": BOXES + """
coal = Chest<requester, item=coal, rate=0.5/s> @(14, 2)
net ore_: src.o_out -> col.f_in
net fuel: coal -> col.f_in
""",
    # both lanes driven by module ports (eng.en_out and adv.ac_out into chem.ea_in)
    "two_ports": BOXES + """
cb = CoalBox @(16, 0)
net ore_: src.o_out -> col.f_in
net fuel: cb.c_out -> col.f_in
""",
}


_DIRS = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}


def _pair_joins_on_undergrounds(lay):
    """[underground keys] of a pair's route entered by a belt of one of its single nets (A's or
    B's last belt pointing into it): the join side-loaded onto an underground."""
    at = {(float(e.x), float(e.y)): e for e in lay.entities.values()}
    out = []
    for e in lay.entities.values():
        net = e.attrs.get("net", "")
        if "underground" not in e.name or e.attrs.get("ug") != "in" or "|" not in net:
            continue
        for d, (dx, dy) in _DIRS.items():
            o = at.get((float(e.x) - dx, float(e.y) - dy))
            if o is not None and "belt" in o.name and o.dir == d and o.attrs.get("net") != net:
                out.append(e.key)
    return out


class PortPairTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp(prefix="fkpairs-")
        shutil.copy(CELLS, cls.dir)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def flat(self, name):
        path = os.path.join(self.dir, f"{name}.fk")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(CASES[name])
        return elaborate_file(path, CAT)

    def test_each_routes_and_connects(self):
        for name in CASES:
            with self.subTest(case=name):
                flat = self.flat(name)
                self.assertEqual(flat.lane_of.get("ore_"), "ore_|fuel")
                lay = centres.enter(expand.expand_factory(flat, CAT)[0], CAT)
                r = route.route_layout(flat, lay, CAT)
                self.assertEqual(r.failed, {})
                rep = connect.connect(r.layout, CAT, connect.endpoints(flat), flat._port_edges)
                self.assertEqual({n for n, x in rep.nets.items() if x.status != "connected"},
                                 set())
                # 2.1.31: the join is a belt that runs straight on, never an underground side-
                # loaded from both sides (that drops a lane: the PU bay's copper into G1)
                self.assertEqual(_pair_joins_on_undergrounds(r.layout), [])

    def test_a_driver_port_binds_its_own_net(self):
        flat = self.flat("two_ports")
        _frag, binding = expand.fragment_of(flat, "src", CAT)
        self.assertEqual(binding["o_out!"], "ore_")

    def test_a_net_on_the_right_lane_alone_binds_the_far_port(self):
        # 2.1.31 (the PU bay): red circuits ride the left lane up a line and end there, the units
        # made along it leave on the right lane at its far end; the net that takes them names the
        # last cell's paired port, and it bound nothing (the lookup took the left item only)
        path = os.path.join(self.dir, "far.fk")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("""
module Cell box (0,0) (6,2) {
  port rp_in  : in  iron-plate | iron-gear-wheel @(0, 2, s)
  port rp_out : out iron-plate | iron-gear-wheel @(0, 0, n)
  stack rp_in -> rp_out
  a = Assembler<recipe=iron-gear-wheel> @(3, 1)
  net r items iron-plate: rp_in -> a, rp_out
  net g items iron-gear-wheel: rp_in, a -> rp_out
  lanes r | g
}
fe   = Chest<requester, item=iron-plate, rate=2/s> @(2, 14)
line = Stack<cell=Cell, n=2> @(4, 7)
box  = Chest<provider> @(4, 0)
net plates: fe -> line.rp_in
net gears items iron-gear-wheel: line.rp_out -> box
""")
        flat = elaborate_file(path, CAT)
        _frag, binding = expand.fragment_of(flat, "line/1", CAT)
        self.assertEqual(binding["rp_out!"], "gears")
        lay = centres.enter(expand.expand_factory(flat, CAT)[0], CAT)
        r = route.route_layout(flat, lay, CAT)
        # SPEC J2 (5.0.1, Rory 12-08: "put nets where they go"): the cell's gear assembler stands
        # where its hands reach only the plate lane; 5.0.0 laid it mixed, now the pair fails
        why = r.failed.get("line/0/r|line/0/g", "")
        self.assertIn("the lanes can't be kept", why)
        self.assertIn("line/0/a/m0", why)

    def test_one_net_of_both_items_is_no_pair(self):
        path = os.path.join(self.dir, "one.fk")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write('import SmelterPair from "cells.fk"\n'
                     'src = Chest<requester, item="iron-ore,coal", rate=1/s> @(10, 2)\n'
                     'col = Stack<cell=SmelterPair, n=2> @(10, 10)\n'
                     'net f: src -> col.f_in\n')
        self.assertNotIn("f", elaborate_file(path, CAT).lane_of)

    def test_a_feed_lands_on_its_lane_of_a_paired_port(self):
        """SPEC N4, J1 (5.0.2, Rory 12-08: "put nets where they go"): a plain net that feeds a
        paired port arrives on the lane the port declares its items on. Here its driver's
        one-item port puts them on both lanes, so the search side-loads them onto the left one;
        the lane trace finds nothing foreign (puchain's redc: 5.0.1 failed it, 5.0.0 laid it on
        both lanes)."""
        from fkcore import lanes
        path = os.path.join(self.dir, "feed.fk")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("""
module P box (0,0) (4,3) {
  port rp_in  : in  advanced-circuit | processing-unit @(2, 3, s)
  port rp_out : out advanced-circuit | processing-unit @(2, 0, n)
  stack rp_in -> rp_out
  net r items advanced-circuit: rp_in -> rp_out
  net p items processing-unit:  rp_in -> rp_out
  lanes r | p
}
module R box (0,0) (3,2) {
  port r_out : out advanced-circuit @(1, 0, n)
  c = Chest<infinity, item=advanced-circuit, rate=2/s> @(1, 2)
  net r items advanced-circuit: c -> r_out
}
red = R @(2, 20)
pu = Stack<cell=P, n=1> @(8, 6)
box = Chest<provider> @(10, 0)
net redc items advanced-circuit: red.r_out -> pu.rp_in
net out items advanced-circuit: pu.rp_out -> box
""")
        flat = elaborate_file(path, CAT)
        lay = centres.enter(expand.expand_factory(flat, CAT)[0], CAT)
        self.assertEqual({k: j.goal_lane for k, j in route.jobs(flat, lay, CAT).items()
                          if j.goal_lane}, {"redc": {((10, 10), 0): "L"}})
        r = route.route_layout(flat, lay, CAT)
        self.assertEqual(r.failed, {})
        self.assertIn("side-loads", next(ln for ln in r.lines if ln.startswith("routed    redc")))
        self.assertEqual(lanes.foreign_connections(r.layout, CAT, flat, flat._port_edges), {})

    def test_a_net_off_a_paired_port_takes_its_own_lane_alone(self):
        """SPEC J1, N4 (5.0.2, Rory 12-08: no end receives material it doesn't ask for): done
        starts at a paired out port (advanced circuits | processing units) and takes the units
        only. Its belt side-loads into an underground entrance whose closed side stops the
        circuits' lane (it backs up there, past its own net's last end); only the units reach
        the chest (puchain's done: 5.0.1 failed it, 5.0.0 ran both lanes into it)."""
        from fkcore import lanes, steps
        path = os.path.join(self.dir, "off.fk")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("""
module P box (0,0) (4,3) {
  port rp_in  : in  advanced-circuit | processing-unit @(2, 3, s)
  port rp_out : out advanced-circuit | processing-unit @(2, 0, n)
  stack rp_in -> rp_out
  net r items advanced-circuit: rp_in -> rp_out
  net p items processing-unit:  rp_in -> rp_out
  lanes r | p
}
a = Chest<infinity, item=advanced-circuit, rate=1/s> @(4, 20)
u = Chest<infinity, item=processing-unit, rate=1/s> @(14, 20)
pu = Stack<cell=P, n=1> @(8, 8)
box = Chest<provider> @(10, 0)
net feed_a items advanced-circuit: a -> pu.rp_in
net feed_u items processing-unit: u -> pu.rp_in
net done items processing-unit: pu.rp_out -> box
""")
        flat = elaborate_file(path, CAT)
        lay = centres.enter(expand.expand_factory(flat, CAT)[0], CAT)
        r = route.route_layout(flat, lay, CAT)
        self.assertEqual(r.failed, {})
        ugs = [e for k, e in r.layout.entities.items()
               if k.startswith("~done/") and e.name == "underground-belt"]
        self.assertEqual(len(ugs), 2)
        self.assertEqual(lanes.foreign_connections(r.layout, CAT, flat, flat._port_edges), {})
        self.assertTrue(steps.judge(flat, centres.leave(r.layout, CAT), CAT,
                                    steps.asks(flat, CAT)).verdict.complete)


if __name__ == "__main__":
    unittest.main()
