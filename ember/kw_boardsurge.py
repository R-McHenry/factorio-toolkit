"""Keep continuous green circuit service through the robot shop changeover.

Use integrated(text) on the campaign and reference plans. Run this file offline
to check scheduling, the arm locations, and the two unchanged physical stamps.
"""
from collections import Counter
from pathlib import Path
import re

from fk.api import Catalog,read_layout,read_reading
from fk.planner import plan as parser

STAMP='  hatchery: paste kw_hatchery_boards.fkp @0,0 ghosts strict\n'
JOIN='  hatchJoin: paste kw_hatchery_join.fkp @0,0 ghosts strict\n'
WIRE=('  wire @-58,11 small-electric-pole @-53,8 small-electric-pole copper\n'
      '  wire @-21,6 small-electric-pole @-19,10 small-electric-pole copper\n')
OLD_DESK=('  at 99m\n  request @-28,-2 requester-chest electronic-circuit=0\n'
          '  at 99m10s\n  hatchDesk: decon -28,-2,-28,-2\n  at +35s\n')
TIP='[\n  when built hatchDesk\n  hatchTip: paste kw_hatchery_tip.fkp'
MARK='# The starter requester supplies both finishers'


def integrated(text):
    if MARK in text:
        return text
    def swap(old,new):
        nonlocal text
        assert text.count(old)==1,old
        text=text.replace(old,new)
    # All four power anchors already stand at 90m. Order the five feeder
    # arms and the primary pair of AM1s after the inserter shop claims the initial deliveries.
    swap('  at 93m05s\n'+STAMP+JOIN+WIRE,
         '  at 92m30s\n'+STAMP+WIRE+']\n[\n  at 93m05s\n'+JOIN)
    # Eight underground pieces here include both crossings on the route from
    # the western iron furnaces to the circuit press. Give them an early claim.
    before='  steamIron: paste kw_steamfeed_iron.fkp'
    timing='  at 93m05s\n  when done westFuel\n' if '  when done westFuel\n'+before in text else '  at 96m30s\n'
    swap(timing+before,'  at 93m05s\n'+before)
    # Keep the storage and furnace machines independent of the later release.
    swap(OLD_DESK,'  at 99m45s\n')
    swap(TIP,Path('kw_boardsurge.plan').read_text()+TIP)
    # Return the steel desk immediately once its belt is complete, preserving
    # the campus requirement on the downstream desk itself.
    stage='plantCampus' if 'plantCampus: paste' in text else 'faculty'
    gate='  when built steelLift and done '+stage+'\n'
    swap(gate+'  oldSteelDesk:', '  when built steelLift\n  oldSteelDesk:')
    swap('  when built oldSteelDesk and ', '  when built oldSteelDesk and done '+stage+' and ')
    return text


def physical():
    cat=Catalog.load()
    initial=read_reading('history90_layout.json')
    startup=initial.layout
    starter={startup.xy(e):e for e in startup.entities.values()}
    occupied={q for e in startup.entities.values() for q in startup.cells(cat,e)}
    for p in ((-60,56),(-56,56),(-58,11),(-21,6)):
        assert starter[p].name=='small-electric-pole',p
    for p in ((-28,-2),(-36,21)):
        assert starter[p].name=='requester-chest'
    assert startup.dir(starter[-28,-3])==8 and (startup.dir(starter[-28,-1]) or 0)==0
    stations={}
    for stem in ('kw_hatchery_boards','kw_steamfeed_iron'):
        l=read_layout(stem+'.fkp')
        for e in l.entities.values():
            cells=set(l.cells(cat,e))
            assert not occupied & cells,(stem,occupied & cells)
            occupied.update(cells)
            p=l.xy(e)
            assert any(-55<=p[0]-x<55 and -55<=p[1]-y<55 for (x,y),port in starter.items()
                       if port.name=='roboport'),p
            stations[p]=(e.name,l.dir(e) or 0,dict(e.attrs))
    assert stations[-51,10][2]['recipe']=='electronic-circuit'
    assert stations[-52,14][2]['recipe']=='copper-cable'
    for y in (39,31,8):
        assert stations[-54,y][:2]==('long-handed-inserter',8)
        assert stations[-54,y+2][:2]==stations[-54,y-2][:2]==('transport-belt',0)
    for y in range(10,51):
        if y in (30,31,32,38,39,40):continue
        assert stations[-54,y][:2]==('transport-belt',0),y
    assert stations[-53,10][:2]==('inserter',12)
    assert stations[-51,8][:2]==('long-handed-inserter',8)
    for p in ((-52,12),(-51,12)):
        assert stations[p][:2]==('inserter',8)
    for p in ((-50,13),(-50,14)):
        assert stations[p][:2]==('inserter',4)
    print('Starting roboport reach, four power anchors, iron crossings and direct insertion checked.')


def check():
    physical()
    for file in ('kilnway.plan','kilnway-open.plan'):
        orig=Path(file).read_text()
        text=integrated(orig)
        assert integrated(text)==text
        p=parser.parse(text)
        parser.check(p)
        parser.check_names(p)
        def actions(s):
            return Counter(line.strip() for line in s.splitlines() if re.search(
                r'^(?:\w+: )?(?:paste|wire|carry|request|turn|upgrade|recipe|decon|research) ',line.strip()))
        assert actions(orig)==actions(text)
        assert '  at 92m30s\n'+STAMP in text
        assert '  at 93m05s\n  steamIron: paste ' in text
        assert '  at 99m45s\n  auto: paste ' in text
        assert '  when built steelLift\n  oldSteelDesk:' in text
        assert text.index('hatchDesk: decon')<text.index('hatchTip: paste')
        assert 'when built hatchTip and research logistic-robotics' in text
        print(file,'native checks passed, no added ghosts, orders or deliveries.')


if __name__=='__main__':
    check()
