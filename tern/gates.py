"""gates.py [FROM]: every `have ITEM >= N` and `made ITEM >= N` of the plan beside the stock limits of that item's makers: a `have` over
the largest limit never comes true; an item without a maker is named"""
import re,sys,glob
from tern import *
LIM={}
for f in set(re.findall(r'paste out/([\w.]+)\.fkp',open('tern.plan').read())):
    try: l=read_layout(f'out/{f}.fkp')
    except Exception: continue
    for k,e in l.entities.items():
        for a in e.attrs:
            if a[0]=='logistic_condition':
                t=str(a[1]).replace("'",'"'); n=re.search(r'"?name"?: ?"?([\w-]+)',t); c=re.search(r'"?constant"?: ?(\d+)',t)
                if n and c: LIM.setdefault(n[1],set()).add((int(c[1]),f))
base=int(sys.argv[1]) if len(sys.argv)>1 else 0
for i,l in enumerate(open('tern.plan'),1):
    if i<base or l.strip().startswith('#'): continue
    for w,it,n in re.findall(r'\b(have|made) ([\w-]+) >= (\d+)',l):
        n=int(n); L=max((q[0] for q in LIM.get(it,())),default=None)
        if L is None and it not in('rocket-part',): print(i,w,it,n,'NO LIMITED MAKER')
        elif w=='have' and L is not None and n>L: print(i,w,it,n,'> limit',L,[q for q in LIM[it] if q[0]==L][:2])
