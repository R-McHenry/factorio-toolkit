"""Keep the southern copper feed live and give the western gear mill full arm capacity.

Check with PYTHONPATH=C:/fk python -B kw_presslift.py from ember.
"""
from functools import lru_cache
from pathlib import Path
from dataclasses import replace
import json, re

from fk.api import Catalog, asks, elaborate, force, judge, read_layout, read_reading, standing_layout
from fk.circuits.copper import wires_of
from fk.layout.text import dumps
from fk.planner import plan as parser
from kw_masonry import terrain

STEM='kw_presslift'
GEARS=STEM+'_gears'
CAT=Catalog.load()
MARKER='# A five-machine shop makes its own gears and green circuits at the western plate return.'
SPARES="""# Keep the working four-AM1 gear cutoff until the network has machines and spare hands.
[
  at 96m
  when have assembling-machine-1 >= 4 and free inserter >= 4
  gearCapOff: decon 23,30,23,30
  when built gearCapOff
  amFeed: paste kw_amfeed.fkp @0,0 ghosts strict
]
# Three plate inputs and two outputs serve the western machine shop at full AM1 speed.
[
  when done machineFeed and finished @-75,40 >= 1
  westGearHands: paste kw_presslift_gears.fkp @0,0 ghosts strict
  wire @-77,37 small-electric-pole @-76,42 small-electric-pole copper
]
"""


def integrated(text):
    if STEM+'.fkp' in text:
        return text
    def once(old,new):
        nonlocal text
        assert text.count(old)==1,old
        text=text.replace(old,new)
    once('  decon -42,27,-42,27\n','  topCopperBin: decon -42,27,-42,27\n')
    once('  decon -42,32,-42,32\n',
         '  # Shorten the tunnel by one tile and keep the south copper line intact.\n'
         '  spareCopperPole: decon -42,31,-42,31\n')
    once('  wirePlate: paste kw_wireplate.fkp',
         '  when built spareCopperPole and built topCopperBin\n'
         '  wirePlate: paste kw_presslift.fkp')
    once('  decon 23,30,23,30\n','')
    once('  amFeed: paste kw_amfeed.fkp @0,0 ghosts strict\n','')
    once(MARKER,SPARES+MARKER)
    return text


@lru_cache(None)
def stamp(stem):
    if stem=='starter':
        return read_reading('history90_layout.json').layout
    return read_layout(stem+'.fkp')


def compiled(stem):
    project=elaborate(stem+'.fk')
    layout=standing_layout(project)
    table=asks(project)
    result=judge(project,layout,table)
    assert result.verdict.complete and not (project.findings or table.findings or result.findings)
    return replace(layout,wires=tuple(wires_of(layout,CAT)))


def placed(stem):
    l=stamp(stem)
    return {l.xy(e):(e.name,l.dir(e) or 0,dict(e.attrs)) for e in l.entities.values()}


def verify_power():
    start=stamp('starter')
    # Removing the redundant medium pole leaves the other two connected via -36,30.
    a,b,c,t=(-42,29),(-36,30),(-43,31),(-42,31)
    poles={k:start.xy(e) for k,e in start.entities.items() if e.name=='medium-electric-pole'}
    adj={frozenset((poles[w.a],poles[w.b])) for w in start.wires
         if w.colour=='copper' and w.a in poles and w.b in poles}
    for edge in ((a,b),(b,c),(a,t),(c,t)):
        assert frozenset(edge) in adj,edge
    assert sum(t in edge for edge in adj)==2
    def reach(p):
        x,y=p
        return {(i,j) for i in range(x-3,x+4) for j in range(y-3,y+4)}
    left=reach(a)|reach(b)|reach(c)
    assert reach(t)-left=={(-39,34)}
    for e in start.entities.values():
        if e.name.endswith('electric-pole'):continue
        footprint=set(start.cells(CAT,e))
        if footprint & reach(t):assert footprint & left,e


def verify_path():
    orig=placed('starter')
    assert orig[-42,27][0]=='storage-chest'
    assert orig[-42,31][0]=='medium-electric-pole'
    assert (-42,28) not in orig
    assert orig[-42,30][:2]==('transport-belt',4)
    for y in (27,32):
        assert orig[-43,y][:2]==('inserter',12)
        assert orig[-41,y][:2]==('inserter',4)
    for x in (-44,-39):assert orig[x,33][0]=='stone-furnace'
    for y in range(32,37):assert orig[-42,y][:2]==('transport-belt',8)
    assert orig[-42,37][:2]==('transport-belt',4)
    assert placed(STEM)=={(-42,27):('transport-belt',8,{}),
                          (-42,28):('underground-belt',8,{'ug':'in'}),
                          (-42,31):('underground-belt',8,{'ug':'out'})}
    for site,n in [(orig,4),(placed('kw_amfeed'),24)]:
        name,d,attrs=site[23,30]
        assert (name,d)==('inserter',0) and attrs['connect_to_logistic_network']=='true'
        rule=json.loads(attrs['logistic_condition'])
        assert (rule['comparator'],rule['constant'],rule['first_signal']['name'])==('<',n,'assembling-machine-1')
    west=placed('kw_machinefeed')|placed(GEARS)
    assert west[-75,40][2]['recipe']=='iron-gear-wheel'
    for y in range(39,42):
        assert west[-78,y][:2]==('transport-belt',0)
        assert west[-77,y][:2]==('inserter',12)
    for x in (-75,-74):
        assert west[x,42][:2]==('inserter',0)
        assert west[x,43][:2]==('transport-belt',4)
    assert all(west[p][0]=='small-electric-pole' for p in [(-77,37),(-76,42)])
    for x,y in placed(GEARS):
        assert any(max(abs(x-a),abs(y-b))<=2 for a,b in [(-77,37),(-76,42)])


def campaign(path):
    text=integrated(Path(path).read_text())
    assert integrated(text)==text and text.count(SPARES)==1
    plan=parser.parse(text)
    parser.check(plan)
    parser.check_names(plan)
    assert 'decon -42,32,-42,32' not in text and 'kw_wireplate.fkp' not in text
    assert text.count('decon 23,30,23,30')==1
    tiles=set(placed(STEM))|set(placed(GEARS))
    _,blocked,_,surveyed=terrain()
    for x,y in tiles:
        assert (x,y) not in blocked and (x//32,y//32) in surveyed
    pastes=re.findall(r'^  (?:\w+: )?paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)$',text,re.M)
    for name,a,b,tail in [('starter',0,0,'')]+pastes:
        if 'on platform' in tail or name in (STEM,GEARS):continue
        l=stamp(name)
        for e in l.entities.values():
            x,y=l.xy(e)
            if not (-84<=x+int(a)<=-35 and 20<=y+int(b)<=50):continue
            overlap=tiles&{(i+int(a),j+int(b)) for i,j in l.cells(CAT,e)}
            if name=='starter':overlap-={(-42,27),(-42,31)}
            assert not overlap,(path,name,e,overlap)
    protected={(-42,29),(-36,30),(-43,31),(-43,32),(-41,32)}|{(-42,y) for y in range(32,38)}
    for r in re.findall(r'^  (?:\w+: )?decon (-?\d+),(-?\d+),(-?\d+),(-?\d+)$',text,re.M):
        a,b,c,d=map(int,r)
        assert not any(a<=x<=c and b<=y<=d for x,y in protected),r


def check():
    force(research='none')
    for stem in (STEM,GEARS):
        assert dumps(compiled(stem),CAT)==Path(stem+'.fkp').read_text()
    verify_power()
    verify_path()
    for path in ('kilnway-open.plan','kilnway.plan'):campaign(path)
    print('Verified both plans, copper continuity, pole coverage, AM1 cutoff and western gear inputs.')


if __name__=='__main__':
    check()
