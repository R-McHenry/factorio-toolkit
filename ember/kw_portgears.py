"""Keep all three steel furnaces upstream of the port pickups supplied.

Check from ember with PYTHONPATH=C:/fk python -B kw_portgears.py.
"""
from dataclasses import replace
from pathlib import Path
import re

from fk.api import force
from fk.judge import carriers, lanes
from fk.planner import plan as parser
from kw_presslift import CAT, stamp

ANCHOR='# The plant beside the western mills gets gears and steel locally.'
EARLY="""  upgrade @-26,65 stone-furnace steel-furnace
  upgrade @-23,65 stone-furnace steel-furnace
"""
LATE="""  turn @-24,60 inserter E
  turn @-22,60 inserter E
  turn @-20,60 inserter E
"""
NOTE="""  # Leave one steel feed running. Send the remaining western plates
  # north to restore circuit production as the oldest ore patch empties.
"""
ORDER="""# Both direct-mining furnaces drop iron onto the plate lane serving the port gears.
[
  at 101m
  carry coal 32 in @-23,65 --inventory fuel
  when research advanced-material-processing
"""+EARLY+"""]
# Three furnaces discharge into the port pickups. Release only the
# downstream furnace that cannot deliver to either of them.
[
  at 112m
  turn @-18,60 inserter E
]
"""


def integrated(text):
    if ORDER in text:
        return text
    assert text.count(EARLY)==text.count(LATE)==text.count(ANCHOR)==1
    text=text.replace(EARLY,'').replace(NOTE,'').replace(LATE,'')
    return text.replace(ANCHOR,ORDER+ANCHOR)


def campaign(path):
    text=integrated(Path(path).read_text())
    assert integrated(text)==text and text.count(ORDER)==1
    assert text.count(EARLY)==1 and 'turn @-24,60' not in text
    parsed=parser.parse(text)
    parser.check(parsed)
    parser.check_names(parsed)
    rows={}
    pastes=re.findall(r'^  (?:\w+: )?paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)$',text,re.M)
    for name,a,b,tail in [('starter',0,0,'')]+pastes:
        if 'on platform' in tail:continue
        l=stamp(name)
        for e in l.entities.values():
            x,y=l.xy(e)
            q=(x+int(a),y+int(b))
            if -65<=q[0]<=-1 and 43<=q[1]<=69:
                rows[q]=e.name,l.dir(e) or 0,dict(e.attrs)
    for x in (-26,-23):
        assert rows[x,65][0]=='stone-furnace'
        assert rows[x,67][:2]==('electric-mining-drill',0)
    for x in (-24,-22,-20,-18):
        assert rows[x,60][:2]==('inserter',8)
        assert ('turn @%d,60 inserter E'%x in text)==(x==-18)
        if x==-18:rows[x,60]=('inserter',4,rows[x,60][2])
    # Recreate the two deliberate gaps in the starter mining row.
    for x in (-14,-11):
        for y in (65,67):rows.pop((x,y))
    for missing in [set(),{(-60,60)}]:
        check_routes(rows,missing)


def check_routes(rows,missing):
    src=stamp('kw_portworks')
    at={p:f'site/{p[0]}_{p[1]}' for p in rows if p not in missing}
    ents={key:src.entity(key,rows[p][0],*p,rows[p][1],rows[p][2]) for p,key in at.items()}
    layout=replace(src,entities=ents,wires=())
    g=lanes.build(carriers.graph(layout,CAT),CAT)
    def reach(p,item):
        seen=lanes.reach(g,[i for i in g.nodes if i[0]==at[p]],items=(item,))
        return {k for k,_ in seen}
    for p in [(-26,65),(-23,65),(-64,60)]:
        targets=reach(p,'iron-plate')
        assert at[-14,58] in targets and at[-24,59] in targets,p
        assert all(at[x,59] in targets for x in (-22,-20))
        assert at[-18,59] not in targets
    for x in (-24,-22,-20):
        assert at[-16,53] in reach((x,59),'steel-plate'),x
    assert at[-16,53] in reach((-14,58),'iron-gear-wheel')
    assert at[-16,53] not in reach((-18,59),'steel-plate')
    assert at[-8,46] in reach((-8,50),'iron-gear-wheel')


if __name__=='__main__':
    force(research='none')
    for path in ('kilnway-open.plan','kilnway.plan'):campaign(path)
    print('Both plans passed the iron, retained steel, gear and arm lane checks with and without the west tunnel.')
