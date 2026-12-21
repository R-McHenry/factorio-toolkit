"""Direct launch from the airframe line. Optional in both Kilnway plans."""
from functools import lru_cache
from math import dist
from pathlib import Path
import re

from fk.api import Catalog, asks, elaborate, force, judge, read_layout, standing_layout
from fk.layout.text import dumps
from fk.planner import plan as parser
from kw_rim import terrain

STEMS=('kw_hivefeed_workers','kw_hivefeed_haulers')


def integrated(text):
    if 'campusWorkers: paste' in text:
        assert 'campusHaulers: paste' in text
        return text
    end=re.search(r'^\)\nend ',text,re.M)
    assert end and 'goldSupply: paste' in text
    return text[:end.start()]+Path('kw_hivefeed_campus.plan').read_text()+text[end.start():]


@lru_cache(None)
def stamp(stem):
    return read_layout(stem+'.fkp')


def check():
    force(research='none')
    cat=Catalog.load()
    chunks,blocked,_=terrain()
    occupied=set()
    pads=set()
    site={}
    for stem in ('kw_academy','kw_air12','kw_goldfeed',*STEMS):
        lay=stamp(stem)
        if stem in STEMS:
            design=elaborate(stem+'.fk')
            l=standing_layout(design)
            table=asks(design)
            result=judge(design,l,table)
            problems=[f for f in (*design.findings,*table.findings,*result.findings) if not f.warning]
            assert not problems,problems
            assert result.verdict.complete
            assert dumps(l,cat)==Path(stem+'.fkp').read_text()
        for e in lay.entities.values():
            p=lay.xy(e)
            cells=set(lay.cells(cat,e))
            if stem in STEMS:
                assert not cells & (occupied|blocked)
                assert {(x//32,y//32) for x,y in cells} <= chunks
                pads.update(cells)
            occupied.update(cells)
            site[p]=(e.name,lay.dir(e) or 0,dict(e.attrs),cells)
    poles={(215,115),(215,120),(222,115),(222,119)}
    assert all(site[p][0]=='small-electric-pole' for p in poles)
    assert dist((222,115),(222,119))<=7.5
    for x in range(212,221):
        assert site[x,122][:2]==('transport-belt',4)
    for y in (151,166,184):
        assert site[207,y][2]['recipe']=='flying-robot-frame'
    assert site[219,115][0]=='roboport'
    for x,product,circuit in [(217,'construction-robot','electronic-circuit'),
                              (220,'logistic-robot','advanced-circuit')]:
        assert site[x,119][2]['recipe']==product
        assert [a['name'] for a in cat.recipe(product)['ingredients']]==[circuit,'flying-robot-frame']
        assert site[x,121][:2]==site[x,117][:2]==('inserter',8)
        assert {(x,118),(x,120)} <= site[x,119][3]
        assert (x,116) in site[219,115][3]
        for y in (117,119,121):
            assert any(max(abs(i-a),abs(j-b))<=2 for i,j in site[x,y][3] for a,b in poles)
    for file in ('kilnway.plan','kilnway-open.plan'):
        text=integrated(Path(file).read_text())
        assert integrated(text)==text
        p=parser.parse(text)
        parser.check(p)
        parser.check_names(p)
        surface='\n'.join(s for s in text.splitlines() if ' on platform' not in s)
        for stem,a,b in re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)',surface):
            if stem in STEMS:
                assert a==b=='0'
                continue
            lay=stamp(stem)
            for e in lay.entities.values():
                for i,j in lay.cells(cat,e):
                    q=i+int(a),j+int(b)
                    assert q not in pads,(stem,q)
        print(file,len(pads),'clear tiles. Both launch paths and power checked.')
    rate=cat.craft_rate('flying-robot-frame','assembling-machine-2')['flying-robot-frame']*60*12
    assert rate==27
    print('Two launches capped to 6/min each by circuit deliveries. Full line leaves',rate-12,
          'frames/min before initial inserter buffering.')


if __name__=='__main__':
    check()
