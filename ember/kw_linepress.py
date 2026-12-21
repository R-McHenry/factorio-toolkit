"""Open the five western workshops without waiting for undergrounds or a bin.

From ember run PYTHONPATH=C:/fk python -B kw_linepress.py to check both plans.
"""
from pathlib import Path
from dataclasses import replace
import re

from fk.api import force
from fk.judge import carriers, lanes
from fk.layout.text import dumps
from fk.planner import plan as parser
from kw_masonry import terrain
from kw_presslift import CAT, compiled, stamp, placed

STEM='kw_linepress'
OUT=STEM+'_out'
SHOP='kw_machinefeed'
OLD="""# West iron can start feeding both presses before their local boards and cable are built.
[
  at 112m
  when done machineFeed
  carry electronic-circuit 48 in @-74,46
  carry electronic-circuit 27 in @-70,46
]
"""
ORDER="""# The western gear shop starts from one delivery. That first craft calls in
# two more iron pickups and a second gear output. Bridge the coal belt by arm
# until the underground pair arrives. The two routes can then run together.
[
  at 100m05s
  when done machineFeed
  lineBasicOff: decon -73,48,-73,48
  lineFastOff: decon -71,48,-71,48
  linePress: paste kw_linepress.fkp @0,0 ghosts strict
  carry iron-plate 12 in @-75,40
  carry copper-plate 36 in @-70,35
  at 104m
  carry iron-plate 12 in @-70,39
  carry iron-plate 27 in @-74,46
  at 105m30s
  carry steel-plate 8 in @4,2
  at 108m
  carry steel-plate 16 in @-70,46
]
# Ship machines straight from the assemblers until the shared bin can take
# them off the short conveyor. Leave the AM1 link to the AM2 maker running.
[
  when built lineBasicOff and built lineFastOff and built westBins
  lineStore: paste kw_linepress_out.fkp @0,0 ghosts strict
]
on lineAM2 repeat 25s when done linePress and finished @-70,46 >= 1 and have assembling-machine-2 < 8 do carry assembling-machine-2 6 out @-70,46
on lineAM1 repeat 35s when done linePress and finished @-74,46 >= 3 and have assembling-machine-1 < 4 do carry assembling-machine-1 4 out @-74,46
# The western steel row has one slow outlet per furnace. Empty the three
# remote furnaces while those arms are under construction.
on lineSteel48 repeat 180s when time >= 104m and time < 145m and finished @-48,48 >= 8 and have steel-plate < 48 do carry steel-plate 20 out @-48,48
on lineSteel46 repeat 180s when time >= 105m and time < 145m and finished @-46,48 >= 8 and have steel-plate < 48 do carry steel-plate 20 out @-46,48
on lineSteel42 repeat 180s when time >= 106m and time < 145m and finished @-42,48 >= 8 and have steel-plate < 48 do carry steel-plate 20 out @-42,48
on lineIron79 repeat 180s when time >= 108m and time < 145m and finished @-79,63 >= 40 and have iron-plate < 80 do carry iron-plate 60 out @-79,63
on lineIron77 repeat 180s when time >= 108m and time < 145m and finished @-77,63 >= 40 and have iron-plate < 80 do carry iron-plate 60 out @-77,63
"""


def integrated(text):
    if STEM+'.fkp' in text:
        return text
    assert text.count(OLD)==1
    return text.replace(OLD,ORDER)


def topology(rows,missing):
    # Assemble the actual neighbors in one frame, keeping only the belts and
    # machines around the shop. Use the toolkit's physical lane graph so that
    # sidedrops, long swings, underground pairing and machine endpoints matter.
    src=stamp(SHOP)
    at={p:f'line/{x}_{y}' for p in rows if p not in missing for x,y in [p]}
    entities={key:src.entity(key,rows[p][0],*p,rows[p][1],rows[p][2]) for p,key in at.items()}
    layout=replace(src,entities=entities,wires=())
    graph=lanes.build(carriers.graph(layout,CAT),CAT)
    def path(a,b,item,expected=True):
        start=[s for s in graph.nodes if s[0]==at[a]]
        reached=lanes.reach(graph,start,items=(item,))
        assert any(k==at[b] for k,_ in reached)==expected,(a,b,item,expected,len(reached))
    for p in [(-75,40),(-74,46),(-70,39)]:
        path((-75,60),p,'iron-plate')
    path((-59,7),(-70,35),'copper-plate')
    path((-70,35),(-70,39),'copper-cable')
    # The first three furnaces can be waiting for arms while the next
    # two run. Verify the entire working chain including the new pickup.
    for x in (-42,-40):
        path((x,53),(x,48),'iron-plate')
        path((x,48),(-40,44),'steel-plate')
        path((x,48),(-70,46),'steel-plate')
    if (-44,49) not in missing:
        path((-44,48),(-70,46),'steel-plate')
    # Preserve the east end for the mall.
    for x in (-38,-36,-34):
        path((x,48),(-70,46),'steel-plate',expected=False)
        path((x,48),(-34,45),'steel-plate')
    for q in [(-74,46),(-70,46)]:
        path((-75,40),q,'iron-gear-wheel')
        path((-70,39),q,'electronic-circuit')
    path((-74,46),(-70,46),'assembling-machine-1')
    if not missing:
        path((-74,46),(-72,58),'assembling-machine-1')
        path((-70,46),(-72,58),'assembling-machine-2')


def campaign(file):
    text=integrated(Path(file).read_text())
    assert integrated(text)==text and text.count(ORDER)==1
    plan=parser.parse(text)
    parser.check(plan)
    parser.check_names(plan)
    pads=set(placed(STEM))
    old=placed(SHOP)
    assert all(old[p]==v for p,v in placed(OUT).items())
    _,blocked,_,chunks=terrain()
    for x,y in pads:
        assert (x,y) not in blocked and (x//32,y//32) in chunks
    rows={}
    pastes=re.findall(r'^  (?:\w+: )?paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)$',text,re.M)
    for name,a,b,tail in [('starter',0,0,'')]+pastes:
        if 'on platform' in tail:continue
        l=stamp(name)
        for e in l.entities.values():
            x,y=l.xy(e)
            q=(x+int(a),y+int(b))
            if not (-85<=q[0]<=-32 and 1<=q[1]<=65):continue
            if name!=STEM:
                assert not pads & {(i+int(a),j+int(b)) for i,j in l.cells(CAT,e)},(name,q)
            if name in (SHOP,STEM,OUT,'kw_presslift_gears','kw_boxstart_west','kw_stores_west','kw_scholar_steel') or q in [(-59,7),(-60,7),(-44,42),(-38,42)]:
                rows[q]=(e.name,l.dir(e) or 0,dict(e.attrs))
    for p,v in placed(STEM).items():
        if 'inserter' in v[0]:
            assert any(k[0]=='small-electric-pole' and max(abs(p[0]-a),abs(p[1]-b))<=2
                       for (a,b),k in rows.items()),p
    for a,b,c,d in re.findall(r'^  (?:\w+: )?decon (-?\d+),(-?\d+),(-?\d+),(-?\d+)$',text,re.M):
        assert not any(int(a)<=x<=int(c) and int(b)<=y<=int(d) for x,y in pads)
    # District 123m50s had all these ghosts, including both original tunnel ends.
    topology(rows,{(-75,54),(-75,50),(-60,8),(-77,40),(-44,44),(-72,58),(-73,48),(-71,48)})
    # Lift 117m55s. No plates entered the three westernmost steel furnaces.
    topology(rows,{(-48,49),(-46,49),(-44,49),(-48,46),(-46,51),(-48,54)})
    topology(rows,set())


def check():
    force(research='none')
    for stem in (STEM,OUT):assert dumps(compiled(stem),CAT)==Path(stem+'.fkp').read_text()
    for file in ('kilnway-open.plan','kilnway.plan'):campaign(file)
    print('Both plans passed FK lane tests for District and Lift missing inputs, east steel and complete output.')


if __name__=='__main__':
    check()
