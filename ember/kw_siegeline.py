"""Prioritize the first mine wave using the existing military science works.

kw_beyond140, 124m50s: all 18 finished military packs were in labs.
The grenade press held two coal while the fast arm at (51,26) took the
entire north belt. At 127m50s both explosives plants lacked water.
"""
from pathlib import Path
import re
from fk.api import read_layout,read_reading
from fk.planner import plan as parser
from kw_mineunlock import integrated as unlock
from kw_ordnance import check_queue

OLD = '  when built coal and have fast-inserter >= 3\n  upgrade @51,26 inserter fast-inserter'
NEW = """  # The ordinary coal tap keeps the east works fed during the first grenades.
  when built coal and made military-science-pack >= 110 and have fast-inserter >= 3
  upgrade @51,26 inserter fast-inserter"""
ORDERS = """# Two western drills join the north belt. Four remain at the coal store.
[
  when built quarrySeven
  turn @52,48 electric-mining-drill W
  turn @52,54 electric-mining-drill W
]
# The underground pipe press can hold a full header's worth of pipe.
# Release one header when the explosives plants are ordered.
[
  when done blast and built pipeShop and ghosts pipe >= 12
  carry pipe 37 out @-10,12 --inventory crafter_input
]
# Cover an unfinished drill pair from the reserve until the belt takes over.
on siegeCoal repeat 120s when time >= 118m and built gray and research military-2 and done grayTransfers and made military-science-pack < 100 and have coal >= 300 and flow grenade < 0.04/s do carry coal 60 in @47,16
"""


def integrated(text):
    text=unlock(text,early_mines=False)
    if 'turn @52,48 electric-mining-drill W' in text:
        return text
    assert text.count(OLD)==1
    text=text.replace(OLD,NEW)
    text=re.sub(r'^on grenadeCoal .*\n','',text,flags=re.M)
    i=text.rindex('\n)\nend ')
    return text[:i]+'\n'+ORDERS+text[i:]


def check(text):
    text=integrated(text)
    assert integrated(text)==text
    ast=parser.parse(text)
    parser.check(ast)
    parser.check_names(ast)
    check_queue(text)
    assert text.index('  research logistic-robotics\n')<text.index('  research land-mine\n')
    assert 'on perimeter repeat 90s when research land-mine do game --file kw_patrol.lua' in text
    assert 'request @11,-1 requester-chest military-science-pack=20' in text
    assert 'request @4,-42 requester-chest coal=64 sulfur=36 steel-plate=48' in text
    cells={}
    def add(l):
        for e in l.entities.values():
            cells[l.xy(e)]=(e.name,l.dir(e) or 0)
    add(read_reading('history90_layout.json').layout)
    for n in ('kw_stores_coal','kw_headwater_coal','kw_mineunlock_arms','kw_mineunlock_direct','kw_ordnance_plant'):
        assert 'paste '+n+'.fkp @0,0' in text
        add(read_layout(n+'.fkp'))
    for y in (48,54):
        assert cells[52,y]==('electric-mining-drill',4)
    for y in range(16,55):
        assert cells[50,y]==('transport-belt',0),(y,cells[50,y])
    # The drill order can precede the bridge supplying its first pole.
    bridge='plantWorks' if 'plantWorks: paste' in text else 'bridge'
    assert f'  when done {bridge}\n  wire @54,44 small-electric-pole @54,47 small-electric-pole copper' in text
    assert cells[51,26]==('inserter',12)
    assert cells[49,16]==('inserter',4)
    assert cells[45,16]==('inserter',4)
    for x in range(-9,6):
        assert cells[x,-36][0]=='pipe'
    for y in range(-47,-36):
        assert cells[-6,y][0]=='pipe'
    for x in range(-6,4):
        assert cells[x,-47][0]=='pipe'
    assert cells[5,-37][0]=='pipe'
    print('Verified coal taps, grenade feed, both water routes and the first wave trigger.')


if __name__=='__main__':
    for name in ('kilnway-open.plan','kilnway.plan'):
        print(name)
        check(Path(name).read_text())
