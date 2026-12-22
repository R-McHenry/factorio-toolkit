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


def loads(split=False):
    cat=Catalog.load()
    layout=read_layout('kw_stores_shop.fkp')
    products=Counter()
    totals=Counter()
    lines=['# Send one starter kit when the main workshop has a place to receive it.',
           '[','  when done shop']
    lab=['[','  when done labLine']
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
            group=lab if split and recipe=='lab' else lines
            group.append(f'  carry {item} {count} in @{x},{y} --slot {slot}')
    assert products==Counter(KIT.keys())+Counter({'iron-gear-wheel':1}),products
    assert totals=={'iron-plate':216,'copper-plate':65,'iron-gear-wheel':90,
                    'electronic-circuit':58,'transport-belt':26,'steel-plate':6},totals
    if split:
        assert len(lab)==5
        lines[1:1]=[*lab,']']
    return '\n'.join([*lines,']'])+'\n'


def verify():
    for name in ('kilnway-open.plan','kilnway.plan'):
        text=Path(name).read_text()
        split=name=='kilnway-open.plan'
        block=loads(split)
        assert text.count(block)==1
        shop='kw_supply_shop' if split else 'kw_stores_shop'
        assert text.count(f'  shop: paste {shop}.fkp')==1
        if split:
            assert text.count('  labLine: paste kw_supply_labline.fkp')==1
            # The lab line also contains its own subassembly machines.
            # Match the original kit recipients by both address and recipe.
            for part,delayed in ((shop,False),('kw_supply_labline',True)):
                layout=read_layout(part+'.fkp')
                actual={layout.xy(e):dict(e.attrs)['recipe'] for e in layout.entities.values()
                        if e.name.startswith('assembling-machine-')}
                source=read_layout('kw_stores_shop.fkp')
                for e in source.entities.values():
                    if not e.name.startswith('assembling-machine-'):continue
                    recipe=dict(e.attrs)['recipe']
                    assert (actual.get(source.xy(e))==recipe)==((recipe=='lab')==delayed)
        other=text.replace(block,'')
        for point in set(re.findall(r'in (@[^ ]+) --slot',block)):
            assert not re.search(r'carry \S+ \d+ in '+point+r'\b',other),point
        parsed=parser.parse(text)
        parser.check(parsed)
        parser.check_names(parsed)
        print(name,'one workshop order,',block.count('  carry '),'separate ingredient slots')


if __name__=='__main__':
    verify()
