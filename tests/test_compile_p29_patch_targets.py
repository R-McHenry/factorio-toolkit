"""Gap pass 29, patches: one patch call over many targets is one step and one saved result;
each target that misses is named (B14, B15, B17, B20, S7)."""
import os
import tempfile
import unittest

from tests import _compilekit as K

#: route the tiny design, then patch every piece of the route in one call, with one target
#: that finds nothing
MANY = K.NOJUDGE + '''
tg = [(r.layout.xy(e), e.name) for k, e in sorted(r.layout.entities.items()) if k.startswith("~")]
tg.append(((50, 50), "transport-belt"))
p = patch(r.layout, d, "faster", module="", targets=tg, set={"note": "x"})
say(f"pieces {len(tg) - 1} missed {len(p.missed)} hit {p.hit}")
got = [e for e in p.layout.entities.values() if e.attr("patch") == "faster"]
say(f"patched {len(got)} notes {sorted({e.attr('note') for e in got})} "
    f"seeds {sorted({e.attr('seed') for e in got})}")
'''


class ManyTargets(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_B14_B17_one_call_many_targets_is_one_step(self):
        """B14 B17 B20: every piece of a route patched by one call: one `patch` step, the change
        made at every target that hit, each seeded (S7)."""
        res, lines = K.run(self.dir, MANY)
        self.assertEqual([s[0] for s in res.steps].count("patch"), 1)
        line = next(x for x in lines if x.startswith("pieces "))
        n = int(line.split()[1])
        self.assertGreater(n, 1)
        self.assertEqual(line, f"pieces {n} missed 1 hit False")
        self.assertIn(f"patched {n} notes ['x'] seeds ['1']", lines)

    def test_B15_each_miss_is_named_on_every_compile_saved_or_not(self):
        """B15: the target that misses is a `patch-miss` under the patch's name naming its cell,
        on the first compile and on the next, when the step's result is the saved one."""
        for k in range(2):
            res, lines = K.run(self.dir, MANY)
            miss = [f for f in res.findings if f.code == "patch-miss"]
            self.assertEqual([(f.where, "50,50" in f.msg) for f in miss], [("faster", True)], k)
            self.assertIn("patch faster: missed its target", lines)
        self.assertTrue(res.steps[[s[0] for s in res.steps].index("patch")][3])   # reused

    def test_B15_several_misses_are_counted(self):
        """B15: two targets missing: two findings, one line saying how many."""
        body = K.NOJUDGE + ('patch(r.layout, d, "two", module="", targets=[((50, 50), "inserter"), '
                            '((51, 50), "inserter")])\n')
        res, lines = K.run(self.dir, body)
        self.assertEqual(len([f for f in res.findings if f.code == "patch-miss"]), 2)
        self.assertIn("patch two: missed 2 of its targets", lines)

    def test_B16_a_patch_names_its_targets_one_way(self):
        """B16: both forms at once, neither, or a target that is not (cell, kind) is a misuse."""
        from fk.compile.patch import patch
        from fk.report import Misuse
        from tests._judgekit import design, cat
        d = design('a = Src<item=iron-plate> @(0, 0)\n')
        for kw in (dict(cell=(0, 0), expect="iron-chest", targets=[((0, 0), "iron-chest")]),
                   dict(), dict(cell=(0, 0)), dict(targets=[]), dict(targets=[(0, 0)])):
            with self.assertRaises(Misuse, msg=str(kw)):
                patch(d.layout, d, "p", module="", catalog=cat(), **kw)

    def test_B14_one_target_is_as_before(self):
        """B14: `cell=` and `expect=` still name one target."""
        from fk.compile.patch import patch
        from tests._judgekit import design, cat
        d = design('a = Src<item=iron-plate> @(0, 0)\n')
        p = patch(d.layout, d, "p", module="", cell=(0, 0), expect="iron-chest",
                  set={"bar": "3"}, catalog=cat())
        self.assertTrue(p.hit)
        self.assertEqual(p.missed, ())
        self.assertEqual([e.attr("bar") for e in p.layout.entities.values() if e.attr("patch")],
                         ["3"])


if __name__ == "__main__":
    unittest.main()
