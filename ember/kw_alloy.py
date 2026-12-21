"""Four low-density structure stacks in two self-contained FK bays.
Compile with python -B kw_alloy.py --build from ember, setting PYTHONPATH=C:/fk.
Only this site's files are regenerated. The main plan supplies two yellow copper
belts S at (310,-42) and (311,-42), and selects kw_alloy_resin for resinEast.
"""
from pathlib import Path
from collections import Counter, defaultdict
import argparse
import math
import re
from fk.api import Catalog, asks, elaborate, force, judge, rate_plan, read_layout, standing_layout
from make_kilnway import build
from spine_build import Parts


def columns():
    """Each 16-machine pair can run on one full copper belt with 6.25% idle."""
    p=Parts()
    for x in (0,14):
        p.col(x,0,26)
    p.col(7,4,27,'N')
    for x in (6,8):
        p.col(x,3,26,'N')
    p.row(6,6,2)
    p.row(8,8,2,'W')
    p.col(7,2,2,'N')
    # Leave (7,3) open. The mixed input stops before the output merge.
    p.pole(5,2)
    p.put('fast-inserter',7,1,'S connect_to_logistic_network=true '
          'logistic_condition=\'{"comparator":"<","constant":800,"first_signal":{"name":"low-density-structure","type":"item"}}\'')
    machines=[]
    sides=[[],[]]
    for side,center in enumerate((3,11)):
        sign=1 if side==0 else -1
        front='W' if side==0 else 'E'
        back='E' if side==0 else 'W'
        for i in range(8):
            y=5+3*i
            machine=f'press{8*side+i}'
            sides[side].append(machine)
            machines.append(f'{machine} = Assembler<entity=assembling-machine-2,recipe=low-density-structure> @({center},{y})')
            p.put('fast-inserter',center-2*sign,y,front)
            p.put('long-handed-inserter',center+2*sign,y-1,back)
            p.put('inserter',center+2*sign,y,front)
            for x in (center-2,center+2):
                p.pole(x,y+1)
    lines = ['lane = Literal<file="kw_alloy.ent"> @(0,0)',
             'port copperW: in copper-plate @(0,0,n)',
             'port copperE: in copper-plate @(14,0,n)',
             'port plastic, steel: in plastic-bar | steel-plate @(7,27,s)',
             'stock = Chest<entity=storage-chest> @(7,0)'] + machines
    for name,src,targets in [('west','copperW',sides[0]),('east','copperE',sides[1]),
                             ('resin','plastic',sum(sides,[])),('metal','steel',sum(sides,[]))]:
        lines.append(f'net {name}: {src} -> '+', '.join(m+'.feed' for m in targets))
    lines.append('net shells: '+', '.join(m+'.take' for m in sum(sides,[]))+' -> stock.fill')
    source='import Assembler, Chest from "machines.fk"\nmodule Alloy16 box (0,0) (14,27) {\n  '
    source+='\n  '.join(lines)+'\n}\n'
    Path('kw_alloy.ent').write_text('\n'.join(p.lines)+'\n',encoding='utf8')
    Path('kw_alloy.fk').write_text(source,encoding='utf8')
    build('kw_alloy_row')


def feeds():
    p=Parts()
    for line in Path('sb_resin.ent').read_text().splitlines():
        if line=='transport-belt 223,46 E':
            line='splitter 223,46 E'
        p.lines.append(line)
    p.save('kw_alloy_resin')
    p=Parts()
    def east(x,y,pairs):
        for n in range(x,x+6*pairs,6):
            p.put('underground-belt',n,y,'E ug=in')
            p.put('underground-belt',n+5,y,'E ug=out')
    def north(x,y,pairs):
        for n in range(y,y-6*pairs,-6):
            p.put('underground-belt',x,n,'N ug=in')
            p.put('underground-belt',x,n-5,'N ug=out')

    # Split each inbound copper belt between two 8-machine columns.
    for x,y,split in ((310,-40,291),(311,-38,307)):
        p.col(x,-41,y-1)
        p.row(split+1,x,y,'W')
        p.put('splitter',split,y,'W')
        p.row(split-14,split-1,y,'W')
        p.col(split-15,y,-37)
        p.col(split-1,y+1,-37)

    # Plastic from above, clearing the ore trunks at -4 and -2, and the
    # copper and steel feeds of the original workshop.
    p.col(224,43,45,'N')
    north(224,42,10)
    p.col(224,-19,-18,'N')
    p.row(224,224,-20)
    east(225,-20,8)
    p.row(273,274,-20)
    p.col(275,-20,-20)
    p.under(275,-19,-14)
    p.under(275,-13,-8)
    p.col(275,-7,-5)
    p.row(275,282,-4)

    # Preserve the end of the y66 steel lane. Sideload plastic opposite
    # steel onto the northbound trunk. Both bays draw both lanes.
    east(264,66,3)
    p.row(282,283,66)
    p.col(284,66,66,'N')
    north(284,65,11)
    p.col(284,-3,-1,'N')
    p.row(284,284,-4,'W')
    p.col(283,-5,-4,'N')
    p.put('splitter',284,-6,'N')
    p.col(283,-8,-7,'N')
    p.row(284,298,-7)
    p.col(299,-8,-7,'N')
    p.save('kw_alloy_feed')

    p=Parts()
    p.put('requester-chest',239,122)
    p.put('fast-inserter',238,122,'E')
    p.save('kw_alloy_return')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--build',action='store_true')
    args=ap.parse_args()
    force(research='none')
    if args.build:
        columns()
        feeds()
