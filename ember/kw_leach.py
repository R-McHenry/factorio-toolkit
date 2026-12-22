"""Rebuild and verify the pressurized branch for the eastern uranium mine.

Run python -B kw_leach.py --build or omit --build for read-only checks.
Use --plan to print the three tracks replacing the former barrel delivery.
The cell shop takes one stack of iron directly at its assembler (443,56).
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys
from fk.api import Catalog, force, read_layout, technologies
from spine_build import Parts


MINE = 'kw_leach_mine'
LINE = 'kw_leach_line'
CELLS = 'kw_leach_cells'


def build():
    # Use relative FK modules. In particular no tank has to fill before
    # the new drills get their acid. The pump splits two fluid segments.
    p = Parts()
    p.put('pump', 0, 0, 'E')
    for x in range(2, 143, 11):
        p.put('pipe-to-ground', x, 0, 'W')
        p.put('pipe-to-ground', min(x+10,142), 0, 'E')
    p.put('pipe', 143, 0)
    for y in range(1, 33, 11):
        p.put('pipe-to-ground', 143, y, 'N')
        p.put('pipe-to-ground', 143, min(y+10,32), 'S')
    p.save(LINE, '''module EastAcid box (0,0) (143,32) {
  path = Literal<file="kw_leach_line.ent"> @(0,0)
  port input: in sulfuric-acid @(0,0,w)
  port manifold: out sulfuric-acid @(143,32,s)
  net acid: input -> manifold
}
line = EastAcid @(274,69)
''')
    p = Parts()
    drills=[(x,y) for x in range(5,18,3) for y in (36,40,44,48)]
    for x,y in drills:
        p.put('electric-mining-drill',x,y,'S' if y%8==4 else 'N')
    for y in (38,46):
        p.row(5,23,y)
    # Belts leave at x=441 to meet the existing centrifuges.
    p.col(24,0,46,'N')
    for y in range(36,49):
        for x in range(4 if y%4==0 else 1):
            p.put('pipe', x, y)
    p.save(MINE, '''module UraniumBank box (0,0) (24,49) {
  field = Literal<file="kw_leach_mine.ent"> @(0,0)
  port acid: in sulfuric-acid @cells (0,36)
  port ore: out uranium-ore @(24,0,n)
''' + '\n'.join(f'  port drill{i}: out uranium-ore @cells ({x},{y})'
                 for i,(x,y) in enumerate(drills)) + '\n  net extraction: ' + ', '.join(
                 f'drill{i}' for i in range(len(drills))) + ''' -> ore
}
mine = UraniumBank @(417,66)
''')
    # One delivery to the assembler covers ten crafts. No chest blank or
    # reagent input inserter is required while the mall consumes blanks.
    p = Parts()
    p.put('assembling-machine-2',0,3,'recipe=uranium-fuel-cell')
    p.put('inserter',0,5,'S')
    p.put('inserter',0,1,'S')
    p.put('storage-chest',0,0)
    p.put('inserter',2,6,'W filters=\'[{"index":1,"name":"uranium-238"}]\' use_filters=true')
    p.put('storage-chest',3,6)
    p.pole(2,5)
    p.pole(2,1)
    p.save(CELLS, '''module FuelCells box (-1,0) (3,6) {
  shop = Literal<file="kw_leach_cells.ent"> @(0,0)
  port fuel: out uranium-fuel-cell @cells (0,3)
  port store: in uranium-fuel-cell @cells (0,0)
  port excess: in uranium-238 @cells (2,6)
  port reserve: in uranium-238 @cells (3,6)
  net cells: fuel -> store
  net depleted: excess -> reserve
}
cells = FuelCells @(443,53)
''')


def orders():
    return """[
  when done eastClaim and research uranium-mining
  uranium: paste kw_leach_mine.fkp @0,0 ghosts strict
]
[
  when done eastClaim and done batteryLine and done processors and research fluid-handling
  uraniumAcid: paste kw_leach_line.fkp @0,0 ghosts strict
]
[
  # The pump press has an open engine inlet on the far side of the mall.
  when built midFluidHandling and have engine-unit >= 1 and have steel-plate >= 1 and have pipe >= 1
  carry engine-unit 1 in @364,176
  carry steel-plate 1 in @364,176
  carry pipe 1 in @364,176
]"""


def verify_fluids(cat, layouts):
    """Build both pressure segments from measured FK fluid box contacts."""
    normal, buried, neighbours = {}, {}, defaultdict(set)
    boxes = {}
    feed=('kw_framefeed','kw_chipacid','kw_processors','kw_propellant', LINE, MINE)
    oil=tuple(stem for stem in layouts if stem.startswith('kw_ignition_') or stem in ('kw_flightpath_hoses','kw_air12'))
    for name in feed+oil:
        lay = layouts[name]
        for entity in lay.entities.values():
            kind, pos = entity.name, lay.xy(entity)
            recipe = dict(entity.attrs).get('recipe')
            resource = 'uranium-ore' if kind == 'electric-mining-drill' else None
            for box in cat.fluid_boxes(kind,pos,lay.dir(entity),recipe=recipe,resource=resource):
                key = pos, box.box
                boxes[key] = (kind, box)
                for c in box.conns:
                    if c.type == 'underground':
                        buried[c.tile,c.dir] = key,c.reach
                    elif c.target:
                        normal[c.tile,c.target] = key
    for (src,dst),key in normal.items():
        if (dst,src) in normal:
            neighbours[key].add(normal[dst,src])
    for ((x,y),d),(key,reach) in buried.items():
        dx,dy = ((0,-1),(1,0),(0,1),(-1,0))[d//4]
        for steps in range(1,reach+1):
            partner = buried.get(((x+dx*steps,y+dy*steps),(d+8)%16))
            if partner:
                neighbours[key].add(partner[0])
                break
    def component(seed):
        result, todo = set(), [seed]
        while todo:
            k = todo.pop()
            if k not in result:
                result.add(k)
                todo.extend(neighbours[k])
        return result
    source = normal[(2,-23),(2,-22)]
    head = (274,69)
    assert boxes[head,1][1].production == 'input' and boxes[head,2][1].production == 'output'
    west, east = component(source), component((head,2))
    assert (head,1) in west and not east & west
    assert ((207,84),1) in west
    assert all(((270,y),1) in west for y in range(71,92,4))
    assert all(((x,y),1) in east for x in range(422,435,3) for y in range(102,115,4))
    if 'kw_ignition_core' in layouts:
        def circuit(pos,fluid):
            key=next(k for k,v in boxes.items() if k[0]==pos and v[1].fluid==fluid)
            group=component(key)
            assert not group.intersection(west|east)
            assert {boxes[t][1].fluid for t in group} <= {None,fluid}
            return {p for p,n in group}
        light=circuit((175,154),'light-oil')
        assert {(x,y) for x in (282,288) for y in (72,76,80,84,89,93)} <= light
        assert {(207,y) for y in range(130,146,3)} <= circuit((197,141),'lubricant')
        print('New lubricant and light-oil runs stay isolated from both acid segments.')
    for segment in (west,east):
        assert {boxes[k][1].fluid for k in segment} <= {None,'sulfuric-acid'}
        assert all(pos[0] != 285 for pos,_ in segment), 'Crossed into the propellant header'
        for axis in (0,1):
            points = [p[axis] for p,_ in segment]
            assert max(points)-min(points) < 320
    print('Starter acid to battery and all processors, then one pump to all 20 drills')


def verify_ore(layouts):
    """Walk every drill outlet to the six intakes, then the shared output."""
    items = {}
    for stem in (MINE,'kw_isotopes',CELLS):
        lay = layouts[stem]
        for e in lay.entities.values():
            pos=lay.xy(e)
            assert pos not in items
            items[pos]=(e.name,lay.dir(e) or 0,dict(e.attrs))
    def walk(start, target):
        seen=set()
        while start!=target:
            assert start not in seen,start
            seen.add(start)
            n,d,_=items[start]
            assert n=='transport-belt'
            dx,dy=((0,-1),(1,0),(0,1),(-1,0))[d//4]
            start=start[0]+dx,start[1]+dy
        return seen|{target}
    feed={(x,65) for x in range(421,442,4)}
    for (x,y),(n,d,attrs) in items.items():
        if n=='electric-mining-drill':
            assert d in (0,8)
            assert feed <= walk((x,y+2 if d==8 else y-2),(421,65))
        elif n=='centrifuge':
            assert attrs['recipe']=='uranium-processing'
            assert items[x,64][:2]==items[x,60][:2]==('inserter',8)
            assert (443,59) in walk((x,59),(444,59))
    assert items[443,58][:2]==items[443,54][:2]==('inserter',8)
    assert items[445,59][:2]==('inserter',12)
    assert json.loads(items[445,59][2]['filters'])[0]['name']=='uranium-238'
    assert items[443,53][0]==items[446,59][0]=='storage-chest'
    print('Ore to centrifuges and products to cell assembly, U-238 overflow filtered')


def check():
    cat = Catalog.load()
    layouts = {s:read_layout(s+'.fkp') for s in (
        'kw_framefeed','kw_chipacid','kw_processors','kw_propellant','kw_ridgeway',
        'kw_isotopes',CELLS,'sb_mid_fluid_handling','sb_mid_steel_processing',
        'sb_mid_uranium_processing','kw_cases_core', LINE, MINE)}
    source=Path('kilnway.plan').read_text(encoding='utf8')
    if 'kw_ignition_core.fkp' in source:
        for stem in ('kw_ignition_core','kw_ignition_basic','kw_ignition_reserve','kw_flightpath_hoses','kw_air12'):
            assert stem+'.fkp' in source
            layouts[stem]=read_layout(stem+'.fkp')
    verify_fluids(cat,layouts)
    # Compare all positions with the proven mine geometry except the old
    # barrel station, tank and its short inlet pipe.
    def positions(lay):
        return {(lay.xy(e),e.name,lay.dir(e) or 0) for e in lay.entities.values()}
    mine=positions(layouts[MINE])
    old=positions(read_layout('kw_pitchblende.fkp'))
    assert mine=={a for a in old if a[0][0]>=417 and a[0]!=(417,101)}
    assert Counter(n for _,n,_ in mine)=={'electric-mining-drill':20,'transport-belt':85,'pipe':25}
    assert Counter(n for _,n,_ in positions(layouts[LINE]))=={'pump':1,'pipe-to-ground':32,'pipe':1}
    old_cells=positions(read_layout('kw_cells.fkp'))
    assert positions(layouts[CELLS])==old_cells-{((445,56),'inserter',4),((446,56),'steel-chest',0)}
    verify_ore(layouts)
    # A placement stamp may overlap its own historical replacement in the
    # old plan. Check the actual alternatives separately.
    plan = Path('kilnway.plan').read_text(encoding='utf8')
    used, relays = {}, {(33,41)}
    for stem,u,v in re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)', plan):
        if stem in ('kw_pitchblende','kw_cells',LINE,MINE,CELLS,'kw_drive','kw_hub'):
            continue
        lay = read_layout(stem+'.fkp')
        for e in lay.entities.values():
            if e.name=='roboport' and stem!='kw_berth':
                x,y = lay.xy(e)
                relays.add((x+int(u),y+int(v)))
            for x,y in lay.cells(cat,e):
                used[x+int(u),y+int(v)]=stem
    linked={(33,41)}
    for _ in relays:
        linked.update(p for p in relays if any(max(abs(p[0]-x),abs(p[1]-y))<=50 for x,y in tuple(linked)))
    assert (423,78) in linked
    with Path('../.game/ember/plays/kw_switch124.jsonl').open(encoding='utf8') as rows:
        survey = [json.loads(json.loads(l)['changed']['lines'][0]) for l in rows
                  if 'kw_range.lua' in l and 'hostiles' in l][-1]
    wet=set(map(tuple,survey['wet']))
    ore={(x,y):amount for x,y,amount in survey['ore']}
    reach=cat.entity('roboport')
    def covered(x,y,k):
        r=reach[k]
        return any(-r<=x-i<r and -r<=y-j<r for i,j in linked)
    for stem in (LINE,MINE,CELLS):
        lay=layouts[stem]
        for e in lay.entities.values():
            for q in lay.cells(cat,e):
                x,y=q
                assert q not in used,(q,stem,used.get(q))
                assert q not in wet and not any(abs(x+.5-i)<2 and abs(y+.5-j)<2 for i,j in survey['cliffs'])
                assert covered(x,y,'construction_radius'),q
                used[q]=stem
            if e.name=='electric-mining-drill':
                x,y=lay.xy(e)
                assert sum(ore.get((x+i,y+j),0) for i in range(-2,3) for j in range(-2,3))>0
    for q in ((443,53),(446,59),(443,56),(364,176),(361,176),(337,166)):
        assert covered(*q,'logistic_radius'),q
    machines={lay.xy(e):dict(e.attrs)['recipe'] for lay in layouts.values()
              for e in lay.entities.values() if 'recipe' in dict(e.attrs)}
    assert machines[364,176]=='pump' and machines[334,166]=='centrifuge'
    assert machines[304,152]==machines[-4,6]=='steel-chest'
    assert machines[443,56]=='uranium-fuel-cell'
    assert ((272,70),'small-electric-pole',0) in positions(layouts['kw_processors'])
    assert cat.entity('small-electric-pole')['supply_area_distance']>=2
    tech=technologies()
    assert 'pump' in tech['fluid-handling'].unlocks
    assert tech['uranium-processing'].trigger=={'entities':['uranium-ore'],'type':'mine-entity'}
    assert 'centrifuge' in tech['uranium-processing'].unlocks
    assert 'uranium-fuel-cell' in tech['nuclear-power'].unlocks
    print('Clear terrain, ore coverage, construction reach without berth, pump power and recipe unlocks OK')


if __name__=='__main__':
    force(research='none')
    if '--build' in sys.argv:
        build()
    if '--plan' in sys.argv:
        print(orders())
    else:
        check()
