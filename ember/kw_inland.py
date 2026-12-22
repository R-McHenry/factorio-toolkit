"""Connect the interior to the perimeter. Static FK, one order per powered spur."""
from pathlib import Path
from math import dist
from collections import Counter
import re,sys
from fk.api import read_layout
from spine_build import Parts
import kw_rim as m
import numpy as np
def gaps(ports,margin=0):
    Y,X=np.mgrid[-332:267,-310:607]
    inside=np.zeros_like(X,dtype=bool)
    for (x,y),(a,b) in zip(m.OUTLINE,m.OUTLINE[1:]+m.OUTLINE[:1]):
        if y!=b:inside ^= ((y>Y+.5)!=(b>Y+.5)) & (X+.5<x+(a-x)*(Y+.5-y)/(b-y))
    for i,j in m.terrain()[1]:
        if -310<=i<=606 and -332<=j<=266:inside[j+332,i+310]=False
    ground=int(inside.sum())
    r=55-margin
    for i,j in ports:
        inside[max(j+332-r,0):j+332+r,max(i+310-r,0):i+310+r]=False
    return ground,int(inside.sum()),list(zip(X[inside].tolist(),Y[inside].tolist()))
def describe(points):
    s=set(points);rect=[]
    while s:
        seen={s.pop()};todo=list(seen)
        for x,y in todo:
            for i,j in [(x+1,y),(x-1,y),(x,y-1),(x,y+1)]:
                if(i,j)in s:
                    s.remove((i,j));seen.add((i,j));todo.append((i,j))
        u,v=zip(*seen);rect.append((len(seen),min(u),min(v),max(u),max(v)))
    print(sorted(rect,reverse=True)[:14])

# The 90-minute relay at -7,38 moves to 54,0 in the opening.
SPURS={
    'Glen':('Hollow3',[(-203,-82)]),
    'Inlet':('Hollow3',[(-106,-92),(-65,-92),(-62,-52)]),
    'Valley':('Ridge3',[(126,-235),(126,-185),(126,-135),(126,-85),(126,-35)]),
    'Pass':('Ridge4',[(176,-235),(176,-185),(226,-185),(273,-152)]),
    'Meadow':('West5',[(-220,124),(-170,124),(-120,124),(-70,124),(-20,124),(30,124)]),
    'Plain':('East3',[(518,-12),(468,0),(418,0),(368,0),(322,14)]),
    'Marsh':('South5',[(419,197),(416,147),(453,103)]),
    'Cape':('East8',[(528,154)]),
    'Crest':('Quarry3',[(-151,-254),(-101,-238),(-51,-242)]),
}

def survey(plan=None):
    nodes,occupied,_,ports,_=m.layout(m.loops(),plan)
    chunks,blocked,_=m.terrain()
    allports=(set(ports)|{v[3]for v in nodes.values()})-{(-7,38)}
    # Exclude every strike tile already reserved by the main perimeter plan.
    for name in m.RAIDS:
        l=read_layout('kw_rim_raid'+name.lower()+'.fkp')
        occupied.update(l.xy(e) for e in l.entities.values())
    def dry(q):
        return q not in occupied and (q[0]//32,q[1]//32) in chunks and m.contains(*q)
    ground,holes,_=gaps(allports)
    print('Open land',ground,'uncovered before',holes)
    for name,(source,goals) in SPURS.items():
        root=nodes[source][4][-1]
        p=nodes[source][3]
        items=[]
        tie=root
        for x,y in goals:
            possible=[(a,b)for a in range(x-14,x+15)for b in range(y-14,y+15)
                      if max(abs(a-p[0]),abs(b-p[1]))<=50 and all(dry(q) for q in m.pad((a,b)))]
            assert possible,(name,x,y,p)
            point=min(possible,key=lambda q:(dist(q,(x,y)),q))
            if point!=(x,y):print(name,(x,y),'moved to',point)
            occupied.update(m.pad(point))
            a,b=point
            near=[(a+i,b+j)for i in range(-4,4)for j in range(-4,4)
                  if dry((a+i,b+j)) and m.reach((a+i,b+j),p)]
            end=min(near,key=lambda q:(dist(q,tie),q))
            route=m.route(tie,end,lambda q:dry(q) and m.reach(q,p))
            assert all(m.reach(t,p) for t in m.pad(point)|set(route))
            items.extend((m.P,q)for q in route)
            items.append((m.R,point))
            occupied.update(route)
            allports.add(point)
            p,tie=point,end
        first=int(re.search('[0-9]+',source)[0])
        base=re.sub('[0-9]+','',source)+str(first if first%2 else first-1)
        yield name,base,root,items
    total,count,mask=gaps(allports)
    print('Uncovered after',count,'of',total)
    if count:describe(mask)
    assert count==0

def compile_routes(build=False,scan=False,plan=None):
    lines=['# Interior coverage. Let the outer loop claim the first available ports.']
    bill=Counter()
    for name,source,root,items in survey(plan):
        stem='kw_rim_spur'+name.lower()
        key='inland'+name
        first=items[0][1]
        assert dist(root,first)<=7.5
        n=sum(t==m.R for t,q in items)
        if build:
            p=Parts()
            for kind,pos in items:p.put(kind,*pos)
            old=Path(stem+'.ent')
            if not old.exists() or old.read_text().splitlines()!=p.lines:p.save(stem)
        bill.update(t for t,q in items)
        if scan:continue
        l=read_layout(stem+'.fkp')
        assert Counter((e.name,l.xy(e))for e in l.entities.values())==Counter(items)
        live={first}
        for _ in range(len(items)):
            for w in l.wires:
                a,b=l.xy(l.entities[w.a]),l.xy(l.entities[w.b])
                assert dist(a,b)<=7.5
                if a in live or b in live:live.update([a,b])
        assert live=={q for t,q in items if t==m.P},name
        assert all(any(max(abs(i-x),abs(j-y))<=4 for x,y in live)
                   for t,(i,j) in items if t==m.R)
        lines+=['[',f'  when built rim{source} and free roboport >= {n+1} and free small-electric-pole >= {len(live)}',
                f'  {key}: paste {stem}.fkp @0,0 ghosts strict',
                '  wire @%d,%d small-electric-pole @%d,%d small-electric-pole copper'%(*root,*first),']']
    print('Interior supply',dict(bill))
    return '\n'.join(lines)

def integrate(text):
    if 'inlandGlen:' in text:return text
    marker='# Four connected mine rows.'
    return text.replace(marker,compile_routes()+'\n'+marker)

if __name__=='__main__':
    result=compile_routes('--build' in sys.argv,'--scan' in sys.argv)
    if '--scan' not in sys.argv and '--build' not in sys.argv:assert result in Path('kilnway.plan').read_text()
