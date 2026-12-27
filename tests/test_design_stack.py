"""Stacks: COUNT instances of one module in a line, the step from the mating (M21, M22).

Cells are written inline in the new language; each test elaborates a small design and reads the
cells' origins in the design's own system.
"""
import os
import tempfile
import unittest

from fk.design import elaborate
from fk.design import model as M
from fk.design import stack as stackmod
from fk.facts.catalog import Catalog
from tests._marks import xfail

_CAT = []


def cat():
    if not _CAT:
        _CAT.append(Catalog.load())
    return _CAT[0]


def compile(src, params=None):
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "t.fk")
        with open(p, "w", encoding="utf-8") as f:
            f.write(src)
        return elaborate(p, params, catalog=cat())


def origin(d, path):
    """An instance's origin and turn in the design's system."""
    t = d.root.find(f"{d.root.name}/{path}").to_world()
    return (t.x, t.y, t.rot)


def cells_of(d, stack):
    return sorted((p for p in d.instances if p.startswith(stack + "/") and p.count("/") == 1),
                  key=lambda p: int(p.split("/")[1]))


def found(d, code):
    return [f for f in d.findings if f.code == code]


# One pair of mating ports: plates enter on the west edge and leave four cells east.
ROW = '''
module C<item = iron-plate> box (-1, 0) (2, 0) {
  port i: in $item @(-1, 0, w)
  port o: out $item @(2, 0, e)
  port side: out coal @(0, 0, s)
}
'''

# Two pairs that run against each other: plates east on row 0, copper west on row 1.
COUNTER = '''
module C box (0, 0) (2, 1) {
  port a_in: in iron-plate @(0, 0, w)
  port a_out: out iron-plate @(2, 0, e)
  port b_in: in copper-plate @(2, 1, e)
  port b_out: out copper-plate @(0, 1, w)
}
'''


class Step(unittest.TestCase):
    """M21: the step between cells follows from the mating."""

    def test_M21_step_follows_from_the_mating(self):
        """M21: the next cell stands where its in port meets this cell's out port."""
        d = compile(ROW + "s = Stack<cell=C, n=3> @(10, 5)\n")
        self.assertEqual([origin(d, p) for p in cells_of(d, "s")],
                         [(10, 5, 0), (14, 5, 0), (18, 5, 0)])
        self.assertFalse(found(d, "stack"))

    def test_M21_step_follows_from_the_mating_and_from_nothing_else(self):
        """M21: the step comes from the mating ports alone, not from the cell's area; it may be diagonal."""
        d = compile('''
module D box (0, 0) (5, 5) {
  port i: in coal @(0, 0, n)
  port o: out coal @(1, 2, s)
}
s = Stack<cell=D, n=3> @(0, 0)
''')
        # next cell's (0, 0) north edge on this cell's (1, 2) south edge: (1, 3)
        self.assertEqual([origin(d, p)[:2] for p in cells_of(d, "s")], [(0, 0), (1, 3), (2, 6)])

    def test_M21_mated_pairs_become_nets_from_one_cell_to_the_next(self):
        """M21: each mated pair meets when one cell stands after another: cell k's out drives cell k+1's in."""
        d = compile(ROW + "s = Stack<cell=C, n=3> @(0, 0)\n")
        mates = sorted(n for n in d.nets if n.startswith("s/mate"))
        self.assertEqual(len(mates), 2)
        pairs = {tuple((c.port, c.role) for c in d.nets[n].connections) for n in mates}
        self.assertEqual(pairs, {(("s/0.o", M.DRIVER), ("s/1.i", M.CONSUMER)),
                                 (("s/1.o", M.DRIVER), ("s/2.i", M.CONSUMER))})
        for n in mates:                                  # G16: the two edges are one edge
            a, b = (d.resolved(c.port) for c in d.nets[n].connections)
            self.assertTrue(a.same(b))

    def test_M21_turned_stack_grows_from_its_origin_turned(self):
        """M21, G9: a Stack turned by rot r grows from its origin, turned."""
        d = compile(ROW + "s = Stack<cell=C, n=3> @(10, 5, rot 1)\n")
        self.assertEqual([origin(d, p) for p in cells_of(d, "s")],
                         [(10, 5, 1), (10, 9, 1), (10, 13, 1)])
        self.assertEqual(d.resolved("s/1.i").at(d.root), ((10, 8), "n"))

    def test_M21_parameters_reach_every_cell(self):
        """M21: a Stack's other parameters are the cell module's, given to every cell."""
        d = compile(ROW + "s = Stack<cell=C, n=2, item=copper-plate> @(0, 0)\n")
        for k in (0, 1):
            self.assertEqual(d.ports[f"s/{k}.i"].items, (("copper-plate",),))

    def test_M21_along_an_in_port_grows_upstream(self):
        """M21: along=<an in port> grows the Stack upstream, so the end items leave by stays put as COUNT rises."""
        ends = []
        for n in (2, 5):
            d = compile(ROW + f"s = Stack<cell=C, n={n}, along=i> @(10, 5)\n")
            self.assertEqual([origin(d, p)[:2] for p in cells_of(d, "s")],
                             [(10 - 4 * k, 5) for k in range(n)])
            ends.append(d.resolved("s/0.o").at(d.root))
            mate = d.nets["s/mate0.0"].connections
            self.assertEqual([(c.port, c.role) for c in mate],
                             [("s/1.o", M.DRIVER), ("s/0.i", M.CONSUMER)])
        self.assertEqual(ends[0], ends[1])

    def test_M21_along_an_out_port_grows_downstream(self):
        """M21: along=<an out port> grows the Stack the way its items flow."""
        d = compile(ROW + "s = Stack<cell=C, n=3, along=o> @(10, 5)\n")
        self.assertEqual([origin(d, p)[:2] for p in cells_of(d, "s")], [(10, 5), (14, 5), (18, 5)])

    def test_M21_along_a_port_that_does_not_mate_is_a_finding(self):
        """M21: along= names a mating port; any other name is reported with the mating ports."""
        d = compile(ROW + "s = Stack<cell=C, n=3, along=side> @(10, 5)\n")
        f = found(d, "stack")
        self.assertTrue(f)
        self.assertIn("i", f[0].text())
        self.assertEqual(cells_of(d, "s"), ["s/0"])

    def test_M21_pair_running_against_the_others_mates_backwards(self):
        """M21: a pair that runs against the others mates backwards: cell k+1's out meets cell k's in."""
        d = compile(COUNTER + "s = Stack<cell=C, n=3, along=a_out> @(0, 0)\n")
        self.assertEqual([origin(d, p)[:2] for p in cells_of(d, "s")], [(0, 0), (3, 0), (6, 0)])
        nets = {tuple((c.port, c.role) for c in n.connections)
                for p, n in d.nets.items() if p.startswith("s/mate")}
        self.assertIn((("s/0.a_out", M.DRIVER), ("s/1.a_in", M.CONSUMER)), nets)
        self.assertIn((("s/1.b_out", M.DRIVER), ("s/0.b_in", M.CONSUMER)), nets)
        self.assertIn((("s/2.b_out", M.DRIVER), ("s/1.b_in", M.CONSUMER)), nets)
        self.assertFalse(found(d, "stack"))

    def test_M21_lone_counterflow_pair_mates_backwards_without_along(self):
        """M21: the step follows from the mating; one pair running against the others mates backwards with no along=."""
        d = compile('''
module C box (0, 0) (2, 2) {
  port a_in: in iron-plate @(0, 0, w)
  port a_out: out iron-plate @(2, 0, e)
  port c_in: in coal @(0, 2, w)
  port c_out: out coal @(2, 2, e)
  port b_in: in copper-plate @(2, 1, e)
  port b_out: out copper-plate @(0, 1, w)
}
s = Stack<cell=C, n=3> @(0, 0)
''')
        self.assertFalse(found(d, "stack"))
        self.assertEqual([origin(d, p)[:2] for p in cells_of(d, "s")], [(0, 0), (3, 0), (6, 0)])

    def test_M21_pairs_giving_unrelated_steps_are_a_finding(self):
        """M21: pairs whose steps are neither the same nor opposite give no step, and say so."""
        d = compile('''
module C box (0, 0) (2, 2) {
  port a_in: in iron-plate @(0, 0, w)
  port a_out: out iron-plate @(2, 0, e)
  port b_in: in coal @(1, 0, n)
  port b_out: out coal @(1, 2, s)
}
s = Stack<cell=C, n=3, along=a_in> @(0, 0)
''')
        self.assertTrue(found(d, "stack"))
        self.assertEqual(cells_of(d, "s"), ["s/0"])

    def test_M21_opposite_steps_without_along_ask_for_along(self):
        """M21: two pairs giving opposite steps, with no along=, are reported with the advice to write along=."""
        d = compile(COUNTER + "s = Stack<cell=C, n=3> @(0, 0)\n")
        f = found(d, "stack")
        self.assertTrue(f)
        self.assertIn("along=", f[0].text())

    def test_M21_cell_with_no_mating_pair_is_a_finding_unless_alone(self):
        """M21: a Stack of two or more needs a mating pair; a Stack of one needs no mating."""
        lone = 'module L box (0, 0) (0, 0) {\n  port o: out coal @(0, 0, e)\n}\n'
        two = compile(lone + "s = Stack<cell=L, n=2> @(0, 0)\n")
        self.assertTrue(found(two, "stack"))
        one = compile(lone + "s = Stack<cell=L, n=1> @(0, 0)\n")
        self.assertFalse(found(one, "stack"))
        self.assertEqual(cells_of(one, "s"), ["s/0"])

    def test_M21_stack_of_none_stands_and_holds_nothing(self):
        """M21: a Stack of none stands and holds nothing."""
        d = compile(ROW + "s = Stack<cell=C, n=0> @(3, 3)\n")
        self.assertEqual(d.instances["s"].kind, M.STACK)
        self.assertEqual(dict(d.instances["s"].params)["n"], 0)
        self.assertEqual(cells_of(d, "s"), [])
        self.assertFalse(found(d, "stack"))
        self.assertFalse([p for p in d.ports if p.startswith("s/")])

    def test_M21_stack_takes_a_module_and_a_count(self):
        """M21: a Stack's cell is a module and its n a count; anything else is reported."""
        for top in ("s = Stack<cell=Nope, n=2> @(0, 0)\n", "s = Stack<cell=C, n=-1> @(0, 0)\n"):
            with self.subTest(top=top):
                d = compile(ROW + top)
                self.assertTrue(found(d, "stack"))
                self.assertNotIn("s", d.instances)

    def test_M3_M21_cell_paths_are_the_stack_path_and_index(self):
        """M3, M21: cell k of a Stack is <stack>/<k>, an instance of the cell module inside the Stack."""
        d = compile(ROW + "s = Stack<cell=C, n=2> @(0, 0)\n")
        self.assertEqual(d.instances["s"].of, "C")
        for k in (0, 1):
            i = d.instances[f"s/{k}"]
            self.assertEqual((i.kind, i.of, i.parent), (M.MODULE, "C", "s"))

    def test_M21_J7_mates_join_the_cells_own_nets_into_one(self):
        """M21, J7: the mates and the nets inside each cell are one net, named by the outermost."""
        d = compile('''
import Chest from "machines.fk"
module C box (-1, 0) (2, 0) {
  port i: in iron-plate @(-1, 0, w)
  port o: out iron-plate @(2, 0, e)
  net n: i -> o
}
s = Stack<cell=C, n=3> @(10, 0)
k = Chest @(30, 0)
net plates: s[-1].o -> k.fill
''')
        joined = {n.joined for p, n in d.nets.items()}
        self.assertEqual(joined, {"plates"})


class Indices(unittest.TestCase):
    """M22: a cell's other ports are named by index."""

    SRC = ROW + '''
import Chest from "machines.fk"
s = Stack<cell=C, n=3> @(0, 0)
k = Chest @(0, 9)
j = Chest @(9, 9)
NETS
'''

    def test_M22_cell_ports_by_index_last_and_every(self):
        """M22: s[k].p names cell k's port, s[-1].p the last cell's, s[*].p every cell's."""
        d = compile(self.SRC.replace("NETS", "net a: s[1].side -> k.fill\n"
                                           "net b: s[-1].side -> j.fill\n"
                                           "net c: s[*].side -> k.fill\n"))
        self.assertEqual(d.nets["a"].connections[0].port, "s/1.side")
        self.assertEqual(d.nets["b"].connections[0].port, "s/2.side")
        self.assertEqual([x.port for x in d.nets["c"].drivers()],
                         ["s/0.side", "s/1.side", "s/2.side"])

    def test_M21_M22_every_cell_of_a_stack_of_none_is_no_cell(self):
        """M21, M22: s[*].p on a Stack of none names no connection and is no finding."""
        d = compile(self.SRC.replace("n=3", "n=0").replace(
            "NETS", "net a: s[*].side, j.take -> k.fill\n"))
        self.assertFalse(found(d, "index"))
        self.assertEqual([x.port for x in d.nets["a"].connections], ["j.take", "k.fill"])

    def test_M22_index_past_the_last_cell_is_a_finding(self):
        """M22: an index that names no cell of the Stack is reported."""
        d = compile(self.SRC.replace("NETS", "net a: s[3].side -> k.fill\n"))
        self.assertTrue(found(d, "index"))
        self.assertEqual([x.port for x in d.nets["a"].connections], ["k.fill"])

    def test_M22_index_on_a_thing_that_is_no_stack_is_a_finding(self):
        """M22: an index names a cell of a Stack; on anything else it is reported."""
        d = compile(self.SRC.replace("NETS", "net a: k[0].take -> j.fill\n"))
        self.assertTrue(found(d, "index"))

    def test_M22_unmated_unnamed_port_is_a_warning(self):
        """M22: a cell port that neither mates nor is named by a net is a warning; a named one is not."""
        d = compile(self.SRC.replace("NETS", "net a: s[1].side -> k.fill\n"))
        warned = {f.where for f in found(d, "unmated")}
        self.assertTrue(all(f.warning for f in found(d, "unmated")))
        # one finding for each Stack and port name, with its cells' count and range
        self.assertEqual(warned, {"s[0,2].side", "s[0].i", "s[2].o"})
        side = next(f for f in found(d, "unmated") if f.where == "s[0,2].side")
        self.assertIn("2 of the 3 cells (0,2)", side.msg)

    def test_M22_open_ports_of_many_cells_are_one_finding(self):
        """M22: a Stack of many cells whose port no net names is one finding, not one a cell."""
        d = compile(self.SRC.replace("n=3", "n=12").replace("NETS", ""))
        side = [f for f in found(d, "unmated") if f.where.endswith(".side")]
        self.assertEqual([f.where for f in side], ["s[0..11].side"])
        self.assertIn("12 of the 12 cells", side[0].msg)

    def test_M22_index_names_cells(self):
        """M22: an index is k, -1 for the last, or * for every cell; anything past the ends raises."""
        self.assertEqual(stackmod.index(0, 3), (0,))
        self.assertEqual(stackmod.index(-1, 3), (2,))
        self.assertEqual(stackmod.index("*", 3), (0, 1, 2))
        self.assertEqual(stackmod.index("*", 0), ())
        for bad in (3, -4):
            with self.assertRaises(IndexError):
                stackmod.index(bad, 3)


if __name__ == "__main__":
    unittest.main()
