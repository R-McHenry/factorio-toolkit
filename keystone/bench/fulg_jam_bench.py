"""The mended sorter shut up for hours, on flat ground on Fulgora, lightning on:
fulg_jam_bench.py setup | run N LABEL (N windows of 20 game minutes) | open (the proof copy's outputs) | why NAME
(game .game/fulg; compile fulg_make.py scrap 1). Given free: ground, endless scrap, power, rods by the feeds, the drains
(an infinity chest that takes away). A lane with no drain is an output shut.
Copies: "all" two segments with every output shut; one segment for each of ten goods, that good's output shut and the
rest drained."""
import os, sys
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fulg_bench.py")).read().split("sys.path.insert(0, H)")[0])
sys.path.insert(0, H)
from fulg_gen_info import GOODS, lane_row
def code(body):
    o = fk("game", "local s,F=game.planets.fulgora.surface or game.planets.fulgora.create_surface(),game.forces.player " + body, "--sim", "--folder", B)
    if "Cannot execute" in o: sys.exit(o[:600])
    return o.strip()
ALONE = ["processing-unit", "low-density-structure", "electronic-circuit", "iron-gear-wheel", "battery", "holmium-ore", "concrete", "ice", "steel-plate", "solid-fuel"]
COPIES = {"all": (870, 60, 2), "single": (980, 60, 1)}      # both with every output shut
for i, good in enumerate(ALONE): COPIES[good] = (870 + 50 * (i % 5), -130 + 90 * (i // 5), 1)
def drain(x, y):
    return (f"for k=1,2 do s.create_entity{{name='fast-transport-belt',position={{{x}-k+0.5,{y}+0.5}},direction=12,force=F}} end "
            f"s.create_entity{{name='fast-loader',position={{{x}-3,{y}+0.5}},direction=12,type='input',force=F}} "
            f"s.create_entity{{name='infinity-chest',position={{{x}-4.5,{y}+0.5}},force=F}}.remove_unfiltered_items=true ")
def read():
    q = ",".join(f"{{{x},{y},{n}}}" for x, y, n in COPIES.values())
    return [float(v) for v in code("local o={game.tick} for _,q in pairs{" + q + "} do local x,y,n,c=q[1],q[2],q[3],0 "
        "for _,e in pairs(s.find_entities_filtered{name='recycler',area={{x,y},{x+36*n,y+64}}}) do local r,p=e.position.y-y,(e.position.x-x)%36 "
        "if r>17 and r<23 and p>6 and p<30 then c=c+e.products_finished end end o[#o+1]=c end rcon.print(table.concat(o,' '))").split()]
step = sys.argv[1]
if step == "setup":
    print(code("""s.request_to_generate_chunks({1000,0},9) s.force_generate_chunk_requests()
      for _,e in pairs(s.find_entities_filtered{area={{850,-150},{1140,135}}}) do e.destroy() end
      local t={} for x=850,1139 do for y=-150,134 do t[#t+1]={name='fulgoran-rock',position={x,y}} end end s.set_tiles(t,true,false)
      for _,v in pairs(F.technologies) do v.researched=false end F.reset_technology_effects()
      for _,n in pairs({'logistics','logistics-2','fast-inserter','bulk-inserter','recycling','planet-discovery-fulgora'}) do F.technologies[n].researched=true end
      for n,r in pairs(F.recipes) do r.enabled=true end rcon.print('ground')"""))
    for name, (x, y, n) in COPIES.items():
        for k in range(n):
            fk("paste", os.path.abspath(".game/mod/fulg-scrap-1.fkp"), f"@{x + 36 * k},{y}", "on", "fulgora", "--sim", "--folder", B)
            lua("feed", f"in:scrap@{x + 36 * k + 17},{y}:N")
        if name not in ("all", "single"):
            code("".join(drain(x, y + lane_row(i)) for i, (g, e) in enumerate(GOODS) if g != name) + "rcon.print('drains')")
        code(f"""s.create_entity{{name='electric-energy-interface',position={{{x - 4},{y + 9}}},force=F}} s.create_entity{{name='medium-electric-pole',position={{{x - 0.5},{y + 8.5}}},force=F}}
          s.create_entity{{name='medium-electric-pole',position={{{x - 0.5},{y + 1.5}}},force=F}} s.create_entity{{name='medium-electric-pole',position={{{x - 0.5},{y + 17.5}}},force=F}}
          for _,q in pairs{{{{-6,3}},{{-6,20}},{{-6,38}},{{-6,55}},{{8,-4}},{{26,-4}},{{44,-4}},{{62,-4}}}} do local p={{{x}+q[1]+0.5,{y}+q[2]+0.5}} if q[1]<36*{n} and s.can_place_entity{{name='lightning-rod',position=p,force=F}} then s.create_entity{{name='lightning-rod',position=p,force=F}} end end
          local CU=defines.wire_connector_id.pole_copper for _,p in pairs(s.find_entities_filtered{{type='electric-pole',area={{{{{x}-3,{y}}},{{{x}+36*{n},{y}+20}}}}}}) do
            for _,q in pairs(s.find_entities_filtered{{type='electric-pole',position=p.position,radius=9}}) do if q~=p then p.get_wire_connector(CU,true).connect_to(q.get_wire_connector(CU,true)) end end end rcon.print('power')""")
        print("copy", name, flush=True)
elif step == "open":
    x, y, n = COPIES["all"]
    print(code("".join(drain(x, y + lane_row(i)) for i, (g, e) in enumerate(GOODS)) + "rcon.print('opened')"))
elif step == "run":
    a = read()
    for w in range(int(sys.argv[2])):
        fk("sim", "run", "1200s", "--folder", B); b = read(); m = (b[0] - a[0]) / 3600
        print(f"{sys.argv[3]} to {b[0] / 3600:.0f} min: scrap/min " + " | ".join(f"{name.split('-')[0] if name != 'low-density-structure' else 'LDS'} {(b[i + 1] - a[i + 1]) / m:.0f}" for i, name in enumerate(COPIES)), flush=True)
        a = b
elif step == "why":
    x, y, n = COPIES[sys.argv[2]]
    print(code(f"""local sn={{}} for k,v in pairs(defines.entity_status) do sn[v]=k end local o={{}} local c={{}}
      for _,e in pairs(s.find_entities_filtered{{type={{'furnace','inserter'}},area={{{{{x},{y}}},{{{x + 36 * n},{y + 64}}}}}}}) do local r=math.floor(e.position.y-({y})) local k=(r<7 and 'oneway' or r<14 and 'loops' or 'sort')..'.'..e.name:sub(1,4)..':'..(sn[e.status] or '?') c[k]=(c[k] or 0)+1 end
      for k,v in pairs(c) do o[#o+1]=k..'x'..v end local lost=#s.find_entities_filtered{{type='corpse',area={{{{{x}-6,{y}-6}},{{{x + 36 * n},{y + 64}}}}}}}
      for _,row in pairs{{0,6,7,13,30,32}} do local t='row'..row..' ' for xx={x},{x}+35 do local e=s.find_entities_filtered{{position={{xx+0.5,{y}+row+0.5}},type={{'transport-belt','underground-belt','splitter'}}}}[1] local ch='.' if e then local m=0 for i=1,e.get_max_transport_line_index() do m=m+e.get_transport_line(i).get_item_count() end ch=m==0 and '-' or (m>=8 and '#' or tostring(m)) end t=t..ch end o[#o+1]=t end
      rcon.print(table.concat(o,'\\n')..'\\ncorpses '..lost)"""))
