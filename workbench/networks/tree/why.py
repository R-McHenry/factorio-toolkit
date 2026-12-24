"""Who stands still, where, and what for? python3.12 why.py NAME TRAINS SEED MINUTES"""
import sys, bench, designs, game, model, agree, collections, json
name, n, seed, mins = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); S, T, ex = designs.get(name)
print('game agrees:', agree.agrees(T, 'agree#0')); r = bench.run([(S, T, n, seed)], minutes=mins, every=float(sys.argv[5]) if len(sys.argv) > 5 else 1); nm = f'{S.name}-{n}#0'
o = game.lua(f'''local B=BENCH["{nm}"]; local N={{}} for k,v in pairs(defines.train_state) do N[v]=k end; local o={{}}
for i,t in ipairs(B.trains) do local r=B.at[i]; local a,b=t.carriages[1],t.carriages[3]; local s=t.signal; o[#o+1]=i.."|"..N[t.state].."|"..string.format("%.1f,%.1f|%.1f,%.1f",a.position.x,a.position.y,b.position.x,b.position.y).."|"..tostring(r.to).."|"..tostring(r.from).."|"..(game.tick-r.moved).."|"..(s and (s.name.." "..s.position.x..","..s.position.y) or "").."|"..tostring(r.here) end rcon.print(table.concat(o,"\\n"))''')
rows = [l.split('|') for l in o.split('\n')]; json.dump(rows, open('results/why.json', 'w'))
for q in sorted(rows, key=lambda q: -int(q[6])): 
    if q[8] == 'nil': print(q[:8])
