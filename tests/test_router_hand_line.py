"""A hand from the player's belt into a machine of the module (S3, M17, N1).

A module holds the player's belt from its edge port up past a turned machine with a fluid
input, and no inserter: the hand from that belt into the machine is the router's to lay. The
router laid the outside net's belt around the player's belt straight to the machine, so the
items never passed the port (corpus pass, chain-rfchain cells without their feeding inserter,
repro_hand_o). Now the group is cut at the port: the outside part ends at the player's belt, and
the inside part is a hand from the player's belt into the machine.
"""
import unittest

from tests._judgekit import asks, design, judge, route, standing


def setUpModule():
    from fk import force
    force.force("all")


def tearDownModule():
    from fk import force
    force.clear()


CRAFTER = "m: $entity 0,0 recipe=$recipe\n"
BELT = "transport-belt 9,3 N\ntransport-belt 9,2 N\ntransport-belt 9,1 N\ntransport-belt 9,0 N\n"

SRC = '''
box (0, 0) (10, 8)
module FluidChem<recipe, fluid> box (-1, -1) (1, 1) {
  m = Literal<file="crafter.ent", entity=chemical-plant, recipe=$recipe> @(0, 0)
  port feed: in @cells box (-1, -1) (1, 1)
  port take: out @cells box (-1, -1) (1, 1)
  port fin: in $fluid @(1, -1, n)
}
module Cell box (0, 0) (10, 3) {
  c = Literal<file="one.ent"> @(0, 0)
  u = FluidChem<recipe=plastic-bar, fluid=petroleum-gas> @(6, 1, rot 3)
  port f_in: in petroleum-gas @(3, 3, s)
  port coal_in: in coal | coal @(9, 3, s)
  net f: f_in -> u.fin
  net x: coal_in -> u.feed
}
port gas_in: in petroleum-gas @(3, 8, s) rate=20/s
port coal: in coal | coal @(9, 8, s) rate=1/s
e = Cell @(0, 0)
net gas: gas_in -> e.f_in
net cl: coal -> e.coal_in
'''


class HandFromThePlayersBelt(unittest.TestCase):

    def test_S3_M17_the_hand_from_the_players_belt_into_the_turned_machine_is_laid(self):
        from fk.corpus.rounds import ROUNDS
        d = design(SRC, files={"crafter.ent": CRAFTER, "one.ent": BELT}, head=False)
        t = asks(d)
        st = standing(d)
        for options in ROUNDS:
            r = route(d, st, t, options=options)
            j = judge(d, r.layout, t, routed=r, options=options)
            if j.verdict.complete:
                break
        self.assertTrue(j.verdict.complete, j.lines)
        node = r.layout.node
        mine = {e.piece.xy(node): e.name for e in r.layout.route_of("cl")
                if e.owned_by != "player"}
        hands = [xy for xy, n in mine.items() if "inserter" in n]
        # one hand between the player's belt (x=9) and the machine (x=5..7), beside the machine
        self.assertEqual(len(hands), 1, mine)
        self.assertEqual(hands[0][0], 8)
        self.assertIn(hands[0][1], (0, 1, 2))
        # the outside part ends at the player's belt: no belt of the route inside the module
        self.assertFalse([xy for xy, n in mine.items() if "belt" in n and xy[1] <= 3], mine)


if __name__ == "__main__":
    unittest.main()
