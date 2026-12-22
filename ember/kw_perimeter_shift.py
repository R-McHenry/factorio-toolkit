"""Connect the western perimeter and Hollow defense to one quarry branch.

Use integrated(text) for the detailed and district plans. Run the checks offline
with python -B kw_perimeter_shift.py from ember with PYTHONPATH=C:/fk.
"""
from pathlib import Path
from collections import Counter
import json
import re

from fk.api import Catalog, read_layout
from fk.planner import plan as parser
import kw_rim as rim
import kw_westmill as mill
from kw_inland import compile_routes


def wire(a, b):
    return '  wire @%d,%d small-electric-pole @%d,%d small-electric-pole copper' % (*a, *b)


def integrated(text):
    """Leave the opening, district gates, attack groups and interior orders intact."""
    edits = [
        ('  westAnchor: paste kw_port.fkp @-130,54 ghosts strict',
         f'  westAnchor: paste {mill.ANCHOR}.fkp @0,0 ghosts strict\n' + wire(*mill.LINKS[mill.ANCHOR])),
        (wire((-127,54), (-133,51)), wire(mill.APPROACH[-1], (-160,12))),
        (wire((-219,29), (-225,29)), wire((-203,22), (-210,22))),
        (wire((-127,54), (-127,50)), wire(mill.APPROACH[-1], (-153,3))),
    ]
    for old, new in edits:
        if new not in text:
            assert text.count(old) == 1, old
            text = text.replace(old, new)
        assert text.count(new) == 1 and old not in text
    return text


def check_footprint(text):
    """Check the fork and relocated pads against the rest of the actual plan."""
    cat = Catalog.load()
    branch = {mill.ANCHOR, 'kw_rim_rimwest1', 'kw_rim_rimwest3', 'kw_rim_rimhollow1'}
    chunks, blocked, nests = rim.terrain()
    ground = set()
    for stem in branch:
        stamp = read_layout(stem+'.fkp')
        for e in stamp.entities.values():
            for q in stamp.cells(cat, e):
                assert q not in ground and q not in blocked and (q[0]//32, q[1]//32) in chunks, q
                ground.add(q)
    for stem, x, y, tail in re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)', text):
        if stem in branch or 'on platform' in tail:
            continue
        stamp = read_layout(stem+'.fkp')
        for e in stamp.entities.values():
            i,j = stamp.xy(e)
            if -280 <= i+int(x) <= -120 and -50 <= j+int(y) <= 85:
                for a,b in stamp.cells(cat,e):
                    assert (a+int(x),b+int(y)) not in ground, (stem,a,b)
    assert all(rim.dist((x,y),q) > 7 for x,y,_ in nests for q in ground)
    ore = {(x,y) for x,y,*_ in json.loads(Path('kw_masonry_survey.json').read_text())['ore']}
    ore.update(tuple(map(int,k.split(':')[-1].split(','))) for k in
               json.loads(Path('gantry_survey.json').read_text())['ore'])
    assert not ground & ore, ground & ore


def check(file):
    text = integrated(Path(file).read_text())
    assert integrated(text) == text
    parsed = parser.parse(text)
    parser.check(parsed)
    parser.check_names(parsed)
    check_footprint(text)
    assert rim.compile_rim(plan=text) in text
    routes = compile_routes(plan=text)
    if file == 'kilnway.plan':
        mill.check(text)
    else:
        routes = routes.replace('free roboport', 'have roboport').replace(
            'free small-electric-pole', 'have small-electric-pole')
    assert routes in text
    bill = Counter()
    for stem in re.findall(r'paste (kw_rim_\w+|kw_westmill_anchor)\.fkp ', text):
        bill.update(e.name for e in read_layout(stem+'.fkp').entities.values())
    assert bill == Counter({'land-mine':4161,'roboport':86,'small-electric-pole':643}), bill
    print(file, 'verified. Perimeter and interior including shared quarry anchor', dict(bill))


if __name__ == '__main__':
    for name in ('kilnway.plan', 'kilnway-open.plan'):
        check(name)
