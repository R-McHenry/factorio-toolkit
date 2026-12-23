"""Preserve the bootstrap tank through recipe changeover and consume spare light oil.

Apply integrated(text) to either campaign. Run python -B kw_hivefeed.py offline.
"""
from pathlib import Path
from functools import lru_cache
from math import dist
import re

from fk.api import Catalog, asks, elaborate, force, judge, read_layout, read_reading, standing_layout
from fk.layout.text import dumps
from fk.planner import plan as parser
from kw_rim import terrain

CHANGE = '  recipe @4,2 assembling-machine-1 assembling-machine-2'
DRAINED = '  when built tank'
ORIGINAL = '  decon 5,0,5,0\n'
STEM = 'kw_hivefeed'


def integrated(text):
    if 'hiveFuel: paste' in text:
        assert ORIGINAL not in text
        if 'recipe @8,2 assembling-machine-1 storage-tank' in text:
            assert 'when made storage-tank >= 3\n  at +5s\n  recipe @8,2 assembling-machine-1 copper-cable' in text
        else:
            assert DRAINED in text
        return text
    assert text.count(ORIGINAL)==1 and text.count(CHANGE)==1
    # The existing S arm and the one in kw_relayworks_prime are identical.
    text=text.replace(ORIGINAL,'  # Keep the existing tank output arm at (5,0).\n')
    # Only the recipe handoff needs to wait. No distant building gates this shop.
    text=text.replace(CHANGE,'  # Confirm delivery of the one local light-oil tank before changing recipes.\n'+DRAINED+'\n'+CHANGE)
    end=re.search(r'^\)\nend ',text,re.M)
    assert end
    return text[:end.start()]+Path('kw_hivefeed.plan').read_text()+text[end.start():]


@lru_cache(None)
def stamp(stem):
    return read_layout(stem+'.fkp')


def check_orders(cat,pads):
    for file in ('kilnway.plan','kilnway-open.plan'):
        text=integrated(Path(file).read_text())
        assert integrated(text)==text
        parser.check(parser.parse(text))
        parser.check_names(parser.parse(text))
        assert 'tank: paste sprouttank.fkp @0,0 ghosts' in text
        assert text.index(CHANGE)<text.index('pressArms: paste')
        if 'recipe @8,2 assembling-machine-1 storage-tank' in text:
            start=text.index('recipe @8,2 assembling-machine-1 storage-tank')
            finish=text.index('recipe @8,2 assembling-machine-1 copper-cable')
            assert start<finish and 'recipe @4,2 assembling-machine-1 storage-tank' not in text
            assert 'carry storage-tank 1 out @8,2' in text
        else:
            assert text.index(DRAINED)<text.index(CHANGE)
        assert text.count('carry electric-engine-unit 4 out @-17,-18 --name assembling-machine-2')==2
        assert 'wire @-20,-17 small-electric-pole @-22,-21 small-electric-pole copper' in text
        assert 'on drivePickup repeat' in text and 'on hiveLatePickup repeat' in text
        assert 'recipe @-28,1 assembling-machine-2 logistic-robot' in text
        for tag in ('releaseHaulers','releaseBuilders','keepBuilders'):
            assert 'on '+tag+' repeat' in text
        surface='\n'.join(s for s in text.splitlines() if ' on platform' not in s)
        for stem,a,b in re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)',surface):
            if stem==STEM:
                assert a==b=='0'
                continue
            lay=stamp(stem)
            for e in lay.entities.values():
                for x,y in lay.cells(cat,e):
                    q=x+int(a),y+int(b)
                    assert q not in pads,(file,stem,q)
        print(file,len(pads),'tiles clear, tank guard and launch orders checked')


def check():
    force(research='none')
    cat=Catalog.load()
    design=elaborate(STEM+'.fk')
    layout=standing_layout(design)
    req=asks(design)
    result=judge(design,layout,req)
    assert result.verdict.complete
    assert not [f for f in (*design.findings,*req.findings,*result.findings) if not f.warning]
    assert dumps(layout,cat)==Path(STEM+'.fkp').read_text()
    initial=read_reading('history90_layout.json')
    site={}
    occupied=set()
    pads=set()
    chunks,blocked,_=terrain()
    for lay in (initial.layout,stamp('sprouttank'),layout):
        for e in lay.entities.values():
            p=lay.xy(e)
            cells=set(lay.cells(cat,e))
            if lay is layout:
                assert not cells & (occupied|blocked)
                assert {(x//32,y//32) for x,y in cells} <= chunks
                pads.update(cells)
            occupied.update(cells)
            site[p]=e.name,lay.dir(e) or 0,dict(e.attrs),cells
    prime=stamp('kw_relayworks_prime')
    assert [(e.name,prime.dir(e),dict(e.attrs))for e in prime.entities.values()
            if prime.xy(e)==(5,0)]==[site[5,0][:3]]
    assert site[5,0][:2]==('inserter',8)
    assert (5,1) in site[4,2][3] and site[5,-1][0]=='passive-provider-chest'
    assert site[-20,-17][0]==site[-22,-21][0]=='small-electric-pole'
    assert dist((-20,-17),(-22,-21))<=7.5
    for q in [(-25,-22),(-23,-22)]:
        assert any(max(abs(x+22),abs(y+21))<=2 for x,y in site[q][3])
    assert site[-23,-22][:2]==('inserter',12) and (-24,-22) in site[-25,-22][3]
    assert site[-22,-22][0]=='storage-chest'
    assert int(site[-22,-22][2]['bar'])==40
    light={tuple(map(int,k.split('/')[-1].split(',')[:2])) for k,v in initial.seen.items()
           if any(fluid=='light-oil' and amount>0 for _,fluid,amount in v.holds)}
    for q in [(-29,-22),(-25,-22)]:
        name,d,attrs,_=site[q]
        boxes=cat.fluid_boxes(name,q,d,recipe=attrs.get('recipe'))
        assert any(c.target in light for b in boxes for c in b.conns)
    # Both heavy to lubricant and motor to frame have unit yield.
    oil=cat.craft_rate('advanced-oil-processing','oil-refinery')
    light_per_motor=15*oil['light-oil']/oil['heavy-oil']
    motors=3*60*cat.craft_rate('electric-engine-unit','assembling-machine-2')['electric-engine-unit']
    plant=cat.craft_rate('solid-fuel-from-light-oil','chemical-plant')['solid-fuel']
    drain=min(plant,cat.inserter_throughput('inserter'))*60*10
    assert light_per_motor==27 and motors==13.5 and drain>motors*light_per_motor
    print('At',motors,'motors/min the outlet must clear',motors*light_per_motor,
          'light oil/min. Plant and arm can move',round(drain,1),'while the bin has room.')
    check_orders(cat,pads)


if __name__=='__main__':
    check()
