"""Starter plate diversions and a direct advanced-circuit line for roboports."""
from kw_shopreach import transfer_start
from collections import Counter,defaultdict
from pathlib import Path
from math import dist
import sys
import json
import re
from fk.api import Catalog,read_layout,read_reading
from spine_build import Parts

CU,FE,PATH,RED,SPOOLS,TRANSFER = ['kw_sprint_'+k for k in ('copper','iron','bypass','red','tap','transfer')]
BELT,UG,SPLIT='transport-belt','underground-belt','splitter'
ARM,LONG,POLE='inserter','long-handed-inserter','small-electric-pole'
GE,AC,CC='electronic-circuit','advanced-circuit','copper-cable'
STEP={0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}
IRON='iron-plate'
FILTER='''use_filters=true filters='[{"index":1,"name":"iron-plate"}]' '''.strip()


def build():
    # One gap on the iron lane goes around the pipe presses and magazine
    # bench. The existing x-7 lane still supplies them and the bypass
    # merges immediately before the splitter for north circuits and gears.
    p=Parts()
    p.col(-6,13,16,'N')
    p.col(-6,4,6,'N')
    p.col(-6,-4,-3,'N')
    p.put(BELT,-6,-5,'W')
    for y in (12,3):
        p.put(UG,-6,y,'N ug=in')
        p.put(UG,-6,y-5,'N ug=out')
    # The idle upper copper furnaces can now supply the mixed science belt.
    p.col(-49,8,22)
    p.row(-49,-49,23)
    p.put(UG,-48,23,'E ug=in')
    p.put(UG,-43,23,'E ug=out')
    p.save(PATH)
    for name,x,y,d in ((CU,-50,8,'E'),(FE,-6,17,'N'),(SPOOLS,30,-33,'E')):
        p=Parts()
        p.put(SPLIT,x,y,d)
        p.save(name)

    r=Parts()
    def put(n,x,y,d=''):r.put(n,x-39,y+27,d)
    def row(a,b,y,d='E'):r.row(a-39,b-39,y+27,d)
    # Split the original copper line as late as possible, immediately
    # above the second old wire machine. Cross the fluids underground.
    row(31,41,-34)
    put(SPLIT,42,-33,'E')
    row(43,53,-34)
    put(BELT,54,-34,'S')
    for x in (43,54):
        put(BELT,x,-33,'S')
        put(UG,x,-32,'S ug=in')
        put(UG,x,-28,'S ug=out')
        put(ARM,x,-27,'N')
        put('assembling-machine-2',x,-25,'recipe='+CC)
        for sign,d in ((-1,'E'),(1,'W')):
            arm=x+2*sign
            for y in (-26,-24):put(ARM,arm,y,d)
            put(POLE,arm,-25)
            m=x+4*sign
            put('assembling-machine-1',m,-27,'recipe='+GE)
            put('assembling-machine-2',m,-23,'recipe='+AC)
            put(ARM,m,-29,'N')
            put(ARM,m,-25,'N')
            put(ARM,m+sign,-21,'S')
            put(LONG,m,-21,"""N connect_to_logistic_network=true logistic_condition='{"comparator":"<","constant":130,"first_signal":{"name":"advanced-circuit","type":"item"}}'""")
            put('storage-chest',m,-19,'bar=1')
            for y in (-29,-21):put(POLE,m-sign,y)
    # Plastic comes from the original plant. The old red output stays
    # available to science while these four export directly to the swarm.
    row(36,59,-20)
    row(39,58,-30,'W')
    r.save(RED,'''module PortChips box (-8,-7) (20,8) {
  bank = Literal<file="kw_sprint_red.ent"> @(0,0)
  port copper: in copper-plate @(-8,-7,w)
  port iron: in iron-plate @(19,-3,e)
  port plastic: in plastic-bar @(-3,7,w)
}
shop = PortChips @(39,-27)
''')

    # The old requester is often empty when the network is moving iron.
    # One local long arm takes a share from the new bus stock chest.
    t=Parts()
    t.put(LONG,96,56,'S '+FILTER)
    def north(x,y):
        t.put(UG,x,y,'N ug=in')
        t.put(UG,x,y-5,'N ug=out')
    transfer_start(t)
    t.col(96,34,36,'N')
    t.row(96,96,33)
    t.col(97,30,33,'N')
    north(97,29)
    t.row(97,97,23,'W')
    t.col(96,23,23,'N')
    for y in range(22,-21,-6):north(96,y)
    t.col(96,-29,-26,'N')
    t.row(96,96,-30,'W')
    for x in range(95,59,-6):
        t.put(UG,x,-30,'W ug=in')
        t.put(UG,x-5,-30,'W ug=out')
    t.row(59,59,-30,'W')
    t.save(TRANSFER)


def orders():
    return """[
  # Build new branches first. No power or imported material is needed
  # between the old full copper belt and the mixed science feed.
  at 90m30s
  sideLanes: paste kw_sprint_bypass.fkp @0,0 ghosts strict
  when built sideLanes and free splitter >= 2
  decon -50,7,-50,7
  decon -7,17,-6,17
  at +40s
  scienceCopper: paste kw_sprint_copper.fkp @0,0 ghosts strict
  scienceIron: paste kw_sprint_iron.fkp @0,0 ghosts strict
]
[
  # Put a larger share of the inserter output on green science.
  at 100m
  upgrade @19,34 inserter fast-inserter
]
[
  # The first two rows keep their old red feed. This second bank
  # supplies network stock and lets the blue packs draw more freely.
  at 103m
  portChips: paste kw_sprint_red.fkp @0,0 ghosts strict
  wire @37,-29 small-electric-pole @40,-29 small-electric-pole copper
  wire @36,-19 small-electric-pole @40,-21 small-electric-pole copper
  when done portChips and free splitter >= 1
  decon 30,-33,30,-33
  at +40s
  spoolTap: paste kw_sprint_tap.fkp @0,0 ghosts strict
  carry iron-plate 72 in @39,-27
  carry iron-plate 72 in @47,-27
  carry iron-plate 72 in @50,-27
  carry iron-plate 72 in @58,-27
]
[
  at 107m
  upgrade @13,-19 inserter fast-inserter
]
[
  when done portChips and done mill
  at 114m
  # The spur is ready when the stock chest arrives.
  ironToChips: paste kw_sprint_transfer.fkp @0,0 ghosts strict
]
[
  when done portChips
  at 114m
  carry iron-plate 72 in @39,-27
  carry iron-plate 72 in @47,-27
  carry iron-plate 72 in @50,-27
  carry iron-plate 72 in @58,-27
  at 122m
  carry iron-plate 72 in @39,-27
  carry iron-plate 72 in @47,-27
  carry iron-plate 72 in @50,-27
  carry iron-plate 72 in @58,-27
]
[
  when made steel-furnace >= 16
  upgrade @-70,5 stone-furnace steel-furnace
  upgrade @-70,10 stone-furnace steel-furnace
  upgrade @-68,5 stone-furnace steel-furnace
  upgrade @-68,10 stone-furnace steel-furnace
  upgrade @-44,33 stone-furnace steel-furnace
  upgrade @-39,33 stone-furnace steel-furnace
]"""


def check(replay='kw_foundry155'):
    cat=Catalog.load()
    from kw_stores import alias
    plan=Path('kilnway.plan').read_text()
    red='kw_redpower_bank' if 'paste kw_redpower_bank.fkp' in plan else alias(RED,plan)
    own=(FE,CU,PATH,red,SPOOLS,TRANSFER)
    starter=read_reading('kilnway123.json').layout
    core={q:(e.name,starter.dir(e) or 0) for e in starter.entities.values() for q in starter.cells(cat,e)}
    # Compare the new placements with the active surface, all planned
    # future branches, and each observed starter survey in this replay.
    plan=Path('kilnway.plan').read_text()
    future=set()
    for stem,a,b,suffix in re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)([^\n]*)',plan):
        if stem in own or 'on platform-' in suffix:continue
        l=read_layout(stem+'.fkp')
        future.update((x+int(a),y+int(b)) for e in l.entities.values() for x,y in l.cells(cat,e))
    cell={}
    loads=[]
    wires=[]
    poles=set()
    remove={(-50,7),(-7,17),(-6,17),(30,-33)}
    for stem in own:
        l=read_layout(stem+'.fkp')
        for e in l.entities.values():
            n,q,d=e.name,l.xy(e),l.dir(e) or 0
            for p in l.cells(cat,e):
                assert p not in cell and p not in future,(stem,p)
                if p in core:assert p in remove and core[p][0]==BELT,(p,core[p])
                cell[p]=n,d,dict(e.attrs),q
            if n==POLE:poles.add(q)
            if n in (ARM,LONG) or 'assembling' in n:loads.append(q)
        for w in l.wires:
            if w.colour=='copper':wires.append((l.xy(l.entities[w.a]),l.xy(l.entities[w.b])))
    assert cell.keys()&core.keys()==remove
    assert core[-7,18]==(BELT,0) and core[-6,17]==(BELT,12)
    assert core[-50,7]==core[30,-33]==(BELT,4)
    assert core[-7,16]==core[-7,-5]==(BELT,0)
    assert core[-49,7]==core[-42,23]==core[31,-33][:1]+(4,)
    assert core[31,-33]==(BELT,8) and core[35,-20]==(BELT,4)
    assert core[37,-29][0]==core[36,-19][0]==POLE
    live={(37,-29),(36,-19),(96,57)}
    wires.extend([((37,-29),(40,-29)),((36,-19),(40,-21))])
    for _ in poles:
        for a,b in wires:
            assert dist(a,b)<=7.5
            if a in live or b in live:live.update((a,b))
    assert poles<=live
    for x,y in loads:
        assert min(max(abs(x-i),abs(y-j)) for i,j in live)<=2,(x,y)
    assert (96,58) in future and (96,57) in future
    assert cell[96,56][:2]==(LONG,8)
    assert json.loads(cell[96,56][2]['filters'])[0]['name']==IRON
    # Walk both surfaces and tunnels, using the first matching
    # underground end in each direction.
    items={}
    def path(p,last,item):
        seen=set()
        while True:
            assert p not in seen,p
            if p==last and p not in cell:return
            seen.add(p)
            n,d,attrs,_=cell[p]
            assert n in (UG,BELT,SPLIT) and items.setdefault(p,item)==item,p
            if p==last:return
            x,y=p
            i,j=STEP[d]
            if attrs.get('ug')=='in':
                for k in range(1,6):
                    p=x+k*i,y+k*j
                    if p in cell and cell[p][:2]==(UG,d) and cell[p][2]['ug']=='out':break
                else:raise ValueError(('missing exit',x,y))
            else:p=x+i,y+j
    path((-7,17),(-7,16),IRON)
    path((-6,17),(-7,-5),IRON)
    path((-50,7),(-49,7),'copper-plate')
    path((-50,8),(-42,23),'copper-plate')
    path((30,-33),(31,-33),'copper-plate')
    if red=='kw_redpower_bank':
        for x,p in [(54,(30,-34)),(43,(42,-33))]:
            path(p,(x,-33),'copper-plate')
            path((x,-29),(x,-28),'copper-plate')
    else:
        path((30,-34),(54,-28),'copper-plate')
        path((42,-33),(43,-28),'copper-plate')
    if red=='kw_redpower_bank':
        # The two supply lines meet just behind the eastern pickup.
        path((96,54),(47,-30),IRON)
        path((38,-30),(47,-30),IRON)
    else:
        path((96,54),(39,-30),IRON)
    path((36,-20),(59,-20),'plastic-bar')
    deliveries=defaultdict(set)
    outputs=set()
    for p,(n,d,attrs,c) in cell.items():
        if n not in (ARM,LONG) or p==(96,56):continue
        x,y=p
        dx,dy=STEP[d]
        a=2 if n==LONG else 1
        src,dst=(x+a*dx,y+a*dy),(x-a*dx,y-a*dy)
        if red=='kw_redpower_bank' and p in ((43,-31),(54,-31)):
            assert items[src]==items[dst]=='copper-plate'
            continue
        if red=='kw_redpower_bank' and p==(49,-19):
            assert src==(48,-19) and cell[dst][0]=='storage-chest'
            assert all(cell[x,-19][:2]==(BELT,4) for x in range(39,49))
            continue
        if red!=RED and p==(51,-19):
            assert src==(52,-19) and cell[dst][0]=='storage-chest'
            assert all(cell[x,-19][:2]==(BELT,12) for x in range(52,59))
            continue
        item=items[src] if src in items else cell[src][2]['recipe']
        if red!=RED and dst in ((39,-19),(47,-19),(58,-19)):
            assert item==AC and json.loads(attrs['logistic_condition'])['first_signal']['name']==AC
            assert cell[dst][:2]==(BELT,12 if dst[0]==58 else (4 if red=='kw_redpower_bank' else 8))
            outputs.add(cell[src][3])
        elif cell[dst][0]=='storage-chest':
            assert item==AC and -25<=x-54<25 and -25<=y<25
            assert json.loads(attrs['logistic_condition'])['first_signal']['name']==item
            outputs.add(cell[src][3])
        else:deliveries[cell[dst][3]].add(item)
    assert len(outputs)==4 and len(deliveries)==10
    for c,got in deliveries.items():
        recipe=cell[c][2]['recipe']
        assert got=={i['name'] for i in cat.recipe(recipe)['ingredients']},(c,got)
    with Path('../.game/ember/plays/kw_switch124.jsonl').open() as stream:
        base=[json.loads(line) for line in stream if 'kw_range.lua' in line and 'hostiles' in line][-1]
    survey=json.loads(base['changed']['lines'][0])
    wet=set(map(tuple,survey['wet']))
    for x,y in cell:
        assert (x,y) not in wet and not any(abs(x+.5-i)<2 and abs(y+.5-j)<2 for i,j in survey['cliffs'])
    count=0
    if replay:
        with Path('../.game/ember/plays',replay+'.jsonl').open() as stream:
            for line in stream:
                if 'seen' not in line or 'read ' not in line:continue
                row=json.loads(line)
                if row['row']!='view':continue
                data={k.split('/')[-1].split('#')[0]:v for k,v in row['result']['seen'].items()}
                if '30,-33,transport-belt' not in data:continue
                for k in data:
                    a,b,n=k.split(',')
                    x,y=int(a),int(b)
                    if not (-54<=x<=101 and -39<=y<=60):continue
                    conflicts=(set(cat.cells(n,(x,y),0))&cell.keys())-remove
                    assert not conflicts,(k,conflicts)
                count+=1
        assert count>0
    print('Two plate diversions and four port cells clear in',count,'surveys. Arms, power and feeds checked.')


if __name__=='__main__':
    if '--build' in sys.argv:build()
    if '--plan' in sys.argv:print(orders())
    else:check()

# Shared stores
