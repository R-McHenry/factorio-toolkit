"""Give the west green circuit press first access to its half of the copper belt.

Run python -B kw_coppergreen.py from ember with PYTHONPATH=C:/fk.
The existing three-piece UpperCopper stamp moves past the cable press.
"""
from collections import Counter
from math import dist
from pathlib import Path
import re

from fk.api import Catalog, read_layout, read_reading
from fk.planner import plan as parser
from kw_masonry import terrain
from kw_westbelts import compile_site

OLD = """# The first copper split supplies both the south reserve and the science
# trunk. One yellow arm shifts up to about 50 plates/min back north.
[
  at 103m
  when done hatchery and done scienceCopper and done sideLanes
  upperCopper: paste kw_blueshift.fkp @0,0 ghosts strict
  wire @-53,8 small-electric-pole @-47,9 small-electric-pole copper
]
"""


def integrated(text):
    orders = Path('kw_coppergreen.plan').read_text()
    if orders in text:
        return text
    assert text.count(OLD) == 1, 'Expected one original copper tap'
    return text.replace(OLD, orders)


def check(file, cat, tap):
    original = Path(file).read_text()
    text = integrated(original)
    assert integrated(text) == text
    p = parser.parse(text)
    parser.check(p)
    parser.check_names(p)
    assert Counter(re.findall(r'paste (\S+\.fkp)', original)) == Counter(
        re.findall(r'paste (\S+\.fkp)', text))
    assert text.count('upperCopper: paste kw_blueshift.fkp @0,11 ghosts strict') == 1
    assert text.count('carry copper-plate 90 in @-52,14 --slot 0') == 1
    assert 'when built upperCopper\n  turn @-47,19 transport-belt E' in text
    cells = {}
    base = read_reading('history90_layout.json').layout
    ports = [base.xy(e) for e in base.entities.values() if e.name == 'roboport']

    def add(layout, dx=0, dy=0):
        for e in layout.entities.values():
            x, y = layout.xy(e)
            if not (-58 <= x+dx <= -8 and -30 <= y+dy <= 36):
                continue
            for i, j in layout.cells(cat, e):
                cells[i+dx, j+dy] = e.name, layout.dir(e) or 0, dict(e.attrs).get('recipe')
    add(base)
    for name, dx, dy, tail in re.findall(
            r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)', text):
        if name != 'kw_blueshift' and 'on platform' not in tail:
            add(read_layout(name+'.fkp'), int(dx), int(dy))

    _, blocked, _, chunks = terrain()
    for e in tap.entities.values():
        for x, y in tap.cells(cat, e):
            y += 11
            assert (x,y) not in cells and (x,y) not in blocked, (x,y)
            assert (x//32,y//32) in chunks
            assert any(-55 <= x-i < 55 and -55 <= y-j < 55 for i,j in ports)
    # The unloaded north-facing output ends on a bare tile until the turn.
    # Green circuits on y17 can never mix with copper.
    assert (-47,18) not in cells
    add(tap, 0, 11)
    assert cells[-53,19][0] == cells[-47,20][0] == 'small-electric-pole'
    assert dist((-53,19), (-47,20)) <= 7.5
    assert cells[-48,19][:2] == ('inserter',12)
    assert cells[-47,19][:2] == ('transport-belt',0)
    assert cells[-46,19][:2] == ('transport-belt',0)
    assert cells[-50,8][:2] == ('splitter',4)
    assert all(cells[-49,y][:2] == ('transport-belt',8) for y in range(8,20))
    assert all(cells[-50,y][:2] == ('inserter',4) for y in (13,14))
    assert cells[-52,14][2] == 'copper-cable'
    assert cells[-51,10][2] == 'electronic-circuit'
    assert cells[-44,33][0] == 'stone-furnace'
    assert all(cells[-46,y][:2] == ('transport-belt',0) for y in range(-27,20))
    assert all(cells[x,-28][:2] == ('transport-belt',4) for x in range(-46,-10))
    assert all(cells[x,7][:2] == ('transport-belt',4) for x in range(-49,-46))
    print(file, 'native plan, two press inputs, northern return and power checked. No extra ghosts.')


if __name__ == '__main__':
    cat = Catalog.load()
    tap = compile_site(cat, False, 'kw_blueshift')
    for file in ('kilnway-open.plan', 'kilnway.plan'):
        check(file, cat, tap)
