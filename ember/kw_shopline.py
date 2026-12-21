"""First metal-bus workshop, built entirely with AM1s. --test uses a private Oracle."""
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import sys
from fk.api import force, read_layout, Catalog, Oracle
from spine_build import Parts

BINS = {(139,79):'transport-belt',(139,82):'electric-mining-drill',
        (139,85):'inserter',(139,88):'assembling-machine-1',(139,92):'assembling-machine-2',
        (114,84):'lab',(114,88):'splitter',(114,92):'underground-belt'}

TARGETS = {'assembling-machine-2':24,'assembling-machine-1':8,'lab':2,
           'transport-belt':160,'underground-belt':40,'splitter':16,
           'inserter':50,'electric-mining-drill':12}


def cap(item):
    limit=TARGETS[item]
    return (" connect_to_logistic_network=true logistic_condition='"
            '{"comparator":"<","constant":%d,"first_signal":{"name":"%s","type":"item"}}\'' % (limit,item))

def shop():
    p = Parts()
    # Reuse the two material belts, circuit pair and gear positions of ExtendedShop.
    # Leave one empty cell after the last plate user. Steel then takes this column.
    for line in Path('kilnway_shop.ent').read_text().splitlines():
        kind,pos,*rest = line.split()
        x,y = map(int,pos.split(','))
        if x==0 and y>=21:continue
        # Face the copper pickup away from the iron main. Otherwise copper
        # sideloads onto the lane that supplies splitters and tunnels below.
        if (x,y)==(-12,4):line='transport-belt -12,4 N'
        if kind=='inserter' and x==6 and y in (10,13,16,19):
            item=BINS[139,69+y]
            line=f'inserter 6,{y} W'+cap(item)
        p.lines.append(line)

    def machine(x,y,recipe):
        p.put('assembling-machine-1',x,y,'recipe='+recipe)
    machine(-8,4,'copper-cable')
    machine(-8,8,'electronic-circuit')
    for y in (3,6):machine(4,y,'iron-gear-wheel')
    for y in (10,13,16,19,23):
        machine(4,y,BINS[139,69+y])
        p.put('storage-chest',7,y)

    # Low-rate steel draw from the adjacent spine. Avoid the extra gear maker
    # at (129,74) and the existing grid pole at (131,85).
    p.put('inserter',-1,-2,'N')
    p.pole(-2,-1)
    p.col(-1,-1,-1)
    p.under(-1,0,3)
    p.col(-1,4,6)
    p.under(-1,7,9)
    p.col(-1,10,14)
    p.under(-1,15,17)
    p.col(-1,18,21)
    p.row(-1,-1,22)
    p.col(0,22,24)
    p.put('inserter',4,21,'N'+cap('assembling-machine-2'))
    p.put('inserter',2,23,'W')
    p.put('long-handed-inserter',2,24,'W')
    p.put('inserter',6,23,'W'+cap('assembling-machine-2'))
    p.pole(2,25)
    p.pole(6,25)

    # Two returns beneath the benches. The belt assembler has separate
    # withdrawals for the stock bin and the downstream construction recipes.
    p.put('inserter',6,11,'W')
    p.row(7,8,11)
    p.col(9,11,27)
    p.row(-16,9,28,'W')
    p.col(-17,14,28,'N')
    p.col(1,23,26)
    p.row(-9,1,27,'W')
    p.col(-10,13,27,'N')
    p.col(-11,9,22)
    for y in (14,18,22):
        item=BINS[114,70+y]
        machine(-14,y,item)
        if y!=14:p.put('inserter',-12,y,'E')
        if y!=22:p.put('long-handed-inserter',-12,y-1,'E')
        p.put('inserter',-16,y,'W')
        p.put('long-handed-inserter',-16,y+1,'E'+cap(item))
        p.put('storage-chest',-18,y+1)
        p.pole(-16,y-1)
        p.pole(-12,y+1)
    source = ('module Workshop box (-18,-2) (9,28) {\n'
              '  line = Literal<file="kw_shopline.ent"> @(0,0)\n'
              '}\nshop = Workshop @(132,69)\n')
    p.save('kw_shopline',source)

def check():
    cat=Catalog.load()
    l=read_layout('kw_shopline.fkp')
    occupied={q:e.name for e in l.entities.values() for q in l.cells(cat,e)}
    for filename in ('kw_bus_stock','sb_grid','sb_mall_bus','sb_green_return','sb_boards','kw_refine'):
        old=read_layout(filename+'.fkp')
        for e in old.entities.values():
            assert not occupied.keys() & old.cells(cat,e),(filename,old.xy(e))
    for x in range(125,129):
        for y in range(86,90):assert (x,y) not in occupied
    links=[(l.xy(l.entities[w.a]),l.xy(l.entities[w.b])) for w in l.wires if w.colour=='copper']
    poles={l.xy(e) for e in l.entities.values() if e.name=='small-electric-pole'}
    live={(122,72),(134,71),(126,79)}
    for _ in poles:
        for a,b in links:
            if a in live or b in live:live.update((a,b))
    assert not poles-live, poles-live
    for e in l.entities.values():
        if 'inserter' in e.name or 'assembling-machine' in e.name:
            assert any(max(abs(i-x),abs(j-y))<=2 for i,j in live for x,y in l.cells(cat,e)),l.xy(e)
    print(Counter(e.name for e in l.entities.values()))
    return l

def test(l):
    # Supply the shop at its actual three material taps. Leave the outputs
    # undrained and provide a real port for the logistic stock conditions.
    fixtures=[]
    def put(name,x,y,d=None):
        fixtures.append(l.entity(f'lab{x}_{y}',name,x,y,d))
    put('roboport',127,88)
    put('small-electric-pole',127,85)
    put('steel-chest',131,66)
    put('steel-chest',117,73)
    put('fast-inserter',118,73,12)
    put('small-electric-pole',118,71)
    for y in range(63,69):
        put('transport-belt',132,y,8)
        if y<67:
            put('fast-inserter',133,y,4)
            put('steel-chest',134,y)
    put('small-electric-pole',135,65)
    l=l.with_entities(add=fixtures)
    with Oracle(research='none') as o:
        with patch('fk.oracle.oracle.LOGISTIC_CHESTS',frozenset()):
            o.paste(l)
        o._send("""local s=game.get_surface('oracle')
        local feeds={[131]='steel-plate',[117]='copper-plate',[134]='iron-plate'}
        for _,e in pairs(s.find_entities_filtered{type='container'}) do
            local item=feeds[math.floor(e.position.x)]
            if item then e.insert{name=item,count=4000} end
        end""")
        for minute in (3,6,9,12,15,18):
            o.advance(3*3600)
            a=o.reading(None)
            counts={}
            for k,e in a.layout.entities.items():
                pos=a.layout.xy(e)
                if pos in BINS:
                    item=BINS[pos]
                    counts[item]=sum(n for _,s,n in a.seen[k].holds if s==item)
            print(minute,counts,flush=True)
            if all(counts.get(k,0)>=q for k,q in TARGETS.items()):return
        for k,e in a.layout.entities.items():
            if 'assembling' in e.name:
                print(a.layout.xy(e),a.seen[k].doing,a.seen[k].holds)
        raise AssertionError({k:q-counts.get(k,0) for k,q in TARGETS.items() if counts.get(k,0)<q})

if __name__=='__main__':
    force(research='none')
    shop()
    l=check()
    if '--test' in sys.argv:test(l)
