"""Consolidate output paths while retaining the machines and recipe controls.

Run python -B kw_stores.py --build to generate FK variants of existing layouts.
integrate(text) returns a complete plan with the new stamps.
"""
import json, re, sys
from collections import Counter
from dataclasses import replace
from pathlib import Path
from fk.api import Catalog, read_layout, write_layout, parse_plan

B,UG = 'transport-belt','underground-belt'
I,F,L = 'inserter','fast-inserter','long-handed-inserter'
C,P = 'storage-chest','small-electric-pole'
SOURCES = {
    'kw_shopline':'shop','kw_armwing':'arms','kw_yard':'yard',
    'sb_boards':'boards','sb_moreboards':'more','kw_sprint_red':'red',
    'kw_pipebench':'pipes','kw_relayworks_stock':'ovens','kw_reserve':'coal',
    'sb_guardshop':'guns','sb_guardbins':'guards','kw_westmill_bins':'west','sb_oil':'oil',
    'kw_stocktap':'post',
}
NEW={k:'kw_stores_'+v for k,v in SOURCES.items()}
STEP={0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}


def variant(source):
    l=read_layout(source+'.fkp')
    if source=='sb_oil':
        l=replace(l,insts={**l.insts,'shop':replace(l.insts['shop'],area=(-1,0,16,29))})
    at={l.xy(e):e for e in l.entities.values()}
    remove=set()
    add=[]
    def drop(q):
        e=at[q]
        assert e.key not in remove
        remove.add(e.key)
    def put(n,x,y,d=0,a=None):
        if (x,y) in at:
            drop((x,y))
        head=next(iter(l.entities)).rsplit('/',1)[0]
        head={'kw_reserve':'pit/poles','sb_oil':'shop/parts'}.get(source,head)
        key=at[x,y].key if (x,y) in at else head+'/collector_'+str(len(add))
        add.append(l.entity(key,n,x,y,d,a or {}))
    def belt(x,y,d):
        put(B,x,y,d)
    def column(x,a,b,down=True):
        for y in range(a,b+1):
            belt(x,y,8 if down else 0)
    def share(x,top,mid,bottom):
        # Keep direct deposit in the middle. Two short pick-up belts
        # deliver the other machines' items to opposite sides of the bin.
        column(x,top,mid-2)
        put(I,x,mid-1,0)
        put(I,x,mid+1,8)
        column(x,mid+2,bottom,False)
        assert at[x,mid].name==C
    if source=='kw_shopline':
        share(114,84,88,92)
        share(139,82,85,92)
        # The high-volume belt output at (139,79) retains its own bin.
    elif source=='kw_armwing':
        share(92,73,77,81)
    elif source=='kw_yard':
        # The two specialist machines share the left box. Two fast arms
        # deliver 276 yellow belts/min, over both belt AM2s' 180/min.
        put(C,183,49)
        drop((184,49))
        put(L,185,49,4,dict(at[185,49].attrs))
        drop((185,52))
        drop((185,51))
        for x in (182,184):
            put(C,x,51,0,{'bar':'8'})
    elif source in ('sb_boards','sb_moreboards'):
        # Drop straight into the existing green return at x146. Leave
        # one accessible store on the first pair for local bot orders.
        for y in ((80,) if source=='sb_boards' else (88,94)):
            belt(147,y,12)
    elif source=='kw_sprint_red':
        # The first pair feeds the existing blue science arms directly.
        # The eastern pair retains a protected stock for ports and bins.
        for x in (39,47):
            belt(x,-19,8)
        for x in range(52,59):
            belt(x,-19,12)
        put(I,51,-19,4)
        put(C,50,-19,0,{'bar':'2'})
    elif source=='kw_pipebench':
        column(-13,14,15,False)
        put(I,-13,13,8)
    elif source=='kw_relayworks_stock':
        # Use the existing engine takeaway. The boiler's direct stone
        # furnace arm and the furnace output network cap are preserved.
        drop((-38,-14))
        drop((-38,-15))
        put(I,-38,-19,8,dict(at[-38,-15].attrs))
        belt(-38,-20,4)
    elif source=='kw_reserve':
        # Two pairs load from above and below the central drill pair.
        # The long hand reaches past the power pole at 54,52.
        put(C,54,51,0,{'bar':'42'})
        column(54,48,49)
        put(I,54,50,0)
        column(54,54,55)
        put(L,54,53,8)
    elif source=='sb_guardshop':
        drop((-14,4))
    elif source=='sb_guardbins':
        guards=read_layout('sb_guardshop.fkp')
        a=next(e for e in guards.entities.values() if guards.xy(e)==(-14,4))
        put(I,-14,4,8,dict(a.attrs))
        for x in range(-14,-10):
            belt(x,3,4)
        put(I,-10,3,12)
    elif source=='kw_westmill_bins':
        for y in (58,62):
            put(C,-72,y,0,{'bar':'12'})
            belt(-69,y,12)
            belt(-70,y,12)
            put(I,-71,y,4)
    elif source=='sb_oil':
        # Collect all five oil construction products in one vertical
        # lane outside the two input belts. The existing output caps stay.
        for x,y in ((189,69),(188,74),(189,80),(189,85),(189,90)):
            for i in range(x,191):
                belt(i,y,4)
            put(UG,191,y,4,{'ug':'in'})
            put(UG,194,y,4,{'ug':'out'})
        column(195,69,86)
        put(I,195,87,0)
        put(C,195,88)
        put(I,195,89,8)
        belt(195,90,0)
        put(P,194,88)
    elif source=='kw_stocktap':
        # Retain the power post for the northern green-circuit transfer.
        # This affects the extra x95 tap only. The x8 stamp is unchanged.
        drop((8,67))
        drop((8,66))
    else:
        raise ValueError(source)
    return replace(l.with_entities(add=add,remove=remove),name=NEW[source])


def build():
    for k,n in NEW.items():
        write_layout(variant(k),n+'.fkp')


def integrate(text):
    if 'kw_stores_shop.fkp' in text:
        return text
    def swap(a,b):
        nonlocal text
        if text.count(a)!=1:
            raise ValueError(a)
        text=text.replace(a,b)
    for k,v in NEW.items():
        where=' @87,-8' if k=='kw_stocktap' else ' @0,0'
        swap('paste '+k+'.fkp'+where,'paste '+v+'.fkp'+where)
    swap('  upgrade @95,59 inserter fast-inserter\n','')
    swap('  upgrade @-69,61 inserter fast-inserter',
         '  upgrade @-69,61 inserter fast-inserter\n  upgrade @-71,58 inserter fast-inserter\n  upgrade @-71,62 inserter fast-inserter')
    swap('  at 97m30s\n  pipePress:', '  # Claim the shared pipe, engine, boiler and furnace store after the quarry.\n  at 94m20s\n  pipePress:')
    return text


def alias(source,plan):
    name=NEW.get(source,source)
    return name if 'paste '+name+'.fkp ' in plan else source


def canonical(plan):
    for old,new in NEW.items():
        plan=plan.replace('paste '+new+'.fkp ','paste '+old+'.fkp ')
    return plan


def check(plan=None):
    if plan is None:
        plan=Path('kilnway.plan').read_text()
    plan=integrate(plan)
    parse_plan(plan)
    assert integrate(plan)==plan
    cat=Catalog.load()
    old={}
    new={}
    new_arms=set()
    ports=set()
    poles={}
    bill=Counter()
    def collect(l,v,dx=0,dy=0,mark=False):
        for e in l.entities.values():
            x,y=l.xy(e)
            q=x+dx,y+dy
            if e.name=='roboport':
                ports.add(q)
            if e.name in (P,'medium-electric-pole'):
                poles[q]=2 if e.name==P else 3
            for a,b in l.cells(cat,e):
                if mark:
                    assert (a+dx,b+dy) not in v,(q,e.name,v.get((a+dx,b+dy)))
                v[a+dx,b+dy]=(e.name,l.dir(e) or 0,dict(e.attrs),q)
    from fk.api import read_reading
    starter=read_reading('history90_layout.json').layout
    for e in starter.entities.values():
        if e.name=='roboport':
            ports.add(starter.xy(e))
        if e.name in (P,'medium-electric-pole'):
            poles[starter.xy(e)]=2 if e.name==P else 3
    stamps=re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)([^\n]*)',plan)
    for stem,i,j,suffix in stamps:
        if 'on platform-' in suffix or stem=='sb_reserve' or stem in NEW.values():
            continue
        collect(read_layout(stem+'.fkp'),new,int(i),int(j))
    other=set(new)
    changed=set()
    has_bank=any(stem=="kw_redpower_bank" for stem,*_ in stamps)
    for k,v in NEW.items():
        if k=="kw_sprint_red" and has_bank:
            # kw_redpower checks the replacement assembly and both return paths.
            assert "paste "+v+".fkp " not in plan
            continue
        before=read_layout(k+'.fkp')
        after=read_layout(v+'.fkp')
        dx,dy=(87,-8) if k=='kw_stocktap' else (0,0)
        if k=='kw_armwing':
            # Commission all six machines on the tier the early mall has in stock.
            # Compare the original and upgraded variants at identical origins.
            def machines(l):
                return {l.xy(e):(e.name,dict(e.attrs)['recipe']) for e in l.entities.values()
                        if e.name.startswith('assembling-machine-')}
            later=machines(read_layout('kw_crate_arm.fkp'))
            initial_arms=machines(after)
            assert len(initial_arms)==6 and machines(before)==initial_arms
            assert later=={q:('assembling-machine-2',item) for q,(_,item) in initial_arms.items()}
            assert 'when built armWing and have assembling-machine-2 >= 6' in plan
            for (x,y),(machine,item) in initial_arms.items():
                assert machine=='assembling-machine-1'
                assert plan.count(f'upgrade @{x},{y} {machine} assembling-machine-2')==1
        initial={}
        collect(before,initial,dx,dy)
        old.update(initial)
        collect(after,new,dx,dy,True)
        bill.subtract(e.name for e in before.entities.values())
        bill.update(e.name for e in after.entities.values())
        wires=lambda l:{(l.xy(l.entities[w.a]),l.xy(l.entities[w.b])) for w in l.wires}
        assert wires(before)<=wires(after)
        if k=='sb_oil':
            assert ((191,89),(194,88)) in wires(after)
        for e in after.entities.values():
            q=after.xy(e)
            q=q[0]+dx,q[1]+dy
            if initial.get(q)==new[q]:
                continue
            changed.add(q)
            n,d,a,pos=new[q]
            if 'inserter' in n:
                new_arms.add(q)
            radius=25 if n==C or 'logistic_condition' in a else 55
            assert any(-radius<=q[0]-x<radius and -radius<=q[1]-y<radius for x,y in ports),('reach',q)
        for pos,(name,d,a,q) in initial.items():
            if name.startswith('assembling-machine') or 'drill' in name or name==P:
                assert new[pos]==initial[pos]
            if 'logistic_condition' in a and pos not in ((185,52),(95,59),(-38,-15),(-14,4)):
                assert new[pos][2]==a,(pos,name)
    for x,y in new_arms:
        assert any(max(abs(x-a),abs(y-b))<=radius for (a,b),radius in poles.items()),('power',x,y)
    assert new[-38,-19][2]==old[-38,-15][2]
    assert new[191,89][0]==new[194,88][0]==P
    def follow(start,goal):
        q=start
        visited=set()
        while q!=goal:
            assert q not in visited and q in new,(start,goal,q)
            visited.add(q)
            n,d,a,pos=new[q]
            i,j=STEP[d]
            x,y=q
            if n in (B,UG):
                if a.get('ug')=='in':
                    q=next((x+k*i,y+k*j) for k in range(2,6) if (x+k*i,y+k*j) in new
                           and new[x+k*i,y+k*j][:2]==(UG,d) and new[x+k*i,y+k*j][2].get('ug')=='out')
                else:
                    nextq=x+i,y+j
                    options=[]
                    for w in (1,2):
                        for u,v in STEP.values():
                            arm=x+w*u,y+w*v
                            if arm not in new:continue
                            kind,face,attr,_=new[arm]
                            if kind in (F,L,I) and (2 if kind==L else 1)==w and STEP[face]==(-u,-v):
                                options.append(arm)
                    q=options[0] if options else nextq
            elif n in (I,L,F):
                w=2 if n==L else 1
                q=x-w*i,y-w*j
            else:
                raise ValueError((start,goal,q,n))
        assert new[goal][0]==C,(goal,new[goal])
    for x,rows,mid in ((114,(84,92),88),(139,(82,88,92),85),(92,(73,81),77),(54,(48,54),51),(-13,(15,),12)):
        for y in rows:
            follow((x,y),(x,mid))
    for q in ((189,69),(188,74),(189,80),(189,85),(189,90)):
        follow(q,(195,88))
    follow((-38,-19),(-35,-20))
    follow((-14,3),(-9,3))
    for y in (58,62):
        follow((-69,y),(-72,y))
    follow((58,-19),(50,-19))
    follow((185,49),(183,49))
    for x,y,d in ((39,-19,8),(47,-19,8),(147,80,12),(147,88,12),(147,94,12)):
        if has_bank and y==-19:
            assert new[x,y][:2]==(B,4) and new[x,y+1][:2]==(I,0)
            assert json.loads(new[x,y+1][2]['logistic_condition'])['constant']==24
            continue
        assert new[x,y][:2]==(B,d)
        i,j=STEP[d]
        assert new[x+i,y+j][:2]==(I,(d+8)%16)
    assert new[96,58][0]==C and new[96,57][0]==P and (95,59) not in new
    # Catch actual starter entities too, after its planned deconstruction.
    observations=0
    with Path('../.game/ember/plays/kw_supply125.jsonl').open() as f:
        for line in f:
            if 'read ' not in line or 'seen' not in line:continue
            r=json.loads(line)
            if r['row']!='view' or r['tick']<110*3600:continue
            for key,b in r['result']['seen'].items():
                x,y,n=key.split('/')[-1].split('#')[0].split(',')
                p=int(x),int(y)
                if p in old or p in other:continue
                assert p not in changed,(p,n)
            observations+=1
    assert observations
    print('Plan checked against',observations,'surveys. Change in construction bill:',{n:v for n,v in bill.items() if v})
    print('Steel saved:',-bill[C]*8)
    return bill


if __name__=='__main__':
    if '--build' in sys.argv:
        build()
    check()
