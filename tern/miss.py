"""miss.py PART...: what of a compiled part does not stand in the bench's game now"""
import sys,subprocess
from fk.api import *
from tern import CAT
B=r'C:\fk\.game\tern-bench'
for p in sys.argv[1:]:
    l=read_layout(f'out/{p}.fkp'); own={k:e for k,e in l.entities.items() if not k.startswith('+st')}
    xs=[l.xy(e) for e in own.values()]; x0=min(x for x,y in xs)-2; x1=max(x for x,y in xs)+4; y0=min(y for x,y in xs)-2; y1=max(y for x,y in xs)+4
    lua=f"local o={{}} for _,e in pairs(game.surfaces[1].find_entities_filtered{{force='player',area={{{{{x0},{y0}}},{{{x1},{y1}}}}}}}) do local b=e.bounding_box o[#o+1]=e.name..' '..math.floor(e.position.x*2)..' '..math.floor(e.position.y*2)..' '..e.direction..' '..tostring(e.type=='assembling-machine' and e.get_recipe() and e.get_recipe().name or '-') end rcon.print(table.concat(o,'|'))"
    r=subprocess.run([sys.executable,'-m','fk','game','--sim','--folder',B,lua],capture_output=True,text=True,encoding='utf-8').stdout
    S={}
    for q in r.strip().split('|'):
        w=q.split()
        if len(w)>=4: S[(w[0],int(w[1]),int(w[2]))]=w[3:]
    n=0
    for k,e in own.items():
        cs=list(l.cells(CAT,e)); cx=(min(c[0] for c in cs)+max(c[0] for c in cs)+1); cy=(min(c[1] for c in cs)+max(c[1] for c in cs)+1)
        if (e.name,cx,cy) not in S:
            n+=1
            if n<=25:
                here=[a for a in S if abs(a[1]-cx)<=1 and abs(a[2]-cy)<=1]; print(p,k,e.name,l.xy(e),'there:',here[:2])
    print(p,'missing',n,'of',len(own))
