"""Early drill/AM1 feed. Check from ember with PYTHONPATH=C:/fk.
Run with record names to include drill inventories and actual fabrication.
"""
from collections import Counter
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
import json, re

from fk.api import (Catalog, asks, elaborate, force, judge, read_layout,
                    read_reading, standing_layout)
from fk.circuits.copper import wires_of
from fk.layout.text import dumps
from fk.planner import plan as parser
from kw_masonry import terrain

CAT=Catalog.load()
STEM='kw_pitcrew'
BELT='transport-belt'
DRILL='electric-mining-drill'


def orders():
    return Path(STEM+'.plan').read_text()


def integrated(text):
    if STEM+'.fkp' in text:
        return text
    marker='# Leave the working drill pickup in place while the west mine builds.'
    old=marker+'\n[\n  at 94m\n'
    assert text.count(old)==1
    return text.replace(old,orders()+marker+'\n[\n  at 91m30s\n')


def compiled():
    force(research='none')
    project=elaborate(STEM+'.fk')
    layout=standing_layout(project)
    table=asks(project)
    result=judge(project,layout,table)
    assert result.verdict.complete
    assert not (project.findings or table.findings or result.findings)
    return replace(layout,wires=tuple(wires_of(layout,CAT)))


@lru_cache(None)
def stamp(name):
    if name=='starter':
        return read_reading('history90_layout.json').layout
    return read_layout(name+'.fkp')


def campaign(path):
    text=integrated(Path(path).read_text())
    assert integrated(text)==text and text.count(orders())==1
    plan=parser.parse(text)
    parser.check(plan)
    parser.check_names(plan)
    assert 'at 91m30s\n  # Share the iron lane' in text
    assert 'wire @27,56 medium-electric-pole @27,53 medium-electric-pole copper' in text
    pads={(27,54),(28,51),(28,54),(27,34),(27,35)}
    built={}
    early={q for e in stamp('starter').entities.values() for q in stamp('starter').cells(CAT,e)}
    assert not early&{q for e in stamp('kw_amspur').entities.values() for q in stamp('kw_amspur').cells(CAT,e)}
    pastes=re.findall(r'^  (?:\w+: )?paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)$',text,re.M)
    for name,a,b,tail in [('starter',0,0,'')]+pastes:
        if 'on platform' in tail:continue
        l=stamp(name)
        for e in l.entities.values():
            x,y=l.xy(e)
            q=(x+int(a),y+int(b))
            if not (18<=q[0]<=37 and 24<=q[1]<=61):continue
            if name!=STEM:
                assert not pads & {(i+int(a),j+int(b)) for i,j in l.cells(CAT,e)},(name,q)
            built[q]=(e.name,l.dir(e) or 0,dict(e.attrs))
    def at(q,n,d=None):
        m,u,attrs=built[q]
        assert m==n and d in (None,u),(q,m,u)
        return attrs
    at((27,53),'medium-electric-pole')
    at((33,41),'roboport')
    at((26,54),BELT,0)
    arm=at((27,54),'inserter',12)
    assert arm['use_filters']=='true' and json.loads(arm['filters'])[0]['name']=='iron-plate'
    cap=json.loads(arm['logistic_condition'])
    assert arm['connect_to_logistic_network']=='true'
    assert (cap['first_signal']['name'],cap['comparator'],cap['constant'])==(DRILL,'<',12)
    assert at((28,54),'underground-belt',0)['ug']=='in'
    assert at((28,51),'underground-belt',0)['ug']=='out'
    at((28,52),BELT,4)
    # The starter spur is continuous until the arsenal splitter is installed.
    # Both phases must keep the northbound outlet to the drill press.
    first=stamp('kw_amspur')
    assert any(first.xy(e)==(28,45) and e.name==BELT and not first.dir(e)
               for e in first.entities.values())
    assert 'siegeGap: decon 28,45,28,45\n  when built siegeGap\n  siegeFeed: paste kw_siegefeed.fkp' in text
    at((28,45),'splitter',0)
    at((27,44),BELT,0)
    for y in range(41,51):
        if y!=45:at((28,y),BELT,0)
    at((28,40),BELT,4)
    for y in range(38,41):at((29,y),BELT,0)
    at((29,37),'splitter',0)
    for y in (35,36):at((29,y),BELT,0)
    at((29,34),'inserter',8)
    at((28,36),BELT,12)
    at((27,36),BELT,0)
    at((25,36),'long-handed-inserter',4)
    at((27,35),BELT,0)
    at((26,31),'medium-electric-pole')
    backup=at((27,34),'inserter',8)
    rule=json.loads(backup['logistic_condition'])
    assert backup['connect_to_logistic_network']=='true'
    assert (rule['first_signal']['name'],rule['comparator'],rule['constant'])==(DRILL,'<',6)
    assert at((28,32),'assembling-machine-2')['recipe']==DRILL
    at((28,34),'inserter',0)
    at((28,35),'storage-chest')
    for a,b,c,d in re.findall(r'^  (?:\w+: )?decon (-?\d+),(-?\d+),(-?\d+),(-?\d+)$',text,re.M):
        assert not any(int(a)<=x<=int(c) and int(b)<=y<=int(d) for x,y in pads)


def check():
    assert dumps(compiled(),CAT)==Path(STEM+'.fkp').read_text()
    _,blocked,_,surveyed=terrain()
    for x,y in [(27,54),(28,54),(28,51),(27,34),(27,35)]:
        assert (x,y) not in blocked and (x//32,y//32) in surveyed
    for path in ('kilnway-open.plan','kilnway.plan'):campaign(path)
    print('Both plans and the iron path to the drill press passed.')


def record(tag):
    print(tag)
    with Path('../.game/ember/plays',tag+'.jsonl').open(encoding='utf8') as f:
        for line in f:
            if not line.endswith('\n'):break
            row=json.loads(line)
            if row['row']=='interval' and row['tick']%18000==0:
                print(row['tick']//3600,'min, made/standing/spare/ghosts',
                      [row[k].get(DRILL,0) for k in ('made','stands','stock','ghosts')])
            if row['row']!='view':continue
            status=Counter()
            for s in row['lines']:
                if s.startswith('28,32 ') and '['+DRILL+']' in s:
                    print(round(row['tick']/3600,2),s)
                if ' '+DRILL+' ' in s:
                    m=re.search(r' electric-mining-drill [NEWS] (\w+)',s)
                    if m:status[m[1]]+=1
            if status:print('Drills in view',dict(status))


if __name__=='__main__':
    import sys
    check()
    for tag in sys.argv[1:]:record(tag)
