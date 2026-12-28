"""The belt bench on flat ground on Fulgora, gears and power free: fulg_belts_bench.py  (game .game/fulg; compile
fulg_make.py belts 1)."""
import os, sys
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fulg_bench.py")).read().split("sys.path.insert(0, H)")[0])
X, Y = 900, 200
def code(body): return fk("game", "local s,F=game.planets.fulgora.surface or game.planets.fulgora.create_surface(),game.forces.player " + body, "--sim", "--folder", B).strip()
code(f"s.request_to_generate_chunks({{{X},{Y}}},3) s.force_generate_chunk_requests() rcon.print('gen')")
print(code(f"""for _,e in pairs(s.find_entities_filtered{{area={{{{{X-10},{Y-10}}},{{{X+40},{Y+30}}}}}}}) do e.destroy() end
  local t={{}} for x={X-10},{X+39} do for y={Y-10},{Y+29} do t[#t+1]={{name='fulgoran-rock',position={{x,y}}}} end end s.set_tiles(t,true,false)
  for n,r in pairs(F.recipes) do r.enabled=true end rcon.print('ground')"""))
fk("paste", os.path.abspath(".game/mod/fulg-belts-1.fkp"), f"@{X},{Y}", "on", "fulgora", "--sim", "--folder", B)
lua("feed", f"in:iron-gear-wheel@{X+13},{Y}:E", f"power:{X+22},{Y+6}")
code(f"""local sub=s.find_entities_filtered{{name='substation',position={{{X+25},{Y+6}}},radius=3}}[1] for _,p in pairs(s.find_entities_filtered{{name='medium-electric-pole',area={{{{{X},{Y}}},{{{X+14},{Y+10}}}}}}}) do sub.get_wire_connector(defines.wire_connector_id.pole_copper,true).connect_to(p.get_wire_connector(defines.wire_connector_id.pole_copper,true),false,defines.wire_origin.script) end rcon.print('wired')""")
def read(): return [float(v) for v in code("local st=F.get_item_production_statistics(s) local c=0 for _,ch in pairs(s.find_entities_filtered{name='passive-provider-chest',area={{890,190},{940,230}}}) do c=c+ch.get_inventory(1).get_item_count('transport-belt') end rcon.print(game.tick..' '..st.get_input_count('transport-belt')..' '..st.get_output_count('iron-gear-wheel')..' '..c)").split()]
fk("sim", "run", "60s", "--folder", B)
for k in (2, 5):
    a = read(); fk("sim", "run", f"{k*60}s", "--folder", B); b = read(); m = (b[0]-a[0])/3600
    print(f"{k} min: belts {(b[1]-a[1])/m:.0f}/min, gears taken {(b[2]-a[2])/m:.0f}/min, in the chest {b[3]:.0f}", flush=True)
