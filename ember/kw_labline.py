"""Build and inspect independent iron feeds for the starter's laboratory rows.

Run from ember with the FK root on PYTHONPATH. Use --build to compile the FK
source and an optional play name to inspect an actual field survey.
"""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import re

from fk.api import Catalog, read_layout
from fk.planner import plan as parser

DIR = {0:(0,-1), 4:(1,0), 8:(0,1), 12:(-1,0)}
ITEMS = ('automation-science-pack', 'logistic-science-pack',
         'chemical-science-pack', 'military-science-pack')


def check(record=None):
    layout = read_layout('kw_labline.fkp')
    cat = Catalog.load()
    plan = Path('kilnway.plan').read_text()
    fragment = Path('kw_labline.plan').read_text()
    if 'kw_techfeed_return.fkp' in plan:
        from kw_techfeed_check import check_site
        return check_site(record or 'kw_span124',6715,False)
    if 'kw_labline.fkp' not in plan:
        cut = plan.rindex('\n)\nend ')
        plan = plan[:cut]+'\n'+fragment+plan[cut:]
    script = parser.parse(plan)
    parser.check(script)
    parser.check_names(script)

    # Published module footprints, plus the starter anchor positions. A survey
    # below also checks all standing buildings and ghosts at the end of a play.
    ext = {}
    for name,a,b in set(re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)',plan)):
        if name == 'kw_labline':
            continue
        other = read_layout(name+'.fkp')
        for e in other.entities.values():
            for x,y in other.cells(cat,e):
                ext[x+int(a),y+int(b)] = (e.name,other.dir(e) or 0)
    belts = {(17,44):0, (2,28):4}
    poles = {(3,64):3,(2,24):3,(12,38):3,(18,47):3,(14,58):3}
    for q,rad in poles.items():
        ext[q] = ('medium-electric-pole',0)
    for q,d in belts.items():
        ext[q] = ('transport-belt',d)
    footprint = {}
    devices = []
    links = defaultdict(set)
    def connect(a,b):
        assert math.dist(a,b) <= 7.5,(a,b)
        links[a].add(b)
        links[b].add(a)
    for w in layout.wires:
        if w.colour == 'copper':
            connect(layout.xy(layout.entities[w.a]),layout.xy(layout.entities[w.b]))
    for e in layout.entities.values():
        cells = set(layout.cells(cat,e))
        assert not cells.intersection(ext),(e,cells.intersection(ext))
        assert not cells.intersection(footprint),e
        for pos in cells:
            footprint[pos] = e
        if 'inserter' in e.name or 'assembling-machine' in e.name:
            devices.append((e,cells))
    for x,y,t,i,j in re.findall(r'wire @(-?\d+),(-?\d+) (\w+)-electric-pole @(-?\d+),(-?\d+) small-electric-pole copper',fragment):
        a,b = (int(x),int(y)),(int(i),int(j))
        assert ext[a][0]==t+'-electric-pole'
        assert footprint[b].name=='small-electric-pole'
        assert 'wire @%s,%s %s-electric-pole @%s,%s small-electric-pole copper'%(x,y,t,i,j) in plan
        poles[a] = 2 if t=='small' else 3
        connect(a,b)
    for _ in links:
        for p in list(poles):
            for q in links.get(p,()):
                poles.setdefault(q,2)
    assert all(layout.xy(e) in poles for e in layout.entities.values() if e.name.endswith('pole'))
    for e,cells in devices:
        assert any(max(abs(i-x),abs(j-y))<=r for (i,j),r in poles.items()
                   for x,y in cells),('no power',e)
    for pos,d in {(88,61):12,(90,60):4,(91,60):4,(2,61):12,(12,61):12,(11,38):0}.items():
        assert ext[pos] == ('transport-belt',d), (pos, ext.get(pos))
    for xy in [(2,60),(12,60)]:
        arm = footprint[xy]
        assert dict(arm.attrs)['use_filters']=='true'
        assert json.loads(dict(arm.attrs)['filters'])==[dict(index=1,name='iron-plate')]

    def trace(at,end):
        path = []
        while at != end:
            assert at not in path, ('cycle',at,end)
            path.append(at)
            e = footprint[at]
            assert e.name in ('transport-belt','underground-belt')
            x,y = at
            d = layout.dir(e) or 0
            dx,dy = DIR[d]
            if dict(e.attrs).get('ug') == 'in':
                for k in range(2,6):
                    pos = x+k*dx,y+k*dy
                    out = footprint.get(pos)
                    if out and out.name=='underground-belt' and (layout.dir(out) or 0)==d:
                        assert dict(out.attrs)['ug']=='out'
                        at = pos
                        break
                else:
                    raise AssertionError(('unpaired',e))
            else:
                at = x+dx,y+dy
        return path

    assert (90,62) in trace((91,62),(88,61))
    assert len(trace((2,59),(2,29)))==10
    branch = trace((12,59),(11,38))
    assert (11,44) in branch and (11,48) in branch
    for q,d in {(2,60):8,(2,29):8,(12,60):8,(90,61):0,(91,61):0,
                (12,44):12,(12,48):12,(14,46):8,(16,44):12}.items():
        arm = footprint[q]
        assert 'inserter' in arm.name and (layout.dir(arm) or 0)==d
        dx,dy = DIR[d]
        for i in (-1,1):
            endpoint = q[0]+dx*i,q[1]+dy*i
            assert endpoint in footprint or endpoint in ext,(q,endpoint)
    assert dict(footprint[14,48].attrs)['recipe']=='iron-gear-wheel'
    assert dict(footprint[14,44].attrs)['recipe']=='transport-belt'
    print('FK plan, pole links, device coverage, iron routes and workshop connections OK')
    print('Placements', Counter(e.name for e in layout.entities.values()))

    if record:
        from sb_site import load_site
        tick,site = load_site(record)
        actual = {(i,j):n for i,j,n in site}
        for q in (*poles.keys(), *belts.keys()):
            if q not in footprint:
                assert actual[q]==ext[q][0], ('missing anchor',q)
        for x,y,n in site:
            if not (0<=x<=96 and 21<=y<=67):
                continue
            size = (3 if n.startswith(('assembling-machine','electric-mining-drill'))
                    else 4 if n=='roboport' else 2 if 'furnace' in n else 1)
            for i in range(x-size//2,x+(size+1)//2):
                for j in range(y-size//2,y+(size+1)//2):
                    if (i,j) in footprint:
                        e = footprint[i,j]
                        assert (layout.xy(e),e.name)==((x,y),n), ((i,j),e,n)
        print(record,tick/3600,'observed placements',
              Counter(site.get((*layout.xy(e),e.name),{}).get('state','missing')
                      for e in layout.entities.values()))
        for p in [(2,28),(11,38),(14,44),(17,44),(20,32),(22,41),(22,44),(22,47),(22,50)]:
            if p in actual:
                v = site[*p,actual[p]]
                print(p,v['doing'],v['holds'])
        print('Minutes, research, packs made and used over previous interval in red, green, blue, grey order')
        with Path('../.game/ember/plays',record+'.jsonl').open() as f:
            data = [json.loads(line) for line in f if '"row": "interval"' in line]
        if data:
            prev = data[0]
            for row in data[1:]:
                if row['tick']-prev['tick']>=18000 or row is data[-1]:
                    print(row['tick']/3600,row['research'][0],
                          *[[row[k].get(i,0)-prev[k].get(i,0) for i in ITEMS] for k in ('made','used')])
                    prev = row


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--build',action='store_true')
    ap.add_argument('record',nargs='?')
    args = ap.parse_args()
    if args.build:
        from make_kilnway import build
        build('kw_labline')
    check(args.record)
