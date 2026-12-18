"""A module kind as a parameter (M37, M5, M8, M21, M11, M12, U1): ``u = $machine<recipe=$recipe>
@(6, 1, rot 3)`` is an instance whose module a parameter names. The value is a word, a module's
name, read as a kind in the file where the word is written; the named module's parameters and
ports are checked for each value."""
import os
import tempfile
import unittest

from fk.design.elaborate import elaborate
from fk.facts.catalog import Catalog
from fk.lang import parse
from fk.lang.parser import FkSyntaxError
from fk.lang.unparse import text_of

_CAT = []


def cat():
    if not _CAT:
        _CAT.append(Catalog.load())
    return _CAT[0]


def compile(files, top="design.fk"):
    with tempfile.TemporaryDirectory() as d:
        for name, body in files.items():
            with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                f.write(body)
        return elaborate(os.path.join(d, top), catalog=cat())


MACHINES = '''
module Gear<recipe> box (-1, -1) (1, 1) {
  m = Literal<file="ents/crafter.ent", entity=assembling-machine-2, recipe=$recipe> @(0, 0)
  port feed: in @cells box (-1, -1) (1, 1)
  port take: out @cells box (-1, -1) (1, 1)
}
module Chem<recipe> box (-1, -1) (1, 1) {
  m = Literal<file="ents/crafter.ent", entity=chemical-plant, recipe=$recipe> @(0, 0)
  port feed: in @cells box (-1, -1) (1, 1)
  port take: out @cells box (-1, -1) (1, 1)
  port fin: in @m.fluid2
}
'''
CELL = '''
module Cell<machine, recipe> box (-1, -1) (1, 3) {
  u = $machine<recipe=$recipe> @(0, 0, rot 1)
  port t: out @cells box (-1, -1) (1, 1)
  net o: u.take -> t
}
'''


def entities(d):
    return {k: (e.name, d.layout.xy(e), d.layout.dir(e), e.attrs)
            for k, e in d.layout.entities.items()}


def ports(d):
    r = d.root
    return {k: (p.kind, p.way, p.items, p.rate, p.machine, p.fluid,
                p.edge.in_(r).at(r) if p.edge is not None else None,
                sorted(p.cells.in_(r).cells(r)) if p.cells is not None else None)
            for k, p in d.ports.items()}


def nets(d):
    return {k: (n.joined, n.fluid, n.connections) for k, n in d.nets.items()}


def bad(d):
    return [f for f in d.findings if not f.warning]


class Parse(unittest.TestCase):
    """M37, M7, M4."""

    def test_M37_an_instance_kind_may_be_a_parameter(self):
        """M37: `u = $machine<...>` keeps `$machine` as its kind and prints back."""
        f = parse("u = $machine<recipe=$r> @(6, 1, rot 3)\n")
        self.assertEqual(f.top.body[0].kind, "$machine")
        self.assertEqual(text_of(f.top.body[0]), "u = $machine<recipe=$r> @(6, 1, rot 3)")

    def test_M37_M7_a_kind_line_names_a_kind_not_a_parameter(self):
        """M37, M7, M4: `kind K = $m<...>` is refused with the instance line to write."""
        with self.assertRaises(FkSyntaxError) as cm:
            parse("kind K = $m<recipe=x>\n")
        self.assertIn("$m<", cm.exception.advice)


class Elaborate(unittest.TestCase):
    """M37: the named module stands as if written by name."""

    def test_M37_the_same_as_written_by_name(self):
        """M37: `$machine` given Gear places and connects exactly what `Gear` written by name does."""
        by_param = compile({"design.fk": MACHINES + CELL +
                          "c = Cell<machine=Gear, recipe=iron-gear-wheel> @(0, 0)\n"})
        by_name = compile({"design.fk": MACHINES + CELL.replace("$machine", "Gear") +
                         "c = Cell<machine=Gear, recipe=iron-gear-wheel> @(0, 0)\n"})
        self.assertEqual(bad(by_param), [])
        self.assertEqual(entities(by_param), entities(by_name))
        self.assertEqual(ports(by_param), ports(by_name))
        self.assertEqual(nets(by_param), nets(by_name))
        self.assertEqual(by_param.instances["c/u"].of, "Gear")
        self.assertEqual({k: (i.kind, i.of, i.params) for k, i in by_param.instances.items()},
                         {k: (i.kind, i.of, i.params) for k, i in by_name.instances.items()})

    def test_M37_one_cell_two_machines(self):
        """M37: one cell module serves two machine modules, each checked for its own value."""
        d = compile({"design.fk": MACHINES + CELL +
                   "a = Cell<machine=Gear, recipe=iron-gear-wheel> @(0, 0)\n"
                   "b = Cell<machine=Chem, recipe=battery> @(10, 0)\n"})
        self.assertEqual(bad(d), [])
        self.assertEqual((d.instances["a/u"].of, d.instances["b/u"].of), ("Gear", "Chem"))
        self.assertEqual(d.layout.entities["b/u/m/m"].name, "chemical-plant")
        self.assertIn("b/u.fin", d.ports)
        self.assertNotIn("a/u.fin", d.ports)

    def test_M37_a_port_the_named_module_lacks(self):
        """M37: the cell names `u.fin`; for Gear, which has none, the finding names the module,
        the parameter that named it, and the ports it has."""
        cell = CELL.replace("net o: u.take -> t", "net o: u.take -> t\n  net f: u.fin -> t")
        d = compile({"design.fk": MACHINES + cell +
                   "a = Cell<machine=Gear, recipe=iron-gear-wheel> @(0, 0)\n"
                   "b = Cell<machine=Chem, recipe=battery> @(10, 0)\n"})
        f = [f for f in d.findings if f.code == "no-port"]
        self.assertEqual([x.where for x in f], ["a/u.fin"])
        self.assertIn("Gear", f[0].msg)
        self.assertIn("$machine", f[0].msg)
        self.assertIn("feed, take", f[0].advice)

    def test_M37_a_parameter_the_named_module_lacks(self):
        """M37: an argument the named module does not declare names the module and the parameter."""
        cell = CELL.replace("$machine<recipe=$recipe>", "$machine<recipe=$recipe, fluid=water>")
        d = compile({"design.fk": MACHINES + cell +
                   "a = Cell<machine=Gear, recipe=iron-gear-wheel> @(0, 0)\n"})
        f = [f for f in d.findings if f.code == "no-param"]
        self.assertEqual(len(f), 1)
        self.assertIn("Gear (the module $machine names) has no parameter fluid", f[0].msg)

    def test_M37_M11_a_parameter_with_no_value(self):
        """M37, M11: with no value the instance is left out and the parameter is named."""
        d = compile({"design.fk": MACHINES + CELL + "a = Cell<recipe=iron-gear-wheel> @(0, 0)\n"})
        self.assertNotIn("a/u", d.instances)
        self.assertTrue(any(f.code == "unset-param" and "machine" in f.msg for f in d.findings))

    def test_M37_M6_a_word_that_names_no_kind(self):
        """M37, M6: a value that is no module, kind, Stack or Literal is a finding with the word."""
        d = compile({"design.fk": MACHINES + CELL +
                   "a = Cell<machine=Furnace, recipe=iron-plate> @(0, 0)\n"
                   "b = Cell<machine=3, recipe=iron-plate> @(10, 0)\n"})
        f = {x.where: x.msg for x in d.findings if x.code == "no-kind"}
        self.assertIn("$machine is Furnace", f["a/u"])
        self.assertIn("$machine is 3", f["b/u"])

    def test_M37_M12_the_kind_is_reported_with_its_value(self):
        """M12, M37: the compile reports the kind a parameter came to."""
        d = compile({"design.fk": MACHINES + CELL +
                   "a = Cell<machine=Gear, recipe=iron-gear-wheel> @(0, 0)\n"})
        self.assertIn(("a/u kind", "$machine", "Gear"),
                      [(v.where, v.text, v.value) for v in d.values])

    def test_M37_U1_the_word_is_a_plain_parameter_value(self):
        """M37, U1: the parent keeps the word as a plain string among its parameters (and so in
        its content key); the instance's module is the one named."""
        d = compile({"design.fk": MACHINES + CELL +
                   "a = Cell<machine=Gear, recipe=iron-gear-wheel> @(0, 0)\n"})
        params = dict(d.instances["a"].params)
        self.assertIs(type(params["machine"]), str)
        self.assertEqual(params["machine"], "Gear")

    def test_M37_the_word_is_read_where_it_is_written(self):
        """M37: a cell in an imported file takes a machine of the importing file, which the cell's
        own file does not know: the word is read as a kind in the file it is written in."""
        files = {"cells.fk": CELL,
                 "design.fk": 'import Cell from "cells.fk"\n' + MACHINES +
                              "a = Cell<machine=Chem, recipe=battery> @(0, 0)\n"}
        d = compile(files)
        self.assertEqual(bad(d), [])
        self.assertEqual(d.instances["a/u"].of, "Chem")

    def test_M37_through_a_kind_line(self):
        """M7, M37: a kind line that fills `machine` passes the word on, read in its own file."""
        files = {"cells.fk": CELL + "kind ChemCell = Cell<machine=Chem2>\n" +
                 MACHINES.replace("module Chem<", "module Chem2<"),
                 "design.fk": 'import ChemCell from "cells.fk"\n'
                              "a = ChemCell<recipe=battery> @(0, 0)\n"}
        d = compile(files)
        self.assertEqual(bad(d), [])
        self.assertEqual(d.instances["a/u"].of, "Chem2")

    def test_M21_M37_a_stack_cell_named_in_another_file(self):
        """M21, M37: a Stack's `cell=` passed down from another file is read where it is written."""
        files = {"lines.fk": "module Line<cell> box (0, 0) (9, 9) {\n"
                             "  s = Stack<cell=$cell, n=1, recipe=iron-gear-wheel> @(1, 1)\n}\n",
                 "design.fk": 'import Line from "lines.fk"\n' + MACHINES +
                              "l = Line<cell=Gear> @(0, 0)\n"}
        d = compile(files)
        self.assertEqual(bad(d), [])
        self.assertEqual(d.instances["l/s/0"].of, "Gear")


if __name__ == "__main__":
    unittest.main()
