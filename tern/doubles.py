"""doubles.py WORLD PART...: cells that a part shares with another part of the same world"""
import sys; sys.path.insert(0,'C:/fk')
from tern import *
def doubles(W,names):
    c={}
    for n,l in W.parts.items():
        for k,e in l.entities.items():
            if k.startswith('+st'): continue
            for q in l.cells(CAT,e): c.setdefault(q,set()).add((n,e.name))
    return [(q,sorted(v)) for q,v in sorted(c.items()) if len({n for n,_ in v})>1 and any(n in names for n,_ in v)]
if __name__=='__main__':
    W=load_world(sys.argv[1])
    for q,v in doubles(W,sys.argv[2:]): print(q,v)
