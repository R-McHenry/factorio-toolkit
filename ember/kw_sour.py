"""Direct sulfur feed for the blue science belt.

Run from ember. Use --check to verify the saved modules without rebuilding.
Replace the old sulfurPickup / sulfurDrop requester orders with plan().
"""
from collections import Counter, defaultdict
from pathlib import Path
import re
import sys

from fk.api import Catalog, read_layout
from spine_build import Parts

SUPPLY = 'kw_sour'
SIXTH = 'kw_sour_six'
STEP = {0:(0,-1), 4:(1,0), 8:(0,1), 12:(-1,0)}


def plan():
    return '''[
  # Keep the starter sulfur bin for the explosives requester.
  at 100m
  sulfurPickup: paste sb_sulfur_out.fkp @0,0 ghosts strict
]
[
  when done chemLane and done blast and done distill
  sulfurDrop: paste kw_sour.fkp @0,0 ghosts strict
]
[
  when done sulfurDrop and free oil-refinery >= 1
  sixthRefinery: paste kw_sour_six.fkp @0,0 ghosts strict
]'''


def build():
    p=Parts()

    def pair(x,y,i,j):
        assert (x==i or y==j) and 2<=abs(i-x)+abs(j-y)<=10
        a,b=('W','E') if x<i else ('N','S')
        p.put('pipe-to-ground',x,y,a)
        p.put('pipe-to-ground',i,j,b)

    # Continue the water line from the explosives plant. Cross the intake
    # and both frame fluids underground. The south mouth feeds water directly.
    for x in range(8,11): p.put('pipe',x,-36)
    p.put('pipe',10,-35)
    for x in range(11,212,11):
        pair(x,-35,min(x+10,211),-35)
    p.put('pipe',212,-35)
    for a,b in [(-34,-24),(-23,-13),(-12,-2),(-1,9),(10,20),(21,31),(32,37),(38,48)]:
        pair(212,a,212,b)

    # Extend the gas header past the spare refinery position. Cross the
    # crude header and the engine row, then follow the gap to the blue bay.
    for x in range(143,149):p.put('pipe',x,101)
    for a,b in [(149,151),(152,162),(163,173),(174,184),(185,195),(196,206),(207,212)]:
        pair(a,101,b,101)
    p.put('pipe',213,101)
    for a,b in [(48,58),(59,67),(68,78),(79,89),(90,100)]:
        pair(213,a,213,b)
    for x,y in [(213,47),(214,47),(214,48)]:
        p.put('pipe',x,y)
    p.put('chemical-plant',213,50,'N recipe=sulfur')
    p.save(SUPPLY,'''module Sulfur box (8,-36) (214,101) {
  site = Literal<file="kw_sour.ent"> @(0,0)
  port water: in water @(8,-36,w)
  port gas: in petroleum-gas @(143,101,w)
  port science: out sulfur @(212,51,w)
}
supply = Sulfur @(0,0)
''')

    p=Parts()
    p.put('oil-refinery',146,104,'N recipe=basic-oil-processing')
    p.save(SIXTH)


def check():
    cat=Catalog.load()
    source=Path('kilnway.plan').read_text()
    placements=set(re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)',source))
    plan_stems={n for n,_,_ in placements}
    supply='kw_flightpath_sour' if 'kw_flightpath_sour' in plan_stems else SUPPLY
    priority='kw_ignition_core' in plan_stems
    sixth='kw_ignition_reserve' if priority else SIXTH
    row='kw_ignition_basic' if priority else 'kw_refine'
    if priority:assert {row,sixth}<=plan_stems
    if supply in plan_stems:
        assert 'sb_sulfur_in' not in plan_stems and 'request @212,51' not in source
    # Permit evaluating the replacement even before the plan is edited.
    cells={}
    from fk.api import read_reading
    base=read_reading('history90_layout.json').layout
    ports={base.xy(e) for e in base.entities.values() if e.name=='roboport'}-{(-33,34),(-7,38)}
    assert {(33,41),(8,8)}<=ports
    live={}
    anchors=set()
    cost=Counter()
    fluids={}
    own=set()
    for stem,a,b in sorted(placements-{
        ('sb_sulfur_in','0','0'),(supply,'0','0'),(sixth,'0','0')
    })+[(supply,'0','0'),(sixth,'0','0')]:
        l=read_layout(stem+'.fkp')
        for e in l.entities.values():
            i,j=l.xy(e)
            x,y=i+int(a),j+int(b)
            if stem in (supply,sixth):
                cost[e.name]+=1
                own.add((x,y))
            for i,j in l.cells(cat,e):
                q=i+int(a),j+int(b)
                if stem in (supply,sixth):
                    assert q not in cells,(stem,q,cells.get(q))
                cells[q]=stem
            kind=e.name
            d=l.dir(e) or 0
            if kind=='roboport': ports.add((x,y))
            if kind=='small-electric-pole':anchors.add((x,y))
            live[x,y]=(kind,d)
            if cat.has_fluid_boxes(kind):
                fluids[x,y]=cat.fluid_boxes(kind,(x,y),d,recipe=dict(e.attrs).get('recipe'))
    # The starter line was observed full of water at this boundary.
    fluids[-9,-36]=cat.fluid_boxes('pipe',(-9,-36),0)
    assert live[8,-22]==('inserter',0) and live[8,-21][0]=='storage-chest'
    assert all(cells[x,-36]=='kw_ordnance_plant' for x in range(-8,8))
    assert cells[5,-37]=='kw_ordnance_plant' and cells[212,51]==supply
    assert live[211,51]==('inserter',4) and live[210,51]==('transport-belt',12)
    assert live[208,51]==('transport-belt',4) and live[209,51]==('transport-belt',8)
    assert cells[211,51]=='kw_petrol_lane'
    assert (212,52) in anchors and (143,104) in anchors
    assert cells[147,107]==row and cells[148,101]==supply

    # Use the game's connector facts for both sides of every fluid joint.
    # Identify individual fluid boxes so crossing a refinery cannot join two fluids.
    edges=defaultdict(set)
    mouths={}
    for xy,boxes in fluids.items():
        for box in boxes:
            for c in box.conns:
                mouths[c.tile,c.type,c.dir]=(xy,box.box),c
    for (q,kind,d),(node,c) in mouths.items():
        dx,dy=STEP[d]
        for k in range(1,(c.reach or 1)+1):
            other=mouths.get(((q[0]+dx*k,q[1]+dy*k),kind,(d+8)%16))
            if other:
                edges[node].add(other[0])
                break

    def system(x,y,fluid,skip=None):
        node=((x,y),next(box.box for box in fluids[x,y] if box.fluid==fluid))
        group={node}
        queue=[node]
        while queue:
            for other in edges[queue.pop()]:
                assert other in edges and any(t in group for t in edges[other])
                if other[0]!=skip and other not in group:
                    group.add(other)
                    queue.append(other)
        actual={box.fluid for xy,b in group for box in fluids[xy] if box.box==b and box.fluid}
        assert actual=={fluid},(fluid,actual)
        return {xy for xy,b in group}

    water=system(213,50,'water')
    gas=system(213,50,'petroleum-gas')
    crude=system(146,104,'crude-oil')
    assert {(-9,-36),(7,-36),(4,-39),(4,-45),(212,48)}<=water
    assert {(98,96),(102,96),(106,96),(116,100),(214,48)}<=gas
    assert {(x,104) for x in range(128 if priority else 116,147,6)}<=gas&crude
    assert {(147,107),(158,107),(159,99)}<=crude
    assert (own & set(fluids))<=water|gas|crude
    assert system(213,50,'petroleum-gas',skip=(146,104))==gas-{(146,104)}
    if priority or 'kw_flightpath_refine' in plan_stems:
        heavy=system(167,145,'heavy-oil')
        light=system(167,145,'light-oil')
        assert {(x,154) for x in (175,182,189)}<=gas&crude&water&heavy&light
        assert (167,145) in water and {(x,110) for x in (278,282,286)}<=water
        assert {(x,y) for x in (282,288) for y in (72,76,80,84,89,93)}<=light
        if priority:
            assert {(178,173),(185,173)}<=gas&crude&water&heavy&light
            assert {(x,135) for x in range(177,194,4)}<=light&water&gas
            assert {(166,135),(167,145)}<=light&water&heavy
            assert (197,141) in heavy
            assert (161,140) in heavy and (180,127) in light and (156,104) in crude
            print('Five advanced refineries, two heavy and five light crackers share the launch feed.')
        else:print('Three advanced refineries share water, crude, cracking and the launch feed.')
    print('Water reaches explosives and sulfur. All basic refineries share the crude header.')
    print('Petroleum reaches the tank, three plastic plants and the local sulfur plant.')

    relay={(8,8)}
    while True:
        add={p for p in ports-relay if any(max(abs(p[0]-x),abs(p[1]-y))<=50 for x,y in relay)}
        if not add:break
        relay|=add
    r=cat.entity('roboport')['construction_radius']
    for x,y in own:
        assert any(-r<=x-i<r and -r<=y-j<r for i,j in relay),('coverage',x,y)
    print('Construction reach and existing pickup, power and belt junction checked.')
    print(sum(cost.values()),'placements including the backup supply',cost)
    from foundry_numbers import bill
    materials=bill(cost)
    print(*(k+'='+str(round(materials[k],1)) for k in ('iron-plate','copper-plate','steel-plate')))


if __name__=='__main__':
    if '--check' not in sys.argv: build()
    check()
    if '--plan' in sys.argv: print(plan())
