"""netmix.py PART: what lies on each net's belts on the bench, by net, and the first cells of every item that is not the most common"""
import sys,subprocess,collections
from tern import *
l=read_layout(f'out/{sys.argv[1]}.fkp'); own=[(k,l.xy(e)) for k,e in l.entities.items() if e.name in ('transport-belt','underground-belt','splitter')]
lua='local s=game.surfaces.nauvis local o={} for _,q in ipairs({'+','.join('{%d,%d}'%tuple(p) for _,p in own)+'}) do local e=s.find_entities_filtered{type={"transport-belt","underground-belt","splitter"},area={{q[1]+0.1,q[2]+0.1},{q[1]+0.9,q[2]+0.9}}}[1] local r={} if e then for i=1,2 do for _,c in pairs(e.get_transport_line(i).get_contents()) do r[#r+1]=(i==1 and "L" or "R")..c.name end end end o[#o+1]=table.concat(r,"+") end rcon.print(table.concat(o,"|"))'
open('mix_tmp.lua','w').write(lua)
out=subprocess.run([sys.executable,'-m','fk','game','--sim','--folder','C:/fk/.game/tern-bench','--file','mix_tmp.lua'],capture_output=True,text=True).stdout.strip().split('|')
N=collections.defaultdict(lambda: collections.defaultdict(list))
for (k,p),r in zip(own,out):
    n=k.split('/')[0] if k.startswith('~') else k.rsplit('/',1)[0]
    for q in filter(None,r.split('+')): N[n][q].append(tuple(p))
for n,d in sorted(N.items()):
    items={q[1:] for q in d}
    if len(items)>1 or n.startswith('~'): print(n,{q:(len(v),v[:3]) for q,v in d.items()})
