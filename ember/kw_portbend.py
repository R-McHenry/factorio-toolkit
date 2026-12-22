"""Feed the western gear machine directly from the first starter furnace.

The original iron and ore returns stay open. Test the live lane graph
after the final turn, including both side inputs and the overflow.
"""
from pathlib import Path
from dataclasses import replace
import re
from fk.api import Catalog, read_layout, read_reading
from fk.judge import carriers,lanes
from kw_westbelts import compile_site

ORDERS="""# Keep the western press running when the AM2 shop absorbs all the west iron.
# Return unused plates via the existing north bend. Leave the ore lane untouched.
[
  when done westPort and done labPush
  portBend: paste kw_portbend.fkp @0,0 ghosts strict
  when built portBend and built labPush
  turn @-59,60 transport-belt S
]
"""


def integrated(text):
    if ORDERS in text:
        return text
    assert 'portBend:' not in text
    i=text.rindex('\n)\nend ')
    return text[:i]+'\n'+ORDERS+text[i:]


def check(plan,cat,lift):
    assert integrated(plan)==plan and plan.count(ORDERS)==1
    assert plan.count('turn @-59,60 ')==1
    positions={}
    occupied={}
    def put(l,i=0,j=0):
        for e in l.entities.values():
            x,y=l.xy(e)
            q=x+i,y+j
            if not (-66<=q[0]<=-52 and 55<=q[1]<=69):continue
            positions[q]=e.name,l.dir(e) or 0,dict(e.attrs)
            for u,v in l.cells(cat,e):occupied[u+i,v+j]=q
    put(read_reading('history90_layout.json').layout)
    for name,i,j,tail in re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',plan):
        if name!='kw_portbend' and 'on platform' not in tail:
            put(read_layout(name+'.fkp'),int(i),int(j))
    for e in lift.entities.values():
        assert not set(lift.cells(cat,e)).intersection(occupied)
    put(lift)
    assert positions[-59,60][:2]==('transport-belt',4)
    assert positions[-58,61][:2]==('transport-belt',0)
    assert positions[-58,64][0]=='small-electric-pole'
    assert positions[-59,63][:2]==('long-handed-inserter',0)
    assert occupied[-59,65]==(-60,66)
    assert positions[-60,66][2]['recipe']=='iron-gear-wheel'
    assert positions[-56,66][2]['recipe']=='roboport'
    # Model the belt orientation once the receiving belts are installed.
    positions[-59,60]=('transport-belt',8,{})
    ids={q:'test/k'+str(i) for i,q in enumerate(positions)}
    entities={ids[q]:lift.entity(ids[q],n,*q,d,a) for q,(n,d,a) in positions.items()}
    graph=lanes.build(carriers.graph(replace(lift,entities=entities,wires=()),cat),cat)
    def downstream(q,item):
        inputs=[p for p in graph.nodes if p[0]==ids[q]]
        return {k for k,_ in lanes.reach(graph,inputs,items=(item,))}
    for src in [(-59,60),(-64,60)]:
        path=downstream(src,'iron-plate')
        assert {ids[-59,61],ids[-60,66],ids[-55,60]}<=path,src
        assert ids[-59,62] not in path
    assert ids[-56,66] in downstream((-60,66),'iron-gear-wheel')
    assert ids[-60,62] in downstream((-54,62),'iron-ore')
    print('Two iron inputs, plate return, ore crossing and direct gear output verified.')


if __name__=='__main__':
    cat=Catalog.load()
    site=compile_site(cat,False,'kw_portbend')
    for p in ('kilnway.plan','kilnway-open.plan'):
        check(Path(p).read_text(),cat,site)
