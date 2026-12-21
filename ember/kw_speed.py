"""The iron tail from ArmShop supplies the two belt upgrades on one gear lane.

Run python -B kw_speed.py to rebuild and verify. Add --test to run supplied
fixtures against both tiers. --test-requesters checks the later input arms.
--plan prints the research gates and stock orders.
"""
from kw_shopreach import REACH
from collections import Counter
import json
import math
from pathlib import Path
import sys
from unittest.mock import patch

from fk.api import Catalog, Oracle, force, read_layout
from spine_build import Parts
from kw_armwing import SHOP_PORT

# Local origin is the iron intake south of (99,88).
ORIGIN = (99,89)
FACULTY_PORT = (128,134)
STEMS = ('kw_speed_red','kw_speed_blue','kw_speed_auto')
# Yellow ingredient, red/blue network caps and red reserve at each transfer.
COLUMNS = {1: ('transport-belt',48,20,24),
           7: ('underground-belt',10,4,4),
           13: ('splitter',6,2,2)}


def stock(item,limit,op='<'):
    condition = dict(comparator=op,constant=limit,first_signal=dict(name=item,type='item'))
    return " connect_to_logistic_network=true logistic_condition='" + json.dumps(condition,separators=(',',':')) + "'"


def build():
    def save(index,name,box):
        stem = STEMS[index]
        source = (f'module {name} box {box} {{\n'
                  f'  line = Literal<file="{stem}.ent"> @(0,0)\n'
                  '}\n'
                  f'{stem} = {name} @({ORIGIN[0]},{ORIGIN[1]})\n')
        p.save(stem,source)

    p = Parts()
    # West of the plastic plants. Pass under their coal and both science feeds.
    p.col(0,0,2)
    p.row(-8,0,3,'W')
    p.col(-9,3,8)
    p.under(-9,9,11)
    p.col(-9,12,17)
    p.under(-9,18,21)
    p.row(-9,-4,22)
    p.put('assembling-machine-1',-4,25,'recipe=iron-gear-wheel')
    for x in (-5,-4):
        p.put('inserter',x,23,'N')
    p.put('long-handed-inserter',-4,27,'N')
    p.row(-4,13,29)
    for xy in [(-5,15),(-5,21),(-6,23),(-6,27)]:
        p.pole(*xy)
    # Each bin sits one tile north of the gear belt. One long arm crosses
    # the gear belt later so that the blue machine can take spare red stock.
    for x,(part,red,_,_) in COLUMNS.items():
        product = 'fast-'+part
        p.put('assembling-machine-1',x,25,'recipe='+product)
        p.put('long-handed-inserter',x,27,'S'+stock(product,red))
        p.put('inserter',x-1,27,'N'+stock(product,red))
        p.put('storage-chest',x-1,28)
        p.pole(x+1,28)
        p.pole(x-3,27)
    save(0,'RedBelts','(-9,0) (14,29)')

    p = Parts()
    for x,(part,_,blue,reserve) in COLUMNS.items():
        product = 'express-'+part
        p.put('assembling-machine-2',x,32,'S recipe='+product)
        p.put('long-handed-inserter',x-1,30,'N'+stock('fast-'+part,reserve,'>'))
        p.put('inserter',x,30,'N'+stock(product,blue))
        p.put('inserter',x+2,32,'W'+stock(product,blue))
        p.put('storage-chest',x+3,32)
        p.pole(x+2,31)

    # Cross under crude and the two science belts, then tee directly into
    # the frame lubricant feed at (201,89). No new oil processing is needed.
    for x in range(1,14):p.put('pipe',x,34)
    for x in range(14,99,11):
        p.put('pipe-to-ground',x,34,'W')
        p.put('pipe-to-ground',min(x+10,98),34,'E')
    p.put('pipe',99,34)
    for y in (1,12,23):
        p.put('pipe-to-ground',99,y,'N')
        p.put('pipe-to-ground',99,y+10,'S')
    for x in range(99,102):p.put('pipe',x,0)
    save(1,'BlueBelts','(0,0) (101,34)')

    # The first orders fit in the machine input slots. Add continuous
    # replenishment only when the player can build requester chests.
    p = Parts()
    for x,(part,red,_,_) in COLUMNS.items():
        p.put('requester-chest',x-3,25)
        p.put('inserter',x-2,25,'W'+stock('fast-'+part,red))
    p.put('requester-chest',10,31)
    p.put('inserter',11,31,'W'+stock('express-splitter',2))
    save(2,'BeltRequests','(-2,25) (11,31)')


def check():
    from spine_check import verify
    cat = Catalog.load()
    spine = verify(expansion=True)
    occupied = {q:(name,kind,d) for name,kind,pos,d,a,foot in spine for q in foot}
    for stem in ('kw_armwing kw_armwing_bulk kw_armwing_stack kw_framefeed kw_frames '
                 'kw_academy kw_quarryfeed kw_packsteel kw_violetfeed kw_chipacid '
                 'kw_goldfeed kw_purple kw_yellow kw_processors kw_propellant kw_berth').split():
        prior = read_layout(stem+'.fkp')
        for e in prior.entities.values():
            for q in prior.cells(cat,e):occupied[q] = (stem,e.name,prior.dir(e))
    assert occupied[99,88] == ('kw_armwing','transport-belt',8)
    assert occupied[94,98][:2] == ('kw_generation_coal','small-electric-pole')
    assert occupied[201,89][:2] == ('kw_framefeed','pipe')
    assert occupied[91,95][:2]==('kw_generation_coal','small-electric-pole')
    tech = json.loads(Path('../fk/facts/data/research.json').read_text())['technologies']
    for part,*_ in COLUMNS.values():
        assert 'fast-'+part in tech['logistics-2']['unlocks']
        assert 'express-'+part in tech['logistics-3']['unlocks']

    from kw_rim import terrain
    chunks,blocked,_ = terrain()
    def clear(q):
        assert (q[0]//32,q[1]//32) in chunks and q not in blocked,q
    for q in next(foot for _,kind,pos,_,_,foot in spine if kind=='roboport' and pos==SHOP_PORT):
        clear(q)
    poles = {(94,98)}
    links = [((94,98),(94,104)),((101,117),(102,120))]
    layouts = [read_layout(stem+'.fkp') for stem in STEMS]
    relays = {pos for name,kind,pos,d,a,foot in spine if kind=='roboport'}
    # The bus lies in range of the mill, and the shop and campus link to the bus.
    bus = (127,88)
    assert {bus,SHOP_PORT,REACH} <= relays
    faculty = read_layout('kw_supplement_port.fkp')
    assert FACULTY_PORT in {faculty.xy(e) for e in faculty.entities.values() if e.name=='roboport'}
    radius = cat.entity('roboport')['logistic_radius']
    for q in (REACH,SHOP_PORT,FACULTY_PORT):
        assert max(abs(i-j) for i,j in zip(q,bus)) <= 2*radius,q
    assert all(e.name!='roboport' for l in layouts for e in l.entities.values())
    assert len({k for l in layouts for k in l.entities})==sum(len(l.entities) for l in layouts)
    for stem,layout in zip(STEMS,layouts):
        loads = []
        for e in layout.entities.values():
            pos = layout.xy(e)
            x,y = pos
            for q in layout.cells(cat,e):
                assert q not in occupied,(stem,q,occupied.get(q))
                clear(q)
                occupied[q] = (stem,e.name,layout.dir(e))
            if e.name=='small-electric-pole':poles.add(pos)
            if 'inserter' in e.name or 'assembling-machine' in e.name or e.name=='roboport':
                loads.append((pos,layout.cells(cat,e)))
            if e.name.endswith('chest') or 'logistic_condition' in dict(e.attrs):
                # Only the express splitter output needs the later campus port.
                sources = (SHOP_PORT,) if stem==STEMS[0] else (SHOP_PORT,FACULTY_PORT)
                assert any(-radius<=x-i<radius and -radius<=y-j<radius for i,j in sources),pos
            assert any(-55<=x-i<55 and -55<=y-j<55 for i,j in relays),pos
        links.extend((layout.xy(layout.entities[w.a]),layout.xy(layout.entities[w.b]))
                     for w in layout.wires if w.colour=='copper')
        live = {(94,98)}
        if stem==STEMS[1]:
            assert all({a,b}<=poles for a,b in links)
        for _ in poles:
            for a,b in links:
                assert math.dist(a,b)<=7.5
                if {a,b}<=poles and {a,b}&live:live.update((a,b))
        assert not poles-live,poles-live
        for pos,foot in loads:
            assert any(max(abs(x-i),abs(y-j))<=2 for i,j in live for x,y in foot),pos
        print(stem,len(layout.entities),Counter(e.name for e in layout.entities.values()))
    return layouts

ORDERS = ((100,114,'transport-belt',80),
          (106,114,'underground-belt',20),
          (112,114,'splitter',12),
          (112,114,'electronic-circuit',120),
          (112,121,'advanced-circuit',20))


def plan(arm='armWing'):
    orders = [f'  carry {item} {n} in @{x},{y}' for x,y,item,n in ORDERS]
    return '\n'.join([
        '[', f'  when done {arm} and done coalPit and research logistics-2',
        '  speedRed: paste kw_speed_red.fkp @0,0 ghosts strict',
        '  wire @94,98 small-electric-pole @94,104 small-electric-pole copper',
        '  when built speedRed',
        *orders[:-1],']','[',
        '  when done speedRed and done batteryLine and research logistics-3',
        '  speedBlue: paste kw_speed_blue.fkp @0,0 ghosts strict',
        '  wire @101,117 small-electric-pole @102,120 small-electric-pole copper',
        '  when built speedBlue',orders[-1],']','[',
        '  when done speedBlue and research logistic-system',
        '  speedAuto: paste kw_speed_auto.fkp @0,0 ghosts strict',
        '  when built speedAuto',
        '  request @97,114 requester-chest transport-belt=10',
        '  request @103,114 requester-chest underground-belt=4',
        '  request @109,114 requester-chest splitter=2 electronic-circuit=20',
        '  request @109,120 requester-chest advanced-circuit=20',
        ']'])


def test(layouts,requesters=False):
    # Feed the real endpoints. Initial inputs go directly to the same slots
    # as the carry orders. The independent requester fixture needs no iron.
    layout = layouts[0]
    add = [layout.entity(k,e.name,*l.xy(e),l.dir(e),e.attrs)
           for l in layouts[1:] for k,e in l.entities.items()]
    def fixture(name,x,y,d=None):
        add.append(layout.entity(f'lab{x}_{y}',name,x,y,d))
    fixture('steel-chest',99,87)
    fixture('fast-inserter',99,88,0)
    fixture('small-electric-pole',100,88)
    fixture('pipe',201,89)
    for port,pole in ((SHOP_PORT,(91,95)),(FACULTY_PORT,(125,132))):
        fixture('roboport',*port)
        fixture('small-electric-pole',*pole)
    layout = layout.with_entities(add=add)._replace(wires=sum((l.wires for l in layouts),()))
    assert len(layout.entities)==sum(len(l.entities) for l in layouts)+8
    targets = {}
    for x,(part,red,blue,_) in COLUMNS.items():
        targets[98+x,117] = ('fast-'+part,red)
        targets[102+x,121] = ('express-'+part,blue)
    with Oracle(research='none') as o:
        with patch('fk.oracle.oracle.LOGISTIC_CHESTS',frozenset()):
            o.paste(layout)
        lua = "local s=game.get_surface('oracle') "
        if requesters:
            # Transfer each input from its actual bin. Withhold gears to
            # keep the received items in their destination inventories.
            for x,y,item,n in ORDERS:
                by=y if y==114 else y-1
                cmd = ("local c=s.find_entity('requester-chest',{%d.5,%d.5}) "
                       "rcon.print(c.insert{name='%s',count=%d})")%(x-3,by,item,n)
                assert int(o._send(lua+cmd))==n,item
            o.advance(3600)
            a=o.reading(None)
            observed={(a.layout.xy(e),item) for k,e in a.layout.entities.items()
                      if 'assembling-machine' in e.name
                      for _,item,n in a.seen[k].holds if n>0}
            expected={((x,y),item) for x,y,item,_ in ORDERS}
            assert expected<=observed,expected-observed
            print('Requester inputs reached all four machines',sorted(observed))
            return
        o._send(lua+"s.find_entity('steel-chest',{99.5,87.5}).insert{name='iron-plate',count=4800}")
        for x,y,item,n in ORDERS:
            command = ("local m=s.find_entity('assembling-machine-%s',{%d.5,%d.5}) "
                       "local inv=m.get_inventory(defines.inventory.crafter_input) "
                       "rcon.print(inv.insert{name='%s',count=%d})")%(1 if y==114 else 2,x,y,item,n)
            assert int(o._send(lua+command))==n,item
        def read():
            a=o.reading(None)
            counts=Counter()
            for k,e in a.layout.entities.items():
                xy=a.layout.xy(e)
                if xy in targets:
                    item,_=targets[xy]
                    counts[item]+=sum(n for _,name,n in a.seen[k].holds if name==item)
            return a,counts
        def fill(up_to):
            for i in range(up_to):
                o._send(lua+"s.find_entity('pipe',{201.5,89.5}).insert_fluid{name='lubricant',amount=2000}")
                o.advance(5*3600)
                a,counts=read()
                print((i+1)*5,'min',dict(counts),flush=True)
                if not any(counts.values()):break
                if all(counts[item]>=n for item,n in targets.values()):return
            for k,e in a.layout.entities.items():
                if 'assembling-machine' in e.name:
                    print(a.layout.xy(e),a.seen[k].doing,a.seen[k].holds)
            raise AssertionError({k:n-counts[k] for k,n in targets.values() if counts[k]<n})
        fill(9)

if __name__=='__main__':
    force(research='none')
    build()
    layouts=check()
    if '--test' in sys.argv:test(layouts)
    if '--test-requesters' in sys.argv:test(layouts,requesters=True)
    if '--plan' in sys.argv:print(plan())
