"""Hierarchical routing driven by the make script (B9, S2, J7; router pass 44, card 0021).

The owner: the script routes a module alone, pastes that layout at each copy and routes the top
level; where a module's inside already stands, the outside part of a joined net ends at the
module's port and meets the inside there, and the net stays one joined net for the judge.

The test design: a module ``Gear`` (an assembler making gears) with an input port and an output
port on its box's edges; N copies stacked, the last turned half round (G26); a chest feeding
each copy's input and a chest taking each copy's output. Each copy's nets are parts of joined
nets with the top level's (J7), inputs and outputs both. Compiled flat and compiled by script (the
module routed once with ``fk.api.route_module``, pasted at every copy with
``fk.api.place_routes``, the top level routed), the verdicts agree, every inside piece of every
copy is the pasted one, and the outer legs end at the port cells. No game.
"""
import os
import tempfile
import unittest

from fk import api, force
from fk.corpus.rounds import ROUNDS

MODULE = "Gear"
HEAD = '''
import Assembler, Chest from "machines.fk"
module Src<item> box (0, 0) (0, 0) {
  c = Chest @(0, 0)
  port take: out $item @cells (0, 0)
}
module Dst<item> box (0, 0) (0, 0) {
  c = Chest @(0, 0)
  port fill: in $item @cells (0, 0)
}
module Gear box (0, 0) (14, 6) {
  a0 = Assembler<entity=assembling-machine-1, recipe=iron-gear-wheel> @(3, 3)
  a1 = Assembler<entity=assembling-machine-1, recipe=iron-gear-wheel> @(7, 3)
  a2 = Assembler<entity=assembling-machine-1, recipe=iron-gear-wheel> @(11, 3)
  port i: in iron-plate @(0, 3, w)
  port o: out iron-gear-wheel @(14, 3, e)
  net p: i -> a0.feed, a1.feed, a2.feed
  net g: a0.take, a1.take, a2.take -> o
}
'''


def source(n):
    """The design with ``n`` copies of ``Gear``, the last turned half round."""
    rows = [f"box (0, 0) (28, {9 * n + 3})"]
    for k in range(n):
        y = 1 + 9 * k
        if k == n - 1:
            # turned half round: its box stands on x 6..20, y y..y+6, its input on the east
            rows += [f"c{k} = Gear @(20, {y + 6}, rot 2)",
                     f"s{k} = Src<item=iron-plate> @(26, {y + 3})",
                     f"d{k} = Dst<item=iron-gear-wheel> @(1, {y + 3})"]
        else:
            rows += [f"c{k} = Gear @(6, {y})",
                     f"s{k} = Src<item=iron-plate> @(1, {y + 3})",
                     f"d{k} = Dst<item=iron-gear-wheel> @(26, {y + 3})"]
        rows += [f"net in{k}: s{k}.take -> c{k}.i", f"net out{k}: c{k}.o -> d{k}.fill"]
    return HEAD + "\n".join(rows) + "\n"


def copy_paths(d):
    return sorted(p for p, i in d.instances.items() if i.of == MODULE)


def setUpModule():
    force.force("none")


def tearDownModule():
    force.clear()


def _write(n):
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, "h.fk")
    with open(p, "w", encoding="utf-8") as f:
        f.write(source(n))
    return p


def by_script(p, d, t, o):
    inner = api.route_module(p, MODULE, options=o)
    base = d.layout
    for c in copy_paths(d):
        base = api.place_routes(base, inner.layout, d, c)
    p = api.plan_routes(d, base, t, options=o)
    return inner, base, api.route(d, p.layout, t, options=o, plan=p)


def area_cells(d, path):
    a = d.instances[path].area.in_(d.root)
    x0, y0, x1, y1 = a.tuple(d.root)
    return {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}


class Hierarchy(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.o = ROUNDS[1]
        cls.p = _write(3)
        cls.d = api.elaborate(cls.p)
        cls.t = api.asks(cls.d)
        cls.flat = api.route(cls.d, cls.d.layout, cls.t, options=cls.o)
        cls.jf = api.judge(cls.d, cls.flat.layout, cls.t, routed=cls.flat, options=cls.o)
        cls.inner, cls.base, cls.r = by_script(cls.p, cls.d, cls.t, cls.o)
        cls.j = api.judge(cls.d, cls.r.layout, cls.t, routed=cls.r, options=cls.o)

    def test_B9_the_module_alone_has_its_ports_as_ends_and_is_complete(self):
        md = api.elaborate(self.p, module=MODULE)
        self.assertEqual(md.area.tuple(md.root), (0, 0, 14, 6))
        self.assertIn(".i", md.ports)
        self.assertIn(".o", md.ports)
        j = api.judge(md, self.inner.layout, api.asks(md))
        self.assertTrue(j.verdict.complete, j.lines)

    def test_B9_J7_flat_and_by_script_agree_complete(self):
        self.assertTrue(self.jf.verdict.complete, self.jf.lines)
        self.assertTrue(self.j.verdict.complete, self.j.lines)
        self.assertEqual({n.net for n in self.j.nets}, {n.net for n in self.jf.nets})

    def test_B9_G26_pasted_pieces_are_named_by_the_outer_groups(self):
        pasted = set(self.base.entities) - set(self.d.layout.entities)
        self.assertTrue(pasted)
        groups = {self.base.entities[k].owner[1:] for k in pasted}
        # the copies' parts are joined with the top's nets: in0.., out0.. (J7)
        self.assertTrue(groups <= {n.joined or n.path for n in self.d.nets.values()}, groups)

    def test_B9_S2_every_inside_piece_is_the_pasted_one(self):
        pasted = set(self.base.entities) - set(self.d.layout.entities)
        fin = self.r.layout.entities
        self.assertEqual([k for k in pasted if fin.get(k) != self.base.entities[k]], [])
        for c in copy_paths(self.d):
            box = area_cells(self.d, c)
            placed = [k for k, e in fin.items() if k.startswith("~") and k not in pasted
                    and self.r.layout.xy(e) in box]
            self.assertEqual(placed, [], c)
        rows = [r for r in self.r.routes if "stands and is kept" in r.reason]
        self.assertEqual(len(rows), 2 * len(copy_paths(self.d)), self.r.lines)

    def test_B9_the_outer_legs_end_at_the_port_cells(self):
        lay = self.r.layout
        for c in copy_paths(self.d):
            for port in ("i", "o"):
                (x, y), side = self.d.ports[f"{c}.{port}"].edge.in_(self.d.root).at(self.d.root)
                from fk.geom import cells as C
                dx, dy = C.side_step(side)
                out = (x + dx, y + dy)
                at = [e for k, e in lay.entities.items() if k.startswith("~")
                      and lay.xy(e) == out]
                self.assertTrue(at, (c, port, out))

    def test_B9_S2_an_inside_part_taken_apart_is_placed_again_and_says_so(self):
        # a pasted piece of c0's input part taken out: that part is not carried; the finding
        # names the module and what is missing, and the part is placed again
        pasted = sorted(k for k in set(self.base.entities) - set(self.d.layout.entities)
                        if "/c0." in k and "inserter" not in self.base.entities[k].name)
        base = self.base.with_entities(remove=[pasted[0]])
        p = api.plan_routes(self.d, base, self.t, options=self.o)
        r = api.route(self.d, p.layout, self.t, options=self.o, plan=p)
        f = [x for x in r.findings if x.code == "inside-not-carried"]
        self.assertTrue(f, r.lines)
        self.assertEqual(f[0].where, "c0")
        j = api.judge(self.d, r.layout, self.t, routed=r, options=self.o)
        self.assertTrue(j.verdict.complete, j.lines)


if __name__ == "__main__":
    unittest.main()
