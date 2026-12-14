"""Y4, M22: a wire end names a Stack's cells by index, as a net's connection does."""
import os
import tempfile
import unittest

import fk.api as A

CELL = """module C box (0,0) (2,2) {
  c = Literal<file="i.ent"> @(0,0)
  port a: in iron-plate @(0,0,w)
  port b: out iron-plate @(2,0,e)
  port stock: wire h.circuit
  net p: a -> b
}
"""
ENT = "h: inserter 1,1\nb0: transport-belt 0,0 E\nb1: transport-belt 1,0 E\nb2: transport-belt 2,0 E\n"


def design(wires):
    d = tempfile.mkdtemp()
    for name, text in (("cell.fk", CELL), ("i.ent", ENT),
                       ("d.fk", 'import C from "cell.fk"\ns = Stack<cell=C, n=3> @(0,0)\n'
                                "a = C @(0,20)\n" + wires)):
        with open(os.path.join(d, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    return A.elaborate(os.path.join(d, "d.fk"))


class StackWireEnds(unittest.TestCase):

    def test_Y4_a_wire_end_names_one_cell_the_last_and_every_cell(self):
        d = design("wire one red: a.stock -> s[1].stock\n"
                   "wire last green: a.stock -> s[-1].stock\n")
        self.assertEqual([e.entity for e in d.wires["one"].readers], ["s/1/c/h"])
        self.assertEqual([e.entity for e in d.wires["last"].readers], ["s/2/c/h"])
        d = design("wire all red: a.stock -> s[*].stock\n")
        self.assertEqual([e.entity for e in d.wires["all"].readers],
                         ["s/0/c/h", "s/1/c/h", "s/2/c/h"])
        self.assertFalse([f for f in d.findings if f.code in ("wire-end", "index")])

    def test_Y4_an_index_past_the_stack_or_on_no_stack_is_a_finding(self):
        d = design("wire far red: a.stock -> s[5].stock\n")
        self.assertIn("index", [f.code for f in d.findings])
        d = design("wire no red: s[0].stock -> a[0].stock\n")
        self.assertIn(("index", "a"), [(f.code, f.where) for f in d.findings])


if __name__ == "__main__":
    unittest.main()
