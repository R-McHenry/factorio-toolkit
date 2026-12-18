"""Every boxed port is cut, whatever stands inside (M14, M16; pass 57).

The owner: a boxed module is shut both ways (card 0032), and the outside "really should not care
whats inside a module". Before pass 57 a port where the module's own belt stood but did not
carry the inside part whole (here the belt stops short of the hand that feeds the chest) was left
uncut, and the net was placed whole across the box. Now the outside part ends at the connector, and
the inside part is routed inside the box from the module's own belt at the port (the inside part
reading its own side). No game.
"""
import unittest

from fk import force
from fk.corpus.rounds import ROUNDS
from tests._judgekit import asks, design, judge, route

SRC = '''
module Cell box (0, 0) (6, 2) {
  k = Literal<file="cell.ent"> @(0, 0)
  d = Dst<item=iron-plate> @(5, 1)
  port i: in iron-plate @(0, 1, w)
  net n: i -> d.fill
}
box (0, 0) (16, 8)
src = Src<item=iron-plate> @(1, 3)
c = Cell @(6, 2)
net top: src.take -> c.i rate=1/s
'''

FILES = {"cell.ent": "b: transport-belt 0,1 E\nh: fast-inserter 4,1 W\n"}


def setUpModule():
    force.force("none")


def tearDownModule():
    force.clear()


class CutEveryPort(unittest.TestCase):

    def test_M14_M16_the_outside_part_ends_at_the_port_and_places_nothing_inside(self):
        d = design(SRC, files=FILES)
        t = asks(d)
        o = ROUNDS[0]
        r = route(d, None, t, options=o)
        j = judge(d, r.layout, t, routed=r, options=o)
        self.assertTrue(j.verdict.complete, (j.lines, r.lines))
        inside = [k for k, e in r.layout.entities.items() if k.startswith("~top/")
                  and 6 <= r.layout.xy(e)[0] <= 12 and 2 <= r.layout.xy(e)[1] <= 4]
        # only the inside part's pieces stand in the box (keyed ``~top/p<k>.``)
        self.assertEqual([k for k in inside if not k.startswith("~top/p")], [], r.lines)


class FluidCut(unittest.TestCase):
    """A fluid group is cut at a boxed port as a belt group is (pass 57): the lubricant net's
    outside part ends at the module's port, a pipe on the cell outside it; its inside part runs
    from the port to the machine's box inside the module."""

    def test_M14_M16_a_fluid_net_is_cut_at_the_boxed_port(self):
        from tests import test_router_fluid_player as F
        force.force("all")
        try:
            _d, r, j = F.compile(F.CELL, "")
        finally:
            force.force("none")
        self.assertTrue(j.verdict.complete, j.lines)
        node = r.layout.node
        # the inside part's pieces are keyed ``~lube/p1.<piece>``
        outer = [e.piece.xy(node) for e in r.layout.route_of("lube")
                 if e.owned_by != "player" and "." not in e.key.rsplit("/", 1)[-1]]
        # the outside part places nothing in the module's box (rows 0 to 3)
        self.assertTrue(outer)
        self.assertTrue(all(y >= 4 for _x, y in outer), outer)


SEEDED = '''
module Cell box (0, 0) (6, 2) {
  s = Src<item=iron-plate> @(5, 1)
  port o: out iron-plate @(0, 1, w)
  net n: s.take -> o
}
box (0, 0) (20, 10)
dst = Dst<item=iron-plate> @(1, 7)
c = Cell @(10, 2)
net top: c.o -> dst.fill rate=1/s
'''


class Seeded(unittest.TestCase):
    """A seeded group is cut and shut as any other (S4, M14; pass 57). The player's seed of the
    joined net stands inside the module's box, on the inside part's ground: it goes to the search
    with the inside part, which grows from it; the outside part places nothing in the box. Before,
    the seed went with the group's name to the outside part and the net failed (a spill)."""

    def test_S4_M14_a_seed_inside_the_box_is_the_inside_parts(self):
        from fk.design.edit import seed
        from fk.router import standing as st
        from tests._judgekit import lay
        d = design(SEEDED)
        d = seed(d, "top", [lay(d.layout, ["s0 transport-belt 11,3 W"]).entities["s0"]])
        t = asks(d)
        o = ROUNDS[0]
        r = route(d, st.standing_layout(d, None), t, options=o)
        j = judge(d, r.layout, t, routed=r, options=o)
        self.assertTrue(j.verdict.complete, (j.lines, r.lines))
        node = r.layout.node
        seeds = [e for e in r.layout.route_of("top") if e.owned_by == "player"]
        self.assertEqual([e.piece.xy(node) for e in seeds], [(11, 3)])
        cells = [e.piece.xy(node) for e in r.layout.route_of("top")]
        self.assertEqual(len(cells), len(set(cells)), cells)      # nothing placed on the seed
        outer = [e.piece.xy(node) for e in r.layout.route_of("top")
                 if e.owned_by != "player" and "." not in e.key.rsplit("/", 1)[-1]]
        self.assertTrue(all(not (10 <= x <= 16 and 2 <= y <= 4) for x, y in outer), outer)


class PortTwice(unittest.TestCase):

    SRC = '''
module Two box (0, 0) (4, 4) {
  port a: in iron-plate @(0, 1, w)
  port a: in iron-plate @(0, AT, w)
}
box (0, 0) (10, 10)
t = Two @(3, 3)
u = Two @(3, 6)
'''

    def twice(self, at):
        d = design(self.SRC.replace("AT", at), head=False)
        return [f for f in d.findings if f.code == "port-twice"]

    def test_M16_a_port_written_at_two_places_is_an_error_naming_both(self):
        # card 0038: an error (not a warning), once for the module however many copies stand,
        # naming the line of each writing
        got = self.twice("3")
        self.assertEqual(len(got), 1, got)
        f = got[0]
        self.assertFalse(f.warning)
        self.assertEqual(f.line, 4)
        self.assertIn("first at line 3, again at line 4;", f.msg)

    def test_M16_a_port_written_twice_at_one_place_is_an_error_too(self):
        got = self.twice("1")
        self.assertEqual(len(got), 1, got)
        self.assertFalse(got[0].warning)


if __name__ == "__main__":
    unittest.main()
