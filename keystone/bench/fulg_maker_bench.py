"""The maker block on flat ground on Fulgora, fed free from the east: fulg_maker_bench.py setup|window M LABEL|cut ITEM|take
(game .game/fulg; compile fulg_make.py maker 1). Given free: ground, the eight goods, power."""
import os, sys
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fulg_bench.py")).read().split("sys.path.insert(0, H)")[0])
X, Y = 900, 0
GOODS = [("iron-gear-wheel", 0), ("copper-cable", 2), ("ice", 4), ("holmium-ore", 6), ("stone", 8), ("steel-plate", 10), ("concrete", 12), ("processing-unit", 14)]
def code(body): return fk("game", "local s,F=game.planets.fulgora.surface,game.forces.player " + body, "--sim", "--folder", B).strip()
def held():
    return code("local o={} for _,c in pairs(s.find_entities_filtered{name='passive-provider-chest',area={{890,-10},{950,50}}}) do for _,q in pairs(c.get_inventory(1).get_contents()) do o[#o+1]=q.name..'='..q.count end end rcon.print(table.concat(o,' '))")
def window(label, minutes):
    a = code("local t={} local st=F.get_item_production_statistics(s) for _,n in pairs{'electromagnetic-plant','recycler','lightning-rod','holmium-plate','holmium-ore'} do t[#t+1]=st.get_input_count(n) t[#t+1]=st.get_output_count(n) end rcon.print(game.tick..' '..table.concat(t,' '))").split()
    run(int(minutes * 60))
    b = code("local t={} local st=F.get_item_production_statistics(s) for _,n in pairs{'electromagnetic-plant','recycler','lightning-rod','holmium-plate','holmium-ore'} do t[#t+1]=st.get_input_count(n) t[#t+1]=st.get_output_count(n) end rcon.print(game.tick..' '..table.concat(t,' '))").split()
    d = [float(y) - float(x) for x, y in zip(a, b)]; h = d[0] / 216000
    print(f"--- {label}: per hour made plants {d[1]/h:.0f} recyclers {d[3]/h:.0f} rods {d[5]/h:.0f} plate {d[7]/h:.0f} | ore used {d[10]/h:.0f} | chests {held()}", flush=True)
step = sys.argv[1]
if step == "setup":
    print(code("""s.request_to_generate_chunks({920,20},4) s.force_generate_chunk_requests()
      for _,e in pairs(s.find_entities_filtered{area={{880,-20},{960,60}}}) do e.destroy() end
      local t={} for x=880,959 do for y=-20,59 do t[#t+1]={name='fulgoran-rock',position={x,y}} end end s.set_tiles(t,true,false)
      for n,r in pairs(F.recipes) do r.enabled=true end rcon.print('ground')"""))
    print(fk("paste", os.path.abspath(".game/mod/fulg-maker-1.fkp"), f"@{X},{Y}", "on", "fulgora", "--sim", "--folder", B)[:300])
    lua("feed", *[f"in:{n}@{X+35},{Y+y}:E" for n, y in GOODS], f"power:{X+48},{Y+28}")
    print(code("""local CU=defines.wire_connector_id.pole_copper local sub=s.find_entities_filtered{name='substation',area={{940,20},{960,40}}}[1]
      local ps=s.find_entities_filtered{name='medium-electric-pole',area={{900,0},{936,34}}}
      for i=1,#ps do sub.get_wire_connector(CU,true).connect_to(ps[i].get_wire_connector(CU,true),false,defines.wire_origin.script)
        for _,q in pairs(s.find_entities_filtered{type='electric-pole',position=ps[i].position,radius=9}) do if q~=ps[i] then ps[i].get_wire_connector(CU,true).connect_to(q.get_wire_connector(CU,true)) end end end
      for _,p in pairs{{944,24},{955,30}} do s.create_entity{name='lightning-rod',position={p[1]+0.5,p[2]+0.5},force=F} end rcon.print('wired')"""))
elif step == "window": window(sys.argv[3], float(sys.argv[2]))
elif step == "take":
    print(code("for _,c in pairs(s.find_entities_filtered{name='passive-provider-chest',area={{890,-10},{950,50}}}) do c.get_inventory(1).clear() end rcon.print('taken')"))
elif step in ("cut", "give"):
    y = dict(GOODS)[sys.argv[2]]
    print(lua("mode", step + "E", f"{X+35},{Y+y}", sys.argv[2]))
