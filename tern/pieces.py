"""A big layout cut into the pieces a spider can reach from one spot each, so that the plan can wait for
each piece to stand (`when built ew3`) before the spider walks on, instead of guessing how long it takes."""
from fk.api import *
from tour import tour
import json,sys
from dataclasses import replace
def pieces(name,start,reach=18,tag=None,only=None,skip=(),box=None,out_of=None,keys=None,notkeys=None,back=None,**kw):
    """only / skip: kinds of entity, so that a site can be built in two walks, belts before hands. box / out_of: x0,y0,x1,y1,
    the part of the site inside that box or outside it: what a port's robots reach, and what is left for the spider"""
    IN=lambda q,b: b[0]<=q[0]<=b[2] and b[1]<=q[1]<=b[3]
    tag=tag or name; l=read_layout(f'out/{name}.fkp')
    if 'stands' not in l.covers: l=l._replace(covers=tuple(l.covers)+('stands',))      # (the first part of a world has nothing standing)
    own={k:e for k,e in l.entities.items() if not k.startswith('+stands') and (not only or e.name in only) and e.name not in skip and (not box or IN(l.xy(e),box)) and (not out_of or not IN(l.xy(e),out_of)) and (not keys or k.startswith(keys)) and (not notkeys or not k.startswith(notkeys))}
    if back:
        # `back`: tiles from the nearest belt. Poles farther off than that are a line of their own, set down on the way home
        bl=[tuple(l.xy(e)) for e in own.values() if 'electric-pole' not in e.name]
        far=[tuple(l.xy(e)) for e in own.values() if 'electric-pole' in e.name and min(max(abs(l.xy(e)[0]-x),abs(l.xy(e)[1]-y)) for x,y in bl)>back]
        out_=tour([tuple(l.xy(e)) for e in own.values() if tuple(l.xy(e)) not in far],start,reach=reach,**kw)
        rest=[p for p in far if not any(abs(p[0]-a)<=reach and abs(p[1]-b)<=reach for a,b,_ in out_)]
        stops=list(out_)+(list(tour(rest,out_[-1][:2],reach=reach,**kw)) if rest else [])
    else: stops=tour([tuple(l.xy(e)) for e in own.values()],start,reach=reach,**kw)
    put={i:{} for i in range(len(stops))}
    at={k:tuple(l.xy(e)) for k,e in own.items()}
    # each entity goes to the first stop of the walk that reaches it: the walk never turns back
    for k,(x,y) in at.items():
        for i,(a,b,_) in enumerate(stops):
            if abs(x-a)<=reach and abs(y-b)<=reach: put[i][k]=own[k]; break
    where={k:i for i,d in put.items() for k in d}
    out=[]
    for i,(a,b,_) in enumerate(stops):
        if not put[i]: continue
        ents=dict(put[i]); ws=[]
        for w in l.wires:
            e=(w.a.split('.')[0],w.b.split('.')[0]); mine=[q in put[i] for q in e]
            if not any(mine): continue
            if all(mine): ws.append(w); continue
            # the other end stands already: a pole of an earlier piece, or one that stood before them all
            o=e[1] if mine[0] else e[0]
            if o.startswith('+stands'): ents[o]=l.entities[o]; ws.append(w); continue
            # (a pole across the cut of a box belongs to the other half, which nobody waits for: both halves bring it and the wire,
            # or the line is dead at the cut)
            if o in own and where.get(o,99999)>i: continue
            if o not in l.entities: continue
            q='+stands/'+o.replace('/','_').replace('+',''); ents[q]=replace(l.entities[o],key=q)
            ws.append(replace(w,b=w.b.replace(o,q)) if mine[0] else replace(w,a=w.a.replace(o,q)))
        # a wire between two poles that both stand already, both named in this piece: left out, the paste cuts it (the southern iron
        # field went dark at 76m that way, and the run with it)
        nm=lambda o: o if o in ents else '+stands/'+o.replace('/','_').replace('+','')
        have={(w.a,w.b) for w in ws}
        for w in l.wires:
            p,q=w.a.split('.')[0],w.b.split('.')[0]
            if nm(p) not in ents or nm(q) not in ents: continue
            v=replace(w,a=w.a.replace(p,nm(p)),b=w.b.replace(q,nm(q)))
            if (v.a,v.b) not in have: ws.append(v)
        n=len(out)+1
        write_layout(l._replace(entities=ents,wires=tuple(ws)),f'out/{tag}_{n}.fkp'); out.append((a,b,f'{tag}_{n}',len(put[i])))
    json.dump(out,open(f'out/{tag}.pieces.json','w')); return out
def keep(w,ents):
    names=[getattr(w,a) for a in ('a','b') if hasattr(w,a)] or [t for t in w if isinstance(t,str)]
    ks=[]
    for t in names:
        ks.append(any(t==k or t.startswith(k+'.') or t.startswith(k+':') for k in ents))
    return all(ks)
if __name__=='__main__':
    
    a=[x for x in sys.argv[5:]]; o=[x[5:] for x in a if x.startswith('only=')]; k=[x[5:] for x in a if x.startswith('skip=')]
    bx={n:[int(v) for v in x.split('=')[1].split(',')] for x in a for n in ('box','out_of') if x.startswith(n+'=')}
    for q in pieces(sys.argv[1],(int(sys.argv[2]),int(sys.argv[3])),tag=sys.argv[4],only=o and o[0].split(','),skip=k[0].split(',') if k else (),**bx,**{n:x.split('=')[1] for x in a for n in ('keys','notkeys') if x.startswith(n+'=')}): print(q)
