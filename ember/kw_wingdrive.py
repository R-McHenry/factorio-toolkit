"""Start both robot board feeds even while the undergrounds are under construction.

Run from ember with PYTHONPATH=C:/fk python -B kw_wingdrive.py.
"""
from dataclasses import replace
from collections import Counter
from pathlib import Path
import re

from fk.api import force
from fk.judge import carriers, lanes
from fk.layout.text import dumps
from fk.planner import plan as parser
from kw_masonry import terrain
from kw_presslift import CAT, stamp, compiled

STEM='kw_wingdrive'
ANCHOR='  hatchery: paste kw_hatchery_boards.fkp @0,0 ghosts strict\n'
ORDER="""  # Lift boards over copper until both underground ends arrive.
  wingBridge: paste kw_wingdrive.fkp @0,0 ghosts strict
  wire @-53,8 small-electric-pole @-49,5 small-electric-pole copper
"""
PICKUP="""# Drain stalled output into the motor and frame request network at startup.
on wingEarly repeat 12s when time >= 97m and time < 123m and done hatchery and finished @-51,10 >= 4 and free electronic-circuit < 24 and flow construction-robot < 0.07/s do carry electronic-circuit 4 out @-51,10
# Run the auxiliary press through storage while its own bin and crossings are pending.
on wingStash repeat 10s when time >= 96m and time < 145m and done hatchJoin and finished @-57,14 >= 3 and free electronic-circuit < 36 and robots construction < 800 do carry electronic-circuit 4 out @-57,14
"""


def integrated(text):
    if STEM+'.fkp' in text:
        return text
    assert text.count(ANCHOR)==1
    text=text.replace(ANCHOR,ANCHOR+ORDER)
    mark=text.rindex('\n)\nend ')
    return text[:mark]+'\n'+PICKUP+text[mark:]


def topology(rows):
    # The live field lacked the two eastern underground exits. Check with
    # and without them, including both frames and the powered overflow bin.
    for incomplete in (True,False):
        test=dict(rows)
        if incomplete:
            for p in [(-45,5),(-29,-2),(-47,10),(-45,10)]:
                assert test.pop(p)[0]=='underground-belt'
        base=stamp(STEM)
        at={q:f'joined/{q[0]}_{q[1]}' for q in test}
        ents={k:base.entity(k,test[q][0],*q,test[q][1],test[q][2]) for q,k in at.items()}
        l=replace(base,entities=ents,wires=())
        g=lanes.build(carriers.graph(l,CAT),CAT)
        def targets(p,item):
            nodes=[i for i in g.nodes if i[0]==at[p]]
            return {k for k,_ in lanes.reach(g,nodes,items=(item,))}
        feeds=targets((-51,10),'electronic-circuit')
        for p in [(-44,5),(-22,1),(-19,4),(-16,10)]:
            assert at[p] in feeds,(p,incomplete)
        assert at[-46,4] not in feeds
        copper=targets((-46,6),'copper-plate')
        assert at[-46,2] in copper and at[-44,5] not in copper


def verify(path):
    text=integrated(Path(path).read_text())
    assert integrated(text)==text and text.count(ORDER)==1
    plan=parser.parse(text)
    parser.check(plan)
    parser.check_names(plan)
    l=stamp(STEM)
    _,blocked,_,chunks=terrain()
    pads={q for e in l.entities.values() for q in l.cells(CAT,e)}
    assert not pads&blocked
    for x,y in pads:
        assert (x//32,y//32) in chunks
        assert any(max(abs(x-i),abs(y-j))<55 for i,j in [(-14,-23),(-56,41)])
    rows={}
    pastes=re.findall(r'^  (?:\w+: )?paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)$',text,re.M)
    for name,a,b,tail in [('starter',0,0,'')]+pastes:
        if 'on platform' in tail:continue
        site=stamp(name)
        for e in site.entities.values():
            x,y=site.xy(e)
            q=x+int(a),y+int(b)
            if not (-55<=q[0]<=-10 and -6<=q[1]<=16):continue
            if name!=STEM:
                assert not pads&{(i+int(a),j+int(b))for i,j in site.cells(CAT,e)},(name,q)
            rows[q]=e.name,site.dir(e) or 0,dict(e.attrs)
    for box in re.findall(r'^  (?:\w+: )?decon (-?\d+,-?\d+,-?\d+,-?\d+)',text,re.M):
        a,b,c,d=map(int,box.split(','))
        assert not any(a<=x<=c and b<=y<=d for x,y in pads)
    for p in ((-53,8),(-49,5)):
        assert rows[p][0]=='small-electric-pole'
    for e in l.entities.values():
        if 'inserter' in e.name:
            x,y=l.xy(e)
            assert max(abs(x+49),abs(y-5))<=2
    topology(rows)


def check():
    force(research='none')
    l=compiled(STEM)
    assert dumps(l,CAT)==Path(STEM+'.fkp').read_text()
    for path in ('kilnway-open.plan','kilnway.plan'):
        verify(path)
    print('Both campaigns checked with and without the missing undergrounds.')
    print(Counter(e.name for e in l.entities.values()))


if __name__=='__main__':
    check()
