"""a platform in two stages: what makes science first, on the least floor that holds it, then the rest of the ship round it"""
import sys
from tern import *
from fk.api import *
from pieces import pieces
part='b_p1'
A=('cn','cw','ce','kc','km','ko','pe','pw','fe','f_in','f_out','=stock')
l=read_layout(f'out/{part}.fkp')
runs=[tuple(map(int,q.split(','))) for q in open(f'out/{part}.floor').read().split()]
holes={(x,y) for a,b,c,d in runs for x in range(a,c+1) for y in range(b,d+1)}
START={(x,y) for x in range(-5,5) for y in range(-5,5)}
ALL=set(cells(l))|holes|START
at={k:l.xy(e) for k,e in l.entities.items()}
first={k for k in l.entities if k.split('/')[0] in A}
first-={k for k in first if k[0]=='k' and k.endswith('/j')}      # (the hands that feed the fuel: no tank yet to stop them)
first|={k for k,(x,y) in at.items() if k.startswith('sun') and y<=13}
first|={k for k,(x,y) in at.items() if k.startswith('+power') and -6<=y<=11}
l.__class__
import pieces as P
def cut(tag,keep):
    ks=tuple(sorted(keep)); r=P.pieces(part,(0,0),reach=400,tag=tag,keys=ks); assert len(r)==1,r; return read_layout(f'out/{tag}_1.fkp')
a=cut('p1a',first)
# (the first stage has nothing standing to be wired to: what the second stage brings wires itself to the first)
gone={k for k in a.entities if k.startswith('+stands')}
a=a._replace(entities={k:e for k,e in a.entities.items() if k not in gone},wires=tuple(w for w in a.wires if w.a.rsplit('.',1)[0] not in gone and w.b.rsplit('.',1)[0] not in gone))
write_layout(a,'out/p1a_1.fkp'); b=cut('p1b',set(l.entities)-first)
CA={c for k in first for c in cells(l._replace(entities={k:l.entities[k]},wires=()))}
need=CA|START
# joined to the hub by the shortest ways over ground that the ship has in the end
def comp(s,seeds):
    todo=list(seeds); seen=set(seeds)
    while todo:
        x,y=todo.pop()
        for q in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if q in s and q not in seen: seen.add(q); todo.append(q)
    return seen
while True:
    c=comp(need,START); rest=need-c
    if not rest: break
    prev={q:None for q in c}; todo=list(c); hit=None
    while todo and not hit:
        nxt=[]
        for x,y in todo:
            for q in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
                if q in ALL and q not in prev:
                    prev[q]=(x,y); nxt.append(q)
                    if q in rest: hit=q; break
            if hit: break
        todo=nxt
    q=hit
    while q is not None: need.add(q); q=prev[q]
def runs_of(H):
    r=[]
    for x,y in sorted(H,key=lambda c:(c[1],c[0])):
        if r and r[-1][3]==y and r[-1][2]==x-1: r[-1][2]=x
        else: r.append([x,y,x,y])
    return ' '.join(','.join(map(str,q)) for q in r)
open('out/p1a.floor','w').write(runs_of(need-CA-START)); open('out/p1b.floor','w').write(runs_of(ALL-need-set(cells(b))))
print('first',len(need),'then',len(ALL-need),'all',len(ALL)); print(bill(a)); print(bill(b))
