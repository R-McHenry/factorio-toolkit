"""Replay-free check of the booster and the later return using actual starter cells.

From ember with PYTHONPATH pointing at the FK repository, run
python -B kw_techfeed_check.py [--build] [kw_span124 6715].
"""
from collections import Counter, defaultdict
import json
from math import dist
from pathlib import Path
import re
import sys

from fk.api import Catalog, asks, elaborate, force, judge, read_layout, standing_layout, write_layout
from dataclasses import replace
from fk.circuits.copper import wires_of
from fk.layout.text import dumps
from fk.planner import plan as parser
from kw_techfeed import check

G = 'kw_techfeed_gears'
R = 'kw_techfeed_return'
force(research='none')
cat = Catalog.load()


def assembled(stem, build):
    design = elaborate(stem+'.fk')
    tasks = asks(design)
    layout = standing_layout(design)
    result = judge(design,layout,tasks)
    issues = [f for f in (*design.findings,*tasks.findings,*result.findings) if not f.warning]
    assert result.verdict.complete and not issues, issues
    path = Path(stem+'.fkp')
    if build:
        write_layout(layout,str(path))
    # FK adds the wire between the two poles on the green pack return.
    layout=replace(layout,wires=tuple(wires_of(layout,cat)))
    assert path.read_text()==dumps(layout,cat), stem
    return layout


def with_booster(plan):
    if G+'.fkp' not in plan:
        wire = '  wire @2,24 medium-electric-pole @2,27 small-electric-pole copper\n'
        plan = plan.replace(wire,'')
        i = plan.rindex('\n)\nend ')
        plan = plan[:i]+'\n'+Path(G+'.plan').read_text()+plan[i:]
    plan = plan.replace('paste kw_labline.fkp','paste '+R+'.fkp')
    for n in (9,20):
        plan = plan.replace(f'  turn @{n},27 inserter W\n','')
    assert 'wire @2,24 medium-electric-pole @2,27 small-electric-pole copper' in plan
    assert 'wire @4,38 medium-electric-pole @8,37 small-electric-pole copper' in plan
    script = parser.parse(plan)
    parser.check(script)
    parser.check_names(script)
    return plan


def check_site(name,seconds,build):
    check(build)
    plan = with_booster(Path('kilnway-open.plan').read_text())
    loads = {s:assembled(s,build) for s in (G,R)}
    if 'paste kw_supply_labline.fkp ' in plan:
        from kw_firstshift import signatures
        deployed=read_layout('kw_supply_labline.fkp')
        ref=loads.pop(R)
        assert signatures(ref)<=signatures(deployed)
        assert len(deployed.entities)==len(ref.entities)+4
        assert set(deployed.nets)==set(ref.nets)
        loads['kw_supply_labline']=deployed
    added = {}
    tiles = {}
    for stem,l in loads.items():
        assert plan.count('paste '+stem+'.fkp')==1
        for e in l.entities.values():
            p=l.xy(e)
            added[p]=(e.name,l.dir(e) or 0,dict(e.attrs))
            for q in l.cells(cat,e):
                assert q not in tiles,(q,stem,tiles.get(q))
                tiles[q]=p
        print(stem, dict(Counter(e.name for e in l.entities.values())))
    old = read_layout('kw_labline.fkp')
    for e in old.entities.values():
        p=old.xy(e)
        if p[0] in (11,12,14,16) or p[0]>=88:
            assert added[p]==(e.name,old.dir(e) or 0,dict(e.attrs)),p
    # Check all scheduled placements, even ones that are not yet visible.
    for line in plan.splitlines():
        if line.lstrip().startswith('#') or 'platform-' in line:
            continue
        m=re.search(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)',line)
        if not m or m[1] in loads:
            continue
        l=read_layout(m[1]+'.fkp')
        for e in l.entities.values():
            x,y=l.xy(e)
            x+=int(m[2])
            y+=int(m[3])
            if not (-5<=x<=100 and 20<=y<=70):
                continue
            for q in cat.cells(e.name,(x,y),l.dir(e) or 0):
                assert q not in tiles,(q,tiles.get(q),m[1])
    # This survey precedes the large ore order and captures the standing belts.
    with Path('../.game/ember/plays',name+'.jsonl').open('rb') as f:
        snap=next(r['result'] for r in map(json.loads,f) if r.get('row')=='view'
                  and r['tick']==seconds*60 and 'layout' in r['result'])
    placed={}
    for e in snap['layout']['entities'].values():
        x,y,di=map(int,re.findall(r'-?\d+',e['piece'])[:3])
        if not (-5<=x<=28 and 20<=y<=65):
            continue
        assert not set(cat.cells(e['name'],(x,y),di)).intersection(tiles), (x,y,e['name'])
        placed[x,y]=(e['name'],di)
    for p in [(2,24),(4,38),(6,30)]:
        assert placed[p][0]=='medium-electric-pole',p
    for p in ((9,38),(9,39)):
        assert placed[p]==('transport-belt',4 if p==(9,38) else 0),p
    assert placed[2,28]==('transport-belt',4)
    assert placed[4,31][0].startswith('assembling-machine')
    assert dist((2,24),(2,27))<=7.5 and dist((4,38),(8,37))<=7.5
    for (x,y),(n,d,a) in added.items():
        if not n.endswith('inserter') or y>=40:
            continue
        assert any(max(abs(x-i),abs(y-j))<=r for i,j,r in [(2,27,2),(8,37,2),(6,30,3)])
    flow=defaultdict(set)
    for (x,y),(n,d,a) in added.items():
        dx,dy={0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}[d]
        def step(i):
            return x+i*dx,y+i*dy
        if n.endswith('inserter'):
            flow[step(1)].add(step(-1))
        elif n.endswith('belt'):
            if a.get('ug')=='in':
                dest=next(step(i) for i in range(2,6) if step(i) in added
                          and added[step(i)][:2]==(n,d) and added[step(i)][2].get('ug')=='out')
                flow[x,y].add(dest)
            elif step(1) in added and added[step(1)][0].endswith('belt'):
                flow[x,y].add(step(1))
    for source,targets in [((9,38),{(3,32),(2,28)}),((9,39),{(3,32),(2,28)}),
                            ((2,61),{(2,28)}),((12,61),{(13,48),(13,44)})]:
        seen={source}
        todo=[source]
        while todo:
            for q in flow[todo.pop()]-seen:
                todo.append(q)
                seen.add(q)
        assert targets<=seen, (source,targets-seen)
        print(source,'feeds',sorted(targets))
    print(name,seconds,'starter, plan, overlap, reach and flow checks passed')


if __name__=='__main__':
    args=[v for v in sys.argv[1:] if v!='--build']
    check_site(args[0] if args else 'kw_span124',int(args[1]) if args else 6715,'--build' in sys.argv)
