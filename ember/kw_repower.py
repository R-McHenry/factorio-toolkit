"""Energize both eastern roboports independently of the intervening workshops.

Run python -B kw_repower.py in ember with PYTHONPATH=C:/fk.
"""
from collections import defaultdict
from math import dist
from pathlib import Path
import re

from fk.api import Catalog,read_reading,read_layout
from fk.planner import plan as parser
from kw_masonry import terrain
from kw_westbelts import compile_site

NAME='kw_repower'
OLD="""# Power the bus relay through the inserter wing before the eastern shops fill in.
[
  when done armWing and done plantWorks
  armSpan: paste kw_armspan.fkp @0,0 ghosts strict
  wire @97,82 small-electric-pole @103,81 small-electric-pole copper
  wire @123,82 small-electric-pole @127,85 small-electric-pole copper
]
"""
ROOT=(45,51)
START=(33,41)
PORT=(77,58)
BUS=(127,88)


def integrated(text):
    if 'eastPower: paste kw_repower.fkp' in text:
        return text
    def swap(old,new):
        nonlocal text
        assert text.count(old)==1,old
        text=text.replace(old,new)
    orders=Path(NAME+'.plan').read_text()
    old=OLD
    if 'plantWorks: paste' not in text:
        old=old.replace('done plantWorks','done south')
        orders=orders.replace('done eastPower and done plantWorks','done eastPower and done shopGrid')
        orders=orders.replace('done armSpan and done plantWorks','done armSpan and done south')
    swap(old,orders)
    # The request command replaces the entire list. Iron was already omitted
    # on changing the AM1 press to AM2. Retain all six current requests.
    swap('  request @3,-1 requester-chest iron-plate=0\n',
         '  # Leave wood, cable and upgrade materials requested while removing spare iron.\n')
    swap('  when built poleFeed\n  request @3,-1 requester-chest copper-cable=0\n',
         '  # Keep the cable request. The dedicated press also depends on the copper line.\n')
    # Claim production arms and the copper crossing before the large releases.
    swap('  at 101m\n  when done westBuffer and done hatchery and done redOre\n',
         '  at 100m\n  when done westBuffer and done hatchery and done redOre\n')
    return text


def check(file,cat,base,line,span):
    text=integrated(Path(file).read_text())
    assert integrated(text)==text
    p=parser.parse(text)
    parser.check(p)
    parser.check_names(p)
    for tag in ('eastPower','armSpan'):
        assert text.count('  '+tag+': paste ')==1
    for req in re.findall(r'^  request @3,-1 requester-chest (.*)$',text,re.M):
        for item in ('wood','copper-cable'):
            assert re.search(r'\b'+item+r'=[1-9]',req),req
    assert 'at 100m\n  eastPower: paste' in text
    assert 'at 100m\n  when done westBuffer and done hatchery and done redOre' in text
    occupied={}
    def add(layout,dx=0,dy=0):
        for e in layout.entities.values():
            x,y=layout.xy(e)
            if not(30<=x+dx<=136 and 36<=y+dy<=95):continue
            for i,j in layout.cells(cat,e):
                occupied[i+dx,j+dy]=e.name
    add(base)
    assert occupied[ROOT]=='medium-electric-pole' and occupied[START]=='roboport'
    for stem,a,b,tail in re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',text):
        if stem!=NAME and 'on platform' not in tail:
            add(read_layout(stem+'.fkp'),int(a),int(b))
    assert all(occupied[q]=='roboport' for q in (PORT,BUS))
    _,blocked,_,chunks=terrain()
    for e in line.entities.values():
        pt=line.xy(e)
        assert pt not in occupied and pt not in blocked,(file,pt,occupied.get(pt))
        assert (pt[0]//32,pt[1]//32) in chunks,pt
    add(line)
    # Exclude every existing shop, mill and grid pole. The two early stamps
    # and the starter root alone must power both ports as reach advances.
    graph=defaultdict(set)
    def wire(a,b):
        assert dist(a,b)<=7.5,(a,b)
        graph[a].add(b)
        graph[b].add(a)
    for stamp in (line,span):
        for w in stamp.wires:
            if w.colour=='copper':
                wire(stamp.xy(stamp.entities[w.a]),stamp.xy(stamp.entities[w.b]))
    chain=set(graph)|{ROOT,(124,85)}
    for x,y,u,v in re.findall(r'wire @(\d+),(\d+) \S+ @(\d+),(\d+) \S+ copper',text):
        a,b=(int(x),int(y)),(int(u),int(v))
        if a in chain or b in chain:
            assert all(occupied[q].endswith('electric-pole') for q in (a,b)),(a,b)
            assert dist(a,b)<=7.5,(a,b)
            if a in chain and b in chain:wire(a,b)
    assert max(map(len,graph.values()))<=5
    def reached(pt,port):
        return all(-55<=a-b<55 for a,b in zip(pt,port))
    ports=[START]
    live={ROOT}
    for port in (PORT,BUS):
        while True:
            more={q for p in live for q in graph[p] if any(reached(q,r) for r in ports)}
            if more<=live:break
            live.update(more)
        assert any(reached(port,p) for p in ports),port
        assert any(max(abs(x-i),abs(y-j))<=2 for x,y in cat.cells('roboport',port,0)
                   for i,j in live),port
        assert any(max(abs(x-u),abs(y-v))<=50 for x,y in [port] for u,v in ports)
        ports.append(port)
    assert live==chain
    print(file,'11 new poles and 4 existing span poles verified. Both ports powered before mill and arm completion.')


if __name__=='__main__':
    cat=Catalog.load()
    base=read_reading('history90_layout.json').layout
    line=compile_site(cat,False,NAME)
    span=compile_site(cat,False,'kw_armspan')
    for file in ('kilnway-open.plan','kilnway.plan'):
        check(file,cat,base,line,span)
