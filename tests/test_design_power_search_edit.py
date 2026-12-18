"""Power ids, searching step data, a script's own changes to a design, Literal files
(M19, M26, Q12, B11, B12, B16, B19, N6, S4, S5, Y11, M27)."""
import os
import tempfile
import unittest

from fk.asks import asks
from fk.design import edit, elaborate, power
from fk.design import literal as litmod
from fk.design import model as M
from fk.design.search import search
from fk.facts.catalog import Catalog
from fk.geom import Node
from fk.report import Misuse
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


SRC = '''
import Chest, Assembler from "machines.fk"
import PowerSwitch from "switch.fk"
module U box (0, 0) (3, 0) {
  k = Chest @(3, 0)
  port i: in iron-plate @(0, 0, w)
  net n: i -> k.fill
}
a = Assembler<recipe=iron-gear-wheel> @(10, 10)
s = Chest @(0, 0)
k = Chest @(20, 0)
u = U @(0, 5)
sw = PowerSwitch @(30, 30)
lab = U @(40, 40)
power labs: sw.right -> lab.power
net plates: s.take -> a.feed, u.i
net gears: a.take -> k.fill
'''

_D = []


def design():
    if not _D:
        _D.append(compile(SRC))
    return _D[0]


class Power(unittest.TestCase):
    """M19, M26, Q12: power ports and power net ids."""

    def test_M19_every_module_has_one_power_port(self):
        """M19: every module instance, and the top level, has a power port though none is written."""
        d = design()
        for path, inst in d.instances.items():
            if inst.kind == M.MODULE and inst.of != "PowerSwitch":
                self.assertEqual(d.ports[f"{path}.power"].kind, M.POWER, path)
        self.assertEqual(d.ports[".power"].kind, M.POWER)
        lits = [p for p, i in d.instances.items() if i.kind == M.LITERAL]
        self.assertTrue(lits)
        for p in lits:
            self.assertNotIn(f"{p}.power", d.ports)

    def test_M19_switch_has_two_written_power_ports_on_its_entity(self):
        """M19: a switch module has two written power ports, each a copper connector on a named entity."""
        d = design()
        left, right = d.ports["sw.left"], d.ports["sw.right"]
        self.assertEqual((left.kind, right.kind), (M.POWER, M.POWER))
        self.assertEqual(left.entity, right.entity)
        self.assertIn(left.entity, d.layout.entities)
        self.assertEqual((left.connector, right.connector), ("left", "right"))
        self.assertNotIn("sw.power", d.ports)

    def test_M26_power_net_puts_its_target_apart(self):
        """M26: a power net reaches a switch's port; its target and everything inside it get their own id."""
        d = design()
        main, labs = d.power[".power"], d.power["lab.power"]
        self.assertNotEqual(main, labs)
        self.assertEqual(d.power["lab/k.power"], labs)
        self.assertEqual(d.power["sw.right"], labs)
        self.assertEqual(d.power["sw.left"], main)             # in its parent's net
        for p in ("a.power", "s.power", "u.power", "u/k.power"):
            self.assertEqual(d.power[p], main, p)

    def test_M26_ids_are_stable_and_listed(self):
        """M26: the top level's net is 0; each written power net takes the next id; every power port has one."""
        d = design()
        self.assertEqual(d.power[".power"], 0)
        self.assertEqual([(n.id, n.name, n.switch) for n in d.power_nets],
                         [(0, "main", None), (1, "labs", "sw.right")])
        self.assertEqual(set(d.power), {p for p, x in d.ports.items() if x.kind == M.POWER})
        self.assertEqual(dict(compile(SRC).power), dict(d.power))

    def test_M26_entities_take_their_instances_power_id(self):
        """M26, M31: an entity's power id is its instance's; apart exactly when the ids differ."""
        d = design()
        self.assertEqual(power.id_of_entity(d, "lab/k/m/m"), 1)
        self.assertEqual(power.id_of_entity(d, "u/k/m/m"), 0)
        ids = power.ids_of_layout(d, d.layout)
        self.assertEqual(set(ids), set(d.layout.entities))
        self.assertEqual({k for k, v in ids.items() if v == 1}, {"lab/k/m/m"})

    def test_Q12_switches_of_names_each_side_and_its_id(self):
        """Q12: each written power port of a switch is listed with its entity, connector and power id."""
        d = design()
        self.assertEqual(power.switches_of(d), ((d.ports["sw.left"].entity, "left", 0),
                                                (d.ports["sw.right"].entity, "right", 1)))

    def test_M26_power_net_naming_no_power_port_is_a_finding(self):
        """M26: a power line that names no power port is reported."""
        d = compile(SRC + "power odd: sw.middle -> u.power\n")
        self.assertIn("sw.middle", {f.where for f in d.findings if f.code == "no-port"})
        self.assertEqual(d.power["u.power"], 0)


class Search(unittest.TestCase):
    """B11: step data searched by net, role, kind, area and instance path."""

    def test_B11_design_by_net_and_role(self):
        """B11: a design gives (net, connection) pairs by net (a path, a glob or the joined name) and role."""
        d = design()
        got = {(n.path, c.port) for n, c in search(d, net="gears")}
        self.assertEqual(got, {("gears", "a.take"), ("gears", "k.fill")})
        self.assertEqual({c.port for _, c in search(d, net="gears", role=M.CONSUMER)}, {"k.fill"})
        self.assertEqual({n.path for n, _ in search(d, net="plates")}, {"plates", "u/n"})   # joined
        self.assertEqual({n.path for n, _ in search(d, net="*/n")}, {"u/n", "lab/n"})
        drivers = search(d, role=M.DRIVER)
        self.assertTrue(drivers)
        self.assertTrue(all(c.role == M.DRIVER for _, c in drivers))

    def test_B11_design_by_kind_and_path(self):
        """B11: a design gives its ports by kind and instance path, or its instances by instance kind."""
        d = design()
        self.assertEqual({p.path for p in search(d, kind=M.CELL, path="a")}, {"a.feed", "a.take"})
        self.assertEqual({p.path for p in search(d, kind=M.POWER, path="lab")},
                         {"lab.power", "lab/k.power"})
        mods = {i.path for i in search(d, kind=M.MODULE, path="u")}
        self.assertEqual(mods, {"u", "u/k"})
        self.assertTrue(all(i.kind == M.LITERAL for i in search(d, kind=M.LITERAL)))

    def test_B11_design_by_area(self):
        """B11: a design's ports by area, as a box or as X0,Y0,X1,Y1 (G5), in the design's own system."""
        d = design()
        self.assertEqual({p.path for p in search(d, area=(9, 9, 11, 11))}, {"a.feed", "a.take"})
        self.assertEqual({p.path for p in search(d, area="0,0,0,0")}, {"s.fill", "s.take"})
        self.assertEqual({c.port for _, c in search(d, net="plates", area="0,0,0,0")}, {"s.take"})

    def test_B11_layout_by_kind_name_path_and_area(self):
        """B11: a layout gives its entities by entity type, prototype name, instance path and area."""
        L = design().layout
        self.assertEqual([e.key for e in search(L, kind="assembling-machine", catalog=cat())],
                         ["a/m/m"])
        self.assertEqual({e.key for e in search(L, name="iron-chest")},
                         {"s/m/m", "k/m/m", "u/k/m/m", "lab/k/m/m"})
        self.assertEqual([e.key for e in search(L, path="u")], ["u/k/m/m"])
        self.assertEqual([e.key for e in search(L, area=(0, 0, 1, 1), catalog=cat())], ["s/m/m"])
        self.assertEqual([e.key for e in search(L, name="iron-chest", path="lab")], ["lab/k/m/m"])

    def test_B11_ask_table_by_net_role_path_and_item(self):
        """B11: an ask table gives its rows by net, role, instance path and item."""
        t = asks(design(), catalog=cat())
        self.assertEqual({r.port for r in search(t, net="gears")}, {"a.take", "k.fill"})
        self.assertTrue(all(r.role == M.DRIVER for r in search(t, role=M.DRIVER)))
        self.assertEqual({(r.net, r.port) for r in search(t, path="lab")},
                         {("lab/n", "lab.i"), ("lab/n", "lab/k.fill")})
        self.assertEqual({r.port for r in search(t, name="iron-gear-wheel")}, {"a.take", "k.fill"})
        self.assertEqual({r.port for r in search(t, net="gears", role=M.CONSUMER)}, {"k.fill"})

    def test_B11_B16_searching_what_is_not_step_data_raises(self):
        """B16: searching a thing that is not a design, a layout or a table is a misuse of the call."""
        with self.assertRaises(TypeError):
            search(42)


class Edits(unittest.TestCase):
    """B12, B19, N6, S4, S5: a script's own changes to a design."""

    def test_B12_B19_added_net_is_the_players_and_the_design_given_is_unchanged(self):
        """B12, B19: a net a script adds is the player's, in a new design; the one given is unchanged."""
        d = design()
        d2 = edit.add_net(d, "extra", ["k.take"], ["s.fill"])
        net = d2.nets["extra"]
        self.assertEqual(net.owner, "script")
        self.assertEqual([(c.port, c.role) for c in net.connections],
                         [("k.take", M.DRIVER), ("s.fill", M.CONSUMER)])
        self.assertIn("extra", d2.layout.nets)
        self.assertNotIn("extra", d.nets)
        self.assertNotIn("extra", d.layout.nets)

    def test_B16_adding_a_net_that_stands_is_a_misuse(self):
        """B16: adding a net at a path that already stands is a misuse of the call."""
        with self.assertRaises(Misuse):
            edit.add_net(design(), "gears", [], [])

    def test_B16_connection_to_a_power_port_or_no_port_is_a_misuse(self):
        """B16, M23: a connection of a net is an edge or a cell port; anything else is a misuse."""
        with self.assertRaises(Misuse):
            edit.add_net(design(), "x", ["sw.left"], [])
        with self.assertRaises(Misuse):
            edit.add_net(design(), "x", ["nowhere.o"], [])

    def test_N6_connection_added_to_a_standing_net(self):
        """N6: a driver or a consumer can be added to a net that already stands; the ask table counts it."""
        d = design()
        d2 = edit.add_connection(d, "gears", "u.i", M.CONSUMER, rate=2.0)
        self.assertEqual(d2.nets["gears"].connections[-1],
                         M.Connection("u.i", M.CONSUMER, ("iron-plate",), 2.0))
        self.assertEqual(len(d.nets["gears"].connections), 2)
        row = asks(d2, catalog=cat()).of("gears", "u.i")
        self.assertIsNotNone(row)
        self.assertAlmostEqual(row.figure, 2.0)          # written 2 is its figure (A5)

    def test_N6_B16_adding_a_connection_twice_is_a_misuse(self):
        """B16: adding a port that is already a connection of the net is a misuse."""
        with self.assertRaises(Misuse):
            edit.add_connection(design(), "gears", "k.fill", M.CONSUMER)

    def test_B16_adding_to_a_net_that_does_not_stand_is_a_misuse(self):
        """B16: adding a connection to a net that is not in the design is a misuse."""
        with self.assertRaises(Misuse):
            edit.add_connection(design(), "nope", "k.fill", M.CONSUMER)

    def test_B12_alter_replaces_fields_of_a_net_port_or_instance(self):
        """B12: alter gives a new design with some fields of a net, a port or an instance replaced."""
        d = design()
        self.assertEqual(edit.alter(d, "gears", reach="reach lane").nets["gears"].reach, "reach lane")
        self.assertAlmostEqual(edit.alter(d, "k.fill", rate=4.0).ports["k.fill"].rate, 4.0)
        self.assertIsNone(d.nets["gears"].reach)
        with self.assertRaises(Misuse):
            edit.alter(d, "zz", hold=True)
        with self.assertRaises(Misuse):
            edit.alter(d, "gears", bogus=1)

    def test_S4_seed_call_means_the_seed_line(self):
        """S4: seed as a script call gives the same seed as the seed line in source."""
        line = compile(SRC + "seed gears: transport-belt 15,10 E\n")
        call = edit.seed(design(), "gears", ["transport-belt 15,10 E"])
        def plain(d):
            return [(s.net, s.name, s.piece.xy(d.root), s.piece.dir(d.root), s.attrs)
                    for s in d.seeds]
        self.assertEqual(plain(call), plain(line))
        self.assertEqual(call.seeds[0].piece.xy(call.root), (15, 10))
        self.assertEqual(call.seeds[0].piece.dir(call.root), 4)
        self.assertEqual(design().seeds, ())

    def test_S4_unroute_call_means_the_unroute_line(self):
        """S4: unroute as a script call records the same as the unroute line; twice is once."""
        line = compile(SRC + "unroute gears\n")
        call = edit.unroute(design(), "gears")
        self.assertEqual(call.unroute, line.unroute)
        self.assertEqual(call.unroute, ("gears",))
        self.assertEqual(edit.unroute(call, "gears").unroute, ("gears",))

    def test_S5_hold_and_unhold(self):
        """S5: hold marks a net's route as the player's, as the hold word does; unhold gives it back."""
        d = design()
        held = edit.hold(d, "gears")
        self.assertTrue(held.nets["gears"].hold)
        self.assertFalse(edit.unhold(held, "gears").nets["gears"].hold)
        self.assertFalse(d.nets["gears"].hold)
        word = compile(SRC.replace("net gears:", "net gears hold:"))
        self.assertTrue(word.nets["gears"].hold)

    def test_Y11_net_marked_not_flowing_asks_nothing(self):
        """Y11: a net the script marks as not flowing is owed nothing in that judgement."""
        d = design()
        idle = edit.not_flowing(d, nets=["gears"])
        t = asks(d, catalog=cat(), not_flowing=idle)
        self.assertTrue(all(r.figure == 0 for r in t.rows_of("gears")))
        self.assertGreater(asks(d, catalog=cat()).of("gears", "a.take").figure, 0)

    def test_Y11_machine_marked_not_flowing_asks_nothing(self):
        """Y11: a machine the script marks as not flowing gives its ports no figure."""
        d = design()
        idle = edit.not_flowing(d, machines=["a"])
        t = asks(d, catalog=cat(), not_flowing=idle)
        self.assertEqual(t.of("gears", "a.take").figure, 0)

    def test_Y11_B16_not_flowing_on_no_machine_is_a_misuse(self):
        """Y11, B16: marking a path that holds no machine as not flowing is a misuse."""
        with self.assertRaises(Misuse):
            edit.not_flowing(design(), machines=["k"])
        self.assertEqual(edit.not_flowing(design(), machines=["a"]), frozenset({"a.feed", "a.take"}))


class AddInstance(unittest.TestCase):
    """B12, B13, B16, B19, M19: a script stands a new instance in a design."""

    LINE = "b = Assembler<recipe=iron-gear-wheel> @(14, 10, rot 1)\n"

    @staticmethod
    def ents(d, prefix):
        return {k: (e.name, e.piece.xy(d.root), e.piece.dir(d.root), e.attrs)
                for k, e in d.layout.entities.items() if k == prefix or k.startswith(prefix + "/")}

    def test_B12_added_instance_is_what_the_line_elaborates_to(self):
        """B12: add_instance gives the instance, ports and entities the same line in source gives."""
        from fk.compile.content import key
        added = edit.add_instance(design(), "b", "Assembler", {"recipe": "iron-gear-wheel"},
                                  at=(14, 10, 1))
        line = compile(SRC + self.LINE)
        new = sorted(p for p in added.instances if p not in design().instances)
        self.assertEqual(new, sorted(p for p in line.instances if p not in design().instances))
        import dataclasses
        for p in new:                       # where it was written is the call's, not a line's
            self.assertEqual(key(dataclasses.replace(added.instances[p], line=0, file="")),
                             key(dataclasses.replace(line.instances[p], line=0, file="")), p)
        for p in ("b.feed", "b.take", "b.power"):
            self.assertEqual(key(dataclasses.replace(added.ports[p], line=0)),
                             key(dataclasses.replace(line.ports[p], line=0)), p)
        self.assertEqual(self.ents(added, "b"), self.ents(line, "b"))
        self.assertEqual(added.layout.insts["b"], line.layout.insts["b"])
        self.assertEqual(added.power["b.power"], added.power[".power"])          # M19

    def test_B12_N6_an_added_instance_joins_a_net_by_the_next_call(self):
        """B12: the added machine's ports are joined by add_net and have their asks."""
        added = edit.add_instance(design(), "b", "Assembler", {"recipe": "iron-gear-wheel"},
                                  at=(14, 10))
        d = edit.add_net(added, "more", ["b.take"], ["k.fill"])
        self.assertGreater(asks(d, catalog=cat()).of("more", "b.take").figure, 0)

    def test_B12_M19_an_instance_inside_a_module_stands_in_its_cells_and_power(self):
        """B12 M19: added inside a module instance, it stands in the parent's cells and power net."""
        d = edit.add_instance(design(), "c2", "Chest", at=(1, 0), parent="lab")
        self.assertIn("lab/c2", d.instances)
        self.assertEqual(d.instances["lab/c2"].parent, "lab")
        self.assertEqual([xy for _n, xy, _d, _a in self.ents(d, "lab/c2").values()], [(41, 40)])
        self.assertEqual(d.power["lab/c2.power"], d.power["lab.power"])
        self.assertNotEqual(d.power["lab/c2.power"], d.power[".power"])
        self.assertIn("lab/c2.power", next(p for p in d.power_nets if p.id == d.power["lab.power"]).ports)

    def test_B19_B13_the_design_given_is_unchanged_and_candidates_stand_apart(self):
        """B19 B13: the design given is unchanged; two candidates of one name are separate values."""
        d = design()
        before = (set(d.instances), set(d.ports), set(d.layout.entities), set(d.root.children))
        one = edit.add_instance(d, "b", "Chest", at=(14, 10))
        two = edit.add_instance(d, "b", "Assembler", {"recipe": "iron-gear-wheel"}, at=(16, 12))
        self.assertEqual((set(d.instances), set(d.ports), set(d.layout.entities),
                          set(d.root.children)), before)
        self.assertEqual(one.instances["b"].of, "Chest")
        self.assertEqual(two.instances["b"].of, "Assembler")
        self.assertEqual(one.node("b").to_world().x, 14)
        self.assertEqual(two.node("b").to_world().x, 16)
        self.assertEqual(one.layout.entities["a/m/m"].piece.xy(one.root), (10, 10))

    def test_B16_wrong_calls_are_misuses(self):
        """B16 G23: a standing path, a parent that is no module instance, a fraction, an unknown kind."""
        d = design()
        for kw in (dict(name="a", kind="Chest", at=(0, 0)),
                   dict(name="z", kind="NoSuchKind", at=(0, 0)),
                   dict(name="z", kind="Chest", at=(0.5, 0)),
                   dict(name="z", kind="Chest", at=(0, 0), parent="nowhere"),
                   dict(name="z", kind="Chest", at=(0, 0), parent="s/m"),
                   dict(name="not a name", kind="Chest", at=(0, 0))):
            with self.subTest(**{k: str(v) for k, v in kw.items()}):
                with self.assertRaises(Misuse):
                    edit.add_instance(d, **kw)


class LiteralFiles(unittest.TestCase):
    """M27: a Literal file read whole about its origin."""

    def read(self, text, params=None):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.ent")
            with open(p, "w", encoding="utf-8") as f:
                f.write(text)
            return litmod.read(p, params or {}, Node("t"), cat())

    def test_M27_entity_list_read_whole_with_labels_and_parameters(self):
        """M27: an entity list is read whole; each entity is keyed by its label or ordinal; $name is filled."""
        rows, found = self.read("a: iron-chest 0,0\n$what 2,1 E\n", {"what": "inserter"})
        self.assertEqual(found, [])
        self.assertEqual([(lab, e.key, e.name) for lab, e in rows],
                         [("a", "a", "iron-chest"), (None, "2", "inserter")])

    def test_M27_missing_parameter_or_file_is_a_finding(self):
        """M27, B16: a $name with no value, or a file that cannot be read, is reported and reads nothing."""
        rows, found = self.read("a: $what 0,0\n")
        self.assertEqual(rows, [])
        self.assertEqual(found[0].code, "unset-param")
        rows, found = litmod.read(os.path.join(tempfile.gettempdir(), "no-such-fk.ent"), {},
                                  Node("t"), cat())
        self.assertEqual((rows, found[0].code), ([], "literal"))

    def test_M20_machine_of_finds_the_machine_under_a_port(self):
        """M20: the machine a port stands on is the one whose footprint holds the port's cells."""
        d = design()
        self.assertEqual(d.ports["a.feed"].machine, "a/m/m")
        self.assertIsNone(d.ports["s.take"].machine)        # a chest has no rate of its own
        self.assertIsNone(d.ports["u.i"].machine)


if __name__ == "__main__":
    unittest.main()
