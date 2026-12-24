import sys; from tern import *; import collections
l=read_layout(f'out/{sys.argv[1]}.fkp'); P=[(8,8),(24,7),(18,57),(52,-15),(75,29),(125,20)]
own={k:tuple(l.xy(e)) for k,e in l.entities.items() if not k.startswith('+stands')}
R=lambda x,y: any(a-55<=x<a+55 and b-55<=y<b+55 for a,b in P)
o={k:v for k,v in own.items() if not R(*v) and v[0]<178}; print(len(own),'out of reach west of 178:',len(o),sorted(o.values())[:40])
