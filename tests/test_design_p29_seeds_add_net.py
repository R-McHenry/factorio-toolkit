"""Gap pass 29, design edits: an underground seed that does not say its end is a finding
(S4, S3, J3); a net added by ``add_net`` at a port an inner net uses is joined with it and named
by it, as the same net written in source is (B12, J7); a design edit's findings reach the compile's
report (B10, B20)."""
import tempfile
import unittest

from fk.design import edit
from fk.design import model as M
from tests import _compilekit as K
from tests._judgekit import asks, design, judge, route


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


TWO = 'a = Src<item=iron-plate> @(0, 0)\nb = Dst<item=iron-plate> @(10, 0)\n' \
      'net n: a.take rate=1/s -> b.fill rate=1/s\n'


class UndergroundSeeds(unittest.TestCase):

    def test_S4_J3_a_seed_with_no_ug_is_a_finding_naming_it(self):
        """S4 J3: seeded by the call, an underground with no `ug=`, or with the blueprint's
        `type=input`, is a `seed-underground` finding naming the net, the piece and its cell;
        with `ug=in` / `ug=out` it is clean."""
        d = design(TWO)
        bad = edit.seed(d, "n", ["underground-belt 2,0 E", "underground-belt 5,0 E type=output"])
        f = [x for x in bad.findings if x.code == "seed-underground"]
        self.assertEqual([x.where for x in f], ["n", "n"])
        self.assertIn("2,0", f[0].msg)
        self.assertIn("no ug=", f[0].msg)
        self.assertIn("type=output", f[1].msg)
        self.assertIn("ug=in", f[0].advice)
        good = edit.seed(d, "n", ["underground-belt 2,0 E ug=in", "underground-belt 5,0 E ug=out"])
        self.assertEqual([x for x in good.findings if x.code == "seed-underground"], [])

    def test_S3_the_seed_stands_as_written(self):
        """S3: the toolkit picks no end for the seed: its attributes are what the player wrote."""
        d = edit.seed(design(TWO), "n", ["underground-belt 2,0 E"])
        self.assertNotIn("ug", dict(d.seeds[-1].attrs))

    def test_S4_a_seed_line_in_source_is_checked_the_same(self):
        """S4: a `seed` line in source with no `ug=` is the same finding at elaboration."""
        d = design(TWO + 'seed n: underground-belt 2,0 E\n')
        self.assertEqual([x.code for x in d.findings if x.code == "seed-underground"],
                         ["seed-underground"])

    def test_B10_a_seed_finding_reaches_the_compile_report(self):
        """B10 B20: under `fk compile`, the finding of the `seed` call (not a step) is in the
        compile's findings once, gathered when the design is next given to a step."""
        body = '''
from fk.api import *
force(research="none")
d = elaborate(SRC)
d = seed(d, "n", ["underground-belt 2,0 E"])
t = asks(d)
t2 = asks(d)
'''
        with tempfile.TemporaryDirectory() as tmp:
            res, lines = K.run(tmp, body)
        self.assertEqual([f.code for f in res.findings].count("seed-underground"), 1)
        self.assertIn("design edits: 1 findings", lines)


INNER = '''
module U box (0, 0) (3, 0) {
  k = Dst<item=iron-plate> @(3, 0)
  port i: in iron-plate @(0, 0, w)
  net n: i -> k.fill rate=1/s
}
a = Src<item=iron-plate> @(-6, 0)
u = U @(0, 0)
'''


class AddNetAtAnInnerPort(unittest.TestCase):

    def test_B12_J7_an_added_net_joins_the_inner_net_and_names_it(self):
        """B12 J7: `add_net` at a port the inner net `u/n` uses joins the two, named by the
        added net, as the net written in source is."""
        added = edit.add_net(design(INNER), "feed", ["a.take"], ["u.i"])
        written = design(INNER + 'net feed: a.take -> u.i\n')
        self.assertEqual(written.nets["u/n"].joined, "feed")
        self.assertEqual(added.nets["u/n"].joined, "feed")
        self.assertEqual(added.nets["feed"].joined, "feed")
        self.assertEqual({n: x.joined for n, x in added.nets.items()},
                         {n: x.joined for n, x in written.nets.items()})

    def test_B12_N6_a_connection_added_at_an_inner_port_joins_too(self):
        """B12 N6: `add_connection` of the inner port to a standing net joins them as well."""
        d = edit.add_net(design(INNER), "feed", ["a.take"], [])
        self.assertEqual(d.nets["u/n"].joined, "u/n")
        d = edit.add_connection(d, "feed", "u.i", M.CONSUMER)
        self.assertEqual(d.nets["u/n"].joined, "feed")

    def test_B12_the_added_net_routes_as_the_written_one(self):
        """B12: routed and judged, the added net is complete as the written one is."""
        for d in (edit.add_net(design(INNER), "feed", ["a.take"], ["u.i"]),
                  design(INNER + 'net feed: a.take -> u.i\n')):
            t = asks(d)
            r = route(d, table=t)
            j = judge(d, r.layout, t, routed=r)
            self.assertTrue(j.verdict.complete, j.lines)


if __name__ == "__main__":
    unittest.main()
