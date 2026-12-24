# coalmap.py ORE X0 Y0 X1 Y1 [WORLD]: ore cells against what the designs take there
import sys,subprocess
from tern import *
ore,x0,y0,x1,y1=sys.argv[1],*map(int,sys.argv[2:6]); W=load_world(sys.argv[6] if len(sys.argv)>6 else 'b9')
lua=f"local s=game.surfaces[1] local o={{}} for _,e in pairs(s.find_entities_filtered{{name='{ore}',area={{{{{x0},{y0}}},{{{x1+1},{y1+1}}}}}}}) do o[#o+1]=math.floor(e.position.x)..','..math.floor(e.position.y) end rcon.print(table.concat(o,' '))"
r=subprocess.run([sys.executable,'-m','fk','game','--sim','--folder',r'C:\fk\.game\tern',lua],capture_output=True,text=True).stdout
O={tuple(map(int,t.split(','))) for t in r.split() if ',' in t}
dr={}
for n,l in W.parts.items():
    for k,e in l.entities.items():
        if 'mining-drill' in e.name and not k.startswith('+st'):
            for q in l.cells(CAT,e): dr[q]=1
print('     '+''.join(str(x//10%10) if x%10==0 else ' ' for x in range(x0,x1+1))); print('     '+''.join(str(abs(x)%10) for x in range(x0,x1+1)))
for y in range(y0,y1+1): print('%4d '%y+''.join('D' if (x,y) in dr else ('#' if (x,y) in W.cells else ('*' if (x,y) in O else '.')) if (x,y) not in O or (x,y) not in W.cells else '%' for x in range(x0,x1+1)))
