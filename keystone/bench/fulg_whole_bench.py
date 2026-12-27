"""Scrap mine -> sorter (4 segments) -> packs (2 segments), on lightning power, on flat ground on Fulgora, lightning on.
fulg_whole_bench.py setup|run MINUTES LABEL  (game .game/fulg). Compile first: fulg_make.py scrap 4, packs 1, mine 3;
fulg_whole_make.py. Given free: the ground, the scrap under the drills, heavy oil by an infinity pipe (the offshore
pump's part), the drains for packs, processing units and LDS (the rockets' part), extra lightning rods round the belts."""
import os, sys
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fulg_bench.py")).read().split("sys.path.insert(0, H)")[0])
sys.path.insert(0, H)
from fulg_gen_info import GOODS, lane_row
def code(body): return fk("game", "local s,F=game.planets.fulgora.surface,game.forces.player " + body, "--sim", "--folder", B).strip()
def paste(f, x, y): return fk("paste", os.path.abspath(f".game/mod/{f}.fkp"), f"@{x},{y}", "on", "fulgora", "--sim", "--folder", B).strip().split("\n")[0]
def read():
    o = code("local o={game.tick} local st=F.get_item_production_statistics(s) "
             "for _,n in pairs{'scrap','holmium-ore','electromagnetic-science-pack','processing-unit','low-density-structure','battery','electronic-circuit'} do o[#o+1]=st.get_input_count(n) o[#o+1]=st.get_output_count(n) end "
             "local got={} for _,c in pairs(s.find_entities_filtered{name='steel-chest',area={{1270,-40},{1560,200}}}) do local i=c.get_inventory(1) for _,q in pairs(i.get_contents()) do got[q.name]=(got[q.name] or 0)+q.count end i.clear() end "
             "for _,n in pairs{'electromagnetic-science-pack','processing-unit','low-density-structure'} do o[#o+1]=got[n] or 0 end "
             "local c,e=0,0 for _,a in pairs(s.find_entities_filtered{name='accumulator',area={{1270,60},{1560,200}}}) do c=c+1 e=e+a.energy end o[#o+1]=c o[#o+1]=math.floor(e/1e6) "
             "local off=0 for _,m in pairs(s.find_entities_filtered{type={'assembling-machine','furnace','mining-drill'},area={{1270,-40},{1560,70}}}) do if m.status==defines.entity_status.no_power or m.status==defines.entity_status.low_power then off=off+1 end end o[#o+1]=off "
             "o[#o+1]=#s.find_entities_filtered{type='corpse',area={{1270,-40},{1560,200}}} rcon.print(table.concat(o,' '))")
    return [float(x) for x in o.split()]
step = sys.argv[1]; RODS = os.environ.get("RODS") == "1"
if step == "setup":
    print(code("""s.request_to_generate_chunks({1400,60},8) s.force_generate_chunk_requests()
      for _,e in pairs(s.find_entities_filtered{area={{1270,-40},{1560,200}}}) do e.destroy() end
      local t={} for x=1270,1559 do for y=-40,199 do t[#t+1]={name='fulgoran-rock',position={x,y}} end end s.set_tiles(t,true,false)
      for k=0,3 do for x=1400+36*k+17,1400+36*k+38 do for y=-19,-3 do s.create_entity{name='scrap',position={x+0.5,y+0.5},amount=200000} end end end rcon.print('ground')"""))
    print(paste("fulg-scrap-4", 1400, 0))
    print(paste("fulg-packs-seg", 1330, 20)); print(paste("fulg-packs-seg", 1286, 20))
    print(paste("fulg-join", 0, 0))
    for k in range(4):
        print(paste("fulg-mine-3", 1400 + 36 * k + 19, -16))
        print(code(f"""for y=-11,-1 do s.create_entity{{name='fast-transport-belt',position={{{1400+36*k+18}+0.5,y+0.5}},direction=8,force=F}} end rcon.print('scrap belt')"""))
    for i in range(8):
        for j in range(6 if RODS else 5):       # RODS=1: what the first base has, for collectors are studied with its packs
            paste("fulg-rodpower-1" if RODS else "fulg-power-1", 1290 + 18 * i, 75 + 18 * j)
    lua("feed", "pipe:heavy-oil@1373,53")
    for name, (x, y) in (("pk", (1286, 59)), ("PU", (1400, lane_row(10))), ("LDS", (1400, lane_row(5)))):
        lua("feed", f"out:-@{x},{y}")
    print(code("""-- rods round the belts and poles to carry the power from the field
      local n=0 for x=1280,1548,12 do for _,y in pairs{-24,-2,14,66} do if s.can_place_entity{name='lightning-rod',position={x+0.5,y+0.5},force=F} then s.create_entity{name='lightning-rod',position={x+0.5,y+0.5},force=F} n=n+1 end end end
      local m=0 for x=1288,1540,7 do for y=57,73,8 do local p={x+0.5,y+0.5} if s.can_place_entity{name='medium-electric-pole',position=p,force=F} then s.create_entity{name='medium-electric-pole',position=p,force=F} m=m+1 end end end
      for _,q in pairs{{1391,8},{1383,8},{1376,8},{1391,16},{1376,16},{1376,24},{1376,32},{1376,40},{1376,48},{1376,56},{1391,-6},{1398,1},{1391,1}} do local p={q[1]+0.5,q[2]+0.5} if s.can_place_entity{name='medium-electric-pole',position=p,force=F} then s.create_entity{name='medium-electric-pole',position=p,force=F} end end
      rcon.print('rods '..n..' poles '..m)"""))
    print(code("""local n=0 for _,p in pairs(s.find_entities_filtered{type='electric-pole',area={{1270,-40},{1560,200}}}) do local c=p.get_wire_connector(defines.wire_connector_id.pole_copper,true)
        for _,q in pairs(s.find_entities_filtered{type='electric-pole',position=p.position,radius=p.prototype.get_max_wire_distance()}) do
          if q~=p and c.connect_to(q.get_wire_connector(defines.wire_connector_id.pole_copper,true)) then n=n+1 end end end
      local nets={} for _,m in pairs(s.find_entities_filtered{type={'assembling-machine','furnace','mining-drill'},area={{1270,-40},{1560,70}}}) do local k=0 local p=s.find_entities_filtered{type='electric-pole',area={{m.position.x-9,m.position.y-9},{m.position.x+9,m.position.y+9}}}[1] if m.is_connected_to_electric_network() then k=m.electric_network_id end nets[k]=(nets[k] or 0)+1 end
      rcon.print('wires '..n..' machines by network '..serpent.line(nets))"""))
    print(lua("grids", 1270, -40, 1560, 200))
elif step == "run":
    mins = float(sys.argv[2]); a = read(); run(int(mins * 60)); b = read(); m = (b[0] - a[0]) / 3600
    names = ["scrap", "holmium", "packs_made", "PU", "LDS", "battery", "green"]
    made = {n: (b[1 + 2 * i] - a[1 + 2 * i]) / m for i, n in enumerate(names)}
    used = {n: (b[2 + 2 * i] - a[2 + 2 * i]) / m for i, n in enumerate(names)}
    got = b[15:18]
    print(f"--- {sys.argv[3]} to tick {b[0]:.0f} ({m:.0f} min): scrap used {used['scrap']:.0f}/min | delivered/min packs {got[0]/m:.1f} PU {got[1]/m:.0f} LDS {got[2]/m:.0f} | packs made {made['packs_made']:.1f} | "
          f"accumulators {b[18]:.0f} {b[19]:.0f} MJ now | machines unpowered now {b[20]:.0f} | corpses {b[21]:.0f}", flush=True)
