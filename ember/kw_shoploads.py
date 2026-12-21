"""One delivery per ingredient for the main mall. Run from ember with PYTHONPATH=C:/fk."""
from collections import Counter
from pathlib import Path
import re

from fk.api import Catalog, read_layout
from fk.planner import plan as parser

# Kits follow each recipe's input order. Missing ingredients come from local belts.
# Only the first few cycles need a delivery while the three local presses fill up.
KIT = {
    'copper-cable': (65,),
    'electronic-circuit': (42,),
    'iron-gear-wheel': (32,),
    'transport-belt': (12, 12),
    'electric-mining-drill': (20, 12, 6),
    'inserter': (12, 12, 12),
    'assembling-machine-1': (36, 20, 12),
    'assembling-machine-2': (6, 10, 6),
    'lab': (24, 12, 8),
    'splitter': (10, 10, 8),
    'underground-belt': (20, 10),
}


def loads():
    cat=Catalog.load()
    layout=read_layout('kw_stores_shop.fkp')
    products=Counter()
    totals=Counter()
    lines=['# Send one starter kit when the main workshop has a place to receive it.',
           '[','  when done shop']
    for e in layout.entities.values():
        if not e.name.startswith('assembling-machine-'):
            continue
        recipe=dict(e.attrs)['recipe']
        products[recipe]+=1
        x,y=layout.xy(e)
        inputs=cat.recipe(recipe)['ingredients']
        assert len(KIT[recipe])<=len(inputs)
        for slot,count in enumerate(KIT[recipe]):
            item=inputs[slot]['name']
            totals[item]+=count
            lines.append(f'  carry {item} {count} in @{x},{y} --slot {slot}')
    assert products==Counter(KIT.keys())+Counter({'iron-gear-wheel':1}),products
    assert totals=={'iron-plate':216,'copper-plate':65,'iron-gear-wheel':90,
                    'electronic-circuit':58,'transport-belt':26,'steel-plate':6},totals
    return '\n'.join([*lines,']'])+'\n'


def verify():
    block=loads()
    for name in ('kilnway-open.plan','kilnway.plan'):
        text=Path(name).read_text()
        assert text.count(block)==1
        assert text.count('  shop: paste kw_stores_shop.fkp')==1
        other=text.replace(block,'')
        for point in set(re.findall(r'in (@[^ ]+) --slot',block)):
            assert not re.search(r'carry \S+ \d+ in '+point+r'\b',other),point
        parsed=parser.parse(text)
        parser.check(parsed)
        parser.check_names(parsed)
        print(name,'one workshop order,',block.count('  carry '),'separate ingredient slots')


if __name__=='__main__':
    verify()
