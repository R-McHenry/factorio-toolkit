"""Two belted silos and the first flight.

From ember with PYTHONPATH=C:/fk run python -B kw_cargo.py --build. Without
--build check only saved files. No simulator required. Replace the old carry,
first platform and refit statements with kw_cargo.plan. Keep launchPads.
"""
from pathlib import Path
from math import dist
from collections import Counter,defaultdict
import json
import re
import sys

from fk.api import Catalog,read_layout
from fk.facts import platform
from fk.planner import plan as parser
from make_kilnway import build as compile_fk
from kw_basin import trunk
from kw_eastmill import STEP
from spine_build import Parts


def ground():
    p=Parts()
    def take(x,y,d,item):
        p.put('fast-inserter',x,y,d+' use_filters=true filters=\'[{"index":1,"name":"'+item+'"}]\'')
    # Reserve the western LDS bin for science. Bring the eastern bin down
    # the dry corridor between the outposts, jumping the gap in their reach.
    take(300,-36,'W','low-density-structure')
    p.pole(300,-35)
    p.row(301,303,-36)
    p.put('underground-belt',304,-36,'E ug=in')
    p.put('underground-belt',309,-36,'E ug=out')
    p.row(310,311,-36)
    p.col(312,-36,-36)
    trunk(p,312,-35,'S',30)
    p.col(312,-5,-4)
    p.under(312,-3,2)
    p.col(312,3,6)
    trunk(p,312,7,'S',58)
    p.row(308,312,65,'W')
    p.put('underground-belt',307,65,'W ug=in')
    p.put('underground-belt',302,65,'W ug=out')
    p.row(292,301,65,'W')
    p.col(291,65,66)
    # Opposite side loads, one lane of processors and one of structures.
    take(275,95,'W','processing-unit')
    trunk(p,276,95,'N',25)
    p.row(276,276,70)
    p.col(277,69,70,'N')
    p.row(277,290,68)
    p.col(291,68,68,'N')
    p.row(291,294,67)
    p.col(295,67,69)
    p.row(295,302,70)
    p.put('underground-belt',303,70,'E ug=in')
    p.put('underground-belt',308,70,'E ug=out')
    p.row(309,310,70)
    for x in (295,310):
        p.put('fast-inserter',x,71,'N')
    for x,y in ((297,71),(303,74),(303,80),(309,71)):
        p.pole(x,y)
    # The two rocket fuel chests feed the south face of both silos.
    for x in (278,292):
        take(x,96,'N','rocket-fuel')
    p.pole(293,96)
    p.row(278,293,97)
    p.col(294,85,97,'N')
    p.row(294,295,84)
    p.col(296,84,84,'N')
    p.row(296,310,83)
    for x in (296,310):
        p.put('long-handed-inserter',x,81,'S')
    p.save('kw_cargo_ground')


def ship():
    core,wing,guard=Parts(),Parts(),Parts()
    # The game requires an empty front lip. The layout paste supplies
    # foundation under all nine nominal cells, so use a 3x2 form instead.
    for y in (-11,-10):
        core.row(-4,4,y)
    for line in Path('kw_hull.ent').read_text().splitlines():
        kind,pos,*_=line.split()
        x,y=map(int,pos.split(','))
        if kind=='asteroid-collector':
            continue
        if abs(x)<=3 and y<0:
            core.lines.append(line)
        elif kind=='electric-furnace' or kind=='inserter' and y in (-1,-2) or kind=='solar-panel' and x>0:
            wing.lines.append(line)
        else:
            # Load both wings from the hub with piercing rounds. Retire the
            # standard-magazine bench before it can drain the iron return.
            if (x,y) in {(6,2),(4,1),(4,2)}:continue
            if kind=='inserter':
                line='fast-inserter '+line.split(' ',1)[1].replace('firearm-magazine','piercing-rounds-magazine')
            guard.lines.append(line)
    core.save('kw_cargo_intake')
    wing.save('kw_cargo_solar')
    guard.save('kw_cargo_guard')
    # FK tests foundation connectivity one stamp at a time. Combining the
    # feed with the cells gives the whole line a path to the starter pad.
    Path('kw_cargo_orbit.fk').write_text('''import Pack from "kw_orbit.fk"
bus = Literal<file="kw_whitebus.ent"> @(0,0)
white = Pack @(-4,6)
''',encoding='utf8')
    compile_fk('kw_cargo_orbit')
    # Deconstructing buildings does not pick up tiles. Put the whole
    # exhaust behind the science deck and retain the two independent feeds.
    p=Parts()
    for line in Path('kw_drive.ent').read_text().splitlines():
        if not line.startswith('thruster '):
            p.lines.append(line)
    for x in (-3,2):
        for y in range(12,20):
            p.put('pipe',x,y)
    # The original launch threshold exhausted the feed pipes in seconds.
    # Feed the main lines from opposite corners of the two buffers.
    for x in (-5,4):p.put('storage-tank',x,14,'N')
    p.put('thruster',0,21,'N')
    p.save('kw_cargo_drive')



def merged_plan():
    plan=Path('kilnway.plan').read_text()
    if 'rocketFeed:' not in plan:
        plan=re.sub(r'  when built launchPads\n.+?(?=\n\])','',plan,flags=re.S)
        for label in ('hull:', 'propulsion:'):
            if label not in plan:
                continue
            i=plan.index(label)
            plan=plan[:plan.rindex('[\n',0,i)] + plan[plan.index('\n]',i)+2:]
        pos=plan.rindex('\n)\nend ')
        plan=plan[:pos]+'\n'+Path('kw_cargo.plan').read_text()+plan[pos:]
    doc=parser.parse(plan)
    parser.check(doc)
    parser.check_names(doc)
    return plan


def check_ground(plan,cat):
    cells,posts,active={},set(),set()
    for line in plan.splitlines():
        m=re.search(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)',line)
        if not m or ' on platform-' in line:
            continue
        name,a,b=m.groups()
        if name=='kw_cargo_ground':
            assert (int(a),int(b))==(0,0)
            continue
        l=read_layout(name+'.fkp')
        for e in l.entities.values():
            x,y=l.xy(e)
            loc=x+int(a),y+int(b)
            if e.name=='roboport':
                posts.add(loc)
            if not 260<=loc[0]<=330 or not -44<=loc[1]<=110:
                continue
            if e.name=='small-electric-pole':
                active.add(loc)
            for i,j in l.cells(cat,e):
                cells[i+int(a),j+int(b)]=loc,e.name,l.dir(e) or 0,dict(e.attrs)
    blocked=set()
    for row in Path('gantryland.txt').read_text().splitlines():
        if row.startswith(('cliff ','water ')):
            blocked.update(tuple(map(int,q)) for q in re.findall(r'(-?\d+),(-?\d+)',row))
    l=read_layout('kw_cargo_ground.fkp')
    qs={l.xy(e) for e in l.entities.values()}
    for e in l.entities.values():
        q=x,y=l.xy(e)
        assert q not in cells and q not in blocked,(q,cells.get(q))
        assert any(max(abs(x-i),abs(y-j))<55 for i,j in posts),('construction',q)
        cells[q]=q,e.name,l.dir(e) or 0,dict(e.attrs)
    links=[(l.xy(l.entities[w.a]),l.xy(l.entities[w.b])) for w in l.wires]
    for a,b,c,d in re.findall(r'wire @([\d-]+),([\d-]+) small-electric-pole @([\d-]+),([\d-]+) small-electric-pole copper',plan):
        x,y=(int(a),int(b)),(int(c),int(d))
        if x in qs or y in qs:
            assert cells[x][1]==cells[y][1]=='small-electric-pole'
            links.append((x,y))
    for _ in links:
        for a,b in links:
            assert dist(a,b)<=7.5,(a,b)
            if a in active or b in active:
                active.update((a,b))
    graph=defaultdict(set)
    def reach(q):
        stack=[q]
        seen={q}
        while stack:
            for pt in graph[stack.pop()]-seen:
                stack.append(pt)
                seen.add(pt)
        return seen
    for q in qs:
        x,y=q
        _,kind,d,attrs=cells[q]
        dx,dy=STEP[d]
        if kind=='small-electric-pole':
            assert q in active,q
        elif 'inserter' in kind:
            assert any(max(abs(x-i),abs(y-j))<=2 for i,j in active),q
            k=2 if kind.startswith('long-') else 1
            start,end=(x+k*dx,y+k*dy),(x-k*dx,y-k*dy)
            graph[cells[start][0]].add(cells[end][0])
        elif attrs.get('ug')=='in':
            end=next(((x+k*dx,y+k*dy) for k in range(2,6) if (x+k*dx,y+k*dy) in qs
                      and cells[x+k*dx,y+k*dy][2]==d and cells[x+k*dx,y+k*dy][3].get('ug')=='out'),None)
            assert end,q
            graph[q].add(end)
        elif (x+dx,y+dy) in qs:
            graph[q].add((x+dx,y+dy))
    assert cells[291,66][2]==8 and cells[291,68][2]==0 and cells[291,67][2]==4
    for q in ((299,-36),(274,95),(278,95),(292,95)):
        assert cells[q][1]=='storage-chest'
        assert {(297,76),(311,76)}<=reach(q),q
    assert cells[311,91][1]=='cargo-landing-pad'
    print('Ground stamp checked from the four bins to both silos.')


def check_orbit(cat):
    deck=platform.starter_foundation()
    cells={q:'space-platform-hub' for q in cat.cells('space-platform-hub',(0,0),0)}
    hardware=Counter()
    def stage(name):
        nonlocal deck
        l=read_layout('kw_cargo_'+name+'.fkp')
        shape=set()
        for e in l.entities.values():
            area=set(l.cells(cat,e))
            assert not area.intersection(cells),(name,l.xy(e),area.intersection(cells))
            for q in area:
                cells[q]=e.name
            shape|=area
            hardware[e.name]+=1
        added,_,islands=platform.foundation_pasted(deck,shape)
        assert not islands,(name,islands)
        deck=deck|added
        for e in l.entities.values():
            d=l.dir(e) or 0
            rule=platform.edge_rule(e.name,d)
            empty=set()
            if rule:
                x,y=l.xy(e)
                empty={(x+i,y+j) for i,j in rule[1]}-deck
            issues=platform.refusals(e.name,l.xy(e),d,l.cells(cat,e),empty=empty,props='space-platform')
            assert not issues,(name,l.xy(e),issues)
        print(name,len(added),'new tiles')
    stage('intake')
    for x in range(-4,5):
        for y in (-11,-10):
            assert cells.pop((x,y))=='transport-belt'
    for x in (-3,0,3):
        base,clear=platform.edge_rule('asteroid-collector')
        assert {(x+i,-11+j) for i,j in base}<=deck
        assert not {(x+i,-11+j) for i,j in clear}&deck
        for q in cat.cells('asteroid-collector',(x,-11),0):
            assert q not in cells
            cells[q]='asteroid-collector'
    stage('solar')
    stage('orbit')
    assert cells[-5,2]=='inserter' and cells[-4,2]=='space-platform-hub'
    assert cells[3,21]=='transport-belt' and cells[3,22]=='transport-belt'
    stage('guard')
    for x,y in tuple(cells):
        if -6<=x<=4 and 4<=y<=23 or -6<=x<=-5 and 2<=y<=3:
            del cells[x,y]
    stage('drive')
    for x,line,y in [(-5,-3,15),(4,2,13)]:
        assert cells[x,14]=='storage-tank' and cells[line,y]=='pipe'
        assert (line,y) in {c.target for b in cat.fluid_boxes('storage-tank',(x,14),0) for c in b.conns}
    assert hardware['gun-turret']==12 and hardware['solar-panel']==31
    for x in (-3,2):
        assert all(cells[x,y]=='pipe' for y in range(9,20))
    print(len(deck)-len(platform.starter_foundation()),'added tiles. Collector mouths and thrust exhaust clear.')


def check():
    plan=merged_plan()
    cat=Catalog.load()
    check_ground(plan,cat)
    check_orbit(cat)


if __name__=='__main__':
    if '--build' in sys.argv:
        ground()
        ship()
    check()
