"""chkpart.py PART: entities of a part that do not stand on the bench, and what stands on their tiles"""
import sys,json,subprocess
from tern import *
l=read_layout(f'out/{sys.argv[1]}.fkp'); own=[(e.name,*l.xy(e)) for k,e in l.entities.items() if not k.startswith('+st')]
lua='local t={'+','.join('{"%s",%d,%d}'%q for q in own)+'} local s=game.surfaces.nauvis local n=0 for _,q in ipairs(t) do local a={{q[2]-0.9,q[3]-0.9},{q[2]+0.9,q[3]+0.9}} if s.count_entities_filtered{name=q[1],area=a}==0 then n=n+1 if n<25 then local r="" for _,e in pairs(s.find_entities_filtered{area={{q[2],q[3]},{q[2]+0.99,q[3]+0.99}}}) do r=r.." "..e.name..(e.name=="entity-ghost" and "("..e.ghost_name..")" or "") end rcon.print(q[1].." "..q[2]..","..q[3].." tile "..s.get_tile(q[2],q[3]).name..r) end end end rcon.print("missing "..n.." of "..#t)'
open('chk_tmp.lua','w').write(lua)
print(subprocess.run([sys.executable,'-m','fk','game','--sim','--folder','C:/fk/.game/tern-bench','--file','chk_tmp.lua'],capture_output=True,text=True).stdout[:3000])
