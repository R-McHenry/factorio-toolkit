"""Expose the western steel return to the original western relay.
Check both the ore crossing and the two simultaneous exits at (-51,63).
"""
from dataclasses import replace
from pathlib import Path
import json
import re

from fk.api import Catalog, read_layout, read_reading
from fk.judge import carriers, lanes
from kw_masonry import terrain
from kw_westbelts import compile_site

OLD = """  # Use the original press to open the bus even while the belted press is a ghost.
  when made roboport >= 2
  carry steel-plate 90 in @0,2
  carry iron-gear-wheel 90 in @0,2
  carry advanced-circuit 90 in @0,2"""
PAIR = """  # Keep the working press funded while the western assembly bench builds.
  when made roboport >= 2
  carry advanced-circuit 90 in @0,2 --slot 2
  carry steel-plate 90 in @0,2 --slot 0
  carry iron-gear-wheel 90 in @0,2 --slot 1
  when done portWorks and (made roboport >= 3 or (finished @-14,58 >= 45 and have advanced-circuit >= 45))
  carry advanced-circuit 90 in @-16,53 --slot 2"""
EXPORT = """# Use the steel lift as a second outlet inside the first relay.
[
  when done motorSteelLine
  steelExport: paste kw_steelexport.fkp @0,0 ghosts strict
]
"""


def integrated(text):
    if 'steelExport: paste ' in text:
        return text
    assert text.count(OLD)==1
    i=text.rindex('\n)\nend ')
    return (text[:i]+EXPORT+text[i:]).replace(OLD,PAIR)


def check(plan, cat, site):
    assert integrated(plan)==plan and plan.count(PAIR)==plan.count(EXPORT)==1
    # Explicit input slots let each robot order reserve its own ingredient.
    assert [(i['name'],i['amount']) for i in cat.recipe('roboport')['ingredients']]==[
        ('steel-plate',45),('iron-gear-wheel',45),('advanced-circuit',45)]
    assert plan.index('recipe @0,2 assembling-machine-1 roboport')>0
    assert plan.count('portWorks: paste kw_portworks.fkp @0,0 ghosts strict')==1
    # Check both the unopened shared bin and the independent workshop cutoff.
    from fk.planner.conditions import Look, holds, parse_cond
    orders=re.findall(r'^  when (made steel-furnace .*)\n  carry steel-plate 48 in @-4,-4$',plan,re.M)
    assert len(orders)==2
    for clause,ports,deadline,furnaces,steel in zip(orders,(3,4),(124,128),(3,16),(850,1275)):
        tokens=clause.replace('(', ' ( ').replace(')', ' ) ').split()
        gate,n=parse_cond(tokens)
        assert n==len(tokens)
        def may_send(t,p,s=steel,f=furnaces):
            return holds(gate,Look(tick=t*3600,made={'roboport':p,'steel-plate':s,'steel-furnace':f}))[0]
        assert not may_send(deadline-1,ports-1)
        assert may_send(deadline-1,ports) and may_send(deadline,ports-1)
        assert not may_send(deadline,ports,s=steel-1) and not may_send(deadline,ports,f=furnaces-1)
    if 'plantWorks: paste kw_district_works.fkp' in plan:
        assert 'when research advanced-material-processing and (made roboport >= 3 or time >= 124m)\n  carry steel-plate 24 in @-4,-4' in plan
    cells={}
    pos={}
    def add(layout, dx=0, dy=0):
        for e in layout.entities.values():
            x,y=layout.xy(e)
            q=x+dx,y+dy
            if not (-107<=q[0]<=-44 and 40<=q[1]<=77):
                continue
            for i,j in layout.cells(cat,e):
                cells[i+dx,j+dy]=q
            pos[q]=e.name,layout.dir(e) or 0,dict(e.attrs)
    add(read_reading('history90_layout.json').layout)
    for stem,x,y,tail in re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',plan):
        if stem!='kw_steelexport' and 'on platform' not in tail:
            add(read_layout(stem+'.fkp'),int(x),int(y))
    _,blocked,_,known=terrain()
    assert pos[-56,41][0]=='roboport' and pos[-106,47][0]=='roboport'
    assert pos[-50,61][0]=='small-electric-pole'
    for e in site.entities.values():
        x,y=q=site.xy(e)
        assert q not in cells and q not in blocked and (x//32,y//32) in known
        assert -25<=x+56<25 and -25<=y-41<25
        assert max(abs(x+50),abs(y-61))<=2
    add(site)
    assert pos[-50,63][:2]==('inserter',12)
    assert pos[-49,63][0]=='storage-chest'
    cond=json.loads(pos[-50,63][2]['logistic_condition'])
    assert cond['first_signal']['name']=='steel-plate' and cond['constant']==135
    assert pos[-51,61][:2]==('long-handed-inserter',8)
    assert pos[-56,66][2]['recipe']=='roboport'
    # Use the built routes before and after releasing the near pickup.
    for released in (False,True):
        ids={q:'route/k'+str(i) for i,q in enumerate(pos) if not (released and q==(-75,72))}
        entities={k:site.entity(k,pos[q][0],*q,*pos[q][1:]) for q,k in ids.items()}
        g=lanes.build(carriers.graph(replace(site,entities=entities,wires=()),cat),cat)
        def reaches(q):
            start=[node for node in g.nodes if node[0]==ids[q]]
            return {k for k,_ in lanes.reach(g,start,items=('steel-plate',))}
        for x in (-103,-101,-98,-96,-93,-91,-88,-86,-83,-81,-78,-76):
            assert pos[x,69][0]=='stone-furnace' and abs(x+106)<55
            assert f'carry steel-plate 32 out @{x},69' in plan
        out=reaches((-103,71))
        assert {ids[-56,66],ids[-49,63],ids[-51,54]}<=out, released
        assert ids[-49,63] not in reaches((-52,62))
        assert ids[-73,71] in reaches((-76,71))
    print('Western steel reaches the press, engine lift and early bin. Ore stays separate.')


if __name__=='__main__':
    cat=Catalog.load()
    site=compile_site(cat,False,'kw_steelexport')
    for f in ('kilnway.plan','kilnway-open.plan'):
        check(Path(f).read_text(),cat,site)
