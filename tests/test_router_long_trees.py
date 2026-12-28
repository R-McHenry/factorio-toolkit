"""A belt tree of thousands of tiles, and one that closes on itself, is summed up without a call per tile (S6)."""
import unittest

from fk.router.search import lanesearch as L


def walk(succ, carried, start):
    desc = {}
    for s, down in L._from_ends(succ, carried, start, desc):
        desc[s] = {s}.union(*(desc.get(c, ()) for c in down))
    return desc


class LongTrees(unittest.TestCase):
    def test_S6_a_belt_longer_than_the_call_stack(self):
        n = 5000
        got = [s for s, _d in L._from_ends({i: ("belt", i + 1) for i in range(n)}, {}, 0, {})]
        self.assertEqual(got, list(range(n, -1, -1)))

    def test_S6_a_loop_ends(self):
        got = walk({0: ("belt", 1), 1: ("belt", 2), 2: ("belt", 0)}, {}, 0)
        self.assertEqual(got[0], {0, 1, 2})

    def test_S6_splits_and_carry_hands_are_followed(self):
        got = walk({0: ("split", 0, 1, 2), 1: ("belt", 3)}, {2: [4]}, 0)
        self.assertEqual(got[0], {0, 1, 2, 3, 4})
        self.assertEqual(got[2], {2, 4})


if __name__ == "__main__":
    unittest.main()
