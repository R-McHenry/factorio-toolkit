"""Check three circuit feeds offline. Use --build after editing their FK nets."""

from collections import Counter
from dataclasses import replace
from functools import lru_cache
import json
from pathlib import Path
import re, sys

from fk.api import Catalog, asks, elaborate, force, read_layout, read_reading, standing_layout
from fk.circuits.copper import wires_of
from fk.layout.text import dumps
from kw_rim import terrain

STEMS = ('kw_redstock_ore', 'kw_redstock_iron', 'kw_redstock_feed')
STEP = {0: (0,-1), 4: (1,0), 8: (0,1), 12: (-1,0)}


@lru_cache(None)
def stamp(stem):
    if stem == 'starter90':
        return read_reading('history90_layout.json').layout
    return read_layout(stem+'.fkp')


def check(build=False):
    force(research='none')
    cat = Catalog.load()
    if build:
        from kw_westbelts import compile_site
        from kw_firstshift import signatures, joins
        for stem in STEMS:
            old=read_layout(stem+'.fkp')
            new=standing_layout(elaborate(stem+'.fk'))
            assert signatures(old)==signatures(new)
            assert joins(old)==joins(replace(new,wires=tuple(wires_of(new,cat))))
            compile_site(cat,True,stem)
    chunks, blocked, _ = terrain()
    survey = json.loads(Path('kw_masonry_survey.json').read_text())
    ore = {(x,y): n for x,y,k,n in survey['ore'] if k=='copper-ore'}
    cells, outputs, belts, bill = set(), {}, {}, Counter()
    poles = {(-53,19), (-55,26), (-49,29), (-51,36)}
    anchors = {}
    transfers={}
    for stem in ('starter90', 'forge2west', 'forge2cu', 'kw_stores_red',
                 'kw_steamfeed_iron', *STEMS):
        layout = stamp(stem)
        if stem in STEMS:
            design = elaborate(stem+'.fk')
            expected = standing_layout(design)
            from kw_nets_test import interrupt
            cuts={'kw_redstock_ore':[(-50,22),(-55,20),(-50,36)],
                  'kw_redstock_iron':[(-33,-27),(-22,-35),(-18,-35),(-10,-35),(-6,-32)],
                  'kw_redstock_feed':[(39,-31),(45,-31),(56,-31)]}
            assert design.nets,stem
            interrupt(design,asks(design),expected,cuts[stem])
            wired = replace(expected,wires=tuple(wires_of(expected,cat)))
            assert dumps(wired,cat)==Path(stem+'.fkp').read_text(),stem
        for e in layout.entities.values():
            p = layout.xy(e)
            d = layout.dir(e) or 0
            if stem in ('kw_steamfeed_iron','kw_redstock_iron') and e.name=='long-handed-inserter':
                x,y=p
                dx,dy=STEP[d]
                transfers[x+2*dx,y+2*dy]=(x-2*dx,y-2*dy)
            if 'belt' in e.name:
                belts[p] = d, dict(e.attrs).get('ug')
            if e.name.endswith('electric-pole'):
                anchors[p] = cat.entity(e.name)['supply_area_distance']
            if stem not in STEMS:
                continue
            footprint = set(layout.cells(cat,e))
            assert not footprint & (cells|blocked),(stem,p)
            assert {(x//32,y//32) for x,y in footprint} <= chunks,p
            cells.update(footprint)
            bill[e.name] += 1
            if e.name=='electric-mining-drill':
                x,y = p
                dx,dy = STEP[d]
                outputs[p] = (x+2*dx,y+2*dy), footprint
                assert sum(ore.get((x+i,y+j),0) for i in range(-2,3) for j in range(-2,3))>0,p

    assert len(outputs)==4 and poles <= anchors.keys()
    for drill,(_,footprint) in outputs.items():
        assert any(max(abs(x-i),abs(y-j))<anchors[i,j]
                   for x,y in footprint for i,j in poles),drill
    assert (-56,21) in anchors and 13 <= cat.entity('small-electric-pole')['max_wire_distance']**2

    def walk(start,goal):
        p = start
        seen = set()
        while p!=goal:
            assert p not in seen,('belt cycle',p)
            seen.add(p)
            x,y = p
            d,ug = belts[p]
            dx,dy = STEP[d]
            if p in transfers:
                p=transfers[p]
            elif ug=='in':
                ends = [(x+n*dx,y+n*dy) for n in range(2,6)]
                p = next((q for q in ends if belts.get(q)==(d,'out')),None)
                assert p,('underground gap',x,y)
            else:
                p = x+dx,y+dy
        assert goal in belts
        return seen|{goal}

    for outlet,_ in outputs.values():
        walk(outlet,(-66,2))
    # Steam pickups remain upstream. The east line can still enter the eighth bench.
    taps = {(-42,-26),(-38,-26),(-34,-26),(-6,-30)}
    greens = {(x,-30) for x in (16,24,28,36,39,47,50)}
    for x in (-59,-57,-55,-53):
        assert taps|greens <= walk((x,50),(39,-30))
    assert belts[58,-30]==(12,None)
    assert (50,-30) in walk((58,-30),(39,-30))

    for name in ('kilnway.plan','kilnway-open.plan'):
        plan = Path(name).read_text()
        orders = re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)',plan)
        for stem,a,b in [('starter90',0,0),*orders]:
            # The new bank includes its own version of the old overflow.
            # kw_redpower checks the merged paths. Still check ore and steam here.
            if stem == 'kw_redpower_bank':
                old=stamp('kw_redstock_feed')
                shared={p for e in old.entities.values() for p in old.cells(cat,e)}
                assert not (cells-shared).intersection(
                    p for e in stamp(stem).entities.values() for p in stamp(stem).cells(cat,e))
                continue
            if stem in ('kw_infill_red','kw_infill_red_rest'):
                from kw_infill import split
                source=next(l for l in split() if l.name==stem)
                def fingerprint(l):
                    return {k:(l.xy(e),l.dir(e),e.name,dict(e.attrs)) for k,e in l.entities.items()}
                assert fingerprint(stamp(stem))==fingerprint(source)
                assert (int(a),int(b))==(0,0)
                continue
            if stem in STEMS:
                assert (int(a),int(b))==(0,0)
                continue
            layout = stamp(stem)
            for e in layout.entities.values():
                for x,y in layout.cells(cat,e):
                    p = x+int(a), y+int(b)
                    assert p not in cells,(name,stem,p)
        if 'kw_redstock_ore.fkp' in plan or 'kw_infill_red.fkp' in plan:
            assert 'wire @-56,21 small-electric-pole @-53,19 small-electric-pole copper' in plan
        print(name, len(cells), 'clear cells')
    print('Four drill outlets, four iron sources, three steam taps and seven green feeds verified.')
    print(dict(bill))


if __name__=='__main__':
    check('--build' in sys.argv)
