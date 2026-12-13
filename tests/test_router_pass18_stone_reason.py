"""A lane pair whose one lane joins nets that meet only through its other lane says so (J2, F1;
router pass 18).

chain-purchain's stone: the top's stone net feeds both rail lines' rail makers on the left lane
of each maker's pair port ``stone | steel-plate``; each line's own steel comes in on the right
lane. Nets meeting at a port are one net (J7), so the group is one lane pair, and each line's
steel is owed to both rail makers: the carried router found no way from one sealed line's steel
to the other's maker and said only "does not connect 1 driver->consumer pairs". The reason now
names the pair it could not join and, from the crossing, why (``crossing._lane_apart``).
"""
import types
import unittest

from fk.router import crossing


def conn(port, role, *items):
    return types.SimpleNamespace(port=port, role=role, items=tuple(items))


def net(*conns):
    return types.SimpleNamespace(connections=tuple(conns))


LANES = {"L": frozenset({"stone"}), "R": frozenset({"steel-plate"})}


class LaneApart(unittest.TestCase):

    def design(self, lines=2):
        nets = {"stone": net(conn(".stone_in", "driver", "stone"),
                             *[conn(f"r{k}.stone_in", "consumer", "stone")
                               for k in range(1, lines + 1)])}
        for k in range(1, lines + 1):
            nets[f"r{k}/stone"] = net(conn(f"r{k}.stone_in", "driver", "stone"),
                                      conn(f"r{k}/rail.ab_in", "consumer", "stone", "steel-plate"))
            nets[f"r{k}/steel"] = net(conn(f"r{k}/st.pl_out", "driver", "steel-plate"),
                                      conn(f"r{k}/rail.ab_in", "consumer", "stone", "steel-plate"))
            nets[f"r{k}/rail/x"] = net(conn(f"r{k}/rail.ab_in", "driver", "stone", "steel-plate"),
                                       conn(f"r{k}/rail/u.feed", "consumer", "stone",
                                            "steel-plate"))
        return types.SimpleNamespace(nets=nets), types.SimpleNamespace(parts=tuple(nets))

    def test_J2_F1_two_lines_steel_is_two_nets_on_the_right_lane(self):
        """J2: the right lane's nets of two sealed lines meet only through the stone; the text names both."""
        d, g = self.design(2)
        text = crossing._lane_apart(d, g, LANES)
        self.assertIn("right lane (steel-plate) joins 2 nets", text)
        self.assertIn("r1/steel", text)
        self.assertIn("r2/steel", text)

    def test_J2_one_line_says_nothing(self):
        d, g = self.design(1)
        self.assertEqual(crossing._lane_apart(d, g, LANES), "")


if __name__ == "__main__":
    unittest.main()
