"""A fluid net into a machine the player already serves (S3, N5, M17).

Repros (corpus pass, chain-rfchain, mod-redmod, chain-pmchain, bay-rfbay):

- the turned assembler is fed items by the player's own inserter from the player's belt, and the
  lubricant net into it failed "no route: failed": the crossing took the player's belt that feeds
  the machine items for the fluid net's end;
- the player's pipe stands on the machine's input connection (and runs to the module's edge
  port): the router refused it, "every connection tile of its box is taken", instead of
  continuing the route from the player's pipe.
"""
import unittest

from fk.router.result import FAILED
from tests._judgekit import asks, design, judge, route, standing


def setUpModule():
    from fk import force
    force.force("all")


def tearDownModule():
    from fk import force
    force.clear()


CRAFTER = "m: $entity 0,0 recipe=$recipe\n"

ASM = '''
box (0, 0) (10, 8)
module FluidAsm<recipe, fluid> box (-1, -1) (1, 1) {
  m = Literal<file="crafter.ent", entity=assembling-machine-3, recipe=$recipe> @(0, 0)
  port feed: in @cells box (-1, -1) (1, 1)
  port take: out @cells box (-1, -1) (1, 1)
  port fin: in $fluid @(0, -1, n)
}
'''

#: the module's port on its south edge, the design's lubricant port straight below it
CELL = ASM + '''
module Cell box (0, 0) (10, 3) {
  c = Literal<file="one.ent"> @(0, 0)
  u = FluidAsm<recipe=electric-engine-unit, fluid=lubricant> @(6, 1, rot 3)
  port f_in: in lubricant @(3, 3, s)
  net f: f_in -> u.fin
}
port lube_in: in lubricant @(3, 8, s) rate=1/s
e = Cell @(0, 0)
net lube: lube_in -> e.f_in
'''

#: the machine and the player's pipes at the top level, no module port between
TOP = ASM + '''
c = Literal<file="one.ent"> @(0, 0)
u = FluidAsm<recipe=electric-engine-unit, fluid=lubricant> @(6, 1, rot 3)
port lube_in: in lubricant @(3, 8, s) rate=1/s
net lube: lube_in -> u.fin
'''

FED = "transport-belt 9,2 N\nfeed: inserter 8,2 E\n"
PIPES = "pipe 3,3\npipe 3,2\npipe 3,1\npipe 3,0\npipe 4,1\n"
BOTH = PIPES + FED


def whole(j, net="lube"):
    n = j.of(net)
    return n.routed and n.connected and n.met and not n.leaks


def compile(src, one):
    from fk.corpus.rounds import ROUNDS
    d = design(src, files={"crafter.ent": CRAFTER, "one.ent": one}, head=False)
    t = asks(d)
    st = standing(d)
    for options in ROUNDS:
        r = route(d, st, t, options=options)
        j = judge(d, r.layout, t, routed=r, options=options)
        if whole(j):
            break
    return d, r, j


def pieces(r, net="lube"):
    node = r.layout.node
    return {e.piece.xy(node): e.name for e in r.layout.route_of(net) if e.owned_by != "player"}


class FedByThePlayer(unittest.TestCase):
    """S3: the player's belt and inserter that feed the machine items are another net's."""

    def test_S3_N5_a_fluid_net_into_a_machine_the_players_inserter_feeds_is_routed(self):
        _d, r, j = compile(CELL, FED)
        rec = {x.net: x for x in r.routes}["lube"]
        self.assertNotEqual(rec.state, FAILED, rec.reason)
        self.assertTrue(whole(j), j.lines)
        self.assertFalse(any(xy == (9, 2) for xy in pieces(r)))


class PlayersPipeOnTheConnection(unittest.TestCase):
    """S3: the player's pipe on the box's connection tile is where the route continues from."""

    def test_S3_the_route_continues_from_the_players_pipe_at_the_modules_port(self):
        _d, r, j = compile(CELL, PIPES)
        rec = {x.net: x for x in r.routes}["lube"]
        self.assertNotEqual(rec.state, FAILED, rec.reason)
        self.assertNotIn("every connection tile", rec.reason or "")
        self.assertTrue(whole(j), j.lines)
        # the route joins the player's pipe column at the port: x=3 below the module
        got = pieces(r)
        self.assertTrue(got)
        self.assertTrue(all(x == 3 and y >= 4 for x, y in got), got)

    def test_S3_the_route_continues_from_the_players_pipe_with_no_port_between(self):
        _d, r, j = compile(TOP, "pipe 4,1\npipe 3,1\n")
        rec = {x.net: x for x in r.routes}["lube"]
        self.assertNotEqual(rec.state, FAILED, rec.reason)
        self.assertTrue(whole(j), j.lines)
        self.assertNotIn((4, 1), pieces(r))

    def test_S3_N5_pipes_and_the_feeding_inserter_together(self):
        _d, r, j = compile(CELL, BOTH)
        self.assertTrue(whole(j), j.lines)


if __name__ == "__main__":
    unittest.main()
