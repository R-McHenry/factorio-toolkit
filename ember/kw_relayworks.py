"""Maintain one port press and one pole press on the original logistics grid.

Use integrate(text) on kilnway.plan after the western iron, steam and sprint
orders are present. Running --check reads the current plan without editing it.
"""
import json
import re
import sys
from math import dist
from pathlib import Path
from collections import Counter
from fk.api import Catalog,read_layout,read_reading,parse_plan
from spine_build import Parts

PRIME='kw_relayworks_prime'
STOCK='kw_relayworks_stock'
OUT='kw_relayworks_out'
STEEL='kw_relayworks_steel'
CHIPS='kw_relayworks_chips'
CU='kw_relayworks_copper'
STAMPS=(STOCK,OUT,STEEL,CHIPS,CU)
CENTRES=(-76,-78,-81,-83,-86,-88,-91,-93,-96,-98,-101,-103)
TIES=[((-78,64),(-80,67)),((-71,61),(-73,61)),((25,-29),(28,-34))]


def cap(name,n):
    data=dict(comparator='<',constant=n,first_signal=dict(name=name,type='item'))
    return " connect_to_logistic_network=true logistic_condition='"+json.dumps(data,separators=(',',':'))+"'"


def build():
    # Keep every other recipe and position in the original opening.
    p=Parts()
    for row in Path('gantryprime.fkp').read_text().splitlines():
        if row.startswith('e '):
            line=row.split(' ',2)[2]
            if line.startswith('inserter 3,-2 '):line='inserter 3,-2 S'+cap('small-electric-pole',260)
            if line.startswith('inserter 7,0 '):line='inserter 7,0 N'+cap('copper-cable',160)
            for x,item,limit in [(20,'inserter',8),(28,'electric-mining-drill',7)]:
                if line.startswith(f'inserter {x},34 '):
                    rule=dict(comparator='<',constant=limit,first_signal=dict(name=item))
                    line=f"inserter {x},34 connect_to_logistic_network=true logistic_condition='"+json.dumps(rule,separators=(',',':'))+"'"
            p.lines.append(line)
    p.save(PRIME)
    p=Parts()
    p.put('inserter',1,0,'S'+cap('roboport',8))
    p.save(OUT)
    p=Parts()
    p.put('inserter',-38,-15,'N'+cap('stone-furnace',32))
    p.put('storage-chest',-38,-14,'bar=1')
    p.save(STOCK)
    # Two pickups share the line before the splitter is available.
    p=Parts()
    for x in (27,29):p.put('inserter',x,-34,'S')
    p.pole(28,-34)
    p.row(27,30,-35)
    p.col(31,-35,-35)
    p.save(CU)
    p=Parts()
    p.put('inserter',267,-18,'W'+cap('advanced-circuit',150))
    p.put('storage-chest',268,-18,'bar=1')
    p.save(CHIPS)

    # Opposed side loads keep plates and fuel on separate lanes.
    # One filtered tap on the lower ore line feeds all twelve furnaces.
    p=Parts()
    for x in (-75,-74):
        p.put('inserter',x,61,'N'+cap('steel-plate',180))
    p.pole(-73,61)
    p.row(-74,-74,62,'W')
    p.col(-75,62,63)
    p.row(-75,-74,64)
    p.col(-73,64,66)
    p.row(-73,-73,67,'W')
    p.col(-74,67,67,'N')
    p.put('inserter',-76,65,"W use_filters=true filters='[{\"index\":1,\"name\":\"coal\"}]'")
    p.row(-75,-75,65)
    p.col(-74,65,65)
    p.row(-103,-74,66,'W')
    p.row(-103,-75,71)
    for x in CENTRES:
        p.put('stone-furnace',x,69)
        p.put('inserter',x,67,'N')
        p.put('inserter',x,70,'N')
    for x in range(-105,-74,5):
        for y in (67,70):p.pole(x,y)
    p.put('inserter',-74,71,'W'+cap('steel-plate',180))
    p.put('storage-chest',-73,71,'bar=16')
    p.save(STEEL,'''module RelaySteel box (-105,61) (-73,71) {
  row = Literal<file="kw_relayworks_steel.ent"> @(0,0)
  port plate: in iron-plate @(-75,61,n)
}
site = RelaySteel @(0,0)
''')


def plan():
    lines=['''[
  # The two existing gear feeds remain active. The requester carries two
  # batches of red circuits and steel as soon as the first relays are up.
  when built auto and made roboport >= 3
  at 110m
  request @-1,-1 requester-chest iron-plate=18 advanced-circuit=90 steel-plate=90 iron-gear-wheel=24
  when free inserter >= 2 and have roboport >= 2
  portArmClear: decon 1,0,1,0
  when built portArmClear
  portArm: paste kw_relayworks_out.fkp @0,0 ghosts strict
]
[
  when built prime and free fast-inserter >= 4
  upgrade @3,-2 inserter fast-inserter
  upgrade @5,-2 inserter fast-inserter
  upgrade @7,0 inserter fast-inserter
  upgrade @9,0 inserter fast-inserter
]
[
  when done portChips
  spoolBridge: paste kw_relayworks_copper.fkp @0,0 ghosts strict
  wire @25,-29 small-electric-pole @28,-34 small-electric-pole copper
]
[
  when built spoolTap and built spoolBridge
  decon 27,-34,27,-34
  decon 29,-34,29,-34
]
[
  when done extraRed and done minePort
  portBoards: paste kw_relayworks_chips.fkp @0,0 ghosts strict
]
[
  when done steamShop
  spareOvens: paste kw_relayworks_stock.fkp @0,0 ghosts strict
  when done spareOvens''']
    for i in range(6):
        if i:lines.append('  at +100s')
        lines.append('  carry stone 50 in @-38,-17')
    lines.append(''']
[
  when done westRow and done westBins and done spareOvens
  relaySteel: paste kw_relayworks_steel.fkp @0,0 ghosts strict
  wire @-78,64 small-electric-pole @-80,67 small-electric-pole copper
  wire @-71,61 small-electric-pole @-73,61 small-electric-pole copper
]
[
  when built relaySteel and made steel-furnace >= 60''')
    for i,x in enumerate(CENTRES):
        if i%2==0:lines.append('  when free steel-furnace >= 2')
        lines.append(f'  upgrade @{x},69 stone-furnace steel-furnace')
    lines+= [']','[','  at 125m']
    for i in range(12):
        if i:lines.append('  at +7m')
        lines+=['  when free wood < 110','  game --file kw_relayworks_wood.lua']
    lines.append(']')
    return '\n'.join(lines)


def integrate(text):
    if 'relaySteel:' in text:
        if 'when free inserter >= 2 and have roboport >= 2' not in text:
            text=text.replace('  portArmClear: decon 1,0,1,0','  when free inserter >= 2 and have roboport >= 2\n  portArmClear: decon 1,0,1,0')
        return text.replace('when built spareOvens and built steamShop','when done spareOvens').replace(
            'when built portChips\n  carry iron-plate 72 in @39,-27',
            'when done portChips\n  carry iron-plate 72 in @39,-27')
    assert text.count('paste gantryprime.fkp')==1
    text=text.replace('paste gantryprime.fkp','paste '+PRIME+'.fkp')
    start=text.index('  at 106m',text.index('  upgrade @-1,0 inserter fast-inserter'))
    end=text.index(']',start)
    assert text[start:end].count('carry steel-plate 45 in @0,2')==7
    text=text[:start]+text[end:]
    old='  carry stone 50 in @-38,-17\n  at 110m\n  carry stone 50 in @-38,-17\n'
    assert old in text
    text=text.replace(old,'',1)
    charges=''.join(f'  carry iron-plate 72 in @{x},-27\n'for x in (39,47,50,58))
    after='  spoolTap: paste kw_sprint_tap.fkp @0,0 ghosts strict\n'
    assert after+charges in text
    text=text.replace(after+charges,after)
    before='  when done portChips and free splitter >= 1'
    text=text.replace(before,']\n[\n'+before,1)
    # Issue the prime with the four machines, independent of splitter stock.
    extra='[\n  when done portChips\n'+charges+']\n'
    idx=text.rfind(')')
    return text[:idx]+extra+plan()+'\n'+text[idx:]


def check(text=None):
    if text is None:text=Path('kilnway.plan').read_text()
    p=integrate(text)
    from kw_stores import alias
    local='portWorks:' in p
    stamps=tuple(alias(name,p) for name in STAMPS if name!=OUT or not local)
    parse_plan(p)
    assert integrate(p)==p
    assert p.count('carry stone 50 in @-38,-17')==6
    paired='steelExport: paste kw_steelexport.fkp' in p
    if paired:
        from kw_steelexport import PAIR
        assert p.count(PAIR)==1
        assert p.count('carry advanced-circuit 90 in @-16,53 --slot 2')==1
    for slot,item in enumerate(('steel-plate','iron-gear-wheel','advanced-circuit')):
        assert p.count(f'carry {item} 45 in @0,2')==2
        if local:
            assert p.count(f'carry {item} 90 in @0,2')==1
        if paired:
            assert f'carry {item} 90 in @0,2 --slot {slot}' in PAIR
    assert 'when done portChips\n  carry iron-plate 72 in @39,-27' in p
    cat=Catalog.load()
    occupied={}
    def collect(l,s,a=0,b=0):
        for e in l.entities.values():
            for x,y in l.cells(cat,e):
                occupied[x+a,y+b]=s,e.name,l.dir(e) or 0,dict(e.attrs)
    initial=read_reading('history90_layout.json').layout
    collect(initial,'bootstrap')
    for stem,a,b,tail in re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)([^\n]*)',p):
        if stem in stamps or 'on platform-' in tail:continue
        collect(read_layout(stem+'.fkp'),stem,int(a),int(b))
    a=read_layout('gantryprime.fkp')
    b=read_layout(PRIME+'.fkp')
    def positions(l):
        return {(e.name,l.xy(e),l.dir(e) or 0) for e in l.entities.values()}
    assert positions(a)==positions(b)
    # Preserve both working pickups in place while the supply modules are ghosts.
    for q in ((20,34),(28,34)):
        def pickup(stamp):
            e,=[e for e in stamp.entities.values() if stamp.xy(e)==q]
            return e.name,stamp.dir(e) or 0,dict(e.attrs)
        assert pickup(initial)==pickup(b)
        assert f'decon {q[0]},34,{q[0]},34' not in p
    assert occupied[1,0][1:3]==('inserter',8)
    if not local:del occupied[1,0]
    small={q for q,(_,n,_,_) in occupied.items() if n=='small-electric-pole'}
    medium={q for q,(_,n,_,_) in occupied.items() if n=='medium-electric-pole'}
    relays=[(-14,-23),(8,8),(-81,47),(270,-22),(54,0)]
    assert all(occupied[q][1]=='roboport' for q in relays)
    def cheb(q,r):return max(abs(i-j) for i,j in zip(q,r))
    from kw_masonry import terrain
    _,wet,_,chunks=terrain()
    wires=list(TIES)
    required=set()
    arms=[]
    total=Counter()
    for stem in stamps:
        l=read_layout(stem+'.fkp')
        for e in l.entities.values():
            q=x,y=l.xy(e)
            total[e.name]+=1
            if e.name=='small-electric-pole':required.add(q)
            if 'inserter' in e.name:arms.append(q)
            radius=25 if e.name in ('storage-chest','passive-provider-chest') or 'logistic_condition' in dict(e.attrs) else 55
            assert min(cheb(q,r) for r in relays)<radius,('coverage',q)
            for t in l.cells(cat,e):
                assert t not in occupied,(stem,t,occupied.get(t))
                assert t not in wet and (t[0]//32,t[1]//32) in chunks,('terrain',t)
        wires.extend((l.xy(l.entities[w.a]),l.xy(l.entities[w.b])) for w in l.wires if w.colour=='copper')
        collect(l,stem)
    for _ in wires:
        for a,b in wires:
            assert dist(a,b)<=7.5
            if a in small or b in small:small.update((a,b))
    assert required<=small,required-small
    for q in arms+[(3,-2),(5,-2),(7,0),(9,0),(-1,0),(0,-1),(4,-4),(0,2)]:
        assert any(cheb(q,p)<=2 for p in small) or any(cheb(q,p)<=3 for p in medium),('power',q)
    def cap_at(q,item,n):
        v=occupied[q][3]['logistic_condition']
        if isinstance(v,str):v=json.loads(v)
        assert v['first_signal']['name']==item and v['constant']==n
    cap_at((3,-2),'small-electric-pole',260)
    cap_at((7,0),'copper-cable',160)
    if local:
        cap_at((1,0),'roboport',3)
        cap_at((-15,55),'roboport',8)
        assert occupied[-16,53][3]['recipe']=='roboport'
        assert occupied[-14,58][3]['recipe']=='iron-gear-wheel'
        assert 'request @-19,53 requester-chest advanced-circuit=45' in p
    else:cap_at((1,0),'roboport',8)
    for q,k,d in [((3,-2),'inserter',8),((5,-2),'inserter',0),((-1,0),'inserter',0),
                  ((0,-1),'long-handed-inserter',0),((1,0),'inserter',8),((267,-18),'inserter',12)]:
        assert occupied[q][1:3]==(k,d),(q,occupied[q])
    for q in ((3,-1),(-19,53) if local else (-1,-1),(7,-1)):assert occupied[q][1]=='requester-chest'
    for x in (27,29):assert occupied[x,-33][1:3]==('transport-belt',4)
    for x in range(27,31):assert occupied[x,-35][1:3]==('transport-belt',4)
    assert occupied[31,-35][1:3]==('transport-belt',8)
    assert occupied[31,-34][1:3]==('transport-belt',4)
    assert occupied[266,-18][0]=='kw_chip12_red'
    assert occupied[-38,-17][3]['recipe']=='stone-furnace'
    for x in (-75,-74):
        assert occupied[x,60][1:3]==('transport-belt',4)
        cap_at((x,61),'steel-plate',180)
    from fk.physics.lanephys import fed
    assert occupied[-77,65][1:3]==('transport-belt',4)
    assert occupied[-76,65][1:3]==('inserter',12)
    assert 'coal' in str(occupied[-76,65][3]['filters'])
    assert total['long-handed-inserter']==0
    def trace(points):
        for (x,y),(u,v) in zip(points,points[1:]):
            d={(0,-1):0,(1,0):4,(0,1):8,(-1,0):12}[u-x,v-y]
            assert occupied[x,y][1:3]==('transport-belt',d),(x,y)
    trace([(-74,62),(-75,62),(-75,63),(-75,64),(-74,64),(-73,64),
           (-73,65),(-73,66),(-73,67),(-74,67),(-74,66)])
    trace([(-75,65),(-74,65),(-74,66),(-75,66)])
    lanes,lost=fed('belt',12,[(0,{'L':{'iron-plate'},'R':{'iron-plate'}}),
                              (8,{'L':{'coal'},'R':{'coal'}})])
    assert not lost and {tuple(items) for items in lanes.values()}=={('coal',),('iron-plate',)}
    for x in range(-103,-74):
        assert occupied[x,66][1:3]==('transport-belt',12)
        assert occupied[x,71][1:3]==('transport-belt',4)
    for x in CENTRES:
        for y in (67,70):assert occupied[x,y][1:3]==('inserter',0)
        assert occupied[x,69][1]=='stone-furnace'
    print('Power, reserve conditions, tap directions and construction reach checked.',total)
    for n in ('stone-furnace','steel-furnace'):
        count=len(CENTRES)
        speed=cat.entity(n)['crafting_speed']
        print(n, count*60*speed/cat.recipe('steel-plate')['energy'],'steel/min')
    for item,n in [('roboport',55),('small-electric-pole',400)]:
        r=cat.recipe(item)
        print(item,n,{i['name']:i['amount']*n//r['products'][0]['amount']for i in r['ingredients']})


if __name__=='__main__':
    if '--check' not in sys.argv:build()
    check()

# Shared stores
