"""A found factory in the modded game: built from its layout, every inlet fed without end, every outlet emptied (by-products
too); what does it make? usage: t_game.py MINUTES FILL name ..."""
import re, subprocess, sys, time, collections
F = 'gamefolder'
def fk(*a, t=115): r = subprocess.run([sys.executable, '-m', 'fk', *a, '--folder', F], capture_output=True, text=True, timeout=t); return (r.stdout + r.stderr).strip()
def lua(t): open('.q.lua', 'w').write(t); return fk('game', '--file', '.q.lua', '--sim')
def play(m): open('.end.plan', 'w').write(f'end +{m}\n'); o = fk('sim', 'play', '.end.plan', '--fresh', '--record', 'k', t=300); 'rror' in o and print(o[-400:])
def ports(src): return [(m[1], m[2], int(m[3]), int(m[4]), float(m[6] or 0), m[7] if False else None) for m in re.finditer(r'^port \w+: (in|out) ([\w-]+) @\((-?\d+), (-?\d+), \w\)( rate=([\d.e-]+)/s)?', open(src).read(), re.M)]
FLUIDQ = 'prototypes.fluid[p[2]]'
def place(names, gap=200):
    print(lua(f'''local s=game.surfaces.lab; s.request_to_generate_chunks({{{gap*len(names)//2},60}},{max(8, gap*len(names)//50)}); s.force_generate_chunk_requests(); s.always_day=true
for _,e in pairs(s.find_entities_filtered{{area={{{{-30,-30}},{{{gap*len(names)},220}}}}}}) do if e.valid and e.type~="character" then e.destroy() end end
local t={{}} for x=-20,{gap*len(names)} do for y=-20,210 do t[#t+1]={{name="lab-dark-1",position={{x,y}}}} end end s.set_tiles(t); s.destroy_decoratives{{}}; rcon.print("land")''')[-300:])
    for i, n in enumerate(names):
        X = gap * i; o = fk('paste', f'{n}.fkp', f'@{X},0', '--sim').replace('\n', ' '); print(n, o[-200:]); P = ports(f'{n}.fk'); t = ','.join(f'{{"{w}","{q}",{x + X},{y},{r}}}' for w, q, x, y, r, _ in P)
        print('  ', lua(f'''local s=game.surfaces.lab; local f="lab"; local bad=0
for _,p in ipairs{{{t}}} do local i=p[1]=="in"; local dx=i and -1 or 1
 if {FLUIDQ} then local q=s.create_entity{{name="infinity-pipe",position={{p[3]+dx+0.5,p[4]+0.5}},force=f}}; if not q then bad=bad+1 else q.set_infinity_pipe_filter({{name=p[2],percentage=i and 1 or 0,mode=i and "at-least" or "at-most"}}) end
 else local l=s.create_entity{{name="loader-1x1",position={{p[3]+dx+0.5,p[4]+0.5}},direction=defines.direction.east,type=i and "output" or "input",force=f}}
 local c=s.create_entity{{name=i and "infinity-chest" or "steel-chest",position={{p[3]+2*dx+0.5,p[4]+0.5}},force=f}}; if not(l and c) then bad=bad+1 end
 if i and c then c.set_infinity_container_filter(1,{{name=p[2],count=100,mode="at-least",index=1}}) end end end
local ps=s.find_entities_filtered{{type="electric-pole",area={{{{{X}-1,-1}},{{{X + gap - 30},210}}}}}}; local nets,k={{}},0; for _,q in pairs(ps) do if not nets[q.electric_network_id] then nets[q.electric_network_id]=q; k=k+1 end end
for _,q in pairs(nets) do local e=s.create_entity{{name="electric-energy-interface",position={{{X}+30,-8}},force=f}}; if e then e.electric_buffer_size=1e10; e.power_production=1e9; e.energy=1e10 end
 local sub=s.create_entity{{name="substation",position={{{X}+33,-8}},force=f}}; if sub then sub.get_wire_connector(defines.wire_connector_id.pole_copper,true).connect_to(q.get_wire_connector(defines.wire_connector_id.pole_copper,true),false,defines.wire_origin.script) end end
rcon.print("feeds bad "..bad..", poles "..#ps..", pole networks "..k)'''))
TOTAL = collections.Counter()
def look(gap=200):
    o = lua('''local s=game.surfaces.lab; local o={game.tick}; for _,e in pairs(s.find_entities_filtered{type={"assembling-machine","furnace"}}) do local st="?" for k,v in pairs(defines.entity_status) do if v==e.status then st=k end end local r=e.get_recipe() or (e.previous_recipe and e.previous_recipe.name); o[#o+1]=math.floor(e.position.x/%d).."|"..e.name.."/"..(r and (r.name.name or r.name) or "-").."|"..e.products_finished.."|"..st end
local sum={} for _,c in pairs(s.find_entities_filtered{name="steel-chest"}) do for _,i in pairs(c.get_inventory(1).get_contents()) do local k=math.floor(c.position.x/%d).."|OUT|"..i.name; sum[k]=(sum[k] or 0)+i.count end c.get_inventory(1).clear() end for k,v in pairs(sum) do o[#o+1]=k.."|"..v end rcon.print(table.concat(o,"\\n"))''' % (gap, gap)); L = o.split('\n')
    if not L[0].strip().isdigit(): raise SystemExit(o[-500:])
    R = [l.split('|') for l in L[1:] if l.count('|') == 3]                       # the chests were emptied: keep the count here
    for q in R:
        if q[1] == 'OUT': TOTAL[q[0], q[2]] += int(q[3])
    return int(L[0]), [q for q in R if q[1] != 'OUT'] + [[k[0], 'OUT', k[1], str(v)] for k, v in TOTAL.items()]
def run(m):
    m = float(m)
    while m > 0: play(f'{min(m, 5):g}m'); m -= 5; m > 0 and look()
if __name__ == '__main__':
    mins, fill = sys.argv[1:3]; names = sys.argv[3:]; place(names); run(fill); a = look(); run(mins); b = look(); dt = (b[0] - a[0]) / 3600; print(f'after {fill} min of filling, over {dt:.1f} min:')
    for i, n in enumerate(names):
        k = str(i); A = {r[2]: int(r[3]) for r in a[1] if r[0] == k and r[1] == 'OUT'}; Z = collections.Counter()
        for w, q, x, y, r, _ in ports(f'{n}.fk'):
            if w == 'out': Z[q] += r * 60
        M = [r for r in b[1] if r[0] == k and r[1] != 'OUT']; idle = [r[1] for r in M if r[2] == '0']
        print(f'{n}: made a minute', {r[2]: round((int(r[3]) - A.get(r[2], 0)) / dt, 1) for r in b[1] if r[0] == k and r[1] == 'OUT'}, '| asked', {q: round(v, 1) for q, v in Z.items()}, f'| never ran: {len(idle)} of {len(M)}', idle[:6], '| now', dict(collections.Counter(r[3] for r in M)))
