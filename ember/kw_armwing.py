"""Belted arm workshop at the western end of the metal bus.

Compile with python -B kw_armwing.py. --test runs a separate supplied Oracle.
Install kw_armwing when sb_head is ordered. Attach (93,68) to (87,68).
The two extensions depend on bulk-inserter and stack-inserter respectively.
"""
from collections import Counter
import json
import math
from pathlib import Path
import sys
from unittest.mock import patch

from fk.api import Catalog, Oracle, force, read_layout
from spine_build import Parts


# Coordinates below are local to the end of the iron drop at world (99,60).
ORIGIN = 99, 60
SHOP_PORT = (88,97)
BINS = {13: ('long-handed-inserter',60), 17: ('inserter',120),
        21: ('fast-inserter',120), 25: ('bulk-inserter',12), 29: ('stack-inserter',8)}
STEMS = ('kw_armwing','kw_armwing_bulk','kw_armwing_stack')


def stock(y):
    item,limit = BINS[y]
    c = dict(comparator='<',constant=limit,first_signal=dict(name=item,type='item'))
    return " connect_to_logistic_network=true logistic_condition='" + json.dumps(c,separators=(',',':')) + "'"


def build():
    def machine(x,y,item):
        p.put('assembling-machine-1',x,y,'recipe='+item)

    def bench(y):
        item,_ = BINS[y]
        machine(-4,y,item)
        # Ordinary arms enter the long and fast machines directly. Their own
        # bin may fill up without stopping either upgrade.
        if y != 17:
            # Intermediates must reach bulk and stack even with full stock bins.
            feed = 'S'+stock(y) if y==13 else 'N'
            p.put('inserter',-4,y+2 if y==13 else y-2,feed)
        if y<=21:
            p.put('long-handed-inserter',-2,y-1,'E'+stock(y) if y==13 else 'E')
        if y<=25:
            p.put('inserter',-2,y,'E')
        p.put('inserter',-6,y,'E'+stock(y))
        p.put('storage-chest',-7,y)
        p.pole(-6,y+1)
        if y<=25:
            p.pole(-2,y+1)

    def save(stem,box):
        source = (f'module ArmShop box {box} {{\n'
                  f'  line = Literal<file="{stem}.ent"> @(0,0)\n'
                  '}\n'
                  f'arm = ArmShop @({ORIGIN[0]},{ORIGIN[1]})\n')
        p.save(stem,source)

    p = Parts()
    # Leave both through belts in place. The two iron taps are deliberately
    # ordinary arms. Upgrade only after the second smelting stack supplies ore.
    for x in (-1,0):
        p.put('inserter',x,1,'N')
    p.row(-1,-1,2)
    p.col(0,2,9)
    p.under(0,10,12)
    p.col(0,13,28)    # Southbound iron continuation for red and blue belts.
    p.put('inserter',6,4,'N')
    p.col(6,5,6)
    # One machine per intermediate. Put gears and green circuits on opposite
    # sides of a single belt. The underground pair carries iron under the join.
    machine(-4,5,'iron-gear-wheel')
    p.put('long-handed-inserter',-2,4,'E')
    p.put('inserter',-4,7,'N')
    p.row(-4,-2,8)
    p.col(-1,7,21)
    machine(3,6,'copper-cable')
    p.put('inserter',5,6,'E')
    for x in (3,4):
        p.put('inserter',x,8,'N')
    machine(3,10,'electronic-circuit')
    p.put('inserter',1,9,'W')
    p.put('inserter',1,11,'E')
    p.row(0,0,11,'W')
    for xy in [(-6,8),(-2,6),(-2,2),(4,4),(2,8),(2,12)]:
        p.pole(*xy)
    for y in (13,17,21):
        bench(y)
    save(STEMS[0],'(-7,1) (6,28)')

    # A batch of red circuits can be delivered to (95,85) directly, before
    # requester chests are researched. Other inputs stay entirely local.
    p = Parts()
    p.col(-1,22,25)
    bench(25)
    save(STEMS[1],'(-7,22) (-1,26)')

    # Gleba extension. Feed a requester with jelly, processors and fiber.
    # Remove spoiled jelly from that chest even when the machine has stopped.
    p = Parts()
    bench(29)
    p.put('requester-chest',-7,28)
    p.put('inserter',-6,28,'W')
    p.put('inserter',-8,28,'E use_filters=true filters=\'[{"index":1,"name":"spoilage"}]\'')
    p.put('active-provider-chest',-9,28)
    save(STEMS[2],'(-9,27) (-3,30)')


def check():
    from spine_check import verify
    cat = Catalog.load()
    old = {}
    for stem,kind,pos,direction,attrs,cells in verify(expansion=True):
        for q in cells:
            old[q] = (stem,kind,direction)
    for q in [(98,60),(99,60),(105,63)]:
        assert old[q]==('sb_head','transport-belt',4), (q,old[q])
    assert old[87,68][1]=='small-electric-pole' and old[SHOP_PORT][1]=='roboport'
    tech = json.loads(Path('../fk/facts/data/research.json').read_text())['technologies']
    for y in (21,25,29):
        recipe = BINS[y][0]
        assert recipe in tech[recipe]['unlocks']
    links = [((87,68),(93,68)), ((93,82),(93,86)), ((93,86),(93,90))]
    layouts = [read_layout(stem+'.fkp') for stem in STEMS]
    poles = set()
    loads = []
    for stem,l in zip(STEMS,layouts):
        for e in l.entities.values():
            pos = l.xy(e)
            footprint = l.cells(cat,e)
            for q in footprint:
                assert q not in old, (stem,pos,q,old.get(q))
                old[q] = (stem,e.name,l.dir(e))
            if e.name=='small-electric-pole':
                poles.add(pos)
            if 'inserter' in e.name or 'assembling-machine' in e.name:
                loads.append((pos,footprint))
            if e.name.endswith('chest') or 'logistic_condition' in dict(e.attrs):
                x,y = pos
                assert -25<=x-SHOP_PORT[0]<25 and -25<=y-SHOP_PORT[1]<25, pos
        links.extend((l.xy(l.entities[w.a]),l.xy(l.entities[w.b])) for w in l.wires if w.colour=='copper')
        print(stem,len(l.entities),Counter(e.name for e in l.entities.values()))
    live = {(87,68)}
    assert old[99,88][1:]==('transport-belt',8)
    for _ in poles:
        for a,b in links:
            assert math.dist(a,b)<=7.5 and {a,b}<=poles|live, (a,b)
            if a in live or b in live:
                live.update((a,b))
    assert not poles-live, poles-live
    for pos,cells in loads:
        assert any(max(abs(i-x),abs(j-y))<=2 for i,j in live for x,y in cells), pos
    return layouts


def test(layouts, early=False):
    """Use real logistic stock limits and supply the same points as sb_head."""
    l = layouts[0]
    extra = []
    def put(n,x,y,d=None,attrs=()):
        extra.append(l.entity(f'lab{x}_{y}',n,x,y,d,attrs))
    for addon in layouts[1:]:
        for e in addon.entities.values():
            put(e.name,*addon.xy(e),addon.dir(e),e.attrs)
    if early:
        put('roboport',77,58)
        put('small-electric-pole',80,58)
    else:
        put('roboport',*SHOP_PORT)
        put('small-electric-pole',91,95)
    for y,x in [(60,92),(63,105)]:
        for b in range(x,x+8):
            put('transport-belt',b,y,4)
        put('steel-chest',x-2,y)
        put('fast-inserter',x-1,y,12)
        put('small-electric-pole',x-1,y-1)
    l=l.with_entities(add=extra)
    with Oracle(research='none') as o:
        with patch('fk.oracle.oracle.LOGISTIC_CHESTS',frozenset()):
            o.paste(l)
        s = "local s=game.get_surface('oracle')\n"
        o._send(s+"""s.find_entity('steel-chest',{90.5,60.5}).insert{name='iron-plate',count=4700}
        s.find_entity('steel-chest',{103.5,63.5}).insert{name='copper-plate',count=3500}
        """)
        targets = {pos+60:(item,n) for pos,(item,n) in BINS.items()}
        previous=0
        def run(minutes,required,refill=False):
            nonlocal previous
            for minute in minutes:
                # Jelly spoils in four minutes. Model short deliveries to the
                # requester at (92,88) to avoid losing a single large batch.
                if refill:
                    for _ in range(minute-previous):
                        o._send(s+"""local r=s.find_entity('requester-chest',{92.5,88.5})
                        for item,n in pairs({jelly=20,['processing-unit']=2,['carbon-fiber']=4}) do
                            local need=n-r.get_item_count(item)
                            if need>0 then r.insert{name=item,count=need} end
                        end""")
                        o.advance(3600)
                else:
                    o.advance(3600*(minute-previous))
                previous=minute
                a=o.reading(None)
                counts = Counter()
                tail = set()
                for k,e in a.layout.entities.items():
                    x,y = a.layout.xy(e)
                    for _,item,n in a.seen[k].holds:
                        if x==92 and ((early and y==77) or (y in targets and item==targets[y][0])):
                            counts[item]+=n
                        if (x,y)==(99,88):
                            tail.add(item)
                print(minute,dict(counts),tail,flush=True)
                if tail=={'iron-plate'} and all(counts[item]>=n for item,n in required):
                    return
            for k,e in a.layout.entities.items():
                x,y=a.layout.xy(e)
                if 'assembling-machine' in e.name or (x in (98,99) and y in (69,71,77,81,85)):
                    print((x,y),a.seen[k].doing,a.seen[k].holds)
            raise AssertionError({k:n-counts[k] for k,n in required if counts[k]<n})
        run((3,6,9,12,15,18,21,24,27,30,33),[targets[y] for y in (73,77,81)])
        if early:
            return
        # Allow four parts in progress between the two machines and their bins.
        o._send(s+"""local m=s.find_entity('assembling-machine-1',{95.5,85.5})
        m.get_inventory(defines.inventory.crafter_input).insert{name='advanced-circuit',count=24}""")
        run([previous+i for i in (3,6,9,12,15,18,21)],list(targets.values()),refill=True)


if __name__=='__main__':
    force(research='none')
    if '--early' in sys.argv:
        test([read_layout('kw_stores_arms.fkp')],early=True)
        sys.exit(0)
    build()
    layouts=check()
    if '--test' in sys.argv:
        test(layouts)
