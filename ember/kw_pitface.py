"""Quarry tap. Supply the furnace press even while belts are still queued."""
from pathlib import Path
import re
import sys

from fk.api import Catalog, Oracle, read_layout, read_reading
from kw_masonry import terrain
from kw_westbelts import compile_site

ORDER = """[
  when done nearStone
  pitFace: paste kw_pitface.fkp @0,0 ghosts strict
  wire @64,-4 small-electric-pole @69,-5 small-electric-pole copper
]"""


def check():
    cat = Catalog.load()
    face = compile_site(cat, '--build' in sys.argv, 'kw_pitface')
    cells = {q for e in face.entities.values() for q in face.cells(cat, e)}
    stone, blocked, _, chunks = terrain()
    assert len(cells) == 10 and cells.isdisjoint(blocked)
    assert all((x//32, y//32) in chunks for x, y in cells)
    deposit = sum(stone.get((x,y), 0) for x in range(68,73) for y in range(-5,0))
    assert deposit >= 5*100, deposit
    source = Path('kilnway.plan').read_text()
    assert ORDER in source and ORDER in Path('kilnway-open.plan').read_text()
    base = read_reading('history90_layout.json').layout
    stamps = re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)', source)
    for name, dx, dy, tail in [('base',0,0,'')] + stamps:
        if name == 'kw_pitface' or 'on platform' in tail: continue
        site = base if name == 'base' else read_layout(name+'.fkp')
        for e in site.entities.values():
            x, y = site.xy(e)
            if abs(x+int(dx)-70)>8 or abs(y+int(dy)+3)>8: continue
            assert all((u+int(dx),v+int(dy)) not in cells for u,v in site.cells(cat,e)), name
    print(f'Clear quarry tap at 70,-3 with {deposit} stone in reach before other drills mine.')
    return face


def test(face):
    press = read_layout('kw_stonepress.fkp')
    extra = []
    for k, e in face.entities.items():
        attrs = dict(e.attrs)
        if e.name == 'electric-mining-drill': attrs['resource'] = 'stone'
        extra.append(press.entity('test/' + str(k), e.name, *face.xy(e), face.dir(e), attrs))
    # Count only direct production. No belts, external items or output arm.
    with Oracle(research='none') as o:
        o.paste(press.with_entities(add=extra))
        o.advance(60*60)
        r = o.reading(None)
        units = sum(n for k,e in r.layout.entities.items() if r.layout.xy(e)==(70,0)
                    for _,item,n in r.seen[k].holds if item=='stone-furnace')
        assert units > 0, units
        print(f'Unbelted press holds {units} furnaces after 60 seconds.')


if __name__ == '__main__':
    face = check()
    if '--lab' in sys.argv: test(face)
