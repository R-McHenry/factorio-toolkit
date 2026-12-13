"""peek.py NAME FKP RESEARCH WINDOWS [WARM]: measure as the oracle does, and each window print the
furnaces' states (working / no fuel / no ore), fuel and ore held, and the lanes of chosen belts."""
import os, sys, time, json
sys.path.insert(0, r"C:\fk")
os.environ.setdefault("FK_FACTORIO", r"C:\Program Files (x86)\Steam\steamapps\common\Factorio\bin\x64\factorio.exe")
from fk import api
from fk.oracle.oracle import Oracle, adopt, top_ports
from fk.design.model import DRIVER, CONSUMER
name, lay, research, nwin = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
warm = int(sys.argv[5]) if len(sys.argv) > 5 else 1800
api.force(research=research)
d = api.elaborate(os.path.join(r"C:\fk\corpus", name, "design.fk")); t = api.asks(d)
layout = adopt(d, api.read_layout(lay))
top = top_ports(d)
LUA = """
local s = game.get_surface('oracle')
local out = {}
local st = {}
for _, e in pairs(s.find_entities_filtered{type = 'furnace'}) do
  local k = tostring(e.status)
  for n, v in pairs(defines.entity_status) do if v == e.status then k = n end end
  local fuel = e.get_fuel_inventory().get_item_count()
  local src = e.get_inventory(defines.inventory.crafter_input).get_item_count()
  table.insert(out, string.format('%d,%d:%s f%d o%d', math.floor(e.position.x), math.floor(e.position.y), k, fuel, src))
  st[k] = (st[k] or 0) + 1
end
local belts = {}
for _, e in pairs(s.find_entities_filtered{type = {'transport-belt', 'splitter', 'underground-belt'}}) do
  local p = e.position
  local l1 = e.get_transport_line(1).get_contents()
  local l2 = e.get_transport_line(2).get_contents()
  local function f(c) local r = '' for _, it in pairs(c) do r = r .. string.sub(it.name, 1, 1) .. it.count end return r end
  table.insert(belts, string.format('%g,%g:%s/%s', p.x, p.y, f(l1), f(l2)))
end
local ss = ''
for k, v in pairs(st) do ss = ss .. k .. '=' .. v .. ' ' end
rcon.print(ss .. '|' .. table.concat(out, ' ') .. '|' .. table.concat(belts, ' '))
"""
with Oracle(research=research) as o:
    p = o.place(layout, design=d, table=t)
    seen = set()
    for r in t.rows:
        if (r.port, r.role) in seen: continue
        seen.add((r.port, r.role))
        if o._lookup(p, r.port, r.role)[0].kind == "none": continue
        (o.supply if r.role == DRIVER else o.sink)(d, t, r.port)
    o.advance(warm, warmup=True)
    for k in range(nwin):
        o.advance(3600)
        m = o.measured(d, t)
        ends = {r.port: round(r.got or 0, 3) for r in m.rows if r.port in top}
        rep = o._send(LUA)
        st, furn, belts = rep.split("|")
        print(f"w{k+1} {ends} stock={o.stock(p)} {st}", flush=True)
        if "--furn" in sys.argv or k == nwin - 1:
            print("  F", furn)
        if "--belts" in sys.argv or k == nwin - 1:
            print("  B", belts)
