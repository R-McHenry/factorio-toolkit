"""A merged input box: the connections of one fluid box are one box (game facts, G12, J1).

In 2.1.27 a chemical plant making plastic holds its one input fluid in one box with both of its
input connections (``Catalog.fluid_boxes``: one fluid on a side with several boxes holds them
all). A module's port names one of the two connections. The router fed the plant at the other
connection, and the judge asked for the port's own and said not connected (corpus pass,
mod-redmod, repro_gas_pair/one_cell.fk). Fluid entering at either connection fills the box, so the
router is right: the judge takes the machine's box as the end of a fluid port on the machine's
own edge, joined at any of its connections.
"""
import unittest

from tests._judgekit import asks, design, judge, lay, route, standing


def setUpModule():
    from fk import force
    force.force("all")


def tearDownModule():
    from fk import force
    force.clear()


CRAFTER = "m: $entity 0,0 recipe=$recipe\n"

CHEM = '''
box (0, 0) (23, 16)
module FluidChem<recipe, fluid> box (-1, -1) (1, 1) {
  m = Literal<file="crafter.ent", entity=chemical-plant, recipe=$recipe> @(0, 0)
  port fin: in $fluid @(1, -1, n)
}
'''

ONE_CELL = CHEM + '''
module PlasCell box (0, 0) (10, 7) {
  m1 = FluidChem<recipe=plastic-bar, fluid=petroleum-gas> @(6, 1, rot 3)
  m2 = FluidChem<recipe=plastic-bar, fluid=petroleum-gas> @(6, 5, rot 3)
  port gas_in: in petroleum-gas @(3, 7, s)
  net g: gas_in -> m1.fin, m2.fin
}
port gas_in: in petroleum-gas @(3, 16, s) rate=60/s
p1 = PlasCell @(0, 0)
net gas: gas_in -> p1.gas_in
'''

#: one plant, its port at the west connection of its turned north side (4, 0) and a hand-placed
#: pipe at the other connection (4, 2), run down to the design's port
ONE = CHEM + '''
m = FluidChem<recipe=plastic-bar, fluid=petroleum-gas> @(6, 1, rot 3)
port gas_in: in petroleum-gas @(4, 16, s) rate=10/s
net gas: gas_in -> m.fin
'''


class MergedBox(unittest.TestCase):

    def test_G12_J1_the_router_and_the_judge_agree_on_a_merged_input_box(self):
        from fk.corpus.rounds import ROUNDS
        d = design(ONE_CELL, files={"crafter.ent": CRAFTER}, head=False)
        t = asks(d)
        st = standing(d)
        for options in ROUNDS:
            r = route(d, st, t, options=options)
            j = judge(d, r.layout, t, routed=r, options=options)
            if j.verdict.complete:
                break
        self.assertTrue(j.verdict.complete, j.lines)

    def test_J1_a_pipe_at_the_other_connection_of_the_box_joins_the_port(self):
        d = design(ONE, files={"crafter.ent": CRAFTER}, head=False)
        t = asks(d)
        base = standing(d)
        rows = [f"~gas/p{y} pipe 4,{y} net=gas" for y in range(2, 17)]
        j = judge(d, lay(base, rows), t)
        self.assertTrue(j.verdict.complete, j.lines)
        # and a pipe that joins neither connection does not
        rows = [f"~gas/p{y} pipe 3,{y} net=gas" for y in range(3, 17)]
        j = judge(d, lay(base, rows), t)
        self.assertFalse(j.verdict.complete, j.lines)


if __name__ == "__main__":
    unittest.main()
