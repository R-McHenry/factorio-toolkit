"""A third copper row on the existing mixed belt and a separate plate lane to the reds.

Check both plans with PYTHONPATH=C:/fk python -B kw_cured.py from ember.
"""
from dataclasses import replace
from collections import Counter
from pathlib import Path
import re, sys

from fk.api import force
from fk.judge import carriers, lanes
from fk.layout.text import dumps
from fk.planner import plan as parser
from kw_masonry import terrain
from kw_presslift import CAT, stamp, compiled
from kw_firstshift import signatures, joins

STEM='kw_cured'
ANCHOR='# Reserve one half of the copper split for the northern trunk.'
ORDER="""# Extend the end of the mixed belt by eight tiles. The nine new furnaces
# feed the left lane at the northern bend. The original feed keeps the right.
[
  when done west and done copperInfill
  northCopperRow: paste kw_cured.fkp @0,0 ghosts strict
  wire @-71,3 small-electric-pole @-71,-2 small-electric-pole copper
  wire @-63,3 small-electric-pole @-63,-2 small-electric-pole copper
]
"""


def integrated(text):
    if STEM+'.fkp' in text:
        return text
    assert text.count(ANCHOR)==1
    return text.replace(ANCHOR,ORDER+ANCHOR)


def topology(rows):
    base=stamp(STEM)
    at={q:f'joined/{q[0]}_{q[1]}' for q in rows}
    ents={k:base.entity(k,rows[q][0],*q,rows[q][1],rows[q][2]) for q,k in at.items()}
    l=replace(base,entities=ents,wires=())
    g=lanes.build(carriers.graph(l,CAT),CAT)
    def reach(p,item):
        return lanes.reach(g,[i for i in g.nodes if i[0]==at[p]],items=(item,))
    def targets(p,item):
        return {k for k,_ in reach(p,item)}
    ovens=[(x,0) for x in range(-71,-54,2)]
    live=[]
    for p,(n,_,_) in rows.items():
        if n=='electric-mining-drill' and p[0]<-33 and p[1]>=18 and p[1]<=41 and p!=(-57,33):
            feed=targets(p,'copper-ore')
            if all(at[q] in feed for q in ovens): live.append(p)
    assert len(live)==12 and {(-56,23),(-36,40)}<=set(live),live
    assert all(at[p] in targets((-61,14),'coal') for p in ovens)
    for p in [(-46,-27)]+ovens:
        out=reach(p,'copper-plate')
        lane={n[1] for n in out if n[0]==at[-46,-28]}
        assert lane==({'R'} if p==(-46,-27) else {'L'}),(p,lane)
        for x in (20,32,43,54):
            assert any(n[0]==at[x,-25] for n in out),(p,x)
    # The ore extension ends before the northbound iron lane.
    assert at[-54,2] not in targets((-56,2),'copper-ore')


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
            if not (-78<=q[0]<=60 and -36<=q[1]<=42):continue
            if name!=STEM:
                assert not pads&{(i+int(a),j+int(b))for i,j in site.cells(CAT,e)},(name,q)
            rows[q]=e.name,site.dir(e) or 0,dict(e.attrs)
    for box in re.findall(r'^  (?:\w+: )?decon (-?\d+,-?\d+,-?\d+,-?\d+)',text,re.M):
        a,b,c,d=map(int,box.split(','))
        assert not any(a<=x<=c and b<=y<=d for x,y in pads)
    for x in (-71,-63):
        assert rows[x,3][0]==rows[x,-2][0]=='small-electric-pole'
    assert rows[-56,41][0]==rows[-14,-23][0]=='roboport'
    poles=[p for p,v in rows.items() if v[0]=='small-electric-pole']
    for e in l.entities.values():
        if e.name in ('inserter','electric-mining-drill'):
            assert any(max(abs(x-i),abs(y-j))<=2 for x,y in l.cells(CAT,e) for i,j in poles),l.xy(e)
    topology(rows)


def check(build=False):
    force(research='none')
    l=compiled(STEM)
    previous=stamp(STEM)
    expected=dumps(l,CAT)
    target=Path(STEM+'.fkp')
    if build:
        # Renaming a child or adding an FK net leaves both issued orders intact.
        assert signatures(l)==signatures(previous) and joins(l)==joins(previous)
        target.write_text(expected,encoding='utf8')
        stamp.cache_clear()
    assert expected==target.read_text(encoding='utf8')
    ore_line=next(s for s in Path('ember2survey.txt').read_text().splitlines() if s.startswith('resource copper-ore'))
    ore={(int(x),int(y)):int(n) for x,y,n in re.findall(r'(-?\d+),(-?\d+)=(\d+)',ore_line)}
    for x,y in [(-56,23),(-36,40)]:
        assert sum(ore.get((x+i,y+j),0) for i in range(-2,3) for j in range(-2,3))>=900
    for path in ('kilnway-open.plan','kilnway.plan'):verify(path)
    print('Both plans passed. Twelve drills, nine extra furnaces, two independent lanes and four cable destinations.')
    print(Counter(e.name for e in l.entities.values()))


if __name__=='__main__':
    check('--build' in sys.argv)
