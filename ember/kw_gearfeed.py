"""Short starter iron branches for the existing gear press and crossing shops.

Run python kw_gearfeed.py to compile. --check additionally compares to the archived
kw_tap187 field reads, including the original belts and electric pole grid.
"""
from collections import Counter
import json
from pathlib import Path
import sys

from fk.api import Catalog, force, read_layout
from spine_build import Parts


def feeds():
    # Pickup and delivery on separate belts so both arms can work at once.
    # The two medium poles by the workshop cover the input arms already.
    p = Parts()
    for y,x in ((-7,0),(-8,1)):
        p.put('inserter',-6,y,'W')
        p.row(-5,x-1,y)
        p.col(x,y,-7)
        p.put('inserter',x,-6,'N')
    p.save('kw_gearfeed')

    # Take iron before the two fast belt-shop arms on row 68. Pass under
    # the belt bin, past the gear press, and sideload the existing return.
    q = Parts()
    q.put('inserter',11,62,'W')
    q.row(12,15,62)
    q.put('underground-belt',16,62,'E ug=in')
    q.put('underground-belt',18,62,'E ug=out')
    q.row(19,22,62)
    q.col(23,62,64)
    q.save('kw_crossfeed')

    # Rebuild the end of the coal/ore belt. The starting save has coal
    # packed in the ore lane under the last two furnace inputs.
    ore=Parts()
    ore.row(3,7,63)
    ore.save('kw_sortore')

    # Return the western furnace to the starter copper belt. The old chest
    # site is clear and the underground crosses the coal row and both poles.
    copper=Parts()
    copper.put('transport-belt',-42,27,'S')
    copper.under(-42,28,32)
    copper.save('kw_wireplate')

    # The inherited input arm stops at four AM1s even though its new output
    # arm allows 24. Match the two limits so builders can bank the surplus.
    arm=Parts()
    arm.put('inserter',23,30,'N connect_to_logistic_network=true '
            'logistic_condition=\'{"comparator":"<","constant":24,'
            '"first_signal":{"name":"assembling-machine-1","type":"item"}}\'')
    arm.save('kw_amfeed')


def check():
    cat = Catalog.load()
    # Validate each deliberate replacement separately from clear ground.
    original = json.loads(Path('sprout90.json').read_text())['entities']
    start = {(e['x'],e['y']):(e['name'],e['d']) for e in original}
    def placed(stem):
        layout=read_layout(stem+'.fkp')
        return {layout.xy(e):(e.name,layout.dir(e) or 0) for e in layout.entities.values()}
    ore = placed('kw_sortore')
    assert ore == {(x,63):start[x,63] for x in range(3,8)}
    assert placed('kw_amfeed') == {(23,30):start[23,30]}
    assert start[-42,27][0]=='storage-chest' and (-42,28) not in start
    assert start[-42,32]==start[-42,33]==('transport-belt',8)
    assert placed('kw_wireplate') == {(-42,27):('transport-belt',8),
                                       (-42,28):('underground-belt',8),
                                       (-42,32):('underground-belt',8)}
    new = {}
    for stem in ('kw_gearfeed','kw_crossfeed'):
        layout = read_layout(stem+'.fkp')
        for entity in layout.entities.values():
            for cell in layout.cells(cat,entity):
                assert cell not in new, cell
                new[cell] = entity.name
    print('New pieces',Counter(new.values()))
    with Path('../.game/ember/plays/kw_tap187.jsonl').open() as record:
        for line in record:
            if 'read ' not in line or 'seen' not in line:
                continue
            row = json.loads(line)
            minute = row['tick']/3600
            if minute > 112:
                break
            x1,y1,x2,y2 = map(int,row['words'].split()[1].split(','))
            visible = {c for c in new if x1 <= c[0] <= x2 and y1 <= c[1] <= y2}
            occupied, poles, site = {},set(),{}
            for key,r in row['result']['seen'].items():
                a,b,n = key.split('/')[-1].split(',')
                x,y,n = int(a),int(b),n.split('#')[0]
                if not (-16 <= x <= 32 and -15 <= y <= 72):
                    continue
                site[x,y] = n,r
                if n=='medium-electric-pole' and r['grid']==1:
                    poles.add((x,y))
                size = 3 if n.startswith('assembling-machine') else 2 if 'furnace' in n else 1
                for i in range(-(size//2),(size+1)//2):
                    for j in range(-(size//2),(size+1)//2):
                        occupied[x+i,y+j] = n
            for x,y in visible:
                assert (x,y) not in occupied, (minute,x,y,occupied.get((x,y)))
                if 'inserter' in new[x,y]:
                    assert any(max(abs(x-a),abs(y-b))<=3 for a,b in poles), (minute,x,y)
            print(f'{minute:.2f}m verified {len(visible)}/{len(new)} new tiles within read bounds')
            if (10,62) not in site:
                continue
            for pos in [(-7,-7),(-7,-8),(10,62),(23,65)]:
                name,r = site[pos]
                assert name=='transport-belt' and r['state']=='standing', pos
            lane = [site[x,57][1] for x in range(-1,10)] + [site[10,y][1] for y in range(57,68)]
            cargo = Counter()
            for r in lane:
                for _,item,amount in r['holds']:
                    cargo[item] += amount
            assert set(cargo)=={'iron-plate'},cargo
            print('Starter feeder contents',cargo)


if __name__=='__main__':
    force(research='none')
    feeds()
    if '--check' in sys.argv:
        check()
