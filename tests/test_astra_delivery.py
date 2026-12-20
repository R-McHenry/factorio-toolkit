"""X1 X13 X20 K16. Private lab for material movement and completed robot orders."""
import os
import tempfile
import unittest

from fk.game import read, swarm, write
from fk.game.server import game_root
from fk.planner import game


@unittest.skipUnless(os.getenv("FK_LIVE") == "1", "private Factorio")
class Delivery(unittest.TestCase):
    def test_X1_X13_X20_K16_orders(self):
        with tempfile.TemporaryDirectory(dir=game_root(), prefix="astra-delivery-") as root:
            g = game.start(root)
            try:
                self.run_orders(g)
            finally:
                g.stop()

    def run_orders(self, g):
        setup = g.lua("""
local s, f = game.surfaces.lab, game.forces.lab
s.request_to_generate_chunks({16,16}, 2) s.force_generate_chunk_requests()
local function put(n,x,y,d)
  return assert(s.create_entity{name=n,position={x,y},force=f,direction=d or 0})
end
local r = put('roboport',20,20)
put('electric-energy-interface',24,20)
local p = put('medium-electric-pole',22,22)
local c = put('storage-chest',6,20)
r.insert{name='construction-robot',count=6}
c.insert{name='assembling-machine-3',count=1}
c.insert{name='wooden-chest',count=2}
local m = put('assembling-machine-2',20.5,24.5)
m.set_recipe('iron-gear-wheel')
m.get_inventory(defines.inventory.crafter_input).insert{name='iron-plate',count=4}
local h = put('inserter',20.5,26.5,8)
put('medium-electric-pole',22,26)
local id = defines.wire_connector_id.circuit_red
assert(h.get_wire_connector(id,true).connect_to(p.get_wire_connector(id,true)))
local b = h.get_or_create_control_behavior()
b.circuit_enable_disable = true
b.circuit_condition = {condition={first_signal={type='item',name='iron-plate'},comparator='>',constant=0}}
h.held_stack.set_stack{name='copper-plate',count=1}
rcon.print('ok')""")
        self.assertEqual(setup.strip(),"ok")
        g.run_to(g.tick()+600)
        def inspect():
            return g.lua("""local s=game.surfaces.lab
local h=s.find_entities_filtered{name='inserter'}[1]
if h then rcon.print(tostring(h.get_control_behavior().disabled)..' '..(h.held_stack.valid_for_read and h.held_stack.name or 'empty')) end""").strip()
        self.assertEqual(inspect(),"true copper-plate")
        self.assertFalse(write.upgrade(g,(20,24),"assembling-machine-2","assembling-machine-3").findings)
        from fk.geom import Node
        from fk.layout import Layout
        l = Layout(name="job",node=Node("job"))
        l = l.with_entities(add=[l.entity("job/c","wooden-chest",39,20)])
        write.paste(g,l,ghosts=True)
        snapshots = []
        for dt in (0,10,30,60,120,240,600,1200):
            if dt:
                g.run_to(g.tick()+dt)
            snap = swarm.sample(g,"wooden-chest")
            snapshots.append(snap)
            if dt == 10:
                self.assertTrue(swarm.obligations(swarm.sample(g,"assembling-machine-3")))
        self.assertTrue(swarm.obligations(snapshots[0]))
        self.assertFalse(swarm.obligations(snapshots[-1]))
        assigned = snapshots[1]["networks"][0]
        self.assertEqual((assigned["stock"], assigned["pickup"], assigned["in_transit"]), (1,1,0))
        self.assertEqual(assigned["pickup_points"][0]["name"], "storage-chest")
        self.assertTrue(any(n["in_transit"] for s in snapshots for n in s["networks"]))
        self.assertEqual(inspect(),"true copper-plate")
        def state():
            r = read.read(g)
            return {e.name:(e.attr("recipe"),r.seen[k].holds) for k,e in r.layout.entities.items()}
        before = state()
        print(before)
        self.assertEqual(before["assembling-machine-3"][0],"iron-gear-wheel")
        self.assertIn("wooden-chest",before)
        self.assertFalse(write.decon(g,entities=[((20,26),"inserter"),
                                                ((20,24),"assembling-machine-3")]).findings)
        g.run_to(g.tick()+3600)
        after = state()
        print(after)
        self.assertNotIn("inserter",after)
        self.assertNotIn("assembling-machine-3",after)
        items = {n:q for _,n,q in after["storage-chest"][1]}
        self.assertEqual(items["copper-plate"],1)
        self.assertEqual(items["iron-gear-wheel"],2)
