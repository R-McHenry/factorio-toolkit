"""How fast do construction robots build? One roboport with N robots and a chest of what is wanted, M ghosts round a place D tiles away.
Each case on a surface of its own; how many ghosts are left is looked at twice a second."""
import game, sys, json, itertools, math
HERE = game.HERE
def case(name, N, D, M, what='transport-belt', speed=0.0, ports=1, storage=0, spread=None):
    """robots leave their port; the ghosts fill a block whose middle is D tiles east of the port."""
    return f'''do local s=game.create_surface("{name}#",{{width=600,height=400}}); s.generate_with_lab_tiles=true; s.request_to_generate_chunks({{40,0}},6); s.force_generate_chunk_requests()
local f=game.create_force("F{name}"); f.worker_robots_speed_modifier={speed}; f.worker_robots_storage_bonus={storage}; f.research_all_technologies(); f.worker_robots_speed_modifier={speed}; f.worker_robots_storage_bonus={storage}
local function put(t) t.force=f; local e=s.create_entity(t); if not e then error("no "..t.name) end return e end
put{{name="electric-energy-interface",position={{-20,-20}}}}; put{{name="substation",position={{-8,-4}}}}; put{{name="substation",position={{-16,-14}}}}
local left={N}; for i=1,{ports} do local p=put{{name="roboport",position={{-4*((i-1)%3),4*math.floor((i-1)/3)}}}}; local n=math.ceil(left/({ports}-i+1)); left=left-n; for k=1,math.ceil(n/50) do p.get_inventory(defines.inventory.roboport_robot).insert{{name="construction-robot",count=math.min(50,n-50*(k-1))}} end end
local size=prototypes.entity["{what}"].tile_width; local side=math.ceil(math.sqrt({M})); local step={spread or 0}>0 and {spread or 0} or size
local item=prototypes.entity["{what}"].items_to_place_this[1]
for c=1,math.ceil({M}/(item.count and 1000 or 1000))+3 do put{{name="passive-provider-chest",position={{3.5+c%4,-3.5-math.floor(c/4)}}}} end
local ch=s.find_entities_filtered{{name="passive-provider-chest"}}; local need={M}+20; for _,c in ipairs(ch) do if need>0 then need=need-c.insert{{name=item.name,count=need}} end end
if need>0 then error("chests too small "..need) end
local n=0; for i=0,side-1 do for j=0,side-1 do if n<{M} then n=n+1; s.create_entity{{name="entity-ghost",inner_name="{what}",position={{{D}+(i-side/2+0.5)*step,(j-side/2+0.5)*step}},force=f,direction=0}} end end end end '''
LOOK = '''local o={} for _,s in pairs(game.surfaces) do if s.name:find("#") then local g=s.count_entities_filtered{type="entity-ghost"}; local f=game.forces["F"..s.name:sub(1,-2)]
 local n=f.logistic_networks[s.name] and f.logistic_networks[s.name][1]; local q,w=0,0; for _,p in pairs(s.find_entities_filtered{name="roboport"}) do local c=p.logistic_cell; q=q+c.charging_robot_count; w=w+c.to_charge_robot_count end
 o[#o+1]=s.name:sub(1,-2)..","..g..","..(n and n.available_construction_robots or -1)..","..q..","..w end end return table.concat(o,"|")'''
def run(cases, seconds, every=0.5):
    game.clear(); game.lua('for n in pairs(game.forces) do if n:find("^F") then game.merge_forces(n,"neutral") end end rcon.print("ok")'); game.play('1s')
    for i in range(0, len(cases), 4): game.lua(' '.join(case(**c) for c in cases[i:i+4]) + ' rcon.print("ok")')
    out = {c['name']: [] for c in cases}
    for t, o in game.watch(LOOK, seconds, every):
        for l in o.split('|'):
            n, *v = l.split(','); out[n].append((t, *map(int, v)))
    return out
def rate(rows, M):
    """Things a second between the first tenth and the last fifth, and the whole time."""
    t0 = rows[0][0]; a = next((r for r in rows if r[1] <= 0.9 * M), None); b = next((r for r in rows if r[1] <= 0.2 * M), None); e = next((r for r in rows if r[1] == 0), None)
    return (round((a[1] - b[1]) / ((b[0] - a[0]) / 60), 3) if a and b and b[0] > a[0] else None), (e[0] - t0) / 60 if e else None, max(r[4] for r in rows)
if __name__ == '__main__':
    C = [dict(name=f'n{N}d{D}', N=N, D=D, M=max(60, 6 * N)) for N in (10, 25, 50) for D in (15, 30, 45)]
    R = run(C, 120)
    for c in C: r = rate(R[c['name']], c['M']); print(c['name'], 'M', c['M'], 'a second', r[0], 'each robot', r[0] and round(c['N'] / r[0], 1), 's a thing; all in', r[1], 'waiting to charge at the most', r[2], flush=True)
