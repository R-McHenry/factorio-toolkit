"""The review of 5.0, empirical[3]: nets that failed on mid-size designs main routes whole. Two
fuzz designs (the review's f4 set, seed 4) that main (971f768) routes 8 of 8 and this branch
left one net unrouted at d14133c, each by its own cause."""
import unittest

from fkcore import connect, route
from tests.test_stacks import CAT, flat_of, routed

#: z4_3: n7's first leg met x_pipe with a long hand picking a tile before the leg's end; the belt
#: past the pickup stayed in the tree as stem, so the tree's last belt ran south into it and
#: m11's leg side-loaded onto it from the east. Laid without that tail the belt points east,
#: head-on into m11's underground: "its route does not connect 1 driver->consumer pairs"
Z4_3 = """m1 = Assembler<recipe=copper-cable> @(5, 36)
m2 = Assembler<recipe=electronic-circuit> @(0, 10)
m3 = Assembler<recipe=electronic-circuit> @(15, 1)
m4 = Assembler<recipe=inserter> @(26, 15)
m5 = Assembler<recipe=inserter> @(16, 25)
m6 = Assembler<recipe=iron-gear-wheel> @(10, 1)
m7 = Assembler<recipe=iron-gear-wheel> @(20, 16)
m8 = Assembler<recipe=iron-gear-wheel> @(1, 6)
m9 = Assembler<recipe=pipe> @(5, 21)
m10 = Assembler<recipe=pipe> @(0, 15)
m11 = Assembler<recipe=pipe> @(15, 11)
m12 = Assembler<recipe=transport-belt> @(0, 20)
s_copper = Chest<requester, item=copper-plate, rate=2/s> @(10, 6)
s_iron = Chest<requester, item=iron-plate, rate=4/s> @(20, 20)
x_transp = Chest<provider> @(10, 26)
x_pipe = Chest<provider> @(10, 21)
x_insert = Chest<provider> @(11, 10)
x_electr = Chest<provider> @(26, 10)
x_copper = Chest<provider> @(16, 31)
net n1: s_copper -> m1
net n2: s_iron -> m2, m3, m4, m5, m6, m7, m8, m9, m10, m11, m12
net n3: m1 -> m2, m3, x_copper
net n4: m2, m3 -> m4, m5, x_electr
net n5: m4, m5 -> x_insert
net n6: m6, m7, m8 -> m4, m5, m12
net n7: m9, m10, m11 -> x_pipe
net n8: m12 -> x_transp
"""

#: z4_5: n4's first driver m3 met m7 at its own drop, so the stem (the states upstream of every
#: consumer, where a later driver joins) was that one belt, walled in by the two machines'
#: hands: "m4/m0 cannot reach the net; m5/m0 cannot reach the net"
Z4_5 = """m1 = Assembler<recipe=copper-cable> @(18, 6)
m2 = Assembler<recipe=copper-cable> @(1, 42)
m3 = Assembler<recipe=electronic-circuit> @(8, 2)
m4 = Assembler<recipe=electronic-circuit> @(6, 14)
m5 = Assembler<recipe=electronic-circuit> @(19, 14)
m6 = Assembler<recipe=inserter> @(25, 25)
m7 = Assembler<recipe=inserter> @(12, 0)
m8 = Assembler<recipe=iron-gear-wheel> @(20, 18)
m9 = Assembler<recipe=iron-gear-wheel> @(7, 38)
m10 = Assembler<recipe=pipe> @(2, 32)
m11 = Assembler<recipe=pipe> @(14, 30)
m12 = Assembler<recipe=pipe> @(0, 24)
m13 = Assembler<recipe=transport-belt> @(26, 0)
s_copper = Chest<requester, item=copper-plate, rate=8/s> @(25, 44)
s_iron = Chest<requester, item=iron-plate, rate=1/s> @(18, 44)
x_transp = Chest<provider> @(1, 36)
x_pipe = Chest<provider> @(20, 2)
x_insert = Chest<provider> @(6, 6)
net n1: s_copper -> m1, m2
net n2: s_iron -> m3, m4, m5, m6, m7, m8, m9, m10, m11, m12, m13
net n3: m1, m2 -> m3, m4, m5
net n4: m3, m4, m5 -> m6, m7
net n5: m6, m7 -> x_insert
net n6: m8, m9 -> m6, m7, m13
net n7: m10, m11, m12 -> x_pipe
net n8: m13 -> x_transp
"""


class MainRoutesThem(unittest.TestCase):
    def whole(self, text):
        flat = flat_of(text)
        r = routed(flat)
        self.assertEqual(r.failed, {})
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat), route._ports(flat))
        self.assertEqual(sorted(n for n, x in rep.nets.items() if x.status != "connected"), [])
        return r

    def test_a_tap_met_before_the_legs_end_leaves_no_tail_in_the_tree(self):
        self.whole(Z4_3)

    def test_a_driver_that_reaches_no_stem_leads(self):
        self.whole(Z4_5)


if __name__ == "__main__":
    unittest.main()
