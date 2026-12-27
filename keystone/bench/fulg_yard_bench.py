"""The fuel block and the launch yard (home's Yard<2>) on flat ground on Fulgora: fulg_yard_bench.py setup|window M LABEL
(game .game/fulg; compile fulg_make.py fuel 1 and yard 2). Given free: ground, solid fuel, ice, heavy oil, processing units,
structures and rocket fuel to the yard (the fuel block is measured apart), power, robots, the platform that asks for the cargo
and the cargo in the yard's storage chests."""
import os, sys
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fulg_bench.py")).read().split("sys.path.insert(0, H)")[0])
FX, FY, X, Y = 900, 60, 900, 100
def code(body): return fk("game", "local s,F=game.planets.fulgora.surface,game.forces.player " + body, "--sim", "--folder", B).strip()
def read():
    return [float(v) for v in code("local st=F.get_item_production_statistics(s) local got=0 for _,c in pairs(s.find_entities_filtered{name='steel-chest',area={{880,50},{960,90}}}) do local i=c.get_inventory(1) got=got+i.get_item_count('rocket-fuel') i.clear() end "
        "local parts,sil=0,0 for _,e in pairs(s.find_entities_filtered{name='rocket-silo'}) do parts=parts+e.products_finished sil=sil+1 end "
        "rcon.print(game.tick..' '..got..' '..st.get_input_count('rocket-part')..' '..F.rockets_launched..' '..parts..' '..sil)").split()]
def window(label, minutes):
    a = read(); run(int(minutes * 60)); b = read(); h = (b[0] - a[0]) / 216000
    print(f"--- {label}: fuel delivered/min {(b[1]-a[1])/h/60:.1f} | rocket parts/h {(b[2]-a[2])/h:.0f} | rockets/h {(b[3]-a[3])/h:.1f} ({b[5]:.0f} silos) | " + code(
        "local o={} local sn={} for k,v in pairs(defines.entity_status) do sn[v]=k end for _,e in pairs(s.find_entities_filtered{type={'assembling-machine','rocket-silo'},area={{880,50},{960,130}}}) do local k=e.name:sub(1,6)..':'..(sn[e.status] or '?') o[k]=(o[k] or 0)+1 end local t={} for k,v in pairs(o) do t[#t+1]=k..'x'..v end local cp=#s.find_entities_filtered{type='corpse',area={{880,50},{960,130}}} rcon.print(table.concat(t,' ')..' corpses '..cp)"), flush=True)
step = sys.argv[1]
if step == "setup":
    print(code("""s.request_to_generate_chunks({920,90},4) s.force_generate_chunk_requests()
      for _,e in pairs(s.find_entities_filtered{area={{870,45},{975,140}}}) do e.destroy() end
      local t={} for x=870,974 do for y=45,139 do t[#t+1]={name='fulgoran-rock',position={x,y}} end end s.set_tiles(t,true,false)
      for n,r in pairs(F.recipes) do r.enabled=true end rcon.print('ground')"""))
    for f, x, y in (("fulg-fuel-1", FX, FY), ("fulg-yard-2", X, Y)):
        print(fk("paste", os.path.abspath(f".game/mod/{f}.fkp"), f"@{x},{y}", "on", "fulgora", "--sim", "--folder", B)[:200])
    lua("feed", f"in:solid-fuel@{FX+33},{FY}:E", f"in:ice@{FX+33},{FY+2}:E", f"pipe:heavy-oil@{FX+33},{FY+16}", f"out:-@{FX},{FY}", f"power:{FX+48},{FY+8}",
        f"in:processing-unit@{X},{Y}:W", f"in:rocket-fuel@{X},{Y+2}:W", f"in:low-density-structure@{X},{Y+3}:W", f"power:{X+45},{Y+8}")
    print(code("""local CU=defines.wire_connector_id.pole_copper local function all(a,b) local sub=s.find_entities_filtered{name='substation',area=a}[1]
        for _,p in pairs(s.find_entities_filtered{type='electric-pole',area=b}) do sub.get_wire_connector(CU,true).connect_to(p.get_wire_connector(CU,true),false,defines.wire_origin.script)
          for _,q in pairs(s.find_entities_filtered{type='electric-pole',position=p.position,radius=9}) do if q~=p then p.get_wire_connector(CU,true).connect_to(q.get_wire_connector(CU,true)) end end end end
      all({{940,60},{960,80}},{{900,58},{935,80}}) all({{940,100},{960,120}},{{900,98},{940,120}})
      for x=870,975,16 do for _,y in pairs{56,96,122} do local p={x+0.5,y+0.5} if s.can_place_entity{name='lightning-rod',position=p,force=F} then s.create_entity{name='lightning-rod',position=p,force=F} end end end
      F.technologies['space-platform-thruster'].researched=true
      local pf=F.create_space_platform{name='yard',planet='fulgora',starter_pack='space-platform-starter-pack'} pf.apply_starter_pack()
      local rp=pf.hub.get_requester_point() local sec=rp.add_section()
      sec.set_slot(1,{value={type='item',name='processing-unit',quality='normal',comparator='='},min=1000000,max=1000000,import_from='fulgora'})
      local n=0 for _,e in pairs(s.find_entities_filtered{name='roboport',area={{890,90},{960,140}}}) do e.get_inventory(defines.inventory.roboport_robot).insert{name='logistic-robot',count=30} n=n+1 end
      local m=0 for _,c in pairs(s.find_entities_filtered{name='storage-chest',area={{890,90},{960,140}}}) do c.get_inventory(1).insert{name='processing-unit',count=4000} m=m+1 end
      rcon.print('ports '..n..' chests '..m)"""))
elif step == "window": window(sys.argv[3], float(sys.argv[2]))
elif step == "restock":
    print(code("for _,c in pairs(s.find_entities_filtered{name='storage-chest',area={{890,90},{960,140}}}) do c.get_inventory(1).insert{name='processing-unit',count=4000} end local h=0 for _,p in pairs(F.platforms) do local i=p.hub.get_inventory(defines.inventory.hub_main) h=h+i.get_item_count('processing-unit') i.clear() end rcon.print('restocked; hub had '..h)"))
