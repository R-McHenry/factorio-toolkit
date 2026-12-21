"""Build and check the Kilnway mine waves and their powered relay chain.

Run python -B kw_sortie.py [--build] [kw_record] with the FK root on PYTHONPATH.
kw_sortie.plan replaces the old northClaim, scout and near/far tracks.
The rest of kilnway.plan stays in parallel. Survey script kw_sortie.lua only reads.
"""
from pathlib import Path
import argparse
import json
import math
import re
from collections import defaultdict
from fk.api import Catalog, read_layout
from spine_build import Parts

# Surveyed locations of the same wandering scout group. Keep both nests in
# each case inside the same 50-mine stamp. The eastern group has six worms.
SCOUT = [(96,-156), (102,-157), (98,-148), (105,-147), (95,-160),
         (106,-150), (100,-160), (105,-150), (106,-147), (91,-149), (102,-163), (108,-164)]
NEAR = [(91,-255), (83,-253), (89,-248), (83,-249)]
FAR = [(87,-300), (93,-300), (87,-294), (95,-290), (95,-296)]
EAST = [(195,-131), (201,-128), (197,-127), (190,-138), (193,-137),
        (195,-146), (199,-143), (207,-144)]
POSTS = {
    'point': ((55,-198), (22,-170), (25,-201), [(x,-198) for x in (31,37,43,49,52)]),
    'tip': ((49,-248), (55,-198), (49,-198), [(49,y) for y in range(-204,-247,-6)]),
    'watch': ((222,-67), (248,-23), (225,-19), [(225,y) for y in range(-25,-68,-6)]),
    'height': ((222,-103), (222,-67), (225,-67), [(225,y) for y in range(-73,-104,-6)])
}
WAVES = {
    'kw_sortie_scout': ('point', SCOUT, 50),
    'kw_sortie_near': ('point', NEAR, 50),
    'kw_wave_far': ('tip', FAR, 50),
    'kw_sortie_east': ('height', EAST, 60),
    'kw_sortie_screen': (None, [], 105)
}
PREFIX = 'kw_sortie_'


def reach(xy, port, radius):
    return all(-radius <= i-j < radius for i, j in zip(xy, port))


def wave(post, targets, count):
    port = POSTS[post][0]
    available = {(a+dx,b+dy) for a,b in targets for dx in range(-6,7) for dy in range(-6,7)}
    available = {(x,y) for x,y in available if reach((x,y),port,55)
                 and all(max(abs(x-a),abs(y-b))>=3 for a,b in targets)}
    for k in range(count):
        a,b = targets[k % len(targets)]
        q = min(available, key=lambda p:(math.dist(p,(a,b)),p))
        available.remove(q)
        yield q


def build():
    for stem,(port,base,root,poles) in POSTS.items():
        layout = Parts()
        for q in poles:
            layout.pole(*q)
        layout.put('roboport', *port)
        layout.save(PREFIX+stem)
    for name,(post,targets,count) in WAVES.items():
        if not name.startswith(PREFIX):
            continue
        cells = wave(post,targets,count) if post else (
            (x+(i%2), -72-2*i) for i in range(3) for x in range(244,314,2))
        layout = Parts()
        for q in cells:
            layout.put('land-mine', *q)
        layout.save(name)


def terrain():
    """Read clipped in-game survey files if present, preserving unknown cells."""
    covered, blocked = set(), set()
    for fname in ('ember2survey.txt', 'gantryland.txt'):
        path = Path(fname)
        if not path.exists():
            continue
        head,*rows = path.read_text().splitlines()
        x0,y0,x1,y1 = map(int,head.split()[-1].split(','))
        # Limit the footprint to terrain under the claim.
        local = {(x,y) for x in range(max(20,x0),min(318,x1)+1)
                 for y in range(max(-310,y0),min(-15,y1)+1)}
        for row in rows:
            if not row.startswith(('blocked ', 'cliff ', 'ungenerated ')):
                continue
            cells = {(int(x)+dx,int(y)) for x,y,w in
                     re.findall(r'(-?\d+),(-?\d+)(?:\+(\d+))?',row)
                     for dx in range(int(w or 1))}
            if row.startswith('ungenerated '):
                local -= cells
            else:
                blocked |= cells
        covered |= local
    return covered,blocked


def survey(record):
    """Summarize actual wave orders, stock and kills alongside the survey."""
    seen = stats = None
    if record:
        with Path('../.game/ember/plays',record+'.jsonl').open() as f:
            for line in f:
                if 'kw_sortie.lua' in line and 'cliffs' in line:
                    seen = json.loads(json.loads(line)['changed']['lines'][0])
                if 'interval' in line:
                    r = json.loads(line)
                    if r['row']=='interval':
                        stats = r
                if 'Wave' in line and 'paste ' in line:
                    r = json.loads(line)
                    if (r.get('name') or '').endswith('Wave') and r.get('done'):
                        print('Ordered',r['name'],r['done']/3600,'minutes')
    if stats:
        kills = {k:v for k,v in stats['alerts']['kills'].items()
                 if 'spawner' in k or 'worm' in k}
        print('Last minute',stats['tick']/3600,'cumulative kills',kills)
        print('Land mines', {k:stats[k].get('land-mine',0) for k in ('made','stock','owed')})
    return seen


def check(record=None):
    cat = Catalog.load()
    spec = cat.entity('roboport')
    logistic, construction = spec['logistic_radius'],spec['construction_radius']
    occupied = {}
    plan = Path('kilnway.plan').read_text()
    fragment = Path('kw_sortie.plan').read_text()
    survey_data = survey(record)
    known,wet = terrain()
    cliffs = []
    unknown = set()
    if survey_data:
        wet |= set(map(tuple, survey_data['wet']))
        unknown = set(map(tuple, survey_data['unknown']))
        cliffs = survey_data['cliffs']
        print('Surveyed active ports',survey_data['ports'],'unknown chunks',survey_data['unknown'])
        print('Enemy structures',survey_data['nests'])
    order = re.compile(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)')
    ports = set()
    live = set()
    for stem,dx,dy in set(order.findall(plan)):
        if (stem.startswith(PREFIX) or stem in WAVES or
                stem in ('kw_northclaim','kw_wave_scout','kw_wave_near')):
            continue
        layout = read_layout(stem+'.fkp')
        for e in layout.entities.values():
            x,y = layout.xy(e)
            pos = x+int(dx),y+int(dy)
            if e.name == 'roboport':
                ports.add(pos)
            if e.name == 'small-electric-pole':
                live.add(pos)
            for i,j in layout.cells(cat,e):
                occupied[i+int(dx),j+int(dy)] = stem
    # Standing starter ports observed in kw_supply141.
    ports.update([(-14,-23),(8,8),(33,41)])
    linked = {(8,8)}
    for _ in ports:
        linked |= {p for p in ports if any(max(abs(a-b) for a,b in zip(p,q))<=2*logistic
                                           for q in linked)}
    issues,uncertain = [],defaultdict(int)
    for stem,dx,dy in order.findall(fragment):
        layout = read_layout(stem+'.fkp')
        assert (dx,dy) == ('0','0')
        if stem in WAVES:
            post,targets,count = WAVES[stem]
            anchor = POSTS[post][0] if post else (270,-22)
            assert len(layout.entities)==count
            mines = {layout.xy(e) for e in layout.entities.values()}
            assert len(mines) == count
            for x,y in targets:
                assert all(max(abs(x-i),abs(y-j))>=3 for i,j in mines)
                assert sum(math.dist((x,y),q)<=4.5 for q in mines)>=3, (stem,x,y)
        else:
            port,anchor,root,poles = POSTS[stem.removeprefix(PREFIX)]
            assert max(abs(a-b) for a,b in zip(anchor,port))<=2*logistic
            assert root in live
            assert 'wire @%d,%d small-electric-pole @%d,%d small-electric-pole copper'%(
                *root,*poles[0]) in fragment
            copper = defaultdict(set)
            assert math.dist(root,poles[0])<=7.5
            for w in layout.wires:
                if w.colour!='copper':
                    continue
                a,b = layout.xy(layout.entities[w.a]),layout.xy(layout.entities[w.b])
                assert math.dist(a,b)<=7.5
                copper[a].add(b)
                copper[b].add(a)
            live.add(poles[0])
            for _ in poles:
                live |= {q for p in live for q in copper.get(p,())}
            assert set(poles)<=live, (stem,set(poles)-live)
            linked.add(port)
        assert anchor in linked
        for e in layout.entities.values():
            pos = layout.xy(e)
            assert reach(pos,anchor,construction), (stem,pos,anchor)
            if e.name=='roboport':
                assert pos==port and any(reach((x,y),(a,b),2.5)
                    for x,y in layout.cells(cat,e) for a,b in poles)
            for q in layout.cells(cat,e):
                assert q not in occupied,(stem,q,occupied.get(q))
                occupied[q]=stem
                if q not in known and (not survey_data or (q[0]//32,q[1]//32) in unknown):
                    uncertain[stem]+=1
                if q in wet or any(abs(q[0]+.5-x)<2 and abs(q[1]+.5-y)<2 for x,y in cliffs):
                    issues.append((stem,q))
        print(stem,len(layout.entities),'covered by',anchor)
    print('Cells with unknown terrain',dict(uncertain))
    assert not issues, issues
    if survey_data:
        observed = {(x,y) for x,y,name in survey_data['nests']}
        unexpected = observed-set(SCOUT+NEAR+FAR+EAST)
        if unexpected:
            print('Check additional targets',sorted(unexpected))


if __name__=='__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--build',action='store_true')
    ap.add_argument('record',nargs='?')
    args=ap.parse_args()
    if args.build:
        build()
    check(args.record)
