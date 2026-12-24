"""flow2.py x,y ...: flowm.py in one process: items a minute through belt cells of the bench, by kind and lane"""
import sys,collections,os
from fk.planner import game as pgame
g=pgame.attach(os.environ.get('B',r'C:\fk\.game\tern-bench')); cells=sys.argv[1:]; N=40; st=8
seen=collections.defaultdict(set)
lua="local s=game.surfaces[1] local o={} for _,c in pairs{%s} do local e=s.find_entities_filtered{position={c[1]+.5,c[2]+.5},type={'transport-belt','underground-belt','splitter'}}[1] if e then for i=1,e.get_max_transport_line_index() do for _,d in pairs(e.get_transport_line(i).get_detailed_contents()) do o[#o+1]=c[1]..','..c[2]..'|'..i..'|'..d.stack.name..'|'..d.unique_id end end end end rcon.print(table.concat(o,';'))"%','.join('{%s}'%c for c in cells)
t=g.tick(); t0=t
for i in range(N):
    for w in g.lua(lua).strip().split(';'):
        if w: c,l,n,u=w.split('|'); seen[c].add((l,n,u))
    t+=st; g.run_to(t)
for c in cells:
    k=collections.Counter((l,n) for l,n,u in seen[c]); print(c,{f'{l}:{n}':round(b*3600/(st*N)) for (l,n),b in sorted(k.items())})
