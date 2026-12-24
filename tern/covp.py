"""covp.py PART PORTSFILE: which of a part's things no standing port's builders reach"""
import sys,re; sys.path.insert(0,'C:/fk/tern')
from tern import *
P=[tuple(map(int,m)) for m in re.findall(r'(-?\d+),(-?\d+) c',open(sys.argv[2]).read())]
l=read_layout(f'out/{sys.argv[1]}.fkp'); out=[]
for k,e in l.entities.items():
    if k.startswith('+st'): continue
    x,y=l.xy(e)
    if not any(a-55<=x<a+55 and b-55<=y<b+55 for a,b in P): out.append((x,y))
print(sys.argv[1],'ports',len(P),'things',len(l.entities),'out of reach',len(out),sorted(out)[:6],sorted(out)[-4:])
