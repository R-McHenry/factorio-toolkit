"""Astra regressions against the public reading, design, and planner paths."""
from pathlib import Path
import tempfile
import unittest

from fk.design.elaborate import elaborate
from fk.game import compare, inspection, reading, swarm
from fk.game.write import Changed
from fk.planner.conditions import Look
from fk.planner.play import Play, State, unbuilt
from fk.ratio import material_cost, ratio
from tests import test_game_compare as fixtures
from tests.test_game_read import at


class Astra(unittest.TestCase):
    def test_X9_M27_editable(self):
        r = fixtures.LiteralTest().reading()
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            ent = p/"block.ent"
            compare.to_literal(r, ent, editable=True)
            self.assertIn("w ", ent.read_text())
            source = p/"test.fk"
            source.write_text(compare.as_module(r, "Block", literal_file="block.ent"))
            d = elaborate(str(source), module="Block")
            self.assertEqual(d.findings, ())
            self.assertEqual(len(d.layout.wires), 1)
            self.assertEqual(compare.compare(r, d.layout).differs, ())
            ent.write_text(ent.read_text().replace("iron-gear-wheel", "copper-cable"))
            new = elaborate(str(source), module="Block")
            self.assertEqual(len(compare.compare(r, new.layout).differs), 1)
        part, wires, _ = inspection.section(r, (0,0,2,2))
        self.assertEqual(len(wires), 1)
        self.assertFalse(part.layout.wires)
        from fk.covers.standing import join_standing
        from fk.layout.ops import select
        from fk.layout import Layout
        from fk.geom import Node
        from fk.compile.write import write_layout
        from types import SimpleNamespace
        joined, poles, _ = join_standing(Layout(name="test", node=Node("test")), r)
        selected = select(joined, SimpleNamespace(instances={}, nets={}), [], anchors=poles)
        self.assertEqual(len(selected.wires), 1)
        with tempfile.TemporaryDirectory() as tmp:
            write_layout(selected, str(Path(tmp)/"anchor.fkp"))
        self.assertEqual(len(inspection.occupancy(part)), 5)

    def test_K16_X10_partial_and_checkpoint(self):
        c, name = (-39,25), "electric-mining-drill"
        plan = "b: paste b.fkp ghosts strict\n[when built b, warn built]"
        p = Play(plan, 0)
        p.look(0, Look, lambda a: Changed(call="paste", intended=((c,name,0),)))
        q = Play(plan, 0)
        q.restore(p.snapshot())
        state = q.names["b"]
        self.assertIn((c,name), q.pending_built())
        self.assertEqual(unbuilt(state, Look()), (("refused",c,name),))
        self.assertFalse(unbuilt(state, Look(standing_facing=frozenset([(c,name,0)]))))

    def test_K16_X7_a_turned_furnace_is_built_where_the_game_stands_it(self):
        """K16 X7: the game stands a furnace pasted facing east facing north, on the same cells
        with another origin cell. Strict built and the comparison both take it as the piece."""
        name, cell = "stone-furnace", (6, 3)
        turned = fixtures.L(("p/f", name, *cell, 4, {}))
        stands = fixtures.rd(at(name, (7, 3), 0))
        # the two origins are of the same four cells
        self.assertEqual(turned.box(fixtures.CAT), stands.layout.box(fixtures.CAT))
        self.assertEqual(compare.compare(stands, turned).lines,
                         ("compare: 0 only in the game, 0 only in the layout, 0 differ",))
        self.assertEqual([r["state"] for r in inspection.construction(stands, turned)], ["built"])
        rows = inspection.intention(turned)
        self.assertEqual(rows, (((7, 3), name, -1),))
        p = Play("b: paste f.fkp strict\n[when built b, warn built]", 0)
        p.look(0, Look, lambda a: Changed(call="paste", pasted=((cell, name, "p/f"),),
                                          intended=rows, moved=inspection.moved(turned)))
        q = Play("b: paste f.fkp strict\n[when built b, warn built]", 0)
        q.restore(p.snapshot())
        self.assertEqual(q.names["b"].intended, rows)
        self.assertEqual(q.names["b"].moved, (((7, 3), name, cell),))
        self.assertIn(((7, 3), name), q.pending_built())        # the look reads that cell
        for look, left in ((Look(ghost_cells=frozenset({(cell, name)})), (("ghost", cell, name),)),
                           (Look(standing_facing=frozenset({((9, 3), name, 0)})),
                            (("missing", cell, name),)),
                           (Look(standing_facing=frozenset({((7, 3), name, 0)})), ())):
            self.assertEqual(unbuilt(q.names["b"], look), left)

    def test_X7_a_boiler_standing_the_other_way_on_the_same_cells_differs(self):
        """X7: a direction that means something is a difference, whatever cell is the origin."""
        lay = fixtures.L(("p/b", "boiler", 5, 3, 0, {}))
        x0, y0, x1, y1 = lay.box(fixtures.CAT)
        cell = next((x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)
                    if fixtures.CAT.box("boiler", (x, y), 8) == (x0, y0, x1, y1))
        self.assertNotEqual(cell, (5, 3))
        stands = fixtures.rd(at("boiler", cell, 8))
        c = compare.compare(stands, lay)
        self.assertEqual([(d.name, d.fields) for d in c.differs],
                         [("boiler", (("direction", 0, 8),))])
        self.assertEqual([r["state"] for r in inspection.construction(stands, lay)], ["incorrect"])

    def test_K16_X7_an_engine_keeps_two_directions_and_an_inserter_four(self):
        """K16 X7: a steam engine pasted facing south stands facing north; an inserter does not."""
        lay = fixtures.L(("p/e", "steam-engine", 5, 0, 8, {}), ("p/i", "inserter", 10, 0, 8, {}))
        stands = fixtures.rd(at("steam-engine", (5, 0), 0), at("inserter", (10, 0), 0))
        c = compare.compare(stands, lay)
        self.assertEqual([d.name for d in c.differs], ["inserter"])
        self.assertEqual({n: d for _c, n, d in inspection.intention(lay)},
                         {"steam-engine": 0, "inserter": 8})

    def test_K16_pipe_and_belt(self):
        c = (5,-26)
        for name in ("pipe","transport-belt"):
            s = State(None, (), turned={(c,name,4)})
            self.assertTrue(unbuilt(s, Look()))
            self.assertEqual(bool(unbuilt(s, Look(standing_facing={(c,name,0)}))), name != "pipe")

    def test_X1_X2_inventories(self):
        r = fixtures.rd(at("storage-chest",(1,2),network=4,hold=[["chest","inserter",2]]))
        with tempfile.TemporaryDirectory() as folder:
            back = reading.load(reading.dump(r, str(Path(folder)/"r.json")))
        row, = inspection.locations(back, "inserter")
        self.assertEqual((row["network"],row["count"]), (4,2))

    def test_K19_measured(self):
        from fk.planner.record import IntervalRow, throughput
        a = IntervalRow(60, {"pipe":30}, {}, {}, {}, stock={"pipe":8})
        b = IntervalRow(180, {"pipe":34}, {"pipe":5}, {}, {}, stock={"pipe":7})
        rate = throughput(a,b,"pipe")
        self.assertEqual(rate["made_per_second"], 2)
        self.assertEqual(rate["stock_change"], -1)
        with self.assertRaises(ValueError):
            throughput(b,a,"pipe")

    def test_K24_basket(self):
        cost = material_cost({"iron-gear-wheel": 2, "iron-plate": 5}, raw=["iron-plate"])
        self.assertEqual(dict(cost.raw)["iron-plate"], 9)
        self.assertEqual(material_cost({"inserter": 4}).raw, ratio("inserter", 4).raw)

    def test_X1_K16_coverage_and_interval(self):
        r = dict(x=1,y=1,kind="construction-robot",state="unknown")
        n = dict(id=1,stock=5,supply={"storage":2},available_construction=1)
        s = dict(surface="a",force="f",tick=0,item="pipe",networks=[n,dict(n,id=2)],
                 robots=[r],ports=[dict(x=0,y=0,radius=5,network=1,waiting=0)])
        row, = swarm.supply(s,(1,1),3)
        self.assertEqual(row["shortfall"],1)
        self.assertFalse(swarm.supply(s,(7,7),3))
        avg = swarm.averages([s,dict(s,tick=10,robots=[]),dict(s,tick=40)])
        self.assertEqual(avg["construction-robot"],.25)
