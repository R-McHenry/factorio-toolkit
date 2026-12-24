"""The elaborate step: source and parameter values -> the design (SPEC parts 2, 3, 4, 17).

Sources are written inline in the new language and elaborated from a temporary folder; library
modules (machines.fk, switch.fk) are imported by name, as a player's file does (M29).
"""
import os
import tempfile
import unittest

from fk.design import elaborate
from fk.design import model as M
from fk.facts.catalog import Catalog
from fk.lang.parser import FkSyntaxError
from tests._marks import xfail

_CAT = []


def cat():
    if not _CAT:
        _CAT.append(Catalog.load())
    return _CAT[0]


def compile(src, params=None, files=None):
    """Elaborate ``src`` written as t.fk in a fresh folder, beside ``files``."""
    with tempfile.TemporaryDirectory() as d:
        for name, text in (files or {}).items():
            with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                f.write(text)
        p = os.path.join(d, "t.fk")
        with open(p, "w", encoding="utf-8") as f:
            f.write(src)
        return elaborate(p, params, catalog=cat())


def codes(design, code=None):
    return [f for f in design.findings if code is None or f.code == code]


def rot(x, y, r):
    """G9: a clockwise quarter turn maps (x, y) to (-y, x)."""
    for _ in range(r % 4):
        x, y = -y, x
    return x, y


SIDES = ("n", "e", "s", "w")

CHESTS = '''
import Chest, Assembler from "machines.fk"
a = Assembler<recipe=iron-gear-wheel> @(10, 10)
s = Chest @(0, 0)
k = Chest @(20, 0)
net plates: s.take -> a.feed
net gears: a.take -> k.fill
'''


class Declared(unittest.TestCase):
    """R1, R3, R4: the design holds what the player declared, and nothing else."""

    def test_R1_design_holds_only_what_was_declared(self):
        """R1: the design holds the declared instances and nets, and no piece the player did not write."""
        d = compile(CHESTS)
        self.assertEqual(set(d.layout.entities), {"a/m/m", "s/m/m", "k/m/m"})
        self.assertEqual(set(d.nets), {"plates", "gears"})
        self.assertEqual(set(d.layout.nets), {"plates", "gears"})
        names = {e.name for e in d.layout.entities.values()}
        self.assertFalse(names & {"transport-belt", "inserter", "fast-inserter", "pipe"})
        self.assertEqual(d.seeds, ())

    def test_R3_procedural_source_is_refused(self):
        """R3: nothing procedural is accepted in source; the refusal says what to write (M4)."""
        for line in ("for i in 1..3 {\n}\n", "assert x\n"):
            with self.subTest(line=line), self.assertRaises(FkSyntaxError) as cm:
                compile('import Chest from "machines.fk"\n' + line)
            self.assertTrue(cm.exception.advice)

    def test_R4_M28_set_on_own_entity_is_on_the_layout_entity(self):
        """R4, M28: a set on the player's entity is on it in Design.layout; the value may be a parameter or an expression."""
        d = compile('''
module Box<r, n = 3> box (-1, -1) (1, 1) {
  m = Literal<file="ents/crafter.ent", entity=assembling-machine-2, recipe=iron-plate> @(0, 0)
  set m: recipe = $r, bar = $n * 2
}
b = Box<r=iron-gear-wheel> @(0, 0)
''')
        e = d.layout.entities["b/m/m"]
        self.assertEqual(e.attr("recipe"), "iron-gear-wheel")
        self.assertEqual(e.attr("bar"), "6")
        got = {(s.entity, s.field): s.value for s in d.settings}
        self.assertEqual(got[("b/m/m", "recipe")], "iron-gear-wheel")
        self.assertEqual(got[("b/m/m", "bar")], 6)

    def test_M28_set_naming_no_entity_is_a_finding(self):
        """M28: a set names an entity of the module's Literal; one that names none is reported."""
        d = compile('''
module Box box (0, 0) (0, 0) {
  m = Literal<file="ents/single.ent", entity=iron-chest> @(0, 0)
  set zz: bar = 2
}
b = Box @(0, 0)
''')
        self.assertTrue(codes(d, "no-entity"))
        self.assertIsNone(d.layout.entities["b/m/m"].attr("bar"))


class Instances(unittest.TestCase):
    """M3, M5-M13: instances, kinds, parameters and areas."""

    def test_M5_instance_has_kind_params_origin_and_turn(self):
        """M5: an instance is a kind, its parameters, its origin cell and its turn."""
        d = compile('import Assembler from "machines.fk"\n'
                  'a = Assembler<recipe=iron-gear-wheel> @(5, 7, rot 1)\n')
        i = d.instances["a"]
        self.assertEqual(i.kind, M.MODULE)
        self.assertEqual(i.of, "Assembler")
        self.assertEqual((i.at.x, i.at.y, i.at.rot), (5, 7, 1))
        self.assertEqual(dict(i.params)["recipe"], "iron-gear-wheel")
        self.assertEqual(d.layout.entities["a/m/m"].piece.xy(d.root), (5, 7))

    def test_M5_M7_instance_params_override_its_kinds(self):
        """M5, M7: a kind line fills parameters; the instance's own arguments override them."""
        d = compile('''
import Assembler from "machines.fk"
kind Gear = Assembler<recipe=iron-gear-wheel, entity=assembling-machine-1>
a = Gear<entity=assembling-machine-3> @(0, 0)
b = Gear @(9, 0)
''')
        self.assertEqual(d.layout.entities["a/m/m"].name, "assembling-machine-3")
        self.assertEqual(d.layout.entities["a/m/m"].attr("recipe"), "iron-gear-wheel")
        self.assertEqual(d.layout.entities["b/m/m"].name, "assembling-machine-1")

    def test_M6_no_kind_but_module_stack_or_literal_elaborates(self):
        """M6: a kind that is not a module, a Stack or a Literal is reported and stands nothing."""
        d = compile("x = Thing @(0, 0)\ny = Assembler<recipe=iron-gear-wheel> @(5, 0)\n")
        self.assertNotIn("x", d.instances)
        self.assertNotIn("y", d.instances)
        bad = {f.where for f in codes(d, "no-kind")}
        self.assertEqual(bad, {"x", "y"})
        self.assertFalse(d.layout.entities)

    def test_M8_M11_unset_parameter_is_reported_and_its_dependants_left_out(self):
        """M8, M11: a parameter with no value is reported by name, with what depends on it; nothing is picked."""
        d = compile('''
param n
module M box (0, 0) (0, 0) {
  port o: out coal @(0, 0, e)
}
m = M @(0, $n)
''')
        self.assertNotIn("m", d.instances)
        texts = " ".join(f.text() for f in codes(d, "unset-param"))
        self.assertIn("$n", texts)
        self.assertIn("m", {f.where for f in codes(d, "unset-param")})

    def test_M11_script_value_fills_the_parameter(self):
        """M11: a value from the make script fills a parameter with no default."""
        d = compile('param n\nmodule M box (0, 0) (0, 0) {\n}\nm = M @(0, $n)\n', params={"n": 4})
        self.assertEqual(d.instances["m"].at.y, 4)
        self.assertFalse(codes(d, "unset-param"))

    def test_M11_module_parameter_with_no_value_is_reported(self):
        """M11: a module parameter with no default and no argument is reported by name, with the line to write."""
        d = compile('module M<k> box (0, 0) (0, 0) {\n}\nm = M @(0, 0)\n')
        f = codes(d, "unset-param")
        self.assertTrue(f)
        self.assertIn("k", f[0].text())
        self.assertIn("M<k=", f[0].advice)

    def test_M11_unknown_script_parameter_is_reported(self):
        """M11: a value the make script gives for a parameter the file does not declare is reported."""
        d = compile("param n = 1\n", params={"zz": 2})
        self.assertIn("$zz", {f.where for f in codes(d, "no-param")})

    def test_M10_G23_fraction_where_a_whole_number_is_expected(self):
        """M10, G23: an expression giving a fraction where a whole number is expected is an error naming ceil and floor."""
        d = compile('param half = 3\nmodule M box (0, 0) (0, 0) {\n}\nm = M @($half / 2, 0)\n')
        self.assertNotIn("m", d.instances)
        f = codes(d, "fraction")
        self.assertTrue(f)
        self.assertIn("ceil", f[0].text())
        self.assertIn("floor", f[0].text())

    def test_M12_every_parameter_and_expression_is_reported_with_its_value(self):
        """M12: the compile reports each parameter and expression with the value it came to."""
        d = compile('''
param w = 2
module M<j> box (0, 0) ($j, $j + 1) {
}
m = M<j=$w * 3> @(0, 0)
''')
        got = {(v.where, v.text): v.value for v in d.values}
        self.assertEqual(got[("$w", "")], 2)
        self.assertEqual(got[("m j", "$w * 3")], 6)
        self.assertEqual(got[("m area", "$j + 1")], 7)
        self.assertTrue(any(line.strip().startswith("m j $w * 3 = 6") for line in d.lines))

    def test_M13_box_cells_may_be_expressions(self):
        """M13: a module's box cells may be expressions over its parameters."""
        d = compile('module H<w = 3> box (0, 0) ($w - 1, $w * 2) {\n}\nh = H<w=4> @(5, 5)\n')
        area = d.instances["h"].area
        self.assertEqual(area.tuple(d.node("h")), (0, 0, 3, 8))

    def test_M13_G4_shape_area_holds_the_cells_inside(self):
        """M13, G4: a shape's area holds the cells whose centres are on or inside the polygon."""
        d = compile('module S shape (0, 0) (4, 0) (0, 4) {\n}\ns = S @(20, 20)\n')
        cells = set(d.instances["s"].area.cells(d.node("s")))
        self.assertIn((0, 0), cells)
        self.assertIn((2, 2), cells)          # on the hypotenuse
        self.assertIn((4, 0), cells)
        self.assertNotIn((3, 3), cells)
        self.assertEqual(len(cells), 15)

    def test_G3_box_written_backwards_is_reported_with_the_box_to_write(self):
        """G3: a box's first cell comes first; one written the other way round is reported."""
        d = compile('module B box (2, 2) (0, 0) {\n}\nb = B @(0, 0)\n')
        f = codes(d, "area")
        self.assertTrue(f)
        self.assertIn("box (0,0) (2,2)", f[0].advice)

    def test_M3_paths_are_stable_and_hold_no_position(self):
        """M3: the same source gives the same paths on every compile; moving an instance changes no path."""
        src = '''
import Chest from "machines.fk"
module U box (0, 0) (3, 0) {
  k = Chest @(3, 0)
  port i: in iron-plate @(0, 0, w)
  net n: i -> k.fill
}
u = U @(X, 5)
s = Chest @(0, 0)
net plates: s.take -> u.i
'''
        a = compile(src.replace("X", "0"))
        b = compile(src.replace("X", "0"))
        c = compile(src.replace("X", "17"))
        for d in (b, c):
            self.assertEqual(set(a.instances), set(d.instances))
            self.assertEqual(set(a.ports), set(d.ports))
            self.assertEqual(set(a.nets), set(d.nets))
        self.assertIn("u/k", a.instances)
        self.assertIn("u.i", a.ports)
        self.assertIn("u/n", a.nets)
        for path in list(a.instances) + list(a.ports) + list(a.nets):
            self.assertNotIn("17", path)


class Ports(unittest.TestCase):
    """M14, M16-M20, M23, M27, G24: ports and the connections that name them."""

    UNIT = '''
import Chest from "machines.fk"
module U AREA {
  k = Chest @(3, 0)
  port i: in iron-plate @(0, 0, w)
  net n: i -> k.fill
}
u = U @(5, 5, rot 1)
s = Chest @(0, 0)
net ok: s.take -> u.i
net bad: s.take -> u/k.fill
'''

    def test_M14_reference_past_a_port_is_refused_with_and_without_an_area(self):
        """M14: a reference that reaches inside a module is refused, whether or not the module states an area."""
        for area in ("box (0, 0) (3, 0)", ""):
            with self.subTest(area=area):
                d = compile(self.UNIT.replace("AREA", area))
                self.assertIn("u", {f.where for f in codes(d, "past-port")})
                self.assertEqual([c.port for c in d.nets["bad"].connections], ["s.take"])
                self.assertIn("u.i", [c.port for c in d.nets["ok"].connections])

    def test_M14_no_net_reaches_inside_a_module_except_through_a_port(self):
        """M14: every connection of a net outside a module is one of that module's own ports, or outside it."""
        d = compile(self.UNIT.replace("AREA", "box (0, 0) (3, 0)"))
        for net in d.nets.values():
            for c in net.connections:
                inst = d.ports[c.port].instance
                # a net of scope S reaches S's own ports and the ports of S's direct children
                self.assertTrue(inst == net.scope or d.instances[inst].parent == (net.scope or None),
                                (net.path, c.port))

    def test_M16_G13_edge_port_is_an_edge_of_the_modules_own_cell(self):
        """M16, G13: an edge port is an edge of one of the module's cells, in the instance's own system; turned with it."""
        d = compile(self.UNIT.replace("AREA", "box (0, 0) (3, 0)"))
        p = d.ports["u.i"]
        self.assertEqual(p.kind, M.EDGE)
        self.assertEqual(p.edge.at(d.node("u")), ((0, 0), "w"))
        self.assertEqual(d.resolved("u.i").at(d.root), ((5, 5), "n"))   # rot 1 turns w to n

    def test_M17_cell_port_is_a_set_of_the_modules_cells(self):
        """M17: a cell port is a set of the module's cells; resolved in the design's system."""
        d = compile(self.UNIT.replace("AREA", "box (0, 0) (3, 0)"))
        p = d.ports["u/k.fill"]
        self.assertEqual(p.kind, M.CELL)
        self.assertEqual(set(p.cells.cells(d.node("u/k"))), {(0, 0)})
        self.assertEqual(set(d.resolved("u/k.fill").cells(d.root)), {(5, 8)})
        box = compile('import Assembler from "machines.fk"\na = Assembler<recipe=iron-gear-wheel> @(4, 4)\n')
        self.assertEqual(set(box.resolved("a.feed").cells(box.root)),
                         {(x, y) for x in (3, 4, 5) for y in (3, 4, 5)})

    def test_G24_port_in_instance_system_entity_in_layout_system(self):
        """G24: a port's edge is in its instance's node; an entity's piece is in the layout's node."""
        d = compile(self.UNIT.replace("AREA", "box (0, 0) (3, 0)"))
        self.assertIs(d.ports["u.i"].edge.node, d.node("u"))
        self.assertIs(d.ports["u/k.fill"].cells.node, d.node("u/k"))
        for e in d.layout.entities.values():
            self.assertIs(e.piece.node, d.layout.node)
        self.assertIs(d.layout.node, d.root)

    def test_M20_port_on_a_machine_carries_its_items_and_the_recipes_rate(self):
        """M20, A2: a blank port on a machine takes its items and its ask from the machine's recipe."""
        d = compile('import Assembler from "machines.fk"\na = Assembler<recipe=iron-gear-wheel> @(0, 0)\n')
        feed, take = d.ports["a.feed"], d.ports["a.take"]
        self.assertEqual(feed.machine, "a/m/m")
        self.assertEqual(feed.items, (("iron-plate",),))
        self.assertEqual(take.items, (("iron-gear-wheel",),))
        self.assertAlmostEqual(feed.rate, 3.0)
        self.assertAlmostEqual(take.rate, 1.5)
        self.assertFalse(feed.rate_written)

    def test_M20_port_ask_counts_the_machines_modules_and_beacons(self):
        """M20, A2: the ask of a port on a machine counts the modules in it and the beacons that reach it."""
        ent = ("m: assembling-machine-2 0,0 recipe=iron-gear-wheel modules=speed-module,speed-module\n"
               "b: beacon 3,0 modules=speed-module,speed-module\n")
        mod = '''
module Boosted box (-1, -1) (4, 1) {
  c = Literal<file="boost.ent"> @(0, 0)
  port feed: in @cells box (-1, -1) (1, 1)
}
x = Boosted @(0, 0)
'''
        d = compile(mod, files={"boost.ent": ent})
        # 0.75 crafting speed, 2 plates in 0.5 s: 3/s, times (1 + 0.4 modules + 0.6 beacon)
        self.assertAlmostEqual(d.ports["x.feed"].rate, 6.0, places=6)

    def test_M20_written_rate_on_a_port_stays(self):
        """A5, M20: a rate written on a port is its own figure, even on a machine."""
        d = compile('''
module Box box (-1, -1) (1, 1) {
  m = Literal<file="ents/crafter.ent", entity=assembling-machine-2, recipe=iron-gear-wheel> @(0, 0)
  port feed: in @cells box (-1, -1) (1, 1) rate=7/s
}
b = Box @(0, 0)
''')
        self.assertAlmostEqual(d.ports["b.feed"].rate, 7.0)
        self.assertTrue(d.ports["b.feed"].rate_written)

    def test_M23_N1_every_connection_is_a_port_with_role_and_items(self):
        """M23, N1: every connection of a net is a port, by path, and states its role and items."""
        d = compile(CHESTS + "net t: s -> k.fill\n")
        self.assertIn("s", {f.where for f in codes(d, "no-port")})
        self.assertEqual([c.port for c in d.nets["t"].connections], ["k.fill"])
        for net in d.nets.values():
            for c in net.connections:
                self.assertIn(c.port, d.ports)
                self.assertIn(c.role, (M.DRIVER, M.CONSUMER))
                self.assertIn(d.ports[c.port].kind, (M.EDGE, M.CELL))
        self.assertEqual(d.nets["gears"].connections[0].items, ("iron-gear-wheel",))

    def test_M23_power_port_is_not_a_connection_of_a_net(self):
        """M23, M19: a power port is not a connection of a net; naming one is reported."""
        d = compile(CHESTS + "net r: s.power -> k.fill\n")
        self.assertIn("s.power", {f.where for f in codes(d, "port-kind")})
        self.assertEqual([c.port for c in d.nets["r"].connections], ["k.fill"])

    def test_M27_literal_has_no_ports_and_is_never_a_connection(self):
        """M27: a Literal has no ports, and naming one as a connection is reported."""
        d = compile('''
import Chest from "machines.fk"
lit = Literal<file="ents/single.ent", entity=iron-chest> @(5, 5)
c = Chest @(9, 9)
net q: lit.o -> c.fill
''')
        self.assertEqual(d.instances["lit"].kind, M.LITERAL)
        self.assertFalse([p for p in d.ports.values() if p.instance == "lit"])
        self.assertIn("lit.o", {f.where for f in codes(d, "no-port")})
        self.assertEqual([c.port for c in d.nets["q"].connections], ["c.fill"])
        self.assertEqual(d.layout.entities["lit/m"].piece.xy(d.root), (5, 5))

    def test_G19_blueprint_tile_is_cell_about_the_literals_origin(self):
        """G19: blueprint tile (x, y) is cell (x, y), and the Literal's origin is the blueprint's tile (0, 0)."""
        from fk.layout import blueprint as B
        bp = B.encode({"blueprint": {"item": "blueprint", "version": 562949954076673, "entities": [
            {"entity_number": 1, "name": "iron-chest", "position": {"x": 3.5, "y": 4.5}},
            {"entity_number": 2, "name": "assembling-machine-2", "position": {"x": 1.5, "y": 1.5},
             "recipe": "iron-gear-wheel"}]}})
        d = compile('bp = Literal<file="thing.bp"> @(10, 20)\n', files={"thing.bp": bp})
        at = {e.name: e.piece.xy(d.root) for e in d.layout.entities.values()}
        self.assertEqual(at["iron-chest"], (13, 24))
        self.assertEqual(at["assembling-machine-2"], (11, 21))      # the 3x3's middle cell (G11)

    def test_M27_G18_entity_list_about_the_literals_origin(self):
        """M27, G18: an entity list's entities stand about the Literal's origin, each its own cell and direction."""
        d = compile('x = Literal<file="two.ent"> @(4, 6, rot 1)\n',
                  files={"two.ent": "a: iron-chest 0,0\nb: inserter 2,1 E\n"})
        a, b = d.layout.entities["x/a"], d.layout.entities["x/b"]
        self.assertEqual(a.piece.xy(d.root), (4, 6))
        self.assertEqual(b.piece.xy(d.root), (4 - 1, 6 + 2))         # (2, 1) turned once: (-1, 2)
        self.assertEqual(b.piece.dir(d.root), 8)                      # E turned once: S

    def test_M27_literal_parameter_missing_from_the_file_is_reported(self):
        """M27, M11: a Literal file that writes $name the Literal was given no value for is reported."""
        d = compile('x = Literal<file="ents/single.ent"> @(0, 0)\n')
        self.assertTrue(codes(d, "unset-param"))
        self.assertFalse(d.layout.entities)


class NetsAndJoins(unittest.TestCase):
    """N1, N5, G15, J7: what a connection carries, which way, and which nets are one."""

    PIPES = '''
module Pipe box (0, 0) (1, 0) {
  port i: in water @(0, 0, w)
  port o: out water @(1, 0, e)
  net n: i -> o
}
p = Pipe @(5, 5)
q = Pipe @(8, 5)
net w: p.o -> q.i
'''

    def test_J7_nets_meeting_at_an_edge_port_are_one_net(self):
        """J7: nets that meet at an edge port are joined; the outermost names the whole."""
        d = compile(self.PIPES)
        self.assertEqual({d.nets[n].joined for n in ("p/n", "q/n", "w")}, {"w"})

    def test_J7_M17_nets_ending_at_one_cell_port_stay_apart(self):
        """J7, M17: two nets that end at one cell port (ore and coal into one furnace) stay two nets."""
        d = compile('''
module Source<item> box (0, 0) (0, 0) {
  m = Literal<file="ents/single.ent", entity=iron-chest> @(0, 0)
  port take: out $item @cells (0, 0)
}
module Burn box (-1, -1) (0, 0) {
  m = Literal<file="ents/burner_crafter.ent", entity=stone-furnace, recipe=iron-plate, fuel=coal> @(0, 0)
  port feed: in iron-ore, coal @cells box (-1, -1) (0, 0)
}
o = Source<item=iron-ore> @(0, 0)
c = Source<item=coal> @(0, 4)
f = Burn @(5, 2)
net ore: o.take -> f.feed
net fuel: c.take -> f.feed
''')
        self.assertEqual(d.nets["ore"].joined, "ore")
        self.assertEqual(d.nets["fuel"].joined, "fuel")

    def test_N5_net_of_fluid_ports_is_fluid(self):
        """N5: a net whose ports carry fluid is a fluid net; an item net is not."""
        d = compile(self.PIPES)
        self.assertTrue(d.nets["w"].fluid)
        self.assertTrue(d.ports["p.o"].fluid)
        self.assertFalse(compile(CHESTS).nets["gears"].fluid)

    def test_N5_net_joining_fluid_and_item_ports_is_reported(self):
        """N5: a net that joins a fluid port and an item port is reported."""
        d = compile(self.PIPES + '''
module Src box (0, 0) (0, 0) {
  port o: out coal @(0, 0, e)
}
s = Src @(0, 9)
net mix: s.o -> q.o
''')
        self.assertIn("mix", {f.where for f in codes(d, "fluid-and-items")})

    def test_G15_direction_against_the_ports_own_word_is_a_warning(self):
        """G15: direction comes from the port's own word; a port written against it is a warning."""
        d = compile(self.PIPES + "net wrong: q.i -> p.o\n")
        warned = {f.where for f in codes(d, "direction")}
        self.assertEqual(warned, {"q.i", "p.o"})
        self.assertTrue(all(f.warning for f in codes(d, "direction")))
        self.assertFalse(codes(compile(self.PIPES), "direction"))

    def test_N1_blank_port_carries_what_the_drivers_put_on_its_net(self):
        """N1: a port written with no items carries, on its net, what the net's drivers say travels."""
        d = compile('''
module Blank box (0, 0) (1, 0) {
  port i: in @(0, 0, w)
  port o: out @(1, 0, e)
  net n: i -> o
}
module Src box (0, 0) (0, 0) {
  port o: out iron-plate @(0, 0, e)
}
b = Blank @(0, 9)
s = Src @(-3, 9)
net feed: s.o -> b.i
''')
        for net in ("feed", "b/n"):
            for c in d.nets[net].connections:
                self.assertEqual(c.items, ("iron-plate",), (net, c.port))


class FreeData(unittest.TestCase):
    """M30: data is handed to the script by path and given no meaning."""

    SRC = '''
import Chest from "machines.fk"
DATA0
module H box (0, 0) (1, 1) {
  DATA1
  port o: out coal @(1, 0, e) DATA2
}
h = H @(5, 5) DATA3
c = Chest @(0, 0)
net x: h.o -> c.fill rate=1/s DATA4
'''
    FULL = {"DATA0": "data { project = demo }", "DATA1": "data { colour = red }",
            "DATA2": "data { tag = 1 }", "DATA3": "data { mine = yes }", "DATA4": "data { k = v }"}

    def src(self, which):
        s = self.SRC
        for k, v in self.FULL.items():
            s = s.replace(k, v if k in which else "")
        return s

    def test_M30_data_reaches_the_script_with_the_things_path(self):
        """M30: a file's, a module's, an instance's, a net's and a port's data reach the script with the thing's path."""
        d = compile(self.src(("DATA0", "DATA2", "DATA3", "DATA4")))
        self.assertEqual(dict(d.data[""]), {"project": "demo"})
        self.assertEqual(dict(d.instances["h"].data), {"mine": "yes"})
        self.assertEqual(dict(d.data["h"]), {"mine": "yes"})
        self.assertEqual(dict(d.nets["x"].data), {"k": "v"})
        self.assertEqual(dict(d.ports["h.o"].data), {"tag": 1})
        m = compile(self.src(("DATA1",)))
        self.assertEqual(dict(m.data["h"]), {"colour": "red"})

    def test_M30_instance_data_kept_beside_its_modules_data(self):
        """M30: an instance's data reaches the script at its path even when its module also carries data."""
        d = compile(self.src(("DATA1", "DATA3")))
        self.assertEqual(dict(d.instances["h"].data), {"mine": "yes"})
        self.assertEqual(d.data["h"].get("mine"), "yes")

    def test_M30_data_changes_no_other_field(self):
        """M30: two designs that differ only in data have the same instances, ports, nets, layout and asks."""
        from fk.asks import asks
        from fk.compile.content import key
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "t.fk")
            got = []
            for which in ((), tuple(self.FULL)):
                with open(p, "w", encoding="utf-8") as f:
                    f.write(self.src(which))
                got.append(elaborate(p, catalog=cat()))
        a, b = got
        for field in ("instances", "ports", "nets", "layout", "power", "values"):
            self.assertEqual(key(getattr(a, field)), key(getattr(b, field)), field)
        self.assertEqual(key(asks(a, catalog=cat())), key(asks(b, catalog=cat())))

    def test_M30_designs_differing_only_in_data_have_one_content_key(self):
        """M30: two designs that differ only in data have the same content key."""
        from fk.compile.content import key
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "t.fk")
            got = []
            for which in ((), tuple(self.FULL)):
                with open(p, "w", encoding="utf-8") as f:
                    f.write(self.src(which))
                got.append(elaborate(p, catalog=cat()))
        self.assertEqual(key(got[0]), key(got[1]))


class Turns(unittest.TestCase):
    """G26: a design compiled at turns 0-3 gives exact rotations about its origin."""

    SRC = '''
import Assembler, Chest from "machines.fk"
param r = 0
module Unit box (0, 0) (6, 2) {
  a = Assembler<recipe=iron-gear-wheel> @(2, 1)
  c = Chest @(5, 1)
  s = Chest @(-2, 1)
  port i: in iron-plate @(0, 0, w)
  net n: s.take -> a.feed
  net g: a.take -> c.fill
}
u = Unit @(0, 0, rot $r)
'''

    def test_G26_turns_0_to_3_give_exact_rotations(self):
        """G26: entities, areas, ports and ask figures at turns 0-3 are exact rotations of turn 0."""
        from fk.asks import asks
        base = compile(self.SRC, params={"r": 0})
        ents0 = {k: e.piece.xy(base.root) for k, e in base.layout.entities.items()}
        cells0 = set(base.resolved("u/a.feed").cells(base.root))
        edge0 = base.resolved("u.i").at(base.root)
        area0 = base.instances["u"].area.tuple(base.node("u"))
        figs0 = {(r.net, r.port): r.figure for r in asks(base, catalog=cat()).rows}
        self.assertTrue(figs0)
        for r in (1, 2, 3):
            with self.subTest(turn=r):
                d = compile(self.SRC, params={"r": r})
                for k, xy in ents0.items():
                    e = d.layout.entities[k]
                    self.assertEqual(e.piece.xy(d.root), rot(*xy, r))
                    self.assertEqual(e.piece.dir(d.root) or 0, (4 * r) % 16)
                self.assertEqual(set(d.resolved("u/a.feed").cells(d.root)),
                                 {rot(x, y, r) for x, y in cells0})
                (ex, ey), side = d.resolved("u.i").at(d.root)
                self.assertEqual((ex, ey), rot(*edge0[0], r))
                self.assertEqual(side, SIDES[(SIDES.index(edge0[1]) + r) % 4])
                self.assertEqual(d.instances["u"].area.tuple(d.node("u")), area0)
                self.assertEqual(d.layout.insts["u"].rot, r)
                figs = {(x.net, x.port): x.figure for x in asks(d, catalog=cat()).rows}
                self.assertEqual(figs, figs0)


class Sources(unittest.TestCase):
    """M2, M29, J6: imports, the library, and source that cannot be read."""

    LIB = ('module Pipe box (0, 0) (1, 0) {\n  port i: in water @(0, 0, w)\n'
           '  port o: out water @(1, 0, e)\n  net n: i -> o\n}\nkind P2 = Pipe\n')

    def test_M2_import_brings_a_module_and_a_kind_of_another_file(self):
        """M2: import NAME from FILE brings in a module or a kind of another file."""
        d = compile('import Pipe, P2 from "lib2.fk"\np = Pipe @(5, 5)\nq = P2 @(8, 5)\n',
                  files={"lib2.fk": self.LIB})
        self.assertEqual(d.instances["p"].of, "Pipe")
        self.assertEqual(d.instances["q"].of, "Pipe")
        self.assertIn("q.o", d.ports)
        self.assertEqual(len(d.files), 2)

    def test_M2_J6_import_of_a_name_that_is_not_there_raises(self):
        """M2, J6: an import of a name the file does not hold is source that cannot be read."""
        with self.assertRaises(FkSyntaxError):
            compile('import Nope from "lib2.fk"\n', files={"lib2.fk": self.LIB})
        with self.assertRaises(FkSyntaxError):
            compile('import Pipe from "absent.fk"\n')

    def test_M29_library_module_imported_like_a_players_own(self):
        """M29: a library file is imported by name, with no path, like the player's own."""
        d = compile('import Chest from "machines.fk"\nc = Chest @(0, 0)\n')
        self.assertIn("c.fill", d.ports)
        self.assertTrue(any(p.endswith("machines.fk") for p, _ in d.files))

    def test_M29_a_copy_beside_the_file_wins_over_the_library(self):
        """M29: a copy of a library file beside the player's file is the one imported."""
        mine = ('module Chest box (0, 0) (0, 0) {\n  m = Literal<file="two.ent"> @(0, 0)\n'
                '  port fill: in @cells (0, 0)\n}\n')
        d = compile('import Chest from "machines.fk"\nc = Chest @(0, 0)\n',
                  files={"machines.fk": mine, "two.ent": "a: wooden-chest 0,0\n"})
        self.assertEqual(d.layout.entities["c/m/a"].name, "wooden-chest")
        self.assertNotIn("c.take", d.ports)
        with self.assertRaises(FkSyntaxError):           # the library's Assembler is not seen
            compile('import Assembler from "machines.fk"\n',
                  files={"machines.fk": mine, "two.ent": "a: wooden-chest 0,0\n"})


class Problems(unittest.TestCase):
    """B16: a design problem is a finding, not an exception."""

    def test_B16_design_problems_are_findings(self):
        """B16: unknown kinds, missing ports and unset parameters come back as findings; elaborate returns."""
        d = compile('param n\nx = Thing @(0, $n)\nnet q: a.b -> c.d\n')
        self.assertTrue(codes(d, "unset-param"))
        self.assertTrue(codes(d, "no-port"))
        self.assertTrue(all(f.step == "elaborate" for f in d.findings))
        for f in d.findings:
            self.assertIn(f.text(), d.lines)


if __name__ == "__main__":
    unittest.main()


class LanePorts(unittest.TestCase):
    """G14, M16, M17, M21, J7 (pass 37): two lanes of an edge are two ports; nets join lane by
    lane; a cells port has no lanes."""

    SRC = '''
module Cell box (0, 0) (2, 2) {
  port fe_in, cu_in: in iron-plate | copper-plate @(1, 2, s)
  port fe_out, cu_out: out iron-plate | copper-plate @(1, 0, n)
  port ab: in iron-plate | iron-plate @(0, 1, w)
  net fe: fe_in -> fe_out
  net cu: cu_in -> cu_out
}
s = Stack<cell=Cell, n=3, along=fe_out> @(0, 0)
port i, j: in iron-plate | copper-plate @(1, 9, s)
net a: i -> s[0].fe_in
net b: j -> s[0].cu_in
'''

    def test_G14_two_names_are_two_lane_ports(self):
        d = compile(self.SRC)
        self.assertEqual((d.ports[".i"].lane, d.ports[".i"].items), ("L", (("iron-plate",),)))
        self.assertEqual((d.ports[".j"].lane, d.ports[".j"].items), ("R", (("copper-plate",),)))
        self.assertEqual(d.ports["s/0.ab.l"].lane, "L")
        self.assertEqual(d.ports["s/0.ab.r"].lane, "R")

    def test_J7_M21_nets_on_two_lanes_of_one_belt_are_two_nets(self):
        """M21: a pair mates lane by lane; J7: the two lanes' nets never join, even of one item."""
        d = compile(self.SRC)
        self.assertEqual(d.nets["s/2/fe"].joined, "a")
        self.assertEqual(d.nets["s/2/cu"].joined, "b")
        self.assertFalse(any(n.sushi for n in d.nets.values()))

    def test_M16_a_net_naming_a_pair_port_whole_is_an_error(self):
        d = compile(self.SRC + "port k: in iron-plate @(0, 9, s)\nnet c: k -> s[1].ab\n")
        (f,) = codes(d, "pair-lane")
        self.assertIn("ab.l", f.msg)
        d = compile(self.SRC + "port k: in iron-plate @(0, 9, s)\nnet c: k -> s[1].ab.r\n")
        self.assertEqual(codes(d, "pair-lane"), [])
        self.assertEqual([c.port for c in d.nets["c"].connections], [".k", "s/1.ab.r"])

    def test_M17_a_cells_port_is_any_cells_and_boxes_together(self):
        """M17: a cells port is one or more cells of any shape: cells and boxes, each cell once."""
        d = compile("module M box (0, 0) (2, 2) {\n  port f: in a @cells (0, 0) (2, 0)\n"
                  "  port g: in a @cells (1, 1)\n"
                  "  port h: in a @cells box (0, 0) (2, 0) (1, 2) box (0, 0) (0, 1)\n}\n"
                  "m = M @(5, 0)\n")
        self.assertEqual([sorted(d.resolved(f"m.{p}").cells(d.root)) for p in "fgh"], [
            [(5, 0), (7, 0)], [(6, 1)], [(5, 0), (5, 1), (6, 0), (6, 2), (7, 0)]])

    def test_M17_N1_two_one_lane_nets_into_one_machine_port_stay_apart(self):
        """M17: nets that end at a cells port do not join there and each takes its own item."""
        d = compile('''import Assembler from "machines.fk"
m = Assembler<recipe=electronic-circuit> @(5, 5)
port i, j: in iron-plate | copper-cable @(0, 0, w)
net a: i -> m.feed
net b: j -> m.feed
''')
        self.assertNotEqual(d.nets["a"].joined, d.nets["b"].joined)
        self.assertEqual(d.nets["a"].connections[1].items, ("iron-plate",))
        self.assertEqual(d.nets["b"].connections[1].items, ("copper-cable",))
        self.assertFalse(d.nets["a"].sushi or d.nets["b"].sushi)
