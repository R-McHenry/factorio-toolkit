"""A found factory in the game: built from its layout, every inlet fed without end, every outlet emptied; what does it make?"""
import re, subprocess, sys, time
F = 'gamefolder'
def fk(*a): r = subprocess.run([sys.executable, '-m', 'fk', *a, '--sim', '--folder', F], capture_output=True, text=True, timeout=115); return (r.stdout + r.stderr).strip()
def lua(t): open('.q.lua', 'w').write(t); return fk('game', '--file', '.q.lua')
def ports(src): return [(m[1], m[2], int(m[3]), int(m[4])) for m in re.finditer(r'^port \w+: (in|out) ([\w-]+) @\((\d+), (\d+)', open(src).read(), re.M)]
if __name__ == '__main__':
    names = sys.argv[2:]; mins = float(sys.argv[1])
    print(lua('''local s=game.surfaces[1]; s.request_to_generate_chunks({150,0},12); s.force_generate_chunk_requests(); s.always_day=true
for _,e in pairs(s.find_entities_filtered{area={{-30,-30},{350,150}}}) do if e.valid and e.type~="character"  then e.destroy() end end
local t={} for x=-20,340 do for y=-20,150 do t[#t+1]={name="lab-dark-1",position={x,y}} end end s.set_tiles(t); s.destroy_decoratives{}; game.forces.player.reset(); game.forces.player.research_all_technologies(); rcon.print("land")''')[-200:])
    for i, n in enumerate(names):
        X = 100 * i; print(n, fk('paste', f'{n}.fkp', f'@{X},0')[-160:].replace('\n', ' '))
        P = ports(f'{n}.fk'); t = ','.join(f'{{"{w}","{q}",{x + X},{y}}}' for w, q, x, y in P)
        print(lua(f'''local s=game.surfaces[1]; local f="player"; local bad=0
for _,p in ipairs{{{t}}} do local i=p[1]=="in"; local dx=i and -1 or 1
 local l=s.create_entity{{name="loader-1x1",position={{p[3]+dx+0.5,p[4]+0.5}},direction=defines.direction.east,type=i and "output" or "input",force=f}}
 local c=s.create_entity{{name=i and "infinity-chest" or "steel-chest",position={{p[3]+2*dx+0.5,p[4]+0.5}},force=f}}; if not(l and c) then bad=bad+1 end
 if i and c then c.set_infinity_container_filter(1,{{name=p[2],count=100,mode="at-least",index=1}}) end end
local ps=s.find_entities_filtered{{type="electric-pole",area={{{{{X}-1,-1}},{{{X}+102,132}}}}}}; local e=s.create_entity{{name="electric-energy-interface",position={{{X}+30,-6}},force=f}}; e.electric_buffer_size=1e9; e.power_production=1e8; e.energy=1e9
local sub=s.create_entity{{name="substation",position={{{X}+33,-6}},force=f}}; local best,bd; for _,q in pairs(ps) do local d=(q.position.x-{X}-33)^2+(q.position.y+6)^2; if not bd or d<bd then best,bd=q,d end end
local nets={{}}; local k=0; for _,q in pairs(ps) do if not nets[q.electric_network_id] then nets[q.electric_network_id]=true; k=k+1 end end
local w1=sub.get_wire_connector(defines.wire_connector_id.pole_copper,true); local w2=best.get_wire_connector(defines.wire_connector_id.pole_copper,true); w1.connect_to(w2,false,defines.wire_origin.script)
rcon.print("feeds bad "..bad..", poles "..#ps..", pole networks "..k..", linked "..tostring(sub.electric_network_id==best.electric_network_id))'''))
    def look():
        o = lua('''local s=game.surfaces[1]; local o={game.tick}; for _,e in pairs(s.find_entities_filtered{type="assembling-machine"}) do local st="?" for k,v in pairs(defines.entity_status) do if v==e.status then st=k end end local r=e.get_recipe(); o[#o+1]=math.floor(e.position.x/100).."|"..(r and r.name or "-").."|"..e.products_finished.."|"..st end
local sum={} for _,c in pairs(s.find_entities_filtered{name="steel-chest"}) do for _,i in pairs(c.get_inventory(1).get_contents()) do local k=math.floor(c.position.x/200).."|OUT|"..i.name; sum[k]=(sum[k] or 0)+i.count end end for k,v in pairs(sum) do o[#o+1]=k.."|"..v end rcon.print(table.concat(o,"\\n"))'''); L = o.split('\n'); return int(L[0]), [l.split('|') for l in L[1:] if l.count('|') == 3]
    def play(m): open('.end.plan', 'w').write(f'end +{m}\n'); r = subprocess.run([sys.executable, '-m', 'fk', 'sim', 'play', '.end.plan', '--fresh', '--record', 'k', '--folder', F], capture_output=True, text=True, timeout=115); r.returncode and print((r.stdout + r.stderr)[-300:])
    play('4m'); a = look(); play(f'{int(mins)}m'); b = look(); dt = (b[0] - a[0]) / 3600; print(f'after 4 min of filling, over {dt:.1f} min:')
    for i, n in enumerate(names):
        A = {r[2]: int(r[3]) for r in a[1] if r[0] == str(i) and r[1] == 'OUT'}; print(n, 'packs a minute:', {r[2]: round((int(r[3]) - A.get(r[2], 0)) / dt, 1) for r in b[1] if r[0] == str(i) and r[1] == 'OUT'}, '| machines never used:', sum(1 for r in b[1] if r[0] == str(i) and r[1] != 'OUT' and r[2] == '0'), 'of', sum(1 for r in b[1] if r[0] == str(i) and r[1] != 'OUT'), '| wanted a minute:', {m[1]: round(float(m[2]) * 60, 1) for m in re.finditer(r'out ([\w-]+) @.*rate=([\d.]+)', open(f'{n}.fk').read())})
