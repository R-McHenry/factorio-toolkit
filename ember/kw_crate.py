"""Use idle AM2 stock in the early shops and recover spare green circuits."""
from collections import Counter
from pathlib import Path
import sys
import json
import re
from fk.api import Catalog, read_layout
from spine_build import Parts

REPLACE={'kw_generation_shop':'kw_crate_steam','kw_armwing':'kw_crate_arm',
         'kw_greenpair':'kw_crate_green'}
BIN='kw_crate_bin'
BOOST='kw_crate_wire'
ONE,TWO='assembling-machine-1','assembling-machine-2'
I,L,B='inserter','long-handed-inserter','transport-belt'
P='small-electric-pole'


def build():
    for source,target in REPLACE.items():
        p=Parts()
        p.lines=Path(source+'.ent').read_text().replace(ONE,TWO).splitlines()
        p.save(target,Path(source+'.fk').read_text().replace(source+'.ent',target+'.ent'))
    # Spare boards used to accumulate along a 55-tile belt while the
    # steel-chest feeder, construction bench and arm shops waited for them.
    p=Parts()
    p.put(L,24,58,"""E use_filters=true filters='[{"index":1,"name":"electronic-circuit"}]' connect_to_logistic_network=true logistic_condition='{"comparator":">","constant":7,"first_signal":{"name":"splitter","type":"item"}}'""")
    p.row(22,22,58)
    p.col(23,58,58)
    p.row(23,23,59,'W')
    p.put(I,22,59,'E')
    p.pole(24,59)
    p.save(BIN, Path(BIN+'.fk').read_text())
    # Three direct wire arms and a second copper pickup keep the local
    # electronic circuit AM2 supplied. A spare fast arm opens the route
    # while the two regular arms compete with the smelter order.
    p=Parts()
    p.put(I,-11,38,'N')
    p.put('fast-inserter',-10,41,'W')
    p.save(BOOST, Path(BOOST+'.fk').read_text())


def orders():
    return """[
  # Put spare greens in the arm bin, retaining splitter priority below eight.
  when done armBin
  boardOutlet: paste kw_crate_bin.fkp @0,0 ghosts strict
  wire @27,56 medium-electric-pole @24,59 small-electric-pole copper
]
[
  when done robotBoards
  wireAssist: paste kw_crate_wire.fkp @0,0 ghosts strict
]
[
  # The western iron furnace at -46,53 repeatedly filled to 100 in
  # kw_spring136 while the assembler at 24,32 waited on plates.
  at 111m45s
  carry iron-plate 72 out @-46,53
  carry iron-plate 72 in @24,32
  at 116m
  carry iron-plate 75 out @-46,53
  carry iron-plate 72 in @24,32
  at 120m30s
  carry iron-plate 72 out @-46,53
  carry iron-plate 48 in @20,32
  carry iron-plate 27 in @24,32
  at 130m
  carry iron-plate 80 out @-46,53
  carry iron-plate 72 in @24,32
]"""


def check():
    cat=Catalog.load()
    def snapshot(l):
        cells={q:(e.name,l.dir(e) or 0,dict(e.attrs)) for e in l.entities.values() for q in l.cells(cat,e)}
        wires={(l.xy(l.entities[w.a]),l.xy(l.entities[w.b]),w.colour) for w in l.wires}
        return cells,wires
    for src,dst in REPLACE.items():
        cells,wires=snapshot(read_layout(src+'.fkp'))
        changed,links=snapshot(read_layout(dst+'.fkp'))
        assert {q:(TWO if n==ONE else n,d,a) for q,(n,d,a) in cells.items()}==changed and wires==links
        count=sum(n==ONE for n,_,_ in cells.values())//9
        print(src,'to',dst,count,'AM2 swaps')
    old={}
    plan=Path('kilnway.plan').read_text()
    for stem,a,b,suffix in re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)([^\n]*)',plan):
        if stem in (BIN,BOOST) or 'on platform-' in suffix:continue
        l=read_layout(REPLACE.get(stem,stem)+'.fkp')
        for q,v in snapshot(l)[0].items():old[q[0]+int(a),q[1]+int(b)]=v
    cells={**snapshot(read_layout(BIN+'.fkp'))[0],**snapshot(read_layout(BOOST+'.fkp'))[0]}
    assert not (cells.keys()&old.keys()),cells.keys()&old.keys()
    assert old[21,59][0]=='storage-chest' and old[26,58][:2]==(B,0)
    assert old[27,56][0]=='medium-electric-pole' and cells[24,59][0]==P
    assert cells[24,58][:2]==(L,4) and cells[22,59][:2]==(I,4)
    assert json.loads(cells[24,58][2]['filters'])[0]['name']=='electronic-circuit'
    assert [cells[q][:2] for q in ((22,58),(23,58),(23,59))]==[(B,4),(B,8),(B,12)]
    assert old[-10,38][0]==old[-9,42][0]==P
    assert old[-11,39][2]['recipe']==old[-11,41][2]['recipe']=='copper-cable'
    assert old[-9,41][2]['recipe']=='electronic-circuit'
    assert cells[-11,38][:2]==(I,0) and cells[-10,41][:2]==('fast-inserter',12)
    seen=0
    with Path('../.game/ember/plays/kw_spring136.jsonl').open() as stream:
        for line in stream:
            if 'seen' not in line or 'read ' not in line:continue
            r=json.loads(line)
            if r['row']!='view':continue
            positions={}
            for k,b in r['result']['seen'].items():
                x,y,n=k.split('/')[-1].split('#')[0].split(',')
                x,y=int(x),int(y)
                if not (-50<=x<=33 and 30<=y<=67):continue
                positions[x,y]=(n,b)
                assert not set(cat.cells(n,(x,y),0))&cells.keys(),(x,y,n)
            if (-11,37) not in positions or (26,58) not in positions:continue
            assert positions[-11,37][0]==positions[26,58][0]==B
            if r['tick']>=112*3600:
                assert (21,59) in positions
                seen+=1
    assert seen>0
    print('Branch and extra hands fit the current plan and',seen,'late surveys.')


if __name__=='__main__':
    if '--build' in sys.argv:build()
    if '--plan' in sys.argv:print(orders())
    else:check()
