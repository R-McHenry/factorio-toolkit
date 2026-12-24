"""One starter assembler for southeast oil equipment, using the existing bin.

Run python -B kw_ignition_kit.py to check source, order costs, standing map
and both campaign geometries. integrated(text) replaces the single former
remote charge block. It leaves the field's pumpjack press on its normal cap.
"""
from pathlib import Path
import re
import sys
from fk.api import Catalog, asks, elaborate, force, judge, read_layout, read_reading, standing_layout, write_layout
from fk.layout.text import dumps
from fk.planner import plan as parser
from kw_masonry import terrain

STEM='kw_ignition_kit'
NAME='@31,32'
OLD='# Two pumps are already in stock.'
CAT=Catalog.load()


def module():
    force(research='none')
    project=elaborate(STEM+'.fk')
    layout=standing_layout(project)
    table=asks(project)
    result=judge(project,layout,table)
    assert result.verdict.complete
    assert not [f for f in (*project.findings,*table.findings,*result.findings) if not f.warning]
    return layout


def orders():
    entries=[]
    def charge(recipe,count):
        for i,item in enumerate(CAT.recipe(recipe)['ingredients']):
            entries.append(f"  carry {item['name']} {count*item['amount']} in {NAME} --slot {i}")
    def recipe(product):
        entries.append(f'  recipe {NAME} assembling-machine-1 {product}')
    entries.extend(['# Oil equipment feeds the standing storage chest beside the drill press.',
                    '[','  at 96m',f'  oilKit: paste {STEM}.fkp @0,0 ghosts strict',
                    '  when built oilKit'])
    charge('chemical-plant',2)
    entries.extend(['  when finished @31,32 >= 2','  at 112m','  at +5s',
                    '  # Add five pumpjacks to the two already available.'])
    recipe('pumpjack')
    charge('pumpjack',5)
    entries.extend(['  when made pumpjack >= 10','  at +5s'])
    recipe('storage-tank')
    charge('storage-tank',4)
    entries.extend(['  # Three tanks by minute 96, then three priority controls and the gas buffer.',
                    '  when made storage-tank >= 7','  at +10s',
                    '  changeover: recipe @31,32 assembling-machine-1 oil-refinery',
                    '  # Two older refineries predate the nine needed at this field.'])
    for i in (2,5,8):
        if i>2:entries.append(f'  when made oil-refinery >= {i}')
        charge('oil-refinery',3)
    # Surface orders use 24 chemical plants. Two here, two at the
    # explosive plant and five in the turret shop leave fifteen to issue.
    entries.extend(['  when made oil-refinery >= 11','  at +5s',
                    '  # Include two more plants for local sulfur and acid alongside the capped oil mall.'])
    recipe('chemical-plant')
    charge('chemical-plant',15)
    entries.append(']')
    return '\n'.join(entries)+'\n'


def integrated(plan):
    if STEM+'.fkp' in plan:return plan
    a=plan.index(OLD)
    b=plan.index('\n]',a)+3
    return plan[:a]+orders()+plan[b:]


def check_bill(plan):
    assert plan.count(orders())==1
    assert 'carry steel-plate 25 in @189,88' not in plan
    indices={k:0 for k in ('chemical-plant','pumpjack','storage-tank','oil-refinery')}
    current='chemical-plant'
    for line in orders().splitlines():
        if 'recipe @31,32' in line:
            current=line.split()[-1]
        if not 'carry ' in line:continue
        m=re.fullmatch(r'  carry ([-\w]+) (\d+) in @31,32 --slot (\d+)',line)
        assert m,line
        name,num,i=m.groups()
        req=CAT.recipe(current)['ingredients'][int(i)]
        assert name==req['name']
        count={'chemical-plant':15 if indices['oil-refinery'] else 2,'pumpjack':5,'storage-tank':4,'oil-refinery':3}[current]
        assert int(num)==req['amount']*count
        if i=='0':indices[current]+=count
    assert indices=={'chemical-plant':17,'pumpjack':5,'storage-tank':4,'oil-refinery':9}
    assert '  when made storage-tank >= 7' in orders()
    assert '  when made oil-refinery >= 11' in orders()
    assert '  when made oil-refinery >= 5' in orders() and '  when made oil-refinery >= 8' in orders()


def check(build=False):
    expected=module()
    if build:
        write_layout(expected,STEM+'.fkp',catalog=CAT)
    assert dumps(expected,CAT)==Path(STEM+'.fkp').read_text()
    assert orders()==Path(STEM+'.plan').read_text()
    layout=read_layout(STEM+'.fkp')
    local={layout.xy(e):e for e in layout.entities.values()}
    assert local[31,32].name=='assembling-machine-1'
    assert local[31,30].name=='inserter' and layout.dir(local[31,30])==8
    assert dict(local[31,32].attrs)['recipe']=='chemical-plant'
    cells={q for e in layout.entities.values() for q in layout.cells(CAT,e)}
    assert (31,31) in cells and len(cells)==10
    original=read_reading('history90_layout.json').layout
    at={original.xy(e):e for e in original.entities.values()}
    assert at[31,29].name=='storage-chest' and 'bar' not in dict(at[31,29].attrs)
    assert at[30,30].name=='small-electric-pole'
    assert all(max(abs(x-30),abs(y-30))<=2 for x,y in local)
    assert at[8,8].name=='roboport'
    assert CAT.entity('roboport')['logistic_radius']>=25
    assert all(max(abs(x-8),abs(y-8))<25 for x,y in [*local,(31,29)])
    _,blocked,_,chunks=terrain()
    assert not cells&blocked
    for p in cells:assert (p[0]//32,p[1]//32) in chunks
    for f in ('kilnway.plan','kilnway-open.plan'):
        plan=integrated(Path(f).read_text())
        check_bill(plan)
        parsed=parser.parse(plan)
        parser.check(parsed)
        parser.check_names(parsed)
        for stem,i,j in [('base',0,0)]+re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)',plan):
            if stem==STEM:continue
            other=original if stem=='base' else read_layout(stem+'.fkp')
            for e in other.entities.values():
                x,y=other.xy(e)
                if not 24<=x+int(i)<=38 or not 24<=y+int(j)<=39:continue
                for a,b in other.cells(CAT,e):
                    assert (a+int(i),b+int(j)) not in cells,(stem,e)
        for rect in re.findall(r'decon (-?\d+),(-?\d+),(-?\d+),(-?\d+)',plan):
            a,b,c,d=map(int,rect)
            assert not any(a<=x<=c and b<=y<=d for x,y in cells|{(30,30),(31,29)})
    print('One AM1, one arm, existing pole and storage. Both campaign geometries, schedules and charges checked.')


if __name__=='__main__':
    check('--build' in sys.argv)
