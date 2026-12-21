"""Check cross-module footprints against the compiled bus, ore survey and cliff line."""
from spine_check import verify
from fk.api import Catalog,read_layout
import json
from pathlib import Path
cat=Catalog.load()
cells={}
for name,kind,pos,d,attrs,foot in verify(expansion=True):
    for q in foot:cells[q]=name
rows=[json.loads(l) for l in Path('../.game/ember/plays/kw_switch124.jsonl').open() if 'kw_range.lua' in l and 'hostiles' in l]
survey=json.loads(rows[-1]['changed']['lines'][0])
ore={(x,y) for x,y,_ in survey['ore']}
wet=set(map(tuple,survey['wet']))
for stem in 'kw_north cascademine reachn3 kw_academy kw_purple kw_yellow kw_processors kw_propellant kw_chipfeed kw_berth kw_ridgeway kw_pitchblende kw_isotopes kw_cells kw_northclaim kw_wave_scout kw_wave_near kw_wave_far kw_screen kw_eastguard'.split():
    l=read_layout(stem+'.fkp')
    for e in l.entities.values():
        if e.name=='electric-mining-drill' and stem=='kw_pitchblende':
            x,y=l.xy(e)
            assert sum((i,j) in ore for i in range(x-2,x+3) for j in range(y-2,y+3))>=15
        for q in l.cells(cat,e):
            x,y=q
            if q in cells:raise ValueError((stem,e.name,q,cells[q]))
            if q in wet or any(abs(x+.5-i)<2 and abs(y+.5-j)<2 for i,j in survey['cliffs']):raise ValueError(('terrain',q))
            cells[q]=stem
    print(stem,len(l.entities),'clear')

# Check real copper connectivity inside each new block and all manual junctions.
import re,math
from collections import defaultdict
poles=set()
links=defaultdict(set)
loads=[]
def join(a,b):
    assert math.dist(a,b)<=7.5,(a,b)
    links[a].add(b)
    links[b].add(a)
for stem in 'kw_academy kw_purple kw_yellow kw_processors kw_propellant kw_berth kw_ridgeway kw_pitchblende kw_isotopes kw_cells kw_northclaim'.split():
    l=read_layout(stem+'.fkp')
    for e in l.entities.values():
        if e.name=='small-electric-pole':poles.add(l.xy(e))
        if 'inserter' in e.name or e.name in ('electric-mining-drill','centrifuge','assembling-machine-2','chemical-plant','rocket-silo','roboport'):
            loads.append((e.name,l.xy(e),l.cells(cat,e)))
    for w in l.wires:
        if w.colour=='copper':join(l.xy(l.entities[w.a]),l.xy(l.entities[w.b]))
live={(143,99),(273,102),(348,125),(25,-167),(19,-213),(27,-216)}
for vals in re.findall(r'wire @(-?\d+),(-?\d+) small-electric-pole @(-?\d+),(-?\d+) small-electric-pole copper',Path('kilnway.plan').read_text()):
    x,y,i,j=map(int,vals)
    if (x,y) in poles or (i,j) in poles:join((x,y),(i,j))
for _ in poles:live.update(q for v in tuple(live) for q in links[v])
assert not poles-live,poles-live
coverage={(x+i,y+j) for x,y in live for i in range(-2,3) for j in range(-2,3)}
missing=[(k,p) for k,p,f in loads if not set(f)&coverage]
assert not missing,missing
print('Power coverage checked for',len(loads),'new loads')
