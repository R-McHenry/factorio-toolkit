"""Connect both eastern stacks to the four copper draws of the alloy district."""
from pathlib import Path
from collections import Counter
import json, re
from fk.api import Catalog,read_layout
from spine_build import Parts

NAME='kw_boulevard'
CUTS={310:[(-77,-75),(-73,-71)],311:[(-76,-71)]}


def orders():
    return """[
  when done eastMillTwo
  alloyCopper: paste kw_boulevard.fkp @0,0 ghosts strict
]"""


def build():
    p=Parts()
    for x,holes in CUTS.items():
        y=x-398
        p.row(x+1,324,y,'W')
        for start,stop in holes:
            p.col(x,y,start-1)
            p.under(x,start,stop)
            y=stop+1
        p.col(x,y,-42)
    p.save(NAME)


def check():
    cat=Catalog.load()
    survey=json.loads(Path('kw_prospect.json').read_text())
    plan=Path('kilnway.plan').read_text()
    mine=read_layout(NAME+'.fkp')
    table={mine.xy(e):(mine.dir(e),dict(e.attrs).get('ug')) for e in mine.entities.values()}
    for x,y in table:
        assert not any(a<x+1 and b<y+1 and x<c and y<d for a,b,c,d in survey['cliffs'])
        assert [x,y] not in survey['water']
    seen=set()
    for stem,i,j in re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)',plan.split('# First platform')[0]):
        if stem==NAME:continue
        l=read_layout(stem+'.fkp')
        for e in l.entities.values():
            for a,b in l.cells(cat,e):
                q=(a+int(i),b+int(j))
                assert q not in table,(q,stem,e.name)
                if q in [(325,-87),(325,-88)]:
                    assert l.dir(e)==12 and e.name=='transport-belt'
                    seen.add(q)
    assert len(seen)==2
    used=set()
    for x in (310,311):
        a,b=324,x-398
        while b<=-42:
            assert (a,b) not in used
            used.add((a,b))
            heading,ug=table[a,b]
            if a>x:
                assert heading==12
                a-=1
            else:
                assert heading==8
                if ug=='in':
                    b=next(z for z in range(b+1,b+6) if (a,z) in table)
                    assert table[a,b]==(8,'out')
                else:b+=1
        assert a==x
    assert set(table)==used
    print('Two separate 900/min copper belts reach the alloy plant',Counter(e.name for e in mine.entities.values()))


if __name__=='__main__':
    build()
    check()
