"""A three-sided screen within the first working western port's reach."""
from pathlib import Path
from math import dist
import re

from fk.api import Catalog,read_layout,read_reading
from fk.planner import plan
from kw_westbelts import compile_site
from kw_rim import terrain,reach

NAME='kw_pitguard'
ORDER="""# Order the threatened iron pit at unlock. A single district order
# wraps the west, north and south approaches to the 20-drill pit.
[
  when built westQuarry and done westDig and research land-mine
  pitGuard: paste kw_pitguard.fkp @0,0 ghosts
]
"""

def integrated(text):
    if ORDER in text:return text
    assert 'pitGuard: paste' not in text
    i=text.rindex('\n)\nend ')
    return text[:i]+'\n'+ORDER+text[i:]

def check():
    cat=Catalog.load()
    stamp=compile_site(cat,False,NAME)
    chunks,blocked,_=terrain()
    mines={stamp.xy(e) for e in stamp.entities.values() if e.name=='land-mine'}
    assert len(mines)==len(stamp.entities)==76
    assert all(reach(q,(-106,47)) and q not in blocked and (q[0]//32,q[1]//32) in chunks for q in mines)
    assert {y for x,y in mines if x==-161}==set(range(66,95,2))
    assert {y for x,y in mines if x==-160}==set(range(69,92,2))
    assert {y for x,y in mines if x==-159}==set(range(70,91,2))
    # Check stagger, corner spacing and continuity along each approach.
    for row in range(3):
        a,b=66+2*row,94-2*row
        w=-161+row
        path=sorted((q for q in mines if q[1]==a and q[0]>w),reverse=True)
        path+=sorted(q for q in mines if q[0]==w)
        path+=sorted(q for q in mines if q[1]==b and q[0]>w)
        assert path[0][0]>=-142 and path[-1][0]>=-142
        assert max(dist(u,v) for u,v in zip(path,path[1:]))<=3.17
    for f in ('kilnway.plan','kilnway-open.plan'):
        t=integrated(Path(f).read_text())
        assert integrated(t)==t and t.count(ORDER)==1
        p=plan.parse(t)
        plan.check(p)
        plan.check_names(p)
        stamps=re.findall(r'^  (\w+): paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)$',t,re.M)
        for label,stem,a,b,tail in [('base','',0,0,'')]+stamps:
            if stem==NAME or 'on platform' in tail:continue
            l=read_layout(stem+'.fkp') if stem else read_reading('history90_layout.json').layout
            if label=='westQuarry':
                assert any(e.name=='roboport' and l.xy(e)==(-106,47) for e in l.entities.values())
            for e in l.entities.values():
                x,y=l.xy(e)
                if -167<=x+int(a)<=-134 and 60<=y+int(b)<=100:
                    assert not any((i+int(a),j+int(b)) in mines for i,j in l.cells(cat,e)),(f,stem,x,y)
        print(f,'76 mines, 3 staggered rows, first field at unlock, clear of the full campaign.')

if __name__=='__main__':check()
