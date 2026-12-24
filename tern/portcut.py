"""a chain of ports cut port by port: each new port shows the ground for the next one (a roboport sees two chunks round), so the base's robots
walk outward by themselves. A chain pasted whole over ground nobody has seen is refused, and the plan takes a refused paste for a finished one"""
from fk.api import *
import re,json
from dataclasses import replace
def seg(p,a,b):
    (x,y),(ax,ay),(bx,by)=p,a,b; dx,dy=bx-ax,by-ay; t=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/max(1,dx*dx+dy*dy))); return ((x-ax-t*dx)**2+(y-ay-t*dy)**2)**.5
def cut(name,start):
    l=read_layout(f'out/{name}.fkp'); at=[start]+[(int(a),int(b)) for a,b in re.findall(r'^r\d+ = Dock @\((-?\d+), (-?\d+)\)',open(f'{name}.fk').read(),re.M)]
    own={k:e for k,e in l.entities.items() if not k.startswith('+st')}; where={}
    for k,e in own.items():
        m=re.match(r'r(\d+)/',k); p=l.xy(e)
        where[k]=int(m[1]) if m else min(range(1,len(at)),key=lambda i:(round(seg(p,at[i-1],at[i]),1),i))
    # a pole belongs to the first stretch whose earlier poles reach it: a wire back into a later stretch moves its end forward
    nm=lambda o:'+stands/'+o.replace('/','_').replace('+','')
    n=len(at)-1
    for i in range(1,n+1):
        ents={k:own[k] for k in own if where[k]==i}; ws=[]
        for w in l.wires:
            a,b=w.a.rsplit('.',1)[0],w.b.rsplit('.',1)[0]; a=a if a in l.entities else w.a; b=b if b in l.entities else w.b
            if not (where.get(a)==i or where.get(b)==i): continue
            if where.get(a,0)>i or where.get(b,0)>i: continue
            q=w
            for s,o in (('a',a),('b',b)):
                if o in ents: continue
                if o.startswith('+st'): ents[o]=l.entities[o]; continue
                ents[nm(o)]=replace(l.entities[o],key=nm(o)); q=replace(q,**{s:getattr(q,s).replace(o,nm(o))})
            ws.append(q)
        # wires between two that stand already are named too, or the paste cuts them
        have={(w.a,w.b) for w in ws}; N=lambda o: o if o in ents else nm(o)
        for w in l.wires:
            a,b=w.a.rsplit('.',1)[0],w.b.rsplit('.',1)[0]; a=a if a in l.entities else w.a; b=b if b in l.entities else w.b
            if N(a) in ents and N(b) in ents:
                v=replace(w,a=w.a.replace(a,N(a)),b=w.b.replace(b,N(b)))
                if (v.a,v.b) not in have: ws.append(v)
        cov=l.covers if 'stands' in l.covers else tuple(l.covers)+('stands',)
        write_layout(l._replace(entities=ents,wires=tuple(ws),covers=cov),f'out/{name[2:]}_{i}.fkp')
    json.dump(at[1:],open(f'out/{name}.ports.json','w')); return n,[sum(v==i for v in where.values()) for i in range(1,n+1)]
def plan(name,tag,ind='  ',part=None):
    """the plan's lines: port after port, then the whole chain again (what one paste was refused comes with it)"""
    n=len(json.load(open(f'out/{name}.ports.json'))); o=[]
    a,b=part or (1,n)
    for i in range(a,b+1):
        o+=[f'{ind}{tag}{i}: paste out/{name[2:]}_{i}.fkp @0,0 ghosts',f'{ind}when built {tag}{i}',f'{ind}at +8s']
    return '\n'.join(o+([f'{ind}{name[2:]}: paste out/{name}.fkp @0,0 ghosts'] if b==n else []))
if __name__=='__main__':
    E=json.load
    print(cut('b_reache',(125,20))); last=json.load(open('out/b_reache.ports.json'))[-1]
    print(cut('b_reachn',tuple(json.load(open('out/b_reache.ports.json'))[-2]))); print(cut('b_reachf',tuple(last))); print(cut('b_reachs',(8,8)))
