"""Northern iron, two full yellow belts and a relay.

From C:/fk/ember with PYTHONPATH=C:/fk run python -B kw_highiron.py --build.
Without --build the checks use the compiled stamps. No game required.
"""
from collections import Counter, defaultdict
from math import dist
from pathlib import Path
import json
import re
import sys

from fk.api import Catalog, read_layout
from fk.planner import plan as parser
from kw_frontier_east import terrain
from kw_basin import EXCLUDE, trunk
from kw_eastmill import STEP
from spine_build import Parts

REACH = 'kw_highiron_reach'
TRUNKS = 'kw_highiron_trunks'
SITE = 'kw_highiron'
RELAY = (464,-174)
ANCHOR = (517,-152)
OUTLETS = ((454,-96),(455,-96))
# Westmost drill column, central belt, drills per side.
ROWS = ((477,-218,7),(471,-210,8),(471,-202,8),(474,-194,7))


def build():
    p = Parts()
    for x in range(512,463,-6):
        p.pole(x,-157)
    for y in (-164,-171,-178):
        p.pole(464,y)
    p.put('roboport',*RELAY)
    p.save(REACH)

    # The cliffs are five tiles thick at x454-455. Tunnel under their narrow
    # section at 460-461 before returning west and crossing both copper belts.
    p = Parts()
    # The 135m survey found a worm at (456.52,-104.148). Pass under
    # its footprint and the two copper lanes. Keep straight approaches.
    for x,y,out,bend in ((460,-210,454,-109),(461,-194,455,-108)):
        p.col(x,y,y)
        if x==460:
            trunk(p,x,y+1,'S',-113-y-1)
            p.under(x,-113,-110)
        else:
            trunk(p,x,y+1,'S',bend-y-1)
        p.row(out+1,x,bend,'W')
        p.col(out,bend,-108)
        p.under(out,-107,-102)
        p.col(out,-101,-96)
    p.save(TRUNKS,f'''module IronDrops box (454,-210) (461,-96) {{
  routes = Literal<file="{TRUNKS}.ent"> @(0,0)
  port west: out iron-ore @(454,-96,s)
  port east: out iron-ore @(455,-96,s)
}}
drops = IronDrops @(0,0)
''')

    p = Parts()
    for y in (-184,-190,-196,-202,-208,-215,-221):
        p.pole(464,y)
    for y in range(-222,-189,8):
        for x in range(471,496 if y<=-214 else 490,6):
            p.pole(x,y)
    for i,(x,y,n) in enumerate(ROWS):
        last = x+3*(n-1)
        for a in range(x,last+1,3):
            p.put('electric-mining-drill',a,y-2,'S')
            p.put('electric-mining-drill',a,y+2,'N')
        if i%2==0:
            p.row(469,last,y,'W')
            p.col(468,y,y+6)
            p.row(468,468,y+7,'W')
        else:
            p.row(468,last,y,'W')
            p.put('splitter',467,y-1,'W')
            p.row(461 if i==1 else 462,466,y,'W')
    p.save(SITE,f'''module HighIron box (461,-222) (496,-184) {{
  field = Literal<file="{SITE}.ent"> @(0,0)
  port west: out iron-ore @(461,-210,w)
  port east: out iron-ore @(462,-194,w)
}}
site = HighIron @(0,0)
''')


def check():
    plan = Path('kilnway.plan').read_text()
    if 'paste '+SITE+'.fkp' not in plan:
        k = plan.rindex('\n)\nend ')
        plan = plan[:k]+'\n'+Path(SITE+'.plan').read_text()+plan[k:]
    parsed = parser.parse(plan)
    parser.check(parsed)
    parser.check_names(parsed)
    cat = Catalog.load()
    blocked,chunks,nests = terrain()
    ore = {(x,y):n for x,y,k,n in json.loads(Path('kw_prospect.json').read_text())['ore']
           if k=='iron-ore'}
    ext, belts, occupied = {}, {}, {}
    stamps = (REACH,TRUNKS,SITE)
    ports = {(414,-125),(514,-125),(514,-152)}
    total = Counter()
    order = set(re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)',plan))
    for name,a,b in order:
        if name in stamps:
            continue
        l = read_layout(name+'.fkp')
        for e in l.entities.values():
            for x,y in l.cells(cat,e):
                pt = x+int(a),y+int(b)
                occupied[pt] = name
                ext[pt] = e.name
    worm={(x,y) for x in range(455,458) for y in range(-106,-102)}
    assert not (worm & occupied.keys()), worm & occupied.keys()
    assert ext[ANCHOR]=='small-electric-pole'
    assert all(ext[pt]=='roboport' for pt in ports)
    assert sum(1 for n in occupied.values() if n=='kw_frontier_wave')==60
    ties = {}
    for a,b,c,d in re.findall(r'wire @(\d+),(-?\d+) small-electric-pole @(\d+),(-?\d+) small-electric-pole copper',plan):
        ties[int(c),int(d)] = int(a),int(b)
    powered = {ANCHOR}
    drills = {}
    harvest = set()
    local = []
    for name in stamps:
        assert (name,'0','0') in order
        l = read_layout(name+'.fkp')
        poles = set()
        loads = []
        for e in l.entities.values():
            xy = l.xy(e)
            x,y = xy
            area = set(l.cells(cat,e))
            total[e.name]+=1
            for q in area:
                assert q[1]<=-96 and q not in occupied,(q,occupied.get(q))
                assert q not in worm and q not in EXCLUDE, ('expansion',q)
                assert q not in blocked and (q[0]//32,q[1]//32) in chunks,('terrain',q)
                assert all(max(abs(q[0]-i),abs(q[1]-j))>=3 for i,j in nests),('nest',q)
                assert any(max(abs(q[0]-i),abs(q[1]-j))<55 for i,j in ports),('reach',q)
                occupied[q] = name
                if e.name in ('transport-belt','underground-belt','splitter'):
                    belts[q] = (e.name,l.dir(e) or 0,dict(e.attrs).get('ug'))
            if e.name=='electric-mining-drill':
                drills[xy] = l.dir(e) or 0
                deposit = {(i,j) for i in range(x-2,x+3) for j in range(y-2,y+3) if (i,j) in ore}
                harvest.update(deposit)
                local.append(sum(ore[q] for q in deposit))
            if e.name=='small-electric-pole':
                poles.add(xy)
            if e.name in ('electric-mining-drill','roboport'):
                loads.append(area)
        links = [(l.xy(l.entities[w.a]),l.xy(l.entities[w.b])) for w in l.wires if w.colour=='copper']
        links += [(ties[q],q) for q in poles if q in ties]
        for _ in links:
            for a,b in links:
                assert dist(a,b)<=7.5,(a,b)
                if a in powered or b in powered:
                    powered.update((a,b))
        assert poles<=powered,poles-powered
        for area in loads:
            assert any(max(abs(i-x),abs(j-y))<=2 for x,y in powered for i,j in area),('power',area)
        if name==REACH:
            assert all(max(abs(RELAY[0]-x),abs(RELAY[1]-y))<=50 for x,y in ports)
            ports.add(RELAY)
        print(name,len(l.entities),'placements checked')
    assert len(local)==60 and min(local)>11000
    print('Ore covered',sum(ore[q] for q in harvest),'minimum per drill',min(local))

    # Every pair merges through one splitter with a single west output.
    # Each tunnel must match its nearest compatible exit, even at the
    # perpendicular copper crossing. The bends preserve both lanes.
    delivery = Counter()
    for (x,y),direction in drills.items():
        assert direction in (0,8)
        pt = x,y+2*STEP[direction][1]
        seen = set()
        while pt not in OUTLETS:
            assert pt in belts and pt not in seen,pt
            seen.add(pt)
            kind,d,ug = belts[pt]
            dx,dy = STEP[d]
            if kind=='splitter':
                assert d==12 and pt[0]==467
                pt = 466,-210 if pt[1]<=-210 else -194
            elif ug=='in':
                assert belts[pt[0]-dx,pt[1]-dy][1]==d, ('side feed',pt)
                pt = next(((pt[0]+k*dx,pt[1]+k*dy) for k in range(2,6)
                           if belts.get((pt[0]+k*dx,pt[1]+k*dy))==(kind,d,'out')),None)
                assert pt,('missing tunnel',x,y)
            else:
                pt = pt[0]+dx,pt[1]+dy
        assert belts[pt]==('transport-belt',8,None)
        delivery[pt,direction]+=1
    assert delivery=={(q,d):15 for q in OUTLETS for d in (0,8)},delivery
    print('Two 900/min southern deliveries at',OUTLETS)
    print('Equipment',total)


def check_crossing():
    """Exercise the compiled iron and copper crossing with both observed enemies."""
    from fk.api import Oracle
    lane=read_layout('kw_district_heavy.fkp')
    tiles=[]
    for k,e in lane.entities.items():
        x,y=lane.xy(e)
        if 449<=x<=468 and -115<=y<=-96:
            assert e.name in ('transport-belt','underground-belt')
            tiles.append([e.name,x,y,lane.dir(e) or 0])
    assert len(tiles)==49
    # Isolated lab. The negative control is the exact tile rejected at 135m.
    with Oracle(name='kw-crossing',research='all') as game:
        result=json.loads(game._send("""
local s=game.get_surface('oracle')
local f=game.forces.oracle
s.request_to_generate_chunks({456,-104},1)
s.force_generate_chunk_requests()
local worm=s.create_entity{name='small-worm-turret',force='enemy',position={456.52,-104.148}}
local nest=s.create_entity{name='spitter-spawner',force='enemy',position={461.5,-99.5}}
local function fits(n,x,y,d)
  return s.can_place_entity{name=n,force=f,position={x+0.5,y+0.5},direction=d}
end
local report={enemies=worm~=nil and nest~=nil,old=fits('underground-belt',455,-105,8),clear=0,blocked={}}
for _,p in ipairs(helpers.json_to_table([=[%s]=])) do
  if fits(p[1],p[2],p[3],p[4]) then report.clear=report.clear+1
  else report.blocked[#report.blocked+1]=p end
end
rcon.print(helpers.table_to_json(report))""" % json.dumps(tiles)))
        assert result['enemies'] and not result['old'],result
        assert result['clear']==len(tiles),result
    print('Oracle reproduced the blocked old entrance and cleared all 49 revised belt sites.')


if __name__=='__main__':
    if '--build' in sys.argv:
        build()
    check()
    if '--lab' in sys.argv:check_crossing()
