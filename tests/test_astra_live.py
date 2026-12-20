"""Opt-in acceptance on a private copy of a supplied Ember save."""
import os
import tempfile
import time
import unittest

from fk.game import read, swarm, write
from fk.game.inspection import hands, construction
from fk.game.server import game_root
from fk.planner import game
from fk.layout import Layout
from fk.geom import Node
from fk.layout.ops import select
from fk.circuits.copper import wires_of
from fk.facts.catalog import Catalog


@unittest.skipUnless(os.getenv("FK_LIVE") == "1" and os.getenv("FK_ASTRA_MAP"), "private copy")
class Ember(unittest.TestCase):
    def test_X1_Y13_K16(self):
        with tempfile.TemporaryDirectory(dir=game_root(), prefix="astra-") as folder:
            g = game.start(folder, map_file=os.environ["FK_ASTRA_MAP"],
                           surface="nauvis", force="player")
            try:
                self.check_world(g)
            finally:
                g.stop()

    def extend(self, g, r):
        from pathlib import Path
        from fk.game.inspection import section, occupancy
        from fk.game.compare import to_literal, as_module, compare
        from fk.design.elaborate import elaborate
        from fk.compile.write import write_layout
        from fk.layout import load
        cells = occupancy(r)
        pole = "small-electric-pole"
        stock = swarm.sample(g, pole)
        print("stock", swarm.supply(stock, (0,0), 1))
        for k, e in sorted(r.layout.entities.items()):
            if e.name != pole or not r.seen[k].grid:
                continue
            x, y = r.layout.xy(e)
            if abs(x) > 18 or abs(y) > 18:
                continue
            space = [(x+i, y+j) for i in range(1,5) for j in range(4)
                     if (x+i, y+j) not in cells]
            if space:
                break
        else:
            self.fail("no standing pole near the workshop")
        part, crossing, _ = section(r, (x,y,x,y))
        p = Path(g.folder)
        to_literal(part, p/"pole.ent", editable=True)
        source = p/"block.fk"
        source.write_text(as_module(part,"Block",literal_file="pole.ent"), encoding="utf-8")
        old = elaborate(str(source), module="Block").layout
        self.assertFalse(compare(part,old).differs)
        power = next(iter(old.entities.values())).attr("power")
        a,b = space[0]
        with (p/"pole.ent").open("a",encoding="utf-8") as f:
            f.write(f"extra: {pole} {a},{b} power={power}\n")
        source.write_text(source.read_text().replace(f"({x}, {y}) {{", f"({a}, {b}) {{"))
        design = elaborate(str(source), module="Block")
        self.assertFalse(design.findings)
        write_layout(design.layout, str(p/"extension.fkp"))
        extension = load(str(p/"extension.fkp"))
        self.assertEqual(len(extension.wires),1)
        change = write.paste(g, extension, ghosts=True)
        self.assertEqual(len(change.pasted),2,change.findings)
        for i in range(13):
            fresh = read.read(g,(x-1,y-1,a+1,b+1))
            check = construction(fresh,extension,change=change)
            if all(z["state"]=="built" for z in check):
                break
            print("ghost",i,swarm.counts(swarm.sample(g)))
            g.run_to(g.tick()+300)
        print("verified",check)
        reread = read.read(g)
        self.assertTrue(set(crossing).issubset(reread.layout.wires))
        self.assertTrue(any(w.colour == "copper" and
                            {reread.layout.xy(reread.layout.entities[end]) for end in (w.a,w.b)}
                            == {(x,y),(a,b)} for w in reread.layout.wires))
        self.assertTrue(all(z["state"]=="built" for z in check))

    def check_world(self, g):
        import dataclasses
        from types import SimpleNamespace
        print(g.version())
        t = time.perf_counter()
        r = read.read(g)
        print("read", time.perf_counter()-t, len(r.seen))
        print("hands", sum(bool(h["destination"]) for h in hands(r)))
        self.assertTrue(any(s.network is not None for s in r.seen.values()))
        samples = []
        for i in range(4):
            t = time.perf_counter()
            samples.append(swarm.sample(g, "medium-electric-pole"))
            print("sample", time.perf_counter()-t, swarm.counts(samples[-1]))
            g.run_to(g.tick()+300)
        print(swarm.averages(samples), swarm.supply(samples[0], (0, 0), 1))
        order = next(x["orders"][0] for x in samples[0]["robots"] if x["orders"])
        self.assertTrue(order["item"]["name"], order)
        self.extend(g, r)
        cat = Catalog.load()
        pole = "medium-electric-pole"
        base = Layout(name="extension", node=Node("extension"))
        full = base.with_entities(add=[base.entity("+standing/p0", pole, 0, 0),
                                       base.entity("new/p", pole, 6, 0),
                                       base.entity("new/q", pole, 6, 6, 0, {"power": "other"})])
        full = dataclasses.replace(full, wires=wires_of(full, cat), covers=("standing",))
        design = SimpleNamespace(instances={"new": None}, nets={})
        ext = select(full, design, ["new"], anchors=["+standing/p0"])
        self.assertEqual(len(ext.wires), 1)
        self.assertFalse(select(full, design, ["new"]).wires)
        at = (225, 220, 0)
        anchor = select(full, design, [], covers=["standing"])
        write.paste(g, anchor, at, forced=True, ghosts=False)
        for _ in range(2):
            ch = write.paste(g, ext, at, forced=True, ghosts=False)
            rd = read.read(g, (224,219,233,228))
            print("extension", ch.lines, rd.layout.wires)
            self.assertEqual(len(rd.layout.wires), 1)
            self.assertTrue(all(row["state"] == "built"
                                for row in construction(rd, ext, at=at, change=ch)))
        # A pole ghost beside another ghost, then a save and load with both still outstanding.
        for layout in (anchor, ext):
            write.paste(g, layout, (225,245,0), forced=True, ghosts=True)
        for stage in range(2):
            ghosts = read.read(g,(224,244,233,253))
            self.assertEqual(len(ghosts.layout.wires), 1)
            self.assertEqual(sum(s.state=="ghost" for s in ghosts.seen.values()), 3)
            if not stage:
                g.save("astra_ghosts")
                g.load("astra_ghosts")
        rejected = base.with_entities(add=[
            base.entity("probe/drill","electric-mining-drill",0,0),
            base.entity("probe/chest","wooden-chest",5,0)])
        shift = (263,220,0)
        paste = write.paste(g,rejected,shift,ghosts=True,forced=True)
        print("partial",paste.pasted,paste.findings)
        probe_read = read.read(g,(260,217,271,223))
        rows = construction(probe_read,rejected,at=shift,change=paste)
        self.assertEqual([(row["accepted"],row["state"]) for row in rows],
                         [(False,"missing"),(True,"ghost")])
        # X13: a controlled changeover, in this temporary copy only.
        machine = "assembling-machine-2"
        probe = base.with_entities(add=[base.entity("test/m", machine, 0, 0, 0,
                                                     {"recipe": "iron-gear-wheel"})])
        write.paste(g, probe, (245, 220, 0), forced=True, ghosts=False)
        # A north-facing inserter drops into the south side of the machine.
        arm = base.with_entities(add=[base.entity("test/arm","inserter",0,0,8)])
        write.paste(g,arm,(245,222,0),forced=True,ghosts=False)
        g.run_to(g.tick()+60)
        before = g.lua("""local e=game.surfaces.nauvis.find_entities_filtered{
            name='assembling-machine-2',position={245.5,220.5}}[1]
            assert(e)
            e.get_inventory(defines.inventory.crafter_input).insert{name='iron-plate',count=4}
            e.get_output_inventory().insert{name='iron-gear-wheel',count=2}
            e.crafting_progress=0.5
            local h=game.surfaces.nauvis.find_entities_filtered{name='inserter',position={245.5,222.5}}[1]
            rcon.print(helpers.table_to_json(h.drop_position))
            h.held_stack.set_stack{name='iron-plate',count=1}
            rcon.print(helpers.table_to_json(e.get_output_inventory().get_contents()))""")
        print("before",before)
        self.assertIn("iron-gear-wheel", before, before)
        result = write.set_recipe(g, (245,220), machine, "copper-cable")
        after = read.read(g, (243,218,247,222))
        hand, = hands(after)
        print("changeover",result.changed,hand)
        self.assertEqual(hand["outside_recipe"],("iron-plate",))
        filter_result = g.lua("""local h=game.surfaces.nauvis.find_entities_filtered{
            name='inserter',position={245.5,222.5}}[1]
            h.use_filters=true
            h.set_filter(1,'copper-plate')
            rcon.print(h.held_stack.valid_for_read and h.held_stack.name or 'empty')""")
        self.assertEqual(filter_result.strip(), "iron-plate")
        marked = write.upgrade(g,(245,220),machine,"assembling-machine-3")
        self.assertFalse(marked.findings,marked.findings)
        marked = write.decon(g,entities=[((245,222),"inserter")])
        self.assertFalse(marked.findings,marked.findings)
        pending = read.read(g,(243,218,247,223))
        self.assertTrue(any(s.upgrade=="assembling-machine-3" for s in pending.seen.values()))
        self.assertTrue(any(s.state=="ordered-out" and ("hand","iron-plate",1) in s.holds
                            for s in pending.seen.values()))
        self.assertEqual({n:q for _,_,field,n,q in result.changed if field=="removed-item"},
                         {"iron-plate":6, "iron-gear-wheel":2})
        self.assertTrue(any(e.attr("recipe") == "copper-cable" for e in after.layout.entities.values()))
