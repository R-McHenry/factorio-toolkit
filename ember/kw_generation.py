"""Steam and early thermal support. Run from ember with PYTHONPATH=C:/fk.

The pipe press starts by serving the bootstrap turbine bank. The other
four machines then build boilers and steam engines from iron and stone.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path
from math import dist
from fk.api import Catalog,read_layout,read_reading
from spine_build import Parts

PIPE='kw_generation_pipe'
SHOP='kw_generation_shop'


def workshop():
    p=Parts()
    p.put('assembling-machine-1',-34,-23,'recipe=pipe')
    p.put('inserter',-34,-21,'N')
    p.put('storage-chest',-34,-20,'bar=2')
    for x,y in [(-29,-16),(-36,-16),(-36,-20),(-36,-24)]:p.pole(x,y)
    p.save(PIPE)

    p=Parts()
    for x,y,item in [(-42,-23,'iron-gear-wheel'),(-38,-23,'steam-engine'),
                     (-38,-17,'stone-furnace'),(-34,-17,'boiler')]:
        p.put('assembling-machine-1',x,y,'recipe='+item)
    p.put('inserter',-40,-23,'W')
    p.put('inserter',-36,-23,'E')
    p.put('inserter',-38,-21,'N')
    p.put('storage-chest',-38,-20,'bar=2')
    p.put('inserter',-36,-17,'W')
    p.put('inserter',-34,-19,'N')
    p.put('inserter',-34,-15,'N')
    p.put('storage-chest',-34,-14,'bar=2')
    p.pole(-40,-24)
    p.save(SHOP)


def early():
    return '''[
  at 101m
  pipePress: paste kw_generation_pipe.fkp @0,0 ghosts strict
  wire @-24,-16 small-electric-pole @-29,-16 small-electric-pole copper
  carry iron-plate 90 in @-34,-23
  at 105m
  carry iron-plate 90 in @-34,-23
  # Recover the underground ends for both water and steam before the long fuel line.
  carry iron-plate 24 in @-10,12
  carry pipe 50 in @-10,12
  at 109m
  carry iron-plate 80 in @-34,-23
]
[
  # Leave the first local output for the thermal lines.
  when done pipePress
  at 114m
  steamShop: paste kw_crate_steam.fkp @0,0 ghosts strict
  wire @-36,-24 small-electric-pole @-40,-24 small-electric-pole copper
  carry stone 50 in @-38,-17
  carry iron-plate 96 in @-42,-23
  carry iron-plate 90 in @-38,-23
  carry iron-plate 90 in @-34,-23
  at 117m
  carry stone 50 in @-38,-17
  carry iron-plate 96 in @-42,-23
  carry iron-plate 90 in @-38,-23
  carry iron-plate 90 in @-34,-23
  at 120m
  carry iron-plate 96 in @-42,-23
  carry iron-plate 90 in @-38,-23
  carry iron-plate 90 in @-34,-23
  at 123m
  carry iron-plate 96 in @-42,-23
  carry iron-plate 90 in @-38,-23
  carry iron-plate 90 in @-34,-23
  at 126m
  carry iron-plate 96 in @-42,-23
  carry iron-plate 90 in @-38,-23
  carry iron-plate 90 in @-34,-23
  at 129m
  carry iron-plate 96 in @-42,-23
  carry iron-plate 90 in @-38,-23
  at 132m
  carry iron-plate 96 in @-42,-23
]'''


def site(cat):
    occupied={}
    l=read_reading('history90_layout.json').layout
    for e in l.entities.values():
        for p in l.cells(cat,e):occupied[p]=e.name
    text=Path('kilnway.plan').read_text()
    for stem,a,b in set(re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)',text)):
        if stem.startswith(('kw_generation_','kw_steamfeed_')) or stem=='kw_crate_steam':continue
        old=read_layout(stem+'.fkp')
        for e in old.entities.values():
            for x,y in old.cells(cat,e):occupied[x+int(a),y+int(b)]=stem
    return occupied


def check_shop():
    cat=Catalog.load()
    # kw_stores_ovens belongs to the replacement steam workshop,
    # checked separately with the rest of kw_steamfeed in kw_stores.
    occupied={q:n for q,n in site(cat).items() if n!='kw_stores_ovens'}
    assert occupied[-24,-16]=='small-electric-pole'
    poles={(-24,-16)}
    for s in (PIPE,SHOP):
        l=read_layout(s+'.fkp')
        for e in l.entities.values():
            for q in l.cells(cat,e):
                assert q not in occupied,(q,s,occupied.get(q))
                occupied[q]=s
            if e.name=='small-electric-pole':poles.add(l.xy(e))
            if e.name=='storage-chest':
                x,y=l.xy(e)
                assert -39<=x<11 and -48<=y<2
        for e in l.entities.values():
            if e.name=='small-electric-pole':continue
            assert any(max(abs(i-x),abs(j-y))<=2 for x,y in l.cells(cat,e)
                       for i,j in poles),(s,l.xy(e))
    print('Pipe and generator shops clear. Output bins inside the original robot network.')


COAL='kw_generation_coal'
FUEL='kw_generation_fuel'
LINE='kw_generation_line'
FIRST='kw_generation_first'
SECOND='kw_generation_second'
TAP=[(-17,-35),
     (-17,-34,-17,-24),
     (-17,-23,-17,-13),
     (-17,-12,-17,-3),
     (-17,-2,-17,8),
     (-17,9),
     (-17,10,-17,20),
     (-17,21,-17,27),
     (-17,28,-17,38),
     (-17,39,-17,47),
     (-17,48,-17,58),
     (-17,59),
     (-16,59,-8,59),
     (-7,59,3,59),
     (4,59,14,59),
     (15,59),
     (15,60,15,70),
     (15,71,15,81),
     (15,82)]
CENTRES=range(17,45,3)
TIES=[((45,51),(40,56)),((42,44),(40,47)),((42,44),(45,39)),
      ((60,44),(62,48)),((46,69),(45,75)),((46,81),(46,87))]


def generation():
    from dataclasses import replace
    from fk.api import write_layout
    # One tee preserves the five original drills and their plastic output.
    l=read_layout('sb_polyfeed.fkp')
    e=next(e for e in l.entities.values() if l.xy(e)==(56,71))
    assert e.name=='transport-belt' and l.dir(e)==8
    split=l.entity(e.key,'splitter',55,71,8,{})
    write_layout(replace(l.with_entities(add=[split],remove={e.key}),name=COAL),COAL+'.fkp')

    p=Parts()
    # The south face backs directly onto the power plant.
    for x in range(41,54,3):
        p.put('electric-mining-drill',x,63,'S')
    p.row(41,53,65)
    p.col(54,65,72)

    # Gather the remaining north and east edges on a common feeder.
    p.put('electric-mining-drill',39,49,'N')
    for x in (44,47):p.put('electric-mining-drill',x,42,'N')
    p.put('electric-mining-drill',56,44,'N')
    p.row(39,39,47,'W')
    p.put('underground-belt',38,47,'N ug=in')
    p.put('underground-belt',38,42,'N ug=out')
    p.col(38,41,41,'N')
    p.row(38,48,40)
    p.put('underground-belt',49,40,'E ug=in')
    p.put('underground-belt',54,40,'E ug=out')
    p.row(55,60,40)
    p.row(56,60,42)
    p.col(61,40,43)
    p.under(61,44,47)
    for y in range(48,58,3):
        p.put('electric-mining-drill',59,y,'E')
    p.col(61,48,58)
    p.under(61,59,63)
    p.col(61,64,66)
    p.row(61,61,67,'W')
    p.put('underground-belt',60,67,'W ug=in')
    p.put('underground-belt',55,67,'W ug=out')

    # Rebalance the mine and overflow from the plastic field into two lanes.
    p.col(55,72,72)
    p.put('splitter',54,73,'S')
    p.row(54,54,74,'W')
    p.col(53,74,75)
    p.row(53,53,76)
    p.col(55,74,75)
    p.row(55,55,76,'W')
    p.col(54,76,83)
    p.row(17,54,84,'W')
    for q in ((40,56),(40,59),(40,66),(46,66),(52,66),(46,69),
              (40,47),(45,39),(62,48),(62,54),(62,57)):
        p.pole(*q)
    p.save(FUEL)

    p=Parts()
    for row in TAP:
        if len(row)==2:p.put('pipe',*row)
        else:
            a,b,i,j=row
            assert 2<=abs(a-i)+abs(b-j)<=10
            p.put('pipe-to-ground',a,b,'W' if a<i else 'N')
            p.put('pipe-to-ground',i,j,'E' if a<i else 'S')
    for y in range(83,87):p.put('pipe',15,y)
    p.save(LINE)

    for north,label in [(True,FIRST),(False,SECOND)]:
        p=Parts()
        sign=-1 if north else 1
        for x in CENTRES:
            p.put('inserter',x,84+sign,'S' if north else 'N')
            p.put('boiler',x,84+2*sign,'N' if north else 'S')
            for i in (6,12):p.put('steam-engine',x,84+sign*i)
            p.put('pipe',x,84+9*sign)
        # One pipe in the gap lets each pole power engines on both sides.
        for x in (18,24,30,36,42,45):
            p.pole(x,84+9*sign)
            if north:p.pole(x,83)
        p.pole(46,84+3*sign)
        p.save(label)


def plant():
    return '''[
  # Reserve steam hardware before the eastbound plastic and acid mains.
  when done turbines
  at 118m
  steamWater: paste kw_generation_line.fkp @0,0 ghosts strict
  carry iron-plate 32 in @-10,12
  carry pipe 80 in @-10,12
  at 121m
  carry pipe 80 in @-10,12
  carry iron-plate 40 in @-10,12
]
[
  when done bridge and done steamShop
  at 117m
  boilerFuel: paste kw_generation_fuel.fkp @0,0 ghosts strict
  wire @45,51 medium-electric-pole @40,56 small-electric-pole copper
  wire @42,44 medium-electric-pole @40,47 small-electric-pole copper
  wire @42,44 medium-electric-pole @45,39 small-electric-pole copper
  wire @60,44 small-electric-pole @62,48 small-electric-pole copper
  steamOne: paste kw_generation_first.fkp @0,0 ghosts strict
  wire @46,69 small-electric-pole @45,75 small-electric-pole copper
]
[
  when done steamOne and done steamWater
  at 126m
  steamTwo: paste kw_generation_second.fkp @0,0 ghosts strict
  wire @46,81 small-electric-pole @46,87 small-electric-pole copper
]'''


def check_plant():
    cat=Catalog.load()
    occupied=site(cat)
    poles={a for a,b in TIES[:4]}
    links=list(TIES)
    water={}
    arms=[]
    belts={}
    coverage=set()
    raw=next(r for r in Path('ember2survey.txt').read_text().splitlines() if r.startswith('resource coal '))
    fuel={(int(x),int(y)):int(n) for x,y,n in re.findall(r'(-?\d+),(-?\d+)=(\d+)',raw)}
    total=Counter()
    for stem in (COAL,FUEL,LINE,FIRST,SECOND):
        l=read_layout(stem+'.fkp')
        for e in l.entities.values():
            x,y=l.xy(e)
            d=l.dir(e) or 0
            if stem!=COAL:total[e.name]+=1
            for p in l.cells(cat,e):
                if stem==COAL and occupied.get(p)=='sb_polyfeed':
                    del occupied[p]
                assert p not in occupied,(p,stem,e.name,occupied.get(p))
                occupied[p]=stem
                if e.name in ('transport-belt','underground-belt','splitter'):
                    belts[p]=e.name,d,dict(e.attrs).get('ug')
            if e.name=='small-electric-pole':poles.add((x,y))
            if e.name in ('steam-engine','inserter','electric-mining-drill'):
                arms.append((e.name,(x,y),l.cells(cat,e)))
            if e.name=='electric-mining-drill':
                area={(i,j)for i in range(x-2,x+3)for j in range(y-2,y+3)}&fuel.keys()
                assert area,(x,y)
                coverage|=area
            if cat.has_fluid_boxes(e.name):
                water[x,y]=cat.fluid_boxes(e.name,(x,y),d)
        for w in l.wires:
            if w.colour=='copper':links.append((l.xy(l.entities[w.a]),l.xy(l.entities[w.b])))
    print('New equipment',total,'coal under 18 drills',sum(fuel[q]for q in coverage))
    live={a for a,b in TIES[:4]}
    assert occupied[54,44]=='kw_firstmill_bridge'
    live.update([(54,44),(45,51),(87,83)])
    links.extend([((45,51),(43,56)),((87,83),(87,90))])
    for _ in links:
        for a,b in links:
            assert dist(a,b)<=7.5
            if a in live or b in live: live.update((a,b))
    assert poles<=live,poles-live
    for name,q,foot in arms:
        assert any(max(abs(x-i),abs(y-j))<=2 for x,y in foot for i,j in live),(name,q)
    print('All engine, arm and drill pole connections checked.')
    step={0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}
    # Include projected tubes on the starter for direction-sensitive pairing.
    def collect(l,a,b):
        for e in l.entities.values():
            if e.name not in ('pipe','pipe-to-ground','offshore-pump'):continue
            x,y=l.xy(e)
            q=x+a,y+b
            water[q]=cat.fluid_boxes(e.name,q,l.dir(e) or 0)
    collect(read_reading('history90_layout.json').layout,0,0)
    for s,a,b in set(re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)',Path('kilnway.plan').read_text())):
        if s.startswith('kw_generation_'):continue
        collect(read_layout(s+'.fkp'),int(a),int(b))
    mouths={}
    graph={}
    for xy,boxes in water.items():
        for box in boxes:
            for c in box.conns:mouths[c.tile,c.type,c.dir]=((xy,box.box),c)
    for (q,k,d),(node,c) in mouths.items():
        dx,dy=step[d]
        for j in range(1,(c.reach or 1)+1):
            other=mouths.get(((q[0]+j*dx,q[1]+j*dy),k,(d+8)%16))
            if other:
                graph.setdefault(node,set()).add(other[0])
                break
    def connected(start):
        found={start}
        queue=[start]
        while queue:
            p=queue.pop()
            for q in graph.get(p,()):
                assert p in graph[q]
                if q not in found:
                    queue.append(q)
                    found.add(q)
        return found
    source=connected(((-27,-37),1))
    for sign in (-1,1):
        for x in CENTRES:
            boiler=x,84+sign*2
            assert (boiler,1) in source,('water',boiler)
            steam=connected((boiler,2))
            assert {(boiler,2),((x,84+sign*6),1),((x,84+sign*12),1),
                    ((x,84+sign*9),1)}==steam,('steam',boiler,steam)
    print('Water reaches every boiler. All 20 steam circuits reach both engines.')

    def walk(start,goal):
        p=start
        seen=set()
        while p!=goal:
            assert p in belts and p not in seen,(p,goal)
            seen.add(p)
            name,d,end=belts[p]
            dx,dy=step[d]
            if end=='in':
                peer=next(((p[0]+i*dx,p[1]+i*dy) for i in range(2,6)
                           if belts.get((p[0]+i*dx,p[1]+i*dy))==(name,d,'out')),None)
                assert peer,('unpaired tunnel',p)
                p=peer
            else:p=p[0]+dx,p[1]+dy
        return seen|{goal}
    for name,(x,y),_ in arms:
        if name!='electric-mining-drill': continue
        l=read_layout(COAL+'.fkp' if y==58 else FUEL+'.fkp')
        d=next(l.dir(e) or 0 for e in l.entities.values() if l.xy(e)==(x,y))
        dx,dy=step[d]
        start=x+dx*2,y+dy*2
        if y==58:
            walk(start,(56,71))
        else:
            walk(start,(54,73))
    assert belts[56,71]==belts[55,71]==('splitter',8,None)
    walk((55,71),(55,73))
    walk((56,71),(95,99))
    for x in (54,55):walk((x,73),(54,76))
    fuelpath=walk((54,76),(17,84))
    assert {(x,84) for x in CENTRES}<=fuelpath
    print('Both power banks and the plastic reserve have uninterrupted fuel routes.')



if __name__=='__main__':
    if '--check' not in sys.argv:
        workshop()
        generation()
    check_shop()
    check_plant()
    if '--plan' in sys.argv: print(early(),plant(),sep='\n')

# Shared stores
