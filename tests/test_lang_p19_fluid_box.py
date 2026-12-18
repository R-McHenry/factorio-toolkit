"""A port named by a machine's fluid box (M39, M16, M20, G9, G14): ``port fin: in @m.fluid2`` is
the pipe connection of the game's fluid box 2 of the entity ``m``, its cell and side read from the
game's data for the entity's place and turn. It elaborates to exactly the port written by hand as
its edge."""
import os
import tempfile
import unittest

from fk.design.elaborate import elaborate
from fk.facts.catalog import Catalog
from fk.lang import parse, syntax as S
from fk.lang.parser import FkSyntaxError
from fk.lang.unparse import text_of

_CAT = []


def cat():
    if not _CAT:
        _CAT.append(Catalog.load())
    return _CAT[0]


def compile(text, files=None):
    with tempfile.TemporaryDirectory() as d:
        for name, body in (files or {}).items():
            p = os.path.join(d, name)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                f.write(body)
        p = os.path.join(d, "design.fk")
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
        return elaborate(p, catalog=cat())


def port_view(d, path):
    """What a port is, in the design's own cells: everything but its name and line; its machine
    is named from inside its instance."""
    p = d.ports[path]
    edge = p.edge.in_(d.root).at(d.root) if p.edge is not None else None
    machine = p.machine[len(p.instance):] if p.machine else None
    return (p.kind, p.way, p.items, edge, p.side, p.lane, p.rate, machine, p.fluid)


TWINS = '''
module ByHand<recipe, fluid> box (-1, -1) (1, 1) {
  m = Literal<file="ents/crafter.ent", entity=chemical-plant, recipe=$recipe> @(0, 0)
  port a: in $fluid @(-1, -1, n)
  port b: in $fluid @(1, -1, n)
}
module ByBox<recipe> box (-1, -1) (1, 1) {
  m = Literal<file="ents/crafter.ent", entity=chemical-plant, recipe=$recipe> @(0, 0)
  port a: in @m.fluid1
  port b: in @m.fluid2
}
module AsmByHand<recipe, fluid> box (-1, -1) (1, 1) {
  m = Literal<file="ents/crafter.ent", entity=assembling-machine-3, recipe=$recipe> @(0, 0)
  port a: in $fluid @(0, -1, n)
}
module AsmByBox<recipe> box (-1, -1) (1, 1) {
  m = Literal<file="ents/crafter.ent", entity=assembling-machine-3, recipe=$recipe> @(0, 0)
  port a: in @m.fluid1
}
'''


class Parse(unittest.TestCase):
    """M39, M4: the form parses, prints back, and a wrong connector says what to write."""

    def test_M39_the_form_parses_and_prints_back(self):
        """M39: `@m.fluid2` is PortAt(fluid=("m", 2)); text_of gives the same line."""
        f = parse("module X box (0, 0) (2, 2) {\n  port fin: in @m.fluid2\n"
                  "  port o: out lubricant @m.fluid12 rate=2/s\n}\n")
        a, b = f.modules[0].body
        self.assertEqual(a.at, S.PortAt(fluid=("m", 2)))
        self.assertEqual((a.kind, a.items), ("edge", ()))
        self.assertEqual(b.at.fluid, ("m", 12))
        self.assertEqual(text_of(a), "port fin: in @m.fluid2")
        self.assertEqual(text_of(b), "port o: out lubricant @m.fluid12 rate=2/s")
        self.assertEqual(parse(text_of(f.modules[0])).modules[0].body, f.modules[0].body)

    def test_M39_M4_another_connector_is_refused_with_the_line_to_write(self):
        """M39, M4: `@m.inlet` is no fluid box; the refusal gives `@m.fluid1`."""
        for bad in ("@m.inlet", "@m.fluid0", "@m.fluid"):
            with self.assertRaises(FkSyntaxError) as cm:
                parse(f"module X box (0, 0) (2, 2) {{\n  port fin: in {bad}\n}}\n")
            self.assertIn("@m.fluid1", cm.exception.advice)

    def test_M39_a_side_still_reads_as_a_side(self):
        """G14: `@n`, `@wL` are unchanged; only `ENTITY.` begins a fluid box."""
        f = parse("module X box (0, 0) (2, 2) {\n  port a: in coal @n\n  port b: in coal @wL\n}\n")
        self.assertEqual([p.at for p in f.modules[0].body],
                         [S.PortAt("n", None), S.PortAt("w", "L")])


class SameAsByHand(unittest.TestCase):
    """M39, G9, G26: the box names the edge the hand-written port names, at every turn."""

    def test_M39_G9_chemical_plant_boxes_1_and_2_at_every_turn(self):
        """M39, G9: boxes 1 and 2 of a chemical plant are (-1,-1,n) and (1,-1,n), turned with the module."""
        lines = [TWINS]
        for r in range(4):
            lines.append(f"h{r} = ByHand<recipe=battery, fluid=sulfuric-acid> @({10 * r}, 0, rot {r})")
            lines.append(f"x{r} = ByBox<recipe=battery> @({10 * r}, 0, rot {r})")
        d = compile("\n".join(lines) + "\n")
        self.assertEqual([f for f in d.findings if not f.warning], [])
        for r in range(4):
            for p in ("a", "b"):
                self.assertEqual(port_view(d, f"h{r}.{p}"), port_view(d, f"x{r}.{p}"), (r, p))

    def test_M39_M20_the_fluid_and_the_ask_come_from_the_recipe(self):
        """M39, M20: written with no items, the port carries the fluid the recipe puts in its box,
        and asks what the machine takes of it."""
        d = compile(TWINS + "x = ByBox<recipe=battery> @(0, 0)\n"
                  "e = AsmByBox<recipe=electric-engine-unit> @(10, 0)\n"
                  "h = AsmByHand<recipe=electric-engine-unit, fluid=lubricant> @(10, 0)\n")
        self.assertEqual(d.ports["x.a"].items, (("sulfuric-acid",),))
        self.assertEqual(d.ports["x.b"].items, (("sulfuric-acid",),))
        self.assertTrue(d.ports["x.a"].fluid)
        self.assertGreater(d.ports["x.a"].rate, 0)
        self.assertEqual(d.ports["e.a"].items, (("lubricant",),))
        self.assertEqual(port_view(d, "e.a"), port_view(d, "h.a"))

    def test_M39_written_items_are_kept(self):
        """M39: items written on the port are the port's, as on any port."""
        d = compile('module M box (-1, -1) (1, 1) {\n'
                  '  m = Literal<file="ents/crafter.ent", entity=chemical-plant, recipe=battery> @(0, 0)\n'
                  '  port a: in water @m.fluid1\n}\nx = M @(0, 0)\n')
        self.assertEqual(d.ports["x.a"].items, (("water",),))

    def test_M39_the_entitys_own_turn_counts(self):
        """M39, G12: an entity turned inside its Literal turns its connections with it."""
        files = {"ents/east.ent": "m: chemical-plant 0,0 E recipe=battery\n"}
        d = compile('module M box (-1, -1) (1, 1) {\n'
                  '  m = Literal<file="ents/east.ent"> @(0, 0)\n'
                  '  port a: in @m.fluid2\n'
                  '  port h: in sulfuric-acid @(1, 1, e)\n}\nx = M @(0, 0)\n', files)
        self.assertEqual(port_view(d, "x.a"), port_view(d, "x.h"))

    def test_M39_the_library_machines_keep_their_edges(self):
        """M29, M39: ChemPlant, Refinery and Pumpjack name their pipe ports by box; the edges are
        the game's connections, as they were written by hand."""
        d = compile('import ChemPlant, Refinery, Pumpjack from "machines.fk"\n'
                  "c = ChemPlant<recipe=sulfuric-acid> @(0, 0, rot 1)\n"
                  "r = Refinery<recipe=advanced-oil-processing> @(10, 0)\n"
                  "p = Pumpjack @(20, 0, rot 2)\n")
        self.assertEqual(d.ports["c.in1"].edge.in_(d.root).at(d.root), ((1, -1), "e"))
        self.assertEqual(d.ports["c.out2"].items, (("sulfuric-acid",),))
        self.assertEqual(d.ports["r.in1"].items, (("water",),))
        self.assertEqual(d.ports["r.out3"].items, (("petroleum-gas",),))
        self.assertEqual(d.ports["r.out1"].edge.in_(d.root).at(d.root), ((8, -2), "n"))
        self.assertEqual(d.ports["p.out"].edge.in_(d.root).at(d.root), ((19, 1), "s"))
        # the pumpjack's pipe turns with it: the 2.1.27 read's per-direction positions (card 0034)
        d = compile('import Pumpjack from "machines.fk"\n'
                  + "".join(f"p{r} = Pumpjack @({10 * r}, 0, rot {r})\n" for r in range(4)))
        self.assertEqual([d.ports[f"p{r}.out"].edge.in_(d.root).at(d.root) for r in range(4)],
                         [((1, -1), "n"), ((11, 1), "e"), ((19, 1), "s"), ((29, -1), "w")])


class Refusals(unittest.TestCase):
    """M39, M4: what cannot be named by its box is a finding that gives the edges to write."""

    def codes(self, d):
        return [(f.code, f.where) for f in d.findings if not f.warning]

    def test_M39_no_such_box(self):
        """M39: box 5 of a chemical plant: the finding lists its four boxes."""
        d = compile(TWINS.replace("@m.fluid2", "@m.fluid5") + "x = ByBox<recipe=battery> @(0, 0)\n")
        f = [f for f in d.findings if f.code == "fluid-box"]
        self.assertEqual(len(f), 1)
        self.assertIn("fluid4", f[0].msg)
        self.assertNotIn("x.b", d.ports)

    def test_M39_a_box_of_two_connections_gives_both_edges(self):
        """M39, M16: a steam engine's box joins two connections; a port is one edge, so the
        finding gives the two `@(x, y, side)` to write."""
        d = compile('module E box (-1, -2) (1, 2) {\n'
                  '  m = Literal<file="ents/single.ent", entity=steam-engine> @(0, 0)\n'
                  '  port s: in steam @m.fluid1\n}\nx = E @(0, 0)\n')
        f = [f for f in d.findings if f.code == "fluid-box"]
        self.assertEqual(len(f), 1)
        self.assertEqual(f[0].advice.count("@("), 2)

    def test_M39_no_such_entity(self):
        """M39: the entity is one of the module's Literal's."""
        d = compile(TWINS.replace("@m.fluid2", "@k.fluid2") + "x = ByBox<recipe=battery> @(0, 0)\n")
        self.assertIn(("no-entity", "x.b"), self.codes(d))

    def test_M39_a_box_the_recipe_leaves_unused_in_a_net(self):
        """M39: basic oil processing leaves box 1 empty; its port carries nothing, and naming it
        in a net is a finding."""
        src = ('import Refinery from "machines.fk"\n'
               "r = Refinery<recipe=basic-oil-processing> @(0, 0)\n"
               "port oil: in crude-oil @(0, 6, s)\n")
        d = compile(src)
        self.assertEqual(d.ports["r.in1"].items, ())
        self.assertEqual(d.ports["r.in2"].items, (("crude-oil",),))
        self.assertEqual([f for f in d.findings if f.code == "fluid-box"], [])
        d = compile(src + "net o: oil -> r.in1\n")
        self.assertEqual([f.where for f in d.findings if f.code == "fluid-box"], ["r.in1"])


if __name__ == "__main__":
    unittest.main()
