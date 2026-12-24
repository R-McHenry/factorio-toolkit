"""cutw.py: every piece in the plan against the whole world: wires between two poles a file names, that stand in the world and that the
file does not list. A paste cuts them"""
from tern import *; import re,sys,collections
def wiresof(l):
    pos={k:tuple(l.xy(e)) for k,e in l.entities.items() if 'pole' in e.name or 'substation' in e.name}; out=set()
    for w in l.wires:
        a,b=w.a.split('.')[0],w.b.split('.')[0]
        if a in pos and b in pos: out.add(frozenset((pos[a],pos[b])))
    return pos,out
names=list(dict.fromkeys(re.findall(r'paste out/(\S+?)\.fkp @0,0',open('tern.plan').read()))); world=set(); n=0
for q in names:
    try: l=read_layout(f'out/{q}.fkp')
    except Exception as e: continue
    pos,ws=wiresof(l); P=set(pos.values())
    cut=[tuple(sorted(w)) for w in world if w<=P and w not in ws]
    if cut: print(q,'cuts',sorted(cut)[:6],len(cut)); n+=1
    world={w for w in world if not (w<=P)}|ws
print('files',len(names),'cutting',n)
