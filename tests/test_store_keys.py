"""The review's store and keys job (assessment-20261206, dispatch-store[0], [2], [3]): a compile
key holds what the unit judge reads (the rate model's asks of the unit's machines, the force's
hand sizes), and the failure memo's key holds the settings the net was searched under."""
import shutil
import tempfile
import unittest

from fkcore import avail, centres, expand, lang, route, settingwords
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate

CAT = Catalog.load()

MALL = """
module Mall box (0,0) (15,9) {
  port fe_in : in iron-plate @(0, 2, w)
  pa = Assembler<recipe=iron-chest> @(7, 3)
  box = Chest<provider> @(12, 3)
  net fe: fe_in -> pa
  net po: pa -> box
}
"""

GLASS_BODY = "".join(f"  p{i} = Chest<requester, item=iron-plate, rate=2/s> @(4, {4 + 2 * i})\n"
                     f"  c{i} = Chest<provider, rate=2/s> @(24, {4 + 2 * i})\n"
                     for i in range(10)) \
    + "  net plates: " + ", ".join(f"p{i}" for i in range(10)) + " -> " \
    + ", ".join(f"c{i}" for i in range(10)) + "\n"
GLASS = "module Glass box (0,0) (29,27) {\n" + GLASS_BODY + "}\nm = Glass @(0, 0)\n"


def _layout(src):
    f = lang.parse(src, "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    lay = centres.enter(expand.expand_factory(flat, CAT)[0], CAT)
    return flat, lay


def _hands(r, net):
    return sum(1 for e in r.layout.entities.values()
               if e.owner == f"~{net}" and "inserter" in e.name)


class StoreKeys(unittest.TestCase):
    def setUp(self):
        avail.install(None)
        self.dir = tempfile.mkdtemp(prefix="fkkeys-")

    def tearDown(self):
        avail.install(None)
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_units_asked_apart_are_no_twins(self):
        # dispatch-store[0]: two instances of one mall fed 3/s and 7/s keyed alike (one hand
        # option each, neither served by one long hand), so the 7/s one took the 3/s one's
        # routes as a twin, unclimbed, whichever sorted first
        src = MALL + """
a_src = Chest<requester, item=iron-plate, rate=3/s> @(0, 4)
a = Mall @(4, 2)
b_src = Chest<requester, item=iron-plate, rate=7/s> @(0, 24)
b = Mall @(4, 22)
net fa: a_src -> a.fe_in
net fb: b_src -> b.fe_in
"""
        flat, lay = _layout(src)
        r = route.route_layout(flat, lay, CAT)
        self.assertNotEqual(r.compiled["a"]["key"], r.compiled["b"]["key"])
        self.assertEqual(r.compiled["b"]["from"], "routed")
        alone = MALL + """
b_src = Chest<requester, item=iron-plate, rate=7/s> @(0, 24)
b = Mall @(4, 22)
net fb: b_src -> b.fe_in
"""
        flat2, lay2 = _layout(alone)
        r2 = route.route_layout(flat2, lay2, CAT)
        self.assertEqual(_hands(r, "b/fe"), _hands(r2, "b/fe"))

    def test_a_store_entry_at_another_hand_size_is_not_taken(self):
        # dispatch-store[0]: laid at a stack bonus (hand 3, one hand carries it), the unit was
        # handed from the store to a build at hand 1 with that one hand
        src = MALL + """
src = Chest<requester, item=iron-plate, rate=7/s> @(0, 4)
a = Mall @(4, 2)
net fa: src -> a.fe_in
"""
        flat, lay = _layout(src)
        r1 = route.route_layout(flat, lay, CAT, store=self.dir, hand_size=(3, 3))
        flat, lay = _layout(src)
        r2 = route.route_layout(flat, lay, CAT, store=self.dir, hand_size=(1, 1))
        flat, lay = _layout(src)
        r3 = route.route_layout(flat, lay, CAT, hand_size=(1, 1))
        self.assertNotEqual(r1.compiled["a"]["key"], r2.compiled["a"]["key"])
        self.assertNotEqual(r2.compiled["a"]["from"], "store")
        self.assertEqual(_hands(r2, "a/fe"), _hands(r3, "a/fe"))

    def _twice(self, words):
        out = []
        for _ in (1, 2):
            flat, lay = _layout(GLASS)
            out.append(route.route_layout(flat, lay, CAT, store=self.dir,
                                          net_settings=settingwords.resolve(flat, settingwords.parse(words))))
        self.assertEqual([r.compiled["m"]["from"] for r in out], ["routed", "store"])
        return out

    def test_a_failure_is_searched_again_under_wider_settings(self):
        # dispatch-store[3]: a chest walled on its four near tiles fails with `far off`; with
        # the default ladder the memo said "not searched again" though it routes
        src = """
p = Chest<requester, item=iron-plate, rate=1> @(2, 10)
c = Chest<provider> @(10, 10)
w1 = Chest<provider> @(9, 10)
w2 = Chest<provider> @(11, 10)
w3 = Chest<provider> @(10, 9)
w4 = Chest<provider> @(10, 11)
net fe: p -> c
"""

        def build(words, memo=None):
            flat, lay = _layout(src)
            return route.route_layout(flat, lay, CAT, memo=memo,
                                      net_settings=settingwords.resolve(flat, settingwords.parse(words)))
        r1 = build("far off")
        self.assertIn("fe", r1.failed)
        r2 = build("", r1.memo)
        self.assertNotIn("fe", r2.failed)
        r3 = build("far off", r1.memo)          # the same ladder: the memo stands
        self.assertIn("not searched again", r3.failed.get("fe", ""))

if __name__ == "__main__":
    unittest.main()
