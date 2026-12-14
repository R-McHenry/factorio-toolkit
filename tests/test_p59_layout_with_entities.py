"""``Layout.with_entities`` keeps its results and is linear in the layout (L1; pass 59).

It made the set of keys to remove once per entity of the layout, so a big layout with many
keys removed took seconds (20000 entities, 10000 removed: 200 million set inserts, about
5 s here; now a few milliseconds).
"""
import time
import unittest

from fk.geom import Node
from fk.layout import Layout


def big(n):
    lay = Layout(name="t", node=Node("t"))
    return lay.with_entities(add=[lay.entity(f"a/b{i}", "transport-belt", i % 500, i // 500, 4,
                                             ()) for i in range(n)])


class WithEntities(unittest.TestCase):

    def test_L1_many_removed_from_many_is_fast_and_unchanged(self):
        n = 20000
        lay = big(n)
        remove = [f"a/b{i}" for i in range(0, n, 2)]
        add = [lay.entity("a/b1", "fast-transport-belt", 1, 0, 0, ()),
               lay.entity("a/new", "transport-belt", 0, 999, 0, ())]
        t0 = time.perf_counter()
        got = lay.with_entities(add=add, remove=remove)
        took = time.perf_counter() - t0
        self.assertLess(took, 1.0)
        gone = set(remove)
        want = {k: e for k, e in lay.entities.items() if k not in gone}
        for e in add:
            want[e.key] = e
        self.assertEqual(list(got.entities.items()), list(want.items()))

    def test_L1_a_key_removed_and_added_is_the_added_one(self):
        lay = big(3)
        e = lay.entity("a/b0", "splitter", 5, 5, 0, ())
        got = lay.with_entities(add=[e], remove=["a/b0", "a/b1"])
        self.assertEqual(list(got.entities), ["a/b2", "a/b0"])
        self.assertIs(got.entities["a/b0"], e)

    def test_L1_keys_to_remove_may_come_as_a_generator(self):
        lay = big(5)
        got = lay.with_entities(remove=(f"a/b{i}" for i in (1, 3)))
        self.assertEqual(list(got.entities), ["a/b0", "a/b2", "a/b4"])


if __name__ == "__main__":
    unittest.main()
