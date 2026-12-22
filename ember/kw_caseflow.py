"""Build a stock-limited blank press on the western steel lane.

Run python -B kw_caseflow.py in ember with PYTHONPATH=C:/fk.
"""
from pathlib import Path
import json
import re
from fk.api import Catalog, read_layout, read_reading
from fk.planner import plan as parser
from kw_masonry import terrain
from kw_westbelts import compile_site

NAME = 'kw_caseflow'
ORDERS = """# The two belted blank presses can finish before their outlet arms.
# Collect directly so the first storage chests can unlock the other shops.
[
  at 98m
  when done caseShop and ghosts storage-chest >= 1
  carry steel-plate 24 in @-4,6
]
on boxShuttle repeat 75s when time >= 106m15s and done caseFeed and ghosts storage-chest >= 1 and have storage-chest < 6 and have steel-chest < 2 and finished @-23,53 >= 1 do carry steel-chest 3 out @-23,53
on crateShuttle repeat 75s when time >= 106m15s and done cratePress and ghosts storage-chest >= 1 and have storage-chest < 6 and have steel-chest < 2 and finished @-28,70 >= 1 do carry steel-chest 3 out @-28,70
# The machine shop shares its steel belt and return bin with a second blank press.
# Leave the early port orders alone and shut off at three network blanks.
[
  when time >= 106m and done machineFeed and made roboport >= 3
  westBlanks: paste kw_caseflow.fkp @0,0 ghosts strict
  wire @-68,48 small-electric-pole @-65,44 small-electric-pole copper
]
"""


def integrated(text):
    if ORDERS in text:
        return text
    assert text.count('cratePress: paste kw_boxstart_cases.fkp') == 1
    assert text.count('machineFeed: paste kw_machinefeed.fkp') == 1
    assert 'westBlanks:' not in text and text.count('\n)\nend ') == 1
    return text.replace('\n)\nend ', '\n' + ORDERS + '\n)\nend ')


def check(file, cat, base, tap):
    text = integrated(Path(file).read_text())
    assert integrated(text) == text
    p = parser.parse(text)
    parser.check(p)
    parser.check_names(p)
    cells = {}

    def add(layout, dx=0, dy=0):
        for e in layout.entities.values():
            x, y = layout.xy(e)
            if -79 <= x + dx <= 1 and -5 <= y + dy <= 77:
                for a, b in layout.cells(cat, e):
                    cells[a+dx, b+dy] = (e.name, layout.dir(e) or 0, dict(e.attrs))

    add(base)
    for stem, a, b, tail in re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)', text):
        if stem != NAME and 'on platform' not in tail:
            add(read_layout(stem+'.fkp'), int(a), int(b))
    _, blocked, _, chunks = terrain()
    for e in tap.entities.values():
        for x, y in tap.cells(cat, e):
            assert (x, y) not in cells, ((x, y), cells.get((x, y)))
            assert (x, y) not in blocked and (x//32, y//32) in chunks
    add(tap)
    assert cells[-56,41][0] == 'roboport'
    assert max(16, 17) < cat.entity('roboport')['logistic_radius']
    for pole in [(-68,48), (-65,44)]:
        assert cells[pole][0] == 'small-electric-pole'
    assert 2 < cat.entity('small-electric-pole')['supply_area_distance']
    assert cells[-66,43][:2] == ('transport-belt', 12)
    assert cells[-66,44][:2] == cells[-66,48][:2] == ('inserter', 0)
    attrs = cells[-66,44][2]
    assert attrs['use_filters'] == 'true' and json.loads(attrs['filters'])[0]['name'] == 'steel-plate'
    assert attrs['connect_to_logistic_network'] == 'true'
    cond = json.loads(attrs['logistic_condition'])
    assert cond['constant'] == 3 and cond['first_signal']['name'] == 'steel-chest' and cond['comparator'] == '<'
    assert cells[-65,46][2]['recipe'] == cells[-23,53][2]['recipe'] == 'steel-chest'
    assert cells[-66,49][:2] == ('transport-belt', 8)
    assert all(cells[x,50][:2] == ('transport-belt', 12) for x in range(-71, -65))
    assert all(cells[-72,y][:2] == ('transport-belt', 8) for y in (50, 51, 55, 56))
    assert cells[-72,53][:2] == ('long-handed-inserter', 0)
    assert cells[-72,57][:2] == ('inserter', 0) and cells[-72,58][0] == 'storage-chest'
    assert cells[-5,-1][0] == 'requester-chest'
    assert cells[-5,0][:2] == ('inserter', 0)
    for q in [(-5,0),(-4,4)]:
        attrs = cells[q][2]
        assert attrs['connect_to_logistic_network'] == 'true'
        cond = json.loads(attrs['logistic_condition'])
        assert cond['constant'] == 6 and cond['comparator'] == '<'
        assert cond['first_signal']['name'] == 'storage-chest'
    assert 'on caseStock' in text and 'and have storage-chest < 6 and have steel-plate >= 69' in text
    assert cells[-4,2][0] == 'assembling-machine-1'
    assert cells[-28,70][2]['recipe']=='steel-chest'
    assert 'steel-chest=2' in text
    for name,pt in [('boxShuttle','-23,53'),('crateShuttle','-28,70')]:
        order=next(line for line in text.splitlines() if line.startswith('on '+name+' '))
        assert 'made roboport' not in order
        assert order.endswith(f'and finished @{pt} >= 1 do carry steel-chest 3 out @{pt}')
    assert cat.recipe('storage-chest')['ingredients'][2]['name'] == 'steel-chest'
    assert 'recipe @-4,2 assembling-machine-1 storage-chest' in text
    print(file, 'checked western supply, cap and bin, starter press and final chest slot.')


if __name__ == '__main__':
    cat = Catalog.load()
    tap = compile_site(cat, False, NAME)
    base = read_reading('history90_layout.json').layout
    for file in ('kilnway-open.plan', 'kilnway.plan'):
        check(file, cat, base, tap)
