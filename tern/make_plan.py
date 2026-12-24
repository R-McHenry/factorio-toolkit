"""Writes the plan's repetitive lines (fuel, ore loads) from the layouts, so coordinates never drift."""
from fk.api import *
import sys,json
from camp import camp
from east import site,CLOCKS
from east import bill as BILL
from rockets import send,hub,ship,N,loads,ready,SILOS
import land
EFE=4
EAST=(146,22)      # beside the depot's chests
def origins(fkp,*names):
    l=read_layout(f'out/{fkp}.fkp'); return [(e.name,)+tuple(l.xy(e)) for e in l.entities.values() if e.name in names]
def load(fkp,item,n,*names,ind='  '):
    return '\n'.join(f'{ind}carry {item} {n} in @{x},{y}' for _,x,y in sorted(origins(fkp,*names),key=lambda t:(t[2],t[1])))
F,B='stone-furnace','burner-mining-drill'
M1,M2,M3='@12,-7','@12,-4','@12,-1'
M6='@-10,7'
# (from 38m on: three slots on the mall's own belts, which the robots need not feed)
S1,S2,S3='@49,39','@59,39','@54,39'
HAND={M1:'@13,-7 fast-inserter',M2:'@13,-4 fast-inserter',M3:'@13,-1 fast-inserter',M6:'@-9,7 inserter','@12,7':'@13,7 inserter',S1:'@51,40 fast-inserter',S2:'@61,40 fast-inserter',S3:'@56,40 fast-inserter'}
def swap(m,name,ind='  '):
    """another program on a maker. Its hand may hold the last recipe's item, which would stop it for
    good: turned round once the new recipe is in, it puts that back in the chest (before, it would only
    fetch the old product out of the machine), and then turns back."""
    # (the changed machine keeps what was in it, and the turned hand fetches that too: from the bigger recipes on it stays
    # turned until the machine is empty. Turned back after two seconds the rounds' hand held a plate for good, and with it
    # the military packs, from 37m)
    back=0 if name not in LATE else 28 if m==M6 else 16
    if m==S2 and name=='stor':
        # (the giving chests' parts are the storage chests' too, so its hand holds nothing wrong; and half a second makes one: turned round, the hand
        # took it out of the machine and stood with it for good, and not one port was made in that run)
        return f'{ind}paste out/s_{name}.fkp {m} ghosts'
    if m in (S1,S2,S3):
        # (a slot's request hand waits with the old recipe's part in its fingers, and the new recipe never wants it: a belt for a
        # laboratory kept the second assemblers' maker still from 48m on. It gives the part back to its chest first)
        x,y=map(int,HAND[m].split()[0][1:].split(',')); R=[f'@{x},{y-2} {k}' for k in ('inserter','fast-inserter')]     # (whichever of the two stands there: they are upgraded at 41m)
        both=lambda d: '\n'.join(f'{ind}turn {r} {d}' for r in R)
        return (f'{ind}paste out/s_{name}.fkp {m} ghosts\n{ind}at +1s\n{ind}turn {HAND[m]} E\n{both("W")}\n{ind}at +3s\n{both("E")}'
                f'\n{ind}at +{back or 3}s\n{ind}turn {HAND[m]} W')
    if name in ('mag120','pierce'):
        # a fast hand comes for the plates here. It takes over what the plain one held, a plate the new recipe never wants, and stood with it for
        # half an hour: no piercing round, no military pack, no rockets. Turned round once it stands, and turned back when it has let go
        h=HAND[m].split()[0]
        return (f'{ind}paste out/p_{name}.fkp {m} ghosts\n{ind}at +1s\n{ind}turn {h} inserter E\n{ind}at +25s\n{ind}turn {h} fast-inserter E\n{ind}at +{back}s'
                f'\n{ind}turn {h} fast-inserter W')
    return f'{ind}paste out/p_{name}.fkp {m} ghosts\n{ind}at +1s\n{ind}turn {HAND[m]} E\n{ind}at +{back or 3}s\n{ind}turn {HAND[m]} W'
LATE='magf fast2 furn200b gear2 refinery mag60 mag120 pierce turret12 turretf furn200 am2 pumpjack chem schest pass port engine boil40 solar solareq labs32 proboport labs spack smod fast3 collect crush efurn thrust stor stick mpole cabl pmod tank turb opump barrel reqc repair'.split()
def rounds(name,t0,t1,step):
    return ''.join(f'\n  at {t//60}m{t%60:02d}s\n  paste out/{name}.fkp @0,0 ghosts' for t in range(t0,t1+1,step))
from fk.layout import text as _t
def bill(name):
    from scripts.bill import bill_of
    l=read_layout(f'out/{name}.fkp')      # what the part brings, not the standing poles its wires name
    l=l._replace(entities={k:e for k,e in l.entities.items() if not k.startswith('+stands')},wires=())
    return {l.item:l.count for l in bill_of(l).lines}
STACK={'transport-belt':100,'inserter':50,'long-handed-inserter':50,'stone-furnace':50,'small-electric-pole':50,'pipe':100,'pipe-to-ground':50}
def truck(name,*stops,load=45,share=0.8,only=None,ahead={},trash='yes'):
    """the spider as a truck: loads at the mall, where the logistic robots' trips are short, four fifths of
    a part's bill, walks to the site and lets its twenty robots build out of its trunk"""
    skip=('roboport','passive-provider-chest','storage-chest','requester-chest')
    b={k:max(1,int(v*share)) for k,v in (only or bill(name)).items() if k not in skip}
    # (`ahead`: the next site's parts, asked for already: what the robots bring while it stands here is brought once)
    for k,v in ahead.items(): b[k]=b.get(k,0)+v
    want=' '.join(f"{k}={v}" for k,v in b.items())
    out=f"""  game --file spider.lua requests clear trash={trash} construction-robot=20 {want}
  game --file spider.lua go 28,33
  when arrived kit-spider
  at +{load}s
"""
    for x,y,t in stops: out+=f"""  game --file spider.lua go {x},{y}
  when arrived kit-spider
  at +{t}s
"""
    return out.rstrip('\n')
def nest(n,rear,front,boxf,boxr):
    """turrets a stride apart: a rear row first, the front row under its guns, then both taken up"""
    return f"""  game --file spider.lua go {rear}
  when arrived kit-spider
  {n}1: paste out/sweep_{n}1.fkp @0,0 ghosts
  at +20s
  game --file spider.lua go {front}
  when arrived kit-spider
  {n}2: paste out/sweep_{n}2.fkp @0,0 ghosts
  at +45s
  decon {boxr}
  at +20s
  decon {boxf}
  at +30s"""
def sweep(n,steps,boxes):
    """the same in as many strides as the nest is deep: each row set down under the guns of the one
    before, sixteen turrets and their magazines carried from row to row"""
    out=[]
    for k,((go,wait),box) in enumerate(zip(steps,boxes),1):
        out+=[f'  game --file spider.lua go {go}','  when arrived kit-spider',f'  {n}{k}: paste out/sweep_{n}{k}.fkp @0,0 ghosts',f'  at +{wait}s']
        if k>1: out+=[f'  decon {boxes[k-2]}','  at +15s']
    return '\n'.join(out+[f'  decon {boxes[-1]}','  at +20s'])
GUARD=sorted((x,y) for _,x,y in origins('b_nguard','gun-turret'))
def floor_(part,s): return f"  game --file floor.lua {s} "+open(f'out/{part}.floor').read()
def station(P='S1',srf='platform-1',P2='S2',srf2='platform-2'):
    # two stations off two silos, then the ship's half on the first: a platform makes thirty-four packs a minute however many collectors it has (one and
    # a half ice chunks a minute reach it), and the engine and Vulcanus are fifteen hundred packs. The first silo sends the first hub with its machines,
    # the second, which stands some minutes later, the second; then both send the guns, the engine and the rest of the ground
    A=dict(BILL('p1a_1')); A['space-platform-foundation']=140; B=dict(BILL('p1b_1')); B['space-platform-foundation']=264
    LA=loads(A)
    # (water for the engine's tanks in barrels, iron for the rounds: a thousand plates are two hundred and fifty magazines, a rocket of magazines a hundred)
    L=loads(B)+[[('water-barrel',60)],[('iron-plate',1000)],[('iron-plate',1000)]]
    def up(hub_,part,to,sf,s):
        return hub(to,s=s)+[f'  {hub_}: paste out/nil.fkp @0,0 ghosts',f'  {part}: paste out/p1a_1.fkp @0,0 ghosts on {sf}',floor_('p1a',sf)]+[q for l in LA for q in send(l,to,s=s)]
    a=up('hubup','p1a',P,srf,0)+[f'  p1b: paste out/p1b_1.fkp @0,0 ghosts on {srf}',floor_('p1b',srf)]; b=up('hubup2','p2a',P2,srf2,1)
    # (the first silo has the next rocket too, and two of every three after it)
    for k,l in enumerate(L): (b if k%3==2 else a).extend(send(l,P,s=1 if k%3==2 else 0))
    return ('[ when built silo\n  paste out/b_shiptaps.fkp @0,0 ghosts\n'+'\n'.join(a)+'\n  up1: paste out/nil.fkp @0,0 ghosts\n]\n'
        '[ when built silo2 and built hubup\n'+'\n'.join(b)+'\n  up2: paste out/nil.fkp @0,0 ghosts\n]\n'
        # the barrels are empty by the time the last load of iron is up; the same assembler makes the rounds from there on, forty-five a minute
        f'[ when built up1 and built up2\n  at +60s\n  recipe @6,3 assembling-machine-2 firearm-magazine on {srf}\n  shipup: paste out/nil.fkp @0,0 ghosts\n]')
STATION=station()
def vulcanus(P='S1'):
    # the load for the first works on Vulcanus, seven rockets off both silos, then the spider alone in one, its trunk empty; the flight; the landing as
    # it was tried on the bench (`python land.py`)
    x,y=SILOS[0]; L=loads(dict(land.V1,**land.V1B)); a,b=[],[]
    for k,l in enumerate(L): (b if k%2 else a).extend(send(l,P,s=k%2))
    a+=['  when built vup2','  game --file spider.lua go 105,70','  when arrived kit-spider','  game --file spider.lua requests clear trash=yes','  game --file spider.lua trash unrequested=yes','  at +100s',
        f'  when {ready(0)} and research planet-discovery-vulcanus',f'  game --file spider.lua board x={x} y={y}','  at +30s',f'  game --file spider.lua launch x={x} y={y} platform={P}','  at +70s',
        f'  game --file platform.lua go name={P} to=vulcanus','  at +60s','  game --file hub.lua','  at +240s','  game --file hub.lua']
    K=dict(land.V1B,carbon=200)
    return ('[ when built shipup\n'+'\n'.join(b)+'\n  vup2: paste out/nil.fkp @0,0 ghosts\n]\n'
        '[ when built shipup\n'+'\n'.join(a+land.down(land.V1,P,'vulcanus',140,42)+land.v_first(bulk=K))+'\n]\n'+'\n'.join(land.CLOCKS))
VULC=vulcanus()
EFSN='efs%d'%len(__import__('json').load(open('out/efs.pieces.json')))
POLES='''  paste out/p_pole2.fkp @12,3 ghosts
  at +1s
  turn @13,7 inserter E
  at +4s
  turn @13,7 inserter W'''
GP=__import__('json').load(open('out/guards.json'))
round_=lambda part,n: '\n'.join(f'  carry firearm-magazine {n} in @{x},{y} --name gun-turret' for x,y in GP[part])
def guard(part,x,y,n=8):
    # guns out of the spider's trunk at a far work, with their first rounds: a raid's survivors walk to whatever is built next (sixteen engines
    # of forty in eight minutes, on the bench)
    return f'  game --file spider.lua go {x},{y}\n  when arrived kit-spider\n  {part[2:]}: paste out/{part}.fkp @0,0 ghosts\n  at +25s\n{round_(part,n)}\n  at +14s'
ROUNDS='\n'.join(f'  carry firearm-magazine 7 in @{x},{y} --name gun-turret' for x,y in GUARD)
def hunt(n):
    # single nests taken on the way: two spawners were all that lived west of the home till 85m, and everything that fell on the western iron, on the
    # copper's power line and on the smelter came out of them
    return '  game --file autofire.lua\n'+camp(n)
# (the smelter's own ore: from where its coal road's end is in reach; five minutes at the most)
CUH='''  game --file spider.lua go -52,34
  when arrived kit-spider
  cuh: paste out/b_cuh.fkp @0,0 ghosts
  game --file clear_g.lua -64,20,-40,48
  when built cuh or built cuht'''
def pasteall(tag,name,a=1,b=None):
    """the pieces a..b of a cut part as they stand in its file, one order after another"""
    n=len(json.load(open(f'out/{tag}.pieces.json'))); return chr(10).join(f'  {name}{q}: paste out/{tag}_{q}.fkp @0,0 ghosts' for q in range(a,(b or n)+1))
def clocks():
    # (a site written after the last of these stretches brings a stretch of its own to the very end, and a tag that starts with v: latch.py leaves it out of the padding)
    r=chr(10).join(CLOCKS); CLOCKS.clear(); return r
def arms(made,tag,late,more=''):
    """beside the rockets' own chest till two launchers are full (a hundred tiles nearer than the mall: two hundred in a minute, not sixty-six)"""
    CLOCKS.append(f'[ when built {tag}ask\n  at +110s\n  {tag}askt: paste out/nil.fkp @0,0 ghosts\n]')
    return f"""  game --file spider.lua go 118,38
  when arrived kit-spider and have rocket >= {made} or arrived kit-spider and time >= {late}
  game --file spider.lua requests clear trash=no construction-robot=20{more} rocket=200
  game --file autofire.lua
  {tag}ask: paste out/nil.fkp @0,0 ghosts
  at +50s
  when robots logistic idle >= 20 or built {tag}askt"""
import portcut
plan=f'''# tern.plan (written by make_plan.py)
from start
# -- power first. Two boilers make steam on the kit's spare turbines before the first minute, on two
# grids, the roboport's and the makers'; the reactor stands on its exchangers and is warm at 2m45s
# ten of the port's forty robots move into the spider before anything is ordered: from its trunk each places
# twelve parts a minute where it stands, from a port one or two. Both its roboports are full with twenty
cut @10,14 medium-electric-pole @14,14 medium-electric-pole copper
cut @10,18 medium-electric-pole @14,18 medium-electric-pole copper
makers: paste out/o_makers.fkp @0,0 ghosts
paste out/p_cable.fkp {M1} ghosts
paste out/p_boiler.fkp {M2} ghosts
paste out/p_furnace.fkp {M3} ghosts
plant: paste out/o_plant.fkp @0,0 ghosts
carry uranium-fuel-cell 1 in @-21,-17
paste out/f_boil_b.fkp @0,0 ghosts
paste out/f_boil_a.fkp @0,0 ghosts
[ when made stone-furnace >= 2
  kilns: paste out/o_kilns.fkp @0,0 ghosts
  when made stone-furnace >= 4
  paste out/f_kilns_fe.fkp @0,0 ghosts
]
# -- the first iron line: the spider takes its parts in its own trunk and its ten robots build it
# where it stands. Burner drills and furnaces need no grid, so this does not wait for steam
[ game --file spider.lua requests construction-robot=20 transport-belt=80 burner-mining-drill=10 inserter=22 medium-electric-pole=8 coal=100 roboport=1 storage-chest=3
  game --file spider.lua requests stone-furnace=20
  when made stone-furnace >= 28
  at +4s
  # the coal pit first, then the line: the spider's robots do both, the first roboport's stay home
  game --file spider.lua go 30,57
  at +3s
  south: paste out/o_south.fkp @0,0 ghosts
  paste out/f_pit.fkp @0,0 ghosts
  at +10s
  game --file clear.lua -15,65,5,88
  line: paste out/o_kilnline.fkp @0,0 ghosts
  game --file spider.lua go -9,72
  paste out/f_line.fkp @0,0 ghosts
  at +45s
  # its robots refuel the line from its trunk, which logistic robots keep in coal
  game --file spider.lua go -6,66
  game --file spider.lua requests clear trash=yes coal=150 construction-robot=20
  # (and from here it reaches the first iron column's site too: ten robots a few tiles from their work
  # place more than the network's forty from their ports)
  when built coal
  game --file spider.lua requests transport-belt=53 inserter=24 stone-furnace=12 electric-mining-drill=8 small-electric-pole=2 medium-electric-pole=4
  game --file spider.lua go -13,64
]
# (until the electric columns carry the iron. The last round is before the line is ordered out: a round pasted a minute after
# that put ten of its drills back, on the ore belt of the third iron column, and it stood without ore for good)
[{rounds('f_line_d',205,1256,105)}
]
[{rounds('f_line_f',200,1256,175)}
]
[ at 3m20s
  paste out/f_pit.fkp @0,0 ghosts
  at 5m
  paste out/f_pit.fkp @0,0 ghosts
  at 6m40s
  paste out/f_pit.fkp @0,0 ghosts
  at 8m20s
  paste out/f_pit.fkp @0,0 ghosts
  # the coal row takes over: the pits go, and their chests are wanted
  when built coal
  at +20s
  decon 32,55,37,61
  decon 38,57,44,63
]
# -- the makers' programs. The first lab opens the red pack's recipe, so labs come first
[ when made copper-cable >= 60
{swap(M1,'gear')}
  when made iron-gear-wheel >= 75 and made burner-mining-drill >= 6 and time >= 2m48s
{swap(M1,'red')}
  when made automation-science-pack >= 8
{swap(M1,'gear')}
]
[ when built mall2
  # the mall's own gears reach the network now: assemblers for the circuit block and the science row
{swap(M1,'am1')}
  # gears for the labs its neighbour makes, then for the turrets: nothing else gives the network any
  when built cir
{swap(M1,'gear2')}
]
# gears and pipes to ground for the network off the south's iron road: robots feeding a maker carry two plates a gear and
# ten pipes for two undergrounds, and the stock of gears stood at none from 22m to 62m
[ when built fes or built fe4
  net: paste out/b_net.fkp @0,0 ghosts
  game --file clear_g.lua 28,27,56,33
  # undergrounds and more pipes beside them: the mall's own stand last on its iron lane, and nine undergrounds kept the oil,
  # blue science and the yard unfinished from 45m to 66m
  when built net or robots construction idle >= 20
  ugs: paste out/b_ug.fkp @0,0 ghosts
  game --file clear_g.lua 48,23,67,34
]
[ when built fe4 or built sci
  pipes: paste out/b_pipes.fkp @0,0 ghosts
]
[ when built mall and made burner-mining-drill >= 22 or built mall and time >= 9m15s
  # wooden poles for the first columns: the medium ones want steel
{swap(M6,'pole')}
  when built cu1 and made small-electric-pole >= 60 and research fast-inserter
  # a few fast hands first: the kit's twenty are placed, and the circuit block waits for one
{swap(M6,'fast')}
  when made fast-inserter >= 12
{swap(M6,'cable3')}
  # then poles, before anything that wants them is ordered: a hundred and eighty of the wooden ones by the time the
  # science row stands. Without them it stood dark for nine minutes, eight hundred logs in the chests
  when have copper-cable >= 100
{swap(M6,'pole')}
  when made small-electric-pole >= 190 and research fast-inserter
{swap(M6,'fast')}
  # two hundred and fifty more for the copper, the oil and the eastern iron
  when made fast-inserter >= 24
{swap(M6,'pole')}
]
[ when made boiler >= 2
{swap(M2,'circuit')}
  when made electronic-circuit >= 20
{swap(M2,'lab')}
  labs: paste out/o_lab.fkp @0,0 ghosts
  when made lab >= 2
{swap(M2,'red')}
  # cable and circuits for the first assemblers, then assemblers: the cable-circuit pair takes over
  when made automation-science-pack >= 8
{swap(M2,'cable')}
  when made copper-cable >= 115
{swap(M2,'circuit')}
  when built makers2 and made electronic-circuit >= 34
{swap(M2,'am1')}
  # the mall's last hands: the kit's fifty are in the first furnaces by now
  when made assembling-machine-1 >= 14
{swap(M2,'ins')}
  # cable for the wooden poles
  when built mall
{swap(M2,'cablep')}
  # hands set the pace until the circuit block stands: the mall's own circuits make sixty a minute and
  # drills and assemblers eat them, while the pair's sit in the network. A second maker of inserters
  when built cu1
{swap(M2,'ins3')}
  # the first twenty labs, before the row that feeds them stands
  when built cir
{swap(M2,'labs')}
]
[ when made stone-furnace >= 36
{swap(M3,'burner')}
  when made burner-mining-drill >= 7
{swap(M3,'red')}
  when research automation
{swap(M3,'am1')}
  when made assembling-machine-1 >= 3
{swap(M3,'furnace')}
  when made stone-furnace >= 48
{swap(M3,'am1')}
  when made assembling-machine-1 >= 14
{swap(M3,'furnace')}
  # splitters and undergrounds past the kit's: cheap, and a road without its splitter carries nothing
  # (after the furnaces of the first two iron columns: those want only stone, and with the iron they earn
  # the rest follows; the other way about, undergrounds waited for iron and the iron for four furnaces)
  when built cu1 and made stone-furnace >= 124
{swap(M3,'split')}
  when made splitter >= 10
{swap(M3,'ug')}
  # (no more than the columns want: left at it to 40, it held the network's iron at nothing from 30 to 34m, and the labs had
  # no gears. The furnaces' own maker stands by the stone, so this one is soon full and rests)
  when made underground-belt >= 14
{swap(M3,'furnace')}
]
# the game's queue holds seven. What waits for the trigger is refused, and whatever is asked for after it fills the queue in
# its place: sulfur once stood behind energy distribution, research speed and solar for eleven minutes. So each list is
# short, and ends where something opens
on research repeat 10s when alert no-research do research automation electric-mining-drill logistics logistic-science-pack fast-inserter steel-processing stone-wall military gun-turret automation-2 engine fluid-handling oil-gathering military-2 military-science-pack
# (oil processing opens when the first well flows, not in a laboratory. Red circuits first: their row fills while the rest is read)
[ when research oil-processing
  # (sulfur and explosives first: the mines are what stands between the base and the swarms of 63 and 68m, and the rest of the
  # red and green packs are spent on the same seven names either way)
  research sulfur-processing explosives plastics advanced-circuit chemical-science-pack flammables electric-energy-distribution-1
]
on research2 repeat 10s when alert no-research and research explosives do research battery advanced-oil-processing lubricant electric-engine robotics construction-robotics worker-robots-storage-1 worker-robots-speed-1 repair-pack physical-projectile-damage-1 weapon-shooting-speed-1 modules speed-module worker-robots-speed-2 research-speed-1 electric-energy-distribution-1 logistic-robotics heavy-armor modular-armor solar-energy solar-panel-equipment advanced-material-processing personal-roboport-equipment processing-unit concrete physical-projectile-damage-2 weapon-shooting-speed-2 low-density-structure research-speed-2 flammables rocket-fuel advanced-material-processing-2 productivity-module rocket-silo
# -- steam: one grid again, then the second roboport with the coal, the mall
[ at 2m48s
  paste out/o_ports.fkp @0,0 ghosts
  paste out/o_spine.fkp @0,0 ghosts
  paste out/l_west.fkp @0,0 ghosts
  west: paste out/o_west.fkp @0,0 ghosts
  when made assembling-machine-1 >= 3
  makers2: paste out/o_makers2.fkp @0,0 ghosts
  paste out/p_burner2.fkp {M6} ghosts
  when made assembling-machine-1 >= 5
  paste out/o_makers3.fkp @0,0 ghosts
  when made assembling-machine-1 >= 7
  mall: paste out/o_mall_a.fkp @0,0 ghosts
  when built mall
  # the mall eats first now: one hand at the network's tap instead of two
  decon -2,34,-2,35
]
[ at 1m55s
  paste out/f_boil_a.fkp @0,0 ghosts
]
# stone from the third minute, two burner drills: the kit's is gone by the seventh and every furnace after waited for it
# (after the western copper's drills: every plate of copper before the 12th minute is a circuit of the first drills)
[ when built west or time >= 8m
  stone0: paste out/o_stone0.fkp @0,0 ghosts
  when built stone0
  carry coal 10 in @59,-15
  carry coal 10 in @63,-17
  at +4m
  carry coal 10 in @59,-15
  carry coal 10 in @63,-17
  at +4m
  carry coal 10 in @59,-15
  carry coal 10 in @63,-17
]
[{rounds('f_west_d',240,870,105)}
]
[{rounds('f_west_f',250,850,175)}
]
[ at 2m50s
  paste out/f_k1.fkp @0,0 ghosts
  paste out/f_k2.fkp @0,0 ghosts
  at 5m
  paste out/f_k2.fkp @0,0 ghosts
  at 7m
  paste out/f_k2.fkp @0,0 ghosts
  # the kit's ore is smelted, and the chests are wanted: none can be made before construction robotics
  when built fe1
  decon -2,-15,4,-11
  decon 0,-9,1,-9
  decon 0,-7,1,-7
  decon -2,-5,4,-1
]
# -- the permanent raw stage, as the mall makes its drills
# (not before the mall stands: the columns would take the belts its own belt machine waits for)
[ when built mall and research electric-mining-drill
  # coal before all: the burner line goes out without it
  coal: paste out/b_coal.fkp @0,0 ghosts
  when built coal
  # stone first: every furnace is five of it and the kit's is gone by now. Then the iron column, three
  # hundred plates for two hundred and forty a minute; its parts go to the spider's trunk, so that what
  # the mall makes next is shared with copper only after it has them
  # (the burner pair and its chest make room for the electric one: the kit has one chest of that kind to spare, and it
  # sends its stone on to the stores by the makers)
  decon 59,-17,63,-15
  fe1: paste out/b_fe1.fkp @0,0 ghosts
  at +20s
  stone: paste out/o_stone.fkp @0,0 ghosts
  at +20s
  # copper: until its column stands every plate is a sixty-tile robot trip from the west kiln
  cu1: paste out/b_cu1.fkp @0,0 ghosts
  coal2: paste out/b_coal2.fkp @0,0 ghosts
]
# the copper of the mall's lower row, fifteen belts, while belts lie in stock: ordered with the columns' three hundred they
# stood open from 19 to 24m, and every drill waited for a circuit. (The whole row first was worse: it took the copper
# column's hands)
[ when built mall and time >= 17m
  paste out/o_mall_bcu.fkp @0,0 ghosts
]
[ when built cu1 or robots construction idle >= 28 and time >= 14m
  paste out/o_mall_a2.fkp @0,0 ghosts
  mall2: paste out/o_mall_b.fkp @0,0 ghosts
  # iron before everything it buys: the second column earns its own plates back in two minutes
  when built fe1 or robots construction idle >= 28 and time >= 14m
  # belts first: every line after this waits for them, and they are cheap
  cell: paste out/b_cell.fkp @0,0 ghosts
  fe1w: paste out/b_fe1w.fkp @0,0 ghosts
  fe2: paste out/b_fe2.fkp @0,0 ghosts
  fem: paste out/b_fem.fkp @0,0 ghosts
  when built fe1w
  cir: paste out/b_cir.fkp @0,0 ghosts
  msteel: paste out/b_msteel.fkp @0,0 ghosts
  # eighty-two drills are the four columns' and the copper's: until they are made nothing else is ordered that
  # takes gears; then the last machine of the row goes over to assemblers and the chests may fill
  # (ordered with them, at 27m, a row of thirty assemblers and a hundred and fifty hands left seven drills in four
  # minutes, forty ghosts of drills waiting and a third of the furnaces without ore: a drill is twenty-three plates and digs
  # thirty a minute)
  when built cir and built fe4 or time >= 33m
  paste out/o_mall_a4.fkp @0,0 ghosts
  paste out/o_mall_b4.fkp @0,0 ghosts
  taps: paste out/b_taps.fkp @0,0 ghosts
  sci: paste out/b_sci.fkp @0,0 ghosts
  game --file clear_g.lua 28,1,78,28
  at +45s
  labs20: paste out/b_labs.fkp @0,0 ghosts
  # sixteen guns for the west and eight for the north by the hour: they came at two a minute from 47m, and eight never came
  when research gun-turret and time >= 33m
  paste out/o_mall_b4t.fkp @0,0 ghosts
]
# the second western road shares with the mall's: it stood full to the first mines while the mall took two hundred and
# seventy plates a minute out of its own and wanted twice that. (A splitter is refused while the belts under it stand: once
# asked too soon, the gap stayed and the mall with it)
[ when built cir and built fe4 or time >= 33m
  decon 4,32,4,33
  at +10s
  paste splitter @4,33 E ghosts
  at +20s
  paste splitter @4,33 E ghosts
  at +35s
  paste splitter @4,33 E ghosts
  at +60s
  paste splitter @4,33 E ghosts
  at +2m
  paste splitter @4,33 E ghosts
]
# the spider stays by the burner line while that carries the iron: its fuel is a coal a trip, and forty
# robots of the network's would do nothing else. Then it follows the building sites with a trunk of parts
[ when built fe1
{truck('b_fe2',(-22,48,25),(-20,74,25),(-10,40,20))}
  when built fe1w and time >= 21m50s
{truck('b_fe3',(14,84,30),(-10,76,25))}
{truck('b_fe4',(24,84,30),(-6,76,20))}
  when built cir and built fe4 or time >= 32m
{truck('b_sci',(40,12,25),(62,10,25))}
{truck('b_labs',(62,-5,20),(50,-5,15),load=35)}
  # a small rich patch in the west, a hundred and ninety belts away: its ore fills the home columns' empty furnaces
{site('wfe','b_wfe',unless='time >= 37m')}
  # a site of its own: the northern copper, mine, road and smelter, all out of its trunk, then its coal
  # In two walks, belts and furnaces before hands and drills: the home columns want every drill of the first
  # eighty-two (five that went out with the spider cost three hundred plates a minute), and three hands it had not
  # got held it at one spot for six minutes
  # the oil's pipes in the north-east corner stand half a tile outside the ports' reach: with them it runs, without them not
{truck('b_oil',(96,-27,35),(88,40,25),load=45,share=.7,ahead={'transport-belt':200,'electric-mining-drill':16,'small-electric-pole':24},trash='no')}
  spoil: paste out/nil.fkp @0,0 ghosts
]
[ when built spoil
  # (at 43m, not after blue science: from 42 to 52m two hundred parts were set down in all, with fifty robots idle, the spider waiting for
  # pumps, and forty drills and seven hundred belts in the chests. iron had stood at sixteen hundred and fifty plates a minute since the 40th minute, all of it used, with a
  # hundred and twenty drills in stock)
  # the east's iron to the science row's road: nine hundred plates a minute more than the home furnaces make. The mines and a hundred
  # tiles of belt are the spider's; the smelters are the home robots' (`efb`)
{site('efs',unless='time >= 48m',spare=1.08)}
  spefs: paste out/nil.fkp @0,0 ghosts
]
[ when built spefs
  # the oil field: seven wells and their trunk, before the copper and the blue row. Five of seven refineries stood dry till 64m, the pumps for it lay in stock
  # from 50m on, and the mine maker had waited five minutes for sulfur by then, while the northern nests sent sixty at a time
  # (out of a list of its bill and by its pieces: with four plain pipes too few on board no far well ever gave a drop, and the
  # mine maker stood without gas from 50 to 68m)
{site('field','b_field',wait='have pumpjack >= 7',unless='have pumpjack >= 7 and have small-electric-pole >= 41 and time >= 53m',extra={'gun-turret':6,'firearm-magazine':48})}
  spfield: paste out/nil.fkp @0,0 ghosts
]
[ when built spfield
  # first six guns to the western iron, two minutes while blue's parts are still being made: swarms of forty came there at 62 and at 83m, and
  # ate its sixteen drills, the six guns set down with hardly a round a minute before, and all ten robots of the spider
  game --file spider.lua go 27,45
  when arrived kit-spider and have gun-turret >= 6 and have firearm-magazine >= 42 or arrived kit-spider and time >= 58m
  game --file spider.lua requests clear trash=no construction-robot=20 gun-turret=7 small-electric-pole=8 firearm-magazine=60
  at +30s
  when robots logistic idle >= 12 or time >= 59m
{guard('b_wguard',-146,80,9)}
  # blue science out of its trunk: five hundred parts seventy tiles from the mall's chests
  # (while it builds here its robots' next load comes aboard, all but the belts, the guns and the rounds: the furnaces lie next door. And its
  # last asks are cleared, or the base fills up again what it sets down: twenty assemblers rode along to the end)
{site('blu','b_blue',unless='time >= 57m',spare=1.02,after={2:'  game --file spider.lua requests clear trash=no construction-robot=20 stone-furnace=50 inserter=100 small-electric-pole=52 underground-belt=15 splitter=2 fast-inserter=3 transport-belt=260'})}
  blue: paste out/b_blue.fkp @0,0 ghosts
  spblue: paste out/nil.fkp @0,0 ghosts
]
[ when built spblue
  # on the way six guns for the western iron: three small biters came there at 70m, ate it drill by drill, and with it went the ore of
  # forty furnaces at home, all the steel, and the blue packs
  # the south-western copper: eight million on one patch, ore home on one belt, eight hundred belts. Half of it fills the column that was
  # drawn for the northern mine, half a second one. (Copper stood at five hundred plates a minute from the 56th minute to the 130th while
  # iron went from sixteen hundred to twenty-three hundred: the northern patch has room for sixteen drills, and its neighbours ate them)
  # (in two loads, the smelter and the near half of the road first: with nine hundred and forty belts to one load the spider stood at the dock
  # from 65 to 74m, twenty robots off work, and the copper came that much later)
  # (the smelter as soon as the spider is free, and seven drills on the home patch's last ground beside its ore road: its forty-eight furnaces
  # stood empty from 87 to 103m, and the spider thirteen minutes at the dock for six hundred belts, while red circuits, blue packs and robots
  # all stood for want of copper)
{site('cswg','b_csw',parts=(0,6),base=60,slack=1.2,unless='time >= 57m and have transport-belt >= 465 and have gun-turret >= 10 and made rocket >= 32',wait='have gun-turret >= 10 and made rocket >= 32',spare=1.04,sure=True,rockets=False,aboard=('stone-furnace','inserter','small-electric-pole','underground-belt'),start=hunt('v'),extra={'gun-turret':10,'firearm-magazine':12,'electric-mining-drill':7,'rocket':50},more={'transport-belt':12,'small-electric-pole':8,'underground-belt':2},after={5:guard('b_smguard',-66,-6,12),6:CUH})}
{site('cswg','b_csw',parts=(6,28),base=80,slack=1.5,load=125,sweep=((-88,26,8),),unless='time >= 66m and have small-electric-pole >= 50 and have transport-belt >= 500 and have electric-mining-drill >= 32 and have gun-turret >= 14',wait='have gun-turret >= 14',spare=1.04,sure=True,rockets=False,extra={'gun-turret':18,'firearm-magazine':100,'rocket':60},more={'transport-belt':130,'electric-mining-drill':10,'small-electric-pole':6},via=((-66,-2,16),(-70,45,6)),after={8:guard('b_wguard2',-152,70,10),16:hunt('x'),23:guard('b_csguard',-395,216)})}
  spcsw: paste out/nil.fkp @0,0 ghosts
]
[ when built spcsw
  # the copper's neighbours first, six nests eighty tiles behind the drills: put off behind the northern raid till 109m, with eighty rockets for them, they
  # lived, and ate the whole mine at 114m. And more rounds for the guns there
{arms(200,'s','103m',' firearm-magazine=100')}
{camp('s')}
  game --file spider.lua go -395,216
  when arrived kit-spider
{round_('b_csguard',8)}
  at +12s
  # then once round the north from west to east: every run settlers have come down somewhere else between the smelters and the steel works
{arms(150,'p','110m')}
{camp('p')}
  # then the west, and rounds for the guns of the western iron on the way home: they had shot their eight by 118m, and what came at 124m ate the mine and
  # the copper's road beside it, seventy belts, and the circuits stood without copper from then on
{arms(170,'w','116m',' firearm-magazine=170 gun-turret=4')}
{camp('w')}
  game --file spider.lua go -156,74
  when arrived kit-spider
  paste out/b_wguard.fkp @0,0 ghosts
  paste out/b_wguard2.fkp @0,0 ghosts
{round_('b_wguard',14)}
{round_('b_wguard2',14)}
  at +25s
  spsouth: paste out/nil.fkp @0,0 ghosts
]
[ when built spsouth
  # the nests about the circuits' ground and the plant's, before anything is set down there; the home's robots build the road meanwhile
{arms(130,'ef','122m')}
{camp('ef')}
  game --file spider.lua go 398,-150
  when arrived kit-spider
  at +6s
  efdone: paste out/nil.fkp @0,0 ghosts
]
[ when built efdone
{site('eci','b_eci',parts=(10,23),unless='time >= 118m',spare=1.03,sure=True,more={'inserter':70,'fast-inserter':6},extra={'gun-turret':9,'firearm-magazine':108},after={12:guard('b_ecguard',486,-62,12),14:guard('b_ednguard',518,-142,12)})}
  ecidone: paste out/nil.fkp @0,0 ghosts
]
[ when built westdone
  # (the spider's own work ends here: both fields that follow are the home's robots', through ports)
  ec2done: paste out/nil.fkp @0,0 ghosts
]
[ when built ecidone
  # then round and round, north and west in turn, for as long as there are rockets: a nest that settled at (223,-267) after the first tour sent
  # fifty at 153m, and the power plant, the steel works and everything that lives off them were gone in three minutes
{arms(120,'q','136m')}
{camp('q')}
  westdone: paste out/nil.fkp @0,0 ghosts
]
# -- the south field (b2): the burner line and its road give way to two iron columns and the steel. Its
# last fuel is burnt by 22m: it digs nothing more, and empty machines are one trip each to take up
[ when built fe1w and time >= 21m10s
  # (the walls' chest is one of the wood pile's, nearly empty: there is no other until steel and red circuits)
  decon 4,8,4,8
  brick: paste out/b_brick.fkp @0,0 ghosts
  furn: paste out/b_furn.fkp @0,0 ghosts
  decon -14,65,5,66
  decon -15,67,5,88
  decon -9,64,-7,64
  decon -6,59,-6,64
  decon -3,64,-3,64
  decon 2,63,2,64
  at +20s
  # both columns before the science row: they pay for it. Eight hundred plates a minute for two thousand
  fe3: paste out/b_fe3.fkp @0,0 ghosts
  game --file clear_g.lua -30,60,80,98
  at +40s
  fe4: paste out/b_fe4.fkp @0,0 ghosts
  # the south's iron to the science row, seventy belts: the iron road is then the mall's own. (A gear off a
  # robot-fed maker is three trips, and all fifty robots were at it from 26 to 42m: the mall's own cost none)
  fes: paste out/b_fes.fkp @0,0 ghosts
  game --file clear_g.lua 26,28,70,70
  # steel as soon as the science row stands: wells, refineries, second assemblers are eight hundred plates by 60m, and
  # the three furnaces by the mall make twelve a minute. Its feed is what the third and fourth columns have over
  when built fe4 and built sci or built fe4 and time >= 36m
  steel: paste out/b_steel.fkp @0,0 ghosts
]
# the port by the first makers moves to the bus's east end
[ when built sci
  decon 1,2,4,5
  at +20s
  port7: paste out/b_port.fkp @0,0 ghosts
  # the port that was taken up gave its logistic robots back as things in a chest, sixteen of the fifty: into the others
  when built port7 and have logistic-robot >= 1
  carry logistic-robot 20 in @24,7 --name roboport --inventory roboport_robot
]
# -- oil and blue science (b3): the parts come off the robot-fed makers as their techs open
# (each set up before its technology is in, its chests full when the recipe opens)
[ when research fluid-handling and made steel-plate >= 40
{swap(S2,'pumpjack')}
  when made pumpjack >= 4
{swap(S2,'chem')}
  # (eight for the wells' plastic and sulfur and for the mines' yard, which is what stands between the base and the swarms: they
  # waited behind the far field's pumps, for want of two gears, until the base was lost. Then the far field's seven)
  when made chemical-plant >= 8
{swap(S2,'pumpjack')}
  when made pumpjack >= 11
{swap(S2,'chem')}
]
# (fifty robots place a hundred and fifty parts a minute. Seven sites ordered at once, eleven hundred ghosts, had the steel
# without its coal and the grenades without their machine for a quarter of an hour: they are ordered one after another,
# by what each brings, and blue science, which nothing feeds before 55m, last)
[ when built port7 and built steel and made pipe-to-ground >= 60 or built port7 and time >= 40m
  oil: paste out/b_oil.fkp @0,0 ghosts
  game --file clear_g.lua -30,-45,130,64
]
[ when research automation-2 and built mallx
  # assemblers of the second kind: they take over the science row, half as many packs again off the same belts. Forty-four are the
  # science row's and the yard's, then the last laboratories; the rows of blue science take the next
  when built blue and made assembling-machine-2 >= 78
{swap(S3,'labs')}
  when made lab >= 48 or time >= 82m
{swap(S3,'am2')}
  # fifty of them lie in stock by then, and that is the yards to come
  # steam for the east first: forty engines, twenty boilers. (They came after the ports, off the same machine, at the 100th minute)
  when made assembling-machine-2 >= 130
{swap(S3,'engine')}
  when made steam-engine >= 52
{swap(S3,'boil40')}
  when made boiler >= 30
{swap(S3,'stick')}
  when made iron-stick >= 330
  # (a medium pole takes cable, not copper: the slot asked for plates and stood from 80m to the end, and nothing behind it on the list was ever made)
{swap(S3,'cabl')}
  when have copper-cable >= 120
{swap(S3,'mpole')}
  when made medium-electric-pole >= 45 and research repair-pack
  # (packs for the spider: it came home from each round with a third less of itself, and did not come home from the sixth)
{swap(S3,'repair')}
  when made repair-pack >= 100
  # assemblers again until the silo's modules can be made: a hundred and thirty were used up at 120m, and twenty-seven places of the eastern circuits,
  # the parts and the fuel stood empty
{swap(S3,'am2')}
  when made assembling-machine-2 >= 187 or time >= 100m
  # (and the chemical plants of the last two sites: six places stood empty to the end)
{swap(S3,'chem')}
  # (twenty-five giving chests more: not one was left from 135m on, and the second yard of platform ground stood without a place to put it)
  when made chemical-plant >= 40 or time >= 102m
{swap(S3,'schest')}
  when made steel-chest >= 90 or time >= 107m
{swap(S3,'pass')}
  # (then the second eastern field's assemblers and the second row's of processing units: fourteen were left at 138m, for twenty-six places)
  when made passive-provider-chest >= 76 or time >= 114m
{swap(S3,'am2')}
  when made assembling-machine-2 >= 226 or time >= 133m
{swap(S3,'chem')}
  when research productivity-module
{swap(S3,'pmod')}
  when made productivity-module >= 8
  # (the spider's second port was a chain of its own on this slot: it took the medium poles off it, and nothing after them was ever made)
  when research personal-roboport-equipment and made military-science-pack >= 102 or time >= 150m
{swap(S3,'proboport')}
  when made personal-roboport-equipment >= 1
{swap(S3,'smod')}
]
[ when built labs20
  labs30: paste out/b_labs2.fkp @0,0 ghosts
]
# (a machine keeps a recipe that is still locked, so the rows stand and wait for it)
# -- the general makers move to the mall's belts, chests and all (see b_mallx)
# (at 38m, behind the steel and beside the oil, it took nine minutes, and the wells waited for their pumps; at 31m it took
# the laboratories' maker away with twenty still to make, and research stood for a quarter of an hour. So: after the science
# row, two makers' chests first, and the third's when the laboratories are made)
[ when built sci
  decon 12,-8,18,-6
  decon 12,-2,18,0
  mallx: paste out/b_mallx.fkp @0,0 ghosts
  game --file clear_g.lua 42,34,67,71
  when made lab >= 34 or time >= 42m
  decon 12,-5,18,-3
  # (the steel's own belt was pasted over the splitter that turns half of it up here)
  when built steel or time >= 45m
  paste out/b_spurx.fkp @0,0 ghosts
]
# -- the far field (b4): the base's robots build the refineries, the spider the wells and the trunk
# (one site after another: the smelters for the east's iron stood nineteen minutes short of their last twenty belts, six gaps of two and
# three, while four sites more were ordered behind them. Forty robots set down fifty parts a minute whatever is on the list)
[ when built oil and research oil-processing and built efb1 or research oil-processing and time >= 53m
  ref: paste out/b_ref.fkp @0,0 ghosts
]
# -- the yard (b5): batteries, explosives and landmines, the robots' own row
# the yard's mine maker before the rest: sulfur, explosives and mines, with coal and steel for two hundred carried in by hand
[ when built ref or time >= 56m
  yardm: paste out/yardm.fkp @0,0 ghosts
  when built yardm or time >= 59m
  carry coal 50 in @108,46 --name chemical-plant
]
# rockets for the spider's launchers from the mines' own maker first: two hundred for the nests round the base, a hundred more for the
# east's. Iron and coal by hand, a hundred plates a time: fifty rockets
[ when built yardm and research rocketry
  recipe @112,45 assembling-machine-2 rocket
  carry iron-plate 100 in @112,45 --name assembling-machine-2
  when made explosives >= 40
  carry coal 50 in @108,46 --name chemical-plant
  when made rocket >= 25
  carry iron-plate 50 in @112,45 --name assembling-machine-2
  # (then off the yard's own belt: brought by robots it stood from 104 to 110m, while the steel works had every one of them)
  when built yard
  decon 109,41,109,41
  at +15s
  rkh: paste out/b_rkh.fkp @0,0 ghosts
  at +20s
  paste out/b_rkh.fkp @0,0 ghosts
  carry iron-plate 50 in @112,45 --name assembling-machine-2
  when made rocket >= 800 and research land-mine
  recipe @112,45 assembling-machine-2 land-mine
  carry steel-plate 50 in @112,45 --name assembling-machine-2
  when made land-mine >= 400
  recipe @112,45 assembling-machine-2 rocket
  carry iron-plate 50 in @112,45 --name assembling-machine-2
]
# (while the spider builds blue science next to it: the base's forty robots set down fifty parts a minute so far from the mall, and with both
# to do, and the eastern smelters' eight hundred belts on top, neither stood at 78m)
[ when built packs and built port8 or time >= 61m
  yard: paste out/b_yard.fkp @0,0 ghosts
  game --file clear_g.lua 78,20,130,64
]
# the western port has nothing left to build once the west stands, and there is no other before construction robotics: it goes
# to the east end of the bus, and what the mall makes rides after it: a belt round the south to a chest by the port at (75,29) and
# two in the middle of the east. (A robot flies port, chest, ghost, port: a hundred and ninety tiles for blue science out of the
# mall's own chests, forty robots a hundred parts a minute; sixteen of forty were on the way home with nothing to do)
[ when built wfe5 or time >= 42m
  decon -40,18,-37,21
  at +12s
  port8: paste out/b_p8.fkp @0,0 ghosts
  when built port8 and have logistic-robot >= 1
  carry logistic-robot 20 in @125,20 --name roboport --inventory roboport_robot
]
[ when built port8 and have construction-robot >= 1
  carry construction-robot 20 in @125,20 --name roboport --inventory roboport_robot
]
# (one thing at a time from here on: a ghost that finds no robot goes to the back of the line, so with four hundred waiting
# every block stood nine parts in ten and none of them worked)
# (the road's two hundred and fifty belts had the robots from 38m to 62m, with all else waiting beside them)
[ when built bots and built efb1 or time >= 82m
  road: paste out/b_road.fkp @0,0 ghosts
  game --file clear_g.lua 20,33,146,88
]
[ when built yardm or time >= 58m
  packs: paste out/b_packs.fkp @0,0 ghosts
  game --file clear_g.lua 80,-14,110,8
]
# (four of the mall's chests go to the road's stations while next to nothing is in them, and its hands drop on the belt itself)
[ when built road and built port8
  decon 21,36,21,36
  decon 25,36,25,36
  decon 33,36,33,36
  decon 33,49,33,49
  mid: paste out/b_mid.fkp @0,0 ghosts
  depot: paste out/b_depot.fkp @0,0 ghosts
  at +15s
  roadin: paste out/b_roadin.fkp @0,0 ghosts
]
[ when research construction-robotics and made roboport >= 1
  ports: paste out/b_port2.fkp @0,0 ghosts
]
[ when built yard and made assembling-machine-2 >= 13
  bots: paste out/b_bots.fkp @0,0 ghosts
]
[ when built ref and built yard and research advanced-oil-processing
  adv: paste out/b_adv.fkp @0,0 ghosts
]
# (circuits for the robots' row, by robot, till the southern copper flows: the row hangs on the tail of the belt behind the advanced circuits, which
# take every one while copper is short. Engines, steel, batteries and lubricant stood there from 83m on, and seventeen robots were made in forty
# minutes; seven circuits are a robot)
[ when built adv and research robotics and have electronic-circuit >= 150
  carry electronic-circuit 16 in @104,30 --name assembling-machine-2
  carry electronic-circuit 16 in @120,30 --name assembling-machine-2
  carry electronic-circuit 22 in @100,30 --name assembling-machine-2
  carry electronic-circuit 26 in @108,30 --name assembling-machine-2
  carry electronic-circuit 30 in @116,30 --name assembling-machine-2
  carry electronic-circuit 26 in @112,30 --name assembling-machine-2
  at +150s
  carry electronic-circuit 16 in @104,30 --name assembling-machine-2
  carry electronic-circuit 16 in @120,30 --name assembling-machine-2
  carry electronic-circuit 22 in @100,30 --name assembling-machine-2
  carry electronic-circuit 26 in @108,30 --name assembling-machine-2
  carry electronic-circuit 30 in @116,30 --name assembling-machine-2
  carry electronic-circuit 26 in @112,30 --name assembling-machine-2
  at +150s
  carry electronic-circuit 16 in @104,30 --name assembling-machine-2
  carry electronic-circuit 16 in @120,30 --name assembling-machine-2
  carry electronic-circuit 22 in @100,30 --name assembling-machine-2
  carry electronic-circuit 26 in @108,30 --name assembling-machine-2
  carry electronic-circuit 30 in @116,30 --name assembling-machine-2
  carry electronic-circuit 26 in @112,30 --name assembling-machine-2
  at +150s
  carry electronic-circuit 16 in @104,30 --name assembling-machine-2
  carry electronic-circuit 16 in @120,30 --name assembling-machine-2
  carry electronic-circuit 22 in @100,30 --name assembling-machine-2
  carry electronic-circuit 26 in @108,30 --name assembling-machine-2
  carry electronic-circuit 30 in @116,30 --name assembling-machine-2
  carry electronic-circuit 26 in @112,30 --name assembling-machine-2
  # (a hundred and thirty robots, sixty of them idle, at fifty circuits a minute, while the blue packs stood at sixteen for want of a few more)
  when built cswg28 or time >= 104m
  at +150s
  carry electronic-circuit 16 in @104,30 --name assembling-machine-2
  carry electronic-circuit 16 in @120,30 --name assembling-machine-2
  carry electronic-circuit 22 in @100,30 --name assembling-machine-2
  carry electronic-circuit 26 in @108,30 --name assembling-machine-2
  carry electronic-circuit 30 in @116,30 --name assembling-machine-2
  carry electronic-circuit 26 in @112,30 --name assembling-machine-2
  at +150s
  carry electronic-circuit 16 in @104,30 --name assembling-machine-2
  carry electronic-circuit 16 in @120,30 --name assembling-machine-2
  carry electronic-circuit 22 in @100,30 --name assembling-machine-2
  carry electronic-circuit 26 in @108,30 --name assembling-machine-2
  carry electronic-circuit 30 in @116,30 --name assembling-machine-2
  carry electronic-circuit 26 in @112,30 --name assembling-machine-2
  at +150s
  carry electronic-circuit 16 in @104,30 --name assembling-machine-2
  carry electronic-circuit 16 in @120,30 --name assembling-machine-2
  carry electronic-circuit 22 in @100,30 --name assembling-machine-2
  carry electronic-circuit 26 in @108,30 --name assembling-machine-2
  carry electronic-circuit 30 in @116,30 --name assembling-machine-2
  carry electronic-circuit 26 in @112,30 --name assembling-machine-2
  at +150s
  carry electronic-circuit 16 in @104,30 --name assembling-machine-2
  carry electronic-circuit 16 in @120,30 --name assembling-machine-2
  carry electronic-circuit 22 in @100,30 --name assembling-machine-2
  carry electronic-circuit 26 in @108,30 --name assembling-machine-2
  carry electronic-circuit 30 in @116,30 --name assembling-machine-2
  carry electronic-circuit 26 in @112,30 --name assembling-machine-2
  at +150s
  carry electronic-circuit 16 in @104,30 --name assembling-machine-2
  carry electronic-circuit 16 in @120,30 --name assembling-machine-2
  carry electronic-circuit 22 in @100,30 --name assembling-machine-2
  carry electronic-circuit 26 in @108,30 --name assembling-machine-2
  carry electronic-circuit 30 in @116,30 --name assembling-machine-2
  carry electronic-circuit 26 in @112,30 --name assembling-machine-2
  at +150s
  carry electronic-circuit 16 in @104,30 --name assembling-machine-2
  carry electronic-circuit 16 in @120,30 --name assembling-machine-2
  carry electronic-circuit 22 in @100,30 --name assembling-machine-2
  carry electronic-circuit 26 in @108,30 --name assembling-machine-2
  carry electronic-circuit 30 in @116,30 --name assembling-machine-2
  carry electronic-circuit 26 in @112,30 --name assembling-machine-2
  at +150s
  carry electronic-circuit 16 in @104,30 --name assembling-machine-2
  carry electronic-circuit 16 in @120,30 --name assembling-machine-2
  carry electronic-circuit 22 in @100,30 --name assembling-machine-2
  carry electronic-circuit 26 in @108,30 --name assembling-machine-2
  carry electronic-circuit 30 in @116,30 --name assembling-machine-2
  carry electronic-circuit 26 in @112,30 --name assembling-machine-2
  at +150s
  carry electronic-circuit 16 in @104,30 --name assembling-machine-2
  carry electronic-circuit 16 in @120,30 --name assembling-machine-2
  carry electronic-circuit 22 in @100,30 --name assembling-machine-2
  carry electronic-circuit 26 in @108,30 --name assembling-machine-2
  carry electronic-circuit 30 in @116,30 --name assembling-machine-2
  carry electronic-circuit 26 in @112,30 --name assembling-machine-2
]
# -- the mall's chests: three thousand belts and a hundred and eighty drills for the next doubling
# (not at 35m, as it was: until the western ore comes every plate that goes into a store is a gear the science row lacks)
[ when built wfe5 or time >= 50m
  paste out/o_mall_a3.fkp @0,0 ghosts
  paste out/o_mall_b3.fkp @0,0 ghosts
  # (the mall's paste had put the idle copper requester back)
  at +5s
  decon 7,47,7,47
  # (its chest is the second military pair's until the mines are known)
  when research land-mine and made military-science-pack >= 218
  decon 20,48,20,48
  at +10s
  insreq: paste out/b_insreq.fkp @0,0 ghosts
]
# -- the makers themselves half as fast again
[ when built sci2 and made assembling-machine-2 >= 22
  upgrade @49,39 assembling-machine-1 assembling-machine-2
  upgrade @59,39 assembling-machine-1 assembling-machine-2
  upgrade @54,39 assembling-machine-1 assembling-machine-2
  upgrade @-7,7 assembling-machine-1 assembling-machine-2
  # (one plain hand fed it fifty plates a minute, for thirteen rounds: by 87m there was one in stock and the northern guns had fallen)
  upgrade @-9,7 inserter fast-inserter
  upgrade @15,3 assembling-machine-1 assembling-machine-2
  upgrade @15,7 assembling-machine-1 assembling-machine-2
]
# -- the reactor's other half, all out of the kit: twenty megawatts more before the rows ask for them
[ when built sci
  plant2: paste out/b_plant2.fkp @0,0 ghosts
]
# -- copper: the burner line's ground becomes a second mining row, and the column gets its other side, as soon
# as the first stands: circuits, hands and assemblers all wait for copper while iron piles up
[ when built cu1 or robots construction idle >= 28 and time >= 14m
  decon -55,19,-48,27
  decon -55,28,-53,30
  decon -51,28,-48,30
  decon -52,29,-52,30
  decon -46,19,-43,30
  decon -47,24,-47,30
  at +20s
  cu2m: paste out/b_cu2m.fkp @0,0 ghosts
  cu1w: paste out/b_cu1w.fkp @0,0 ghosts
]
# -- the second assembler, row by row where the packs are made: half as many again off the same belts
[ when built sci and made assembling-machine-2 >= 14 and built efb1 or time >= 53m
  sci2: paste out/b_sci2.fkp @0,0 ghosts
]
[ when built blue and time >= 57m
  paste out/o_mall_a6.fkp @0,0 ghosts
  paste out/o_mall_b6.fkp @0,0 ghosts
]
# (thirty-four of them, half as many blue packs again, and the packs are what every rocket waits for: fifty lay in the chest from
# 63m on, behind a gate that waited for the robots' row)
[ when built blue and made assembling-machine-2 >= 60 and have assembling-machine-2 >= 20
  blue2: paste out/b_blue2.fkp @0,0 ghosts
  when built blue2 and have assembling-machine-2 >= 8
  packs2: paste out/b_packs2.fkp @0,0 ghosts
]
# the block's circuits reach the network: the pair by the makers goes over to wooden poles, its own cable
[ when built cir
  paste out/p_pole2.fkp @12,3 ghosts
  at +1s
  turn @13,7 inserter E
  at +4s
  turn @13,7 inserter W
]
# the block's iron comes first at its splitter from here (two hundred circuits a minute for a hundred and thirty), and then
# its second assemblers with fast hands for the cable
[ when built sci2 and built steel
  paste out/cirprio.fkp @0,0 ghosts
  when made assembling-machine-2 >= 60 and have fast-inserter >= 33 and have assembling-machine-2 >= 16 and built packs or time >= 62m
  cir2: paste out/cir2m.fkp @0,0 ghosts
]
# -- military: the pair by the makers turns from circuits to grenades and packs, a hundred in all; they
# go into the labs by hand order, three each, and the landmine jumps the queue for as long as it takes
# (a slot's request hand was a plain one, fifty things a minute, and a turret is forty)
[ when built mallx and have fast-inserter >= 12
  upgrade @51,38 inserter fast-inserter
  upgrade @56,38 inserter fast-inserter
  upgrade @61,38 inserter fast-inserter
  when research automation-2
  paste out/s_am2.fkp @54,39 ghosts
]
[ when built sci or time >= 34m
{swap(M6,'mag60')}
  when made firearm-magazine >= 60 and research military-2
{swap(M6,'pierce')}
]
# two batteries on the west side for what comes before the mines do. (Six guns stood a screen apart from each other: thirty-seven
# small biters walked over them one by one, and there was not a round in any: the port of the chest the rounds lay in had moved)
# the first slot makes turrets, then refineries once their recipe is open, then turrets again
[ when research oil-processing
{swap(S1,'refinery')}
  when made oil-refinery >= 10
{swap(S1,'turretf')}
  # (chemical plants: seventeen stand between the wells and the lubricant, fourteen were made, and at 105m there was not one electric engine)
  when built arms or made gun-turret >= 70
{swap(S1,'chem')}
  # one tank for the heavy oil: the lubricant's reserve (b_hcc)
  when made chemical-plant >= 20
{swap(S1,'tank')}
  when made storage-tank >= 1 or time >= 75m
{swap(S1,'chem')}
]
[ when built adv and have storage-tank >= 1
  hcc: paste out/b_hcc.fkp @0,0 ghosts
]
# (the west first, then the middle of the north: no gun of forty had fired by the 60th minute, and the first swarms, thirty-seven at 61 to 64m, sixty
# at 66m, came there)
# (thirteen of the stock are the spider's until it has left for the copper)
[ when have gun-turret >= 21 and built nmid or built cswggo1 and have gun-turret >= 15 or time >= 68m
  negun: paste out/b_neguns.fkp @0,0 ghosts
  game --file clear_g.lua 100,-30,150,-24
  when built negun or time >= 71m
  carry firearm-magazine 10 in @104,-28 --name gun-turret
  carry firearm-magazine 10 in @110,-28 --name gun-turret
  carry firearm-magazine 10 in @116,-28 --name gun-turret
  carry firearm-magazine 10 in @122,-28 --name gun-turret
  carry firearm-magazine 10 in @128,-28 --name gun-turret
  carry firearm-magazine 10 in @134,-28 --name gun-turret
  carry firearm-magazine 10 in @140,-28 --name gun-turret
  carry firearm-magazine 10 in @146,-28 --name gun-turret
  at +8m
  carry firearm-magazine 10 in @104,-28 --name gun-turret
  carry firearm-magazine 10 in @110,-28 --name gun-turret
  carry firearm-magazine 10 in @116,-28 --name gun-turret
  carry firearm-magazine 10 in @122,-28 --name gun-turret
  carry firearm-magazine 10 in @128,-28 --name gun-turret
  carry firearm-magazine 10 in @134,-28 --name gun-turret
  carry firearm-magazine 10 in @140,-28 --name gun-turret
  carry firearm-magazine 10 in @146,-28 --name gun-turret
]
[ when built negun and have gun-turret >= 21 or built cswggo1 and built negun and have gun-turret >= 8 or time >= 71m
  plgun: paste out/b_plguns.fkp @0,0 ghosts
  game --file clear_g.lua -50,-45,-5,-22
  when built plgun or time >= 74m
  carry firearm-magazine 10 in @-46,-27 --name gun-turret
  carry firearm-magazine 10 in @-46,-23 --name gun-turret
  carry firearm-magazine 10 in @-41,-27 --name gun-turret
  carry firearm-magazine 10 in @-41,-23 --name gun-turret
  carry firearm-magazine 10 in @-11,-41 --name gun-turret
  carry firearm-magazine 10 in @-12,-36 --name gun-turret
  carry firearm-magazine 10 in @-8,-41 --name gun-turret
  carry firearm-magazine 10 in @-8,-36 --name gun-turret
]
[ when built plgun and have gun-turret >= 21 or built cswggo1 and built plgun and have gun-turret >= 8 or time >= 74m
  negun2: paste out/b_neguns2.fkp @0,0 ghosts
  game --file clear_g.lua 95,-36,150,-29
  when built negun2 or time >= 77m
  carry firearm-magazine 10 in @101,-32 --name gun-turret
  carry firearm-magazine 10 in @107,-32 --name gun-turret
  carry firearm-magazine 10 in @113,-32 --name gun-turret
  carry firearm-magazine 10 in @119,-32 --name gun-turret
  carry firearm-magazine 10 in @125,-32 --name gun-turret
  carry firearm-magazine 10 in @131,-32 --name gun-turret
  carry firearm-magazine 10 in @137,-32 --name gun-turret
  carry firearm-magazine 10 in @143,-32 --name gun-turret
  at +7m
  carry firearm-magazine 8 in @101,-32 --name gun-turret
  carry firearm-magazine 8 in @107,-32 --name gun-turret
  carry firearm-magazine 8 in @113,-32 --name gun-turret
  carry firearm-magazine 8 in @119,-32 --name gun-turret
  carry firearm-magazine 8 in @125,-32 --name gun-turret
  carry firearm-magazine 8 in @131,-32 --name gun-turret
  carry firearm-magazine 8 in @137,-32 --name gun-turret
  carry firearm-magazine 8 in @143,-32 --name gun-turret
]
# the south edge and the yards inside: four small biters came in there at 73m and grazed on the smelters till 90m, with forty-one guns in the
# chests. (The western batteries, which come after these, had not fired once by then)
# (after the spider has the thirteen for the far mines aboard: it left without one, and both were eaten)
# (the middle of the north first: put off till the spider had its thirteen, sixty small biters came down there at 66m, over the laboratories
# and into the reactor)
[ when built west2 and have gun-turret >= 8 or have gun-turret >= 8 and time >= 53m or time >= 58m
  # the middle of the north: sixty that had been at the northern mine came down its belts at 72m
  nmid: paste out/b_nmid.fkp @0,0 ghosts
  game --file clear_g.lua 20,-52,86,-34
  at +50s
{round_('b_nmid',8)}
  when built negun2 and have gun-turret >= 19 or built cswggo1 and built negun2 and have gun-turret >= 6 or time >= 80m
  gsouth: paste out/b_gsouth.fkp @0,0 ghosts
  game --file clear_g.lua -12,92,80,114
  at +50s
{round_('b_gsouth',8)}
  when have gun-turret >= 23 or built cswggo1 and have gun-turret >= 8 or time >= 88m
  ginner: paste out/b_ginner.fkp @0,0 ghosts
  game --file clear_g.lua -40,52,180,96
  at +60s
{round_('b_ginner',6)}
]
[ when built efb1 and have gun-turret >= 14 or time >= 52m
  # (the rounds are made beside them off the circuit block's iron and ride down between the guns: eight carried into each were
  # shot by the 80th minute, and thirty biters walked over the southern battery)
  west2: paste out/b_west.fkp @0,0 ghosts
  # (the southern battery hangs last on the belt of rounds, and at 75m its guns held one and two: ten each by hand)
  # (and the northern battery too: the circuit block's belt had no iron left for their maker, and all eight fell without a shot)
  at +90s
  carry firearm-magazine 10 in @-45,11 --name gun-turret
  carry firearm-magazine 10 in @-40,11 --name gun-turret
  carry firearm-magazine 10 in @-45,13 --name gun-turret
  carry firearm-magazine 10 in @-40,13 --name gun-turret
  carry firearm-magazine 10 in @-45,15 --name gun-turret
  carry firearm-magazine 10 in @-40,15 --name gun-turret
  carry firearm-magazine 10 in @-45,17 --name gun-turret
  carry firearm-magazine 10 in @-40,17 --name gun-turret
  carry firearm-magazine 10 in @-45,49 --name gun-turret
  carry firearm-magazine 10 in @-40,49 --name gun-turret
  carry firearm-magazine 10 in @-45,51 --name gun-turret
  carry firearm-magazine 10 in @-40,51 --name gun-turret
  carry firearm-magazine 10 in @-45,53 --name gun-turret
  carry firearm-magazine 10 in @-40,53 --name gun-turret
  carry firearm-magazine 10 in @-45,55 --name gun-turret
  carry firearm-magazine 10 in @-40,55 --name gun-turret
  at +3m
  carry firearm-magazine 10 in @-45,11 --name gun-turret
  carry firearm-magazine 10 in @-40,11 --name gun-turret
  carry firearm-magazine 10 in @-45,13 --name gun-turret
  carry firearm-magazine 10 in @-40,13 --name gun-turret
  carry firearm-magazine 10 in @-45,15 --name gun-turret
  carry firearm-magazine 10 in @-40,15 --name gun-turret
  carry firearm-magazine 10 in @-45,17 --name gun-turret
  carry firearm-magazine 10 in @-40,17 --name gun-turret
]
# (ordered before its technologies are in: machines keep a locked recipe, and four minutes of packs are four minutes of mines)
[ when built steel and built brick and time >= 40m or built brick and time >= 42m
  # the red packs' own row has long stood: the robot-fed pair's machines and chests go to the block by the coal belt
  decon 12,11,13,11
  decon 14,10,16,12
  decon 17,11,19,11
  decon 20,10,22,12
  decon 23,11,24,11
  at +15s
  mil: paste out/b_mil.fkp @0,0 ghosts
  # (three chests of the wood pile, next to empty, for the yard)
  decon 3,8,3,9
  decon 4,9,4,9
  game --file clear_g.lua 4,44,20,58
  # the first two assemblers of the second kind: nine packs a minute for six, and the mines come five minutes sooner
  when built mil and made assembling-machine-2 >= 2
  upgrade @11,50 assembling-machine-1 assembling-machine-2
  upgrade @11,54 assembling-machine-1 assembling-machine-2
]
# the first laboratories' hub gives its requester: the packs reach the labs on the blue ones' belt. Their technology goes to the front
# once all are made: behind seven others it was refused, and before that the labs would stand over it
# (ahead of the blue site: one belt of its ten waited ten minutes behind five hundred ghosts, and the land-mine research with it)
[ when built labs30
  decon 24,-4,24,-4
  at +10s
  milfeed: paste out/b_milfeed.fkp @0,0 ghosts
  when built milfeed and made military-science-pack >= 120 and research explosives and research flammables
  game --file front.lua rocketry
  # (behind the robots' own technologies: at 68m it stood before them, eight packs short, and nothing was researched for a quarter of an hour)
  when made military-science-pack >= 262 and research construction-robotics
  game --file front.lua land-mine
]
# the wooden poles' maker, whose stock is full: fast hands for the second circuits and the yard, then poles again
[ when time >= 38m and built labs20
{swap('@12,7','fast2')}
  when have fast-inserter >= 56
  # wooden poles twice before the rounds are done: there was none in stock from 57 to 63m, and the science row's second half
  # stood unwired for all of it
{POLES}
  when have small-electric-pole >= 215 or time >= 48m
  # rounds for thirty-two guns: the other maker is at the piercing ones for the packs until 52m
{swap('@12,7','mag120')}
  when time >= 52m
{POLES}
  when have small-electric-pole >= 215 or time >= 56m
{swap('@12,7','pierce')}
  # (from here on the rounds come off a belt, b_arms, and this one makes the last of the piercing ones)
  when made piercing-rounds-magazine >= 166 or time >= 64m
{POLES}
  # fast hands by the hundred: twenty-three lay in stock from 48m on, and the home circuits' second assemblers waited behind thirty for good.
  # Between two turns of wooden poles: it is the same machine, and with the hands left in it for good there was not a pole from 72m on
  when have small-electric-pole >= 215 or time >= 67m
{swap('@12,7','fast3')}
  when made fast-inserter >= 180
{POLES}
  # (and a second time: the network had one left at 140m, and seven machines of two new yards stood without theirs)
  when have small-electric-pole >= 215 and time >= 100m
{swap('@12,7','fast3')}
  when made fast-inserter >= 270 or time >= 124m
{POLES}
]
# -- robots: chests, ports and the robots themselves, as fast as the frames come
# (the steel chests before the technology is in: they need only steel)
[ when made chemical-plant >= 14
{swap(S2,'schest')}
  # (forty steel chests, then all the asking and giving chests of the middle game in one go, then ports alone. Switched to and fro it stood in its own
  # way twice: a gate above its limit, and fifteen of twenty chests with not one steel chest left, while a hundred and fifty robots had no port to fly to)
  when made steel-chest >= 58 and research construction-robotics
{swap(S2,'pass')}
  # (fifty-odd: with twenty-eight, two of the three makers of rocket fuel had no chest to put it in from 110m to the end)
  when made passive-provider-chest >= 52
{swap(S2,'stor')}
  when made storage-chest >= 8
{swap(S2,'port')}
  # (forty-five advanced circuits a port, five a speed module: twenty-two modules are two fifths more advanced circuits for good, and stood at
  # two from 87 to 120m behind the ports)
  when made roboport >= 18
{swap(S2,'pass')}
  when built msa or time >= 122m
{swap(S2,'port')}
]
# speed modules, a hundred and fifty of the red and green packs that lie over, for the three rows blue science hangs on: advanced circuits,
# engines and the packs themselves each stop at forty-five a minute, and their ground is built up on every side. Two in every maker is two
# fifths more off the same belts
# (after the first six ports: ports are what a hundred robots waited for from 100m on)
[ when research speed-module and made roboport >= 6 or research speed-module and time >= 93m
{swap(S1,'smod')}
  when have speed-module >= 20
  msa: paste out/m_adv.fkp @0,0 ghosts
  at +2m
  when have speed-module >= 20
  msb: paste out/m_blue.fkp @0,0 ghosts
  at +2m
  when have speed-module >= 20
  mse: paste out/m_eng.fkp @0,0 ghosts
  when have speed-module >= 6
  msp: paste out/m_plast.fkp @0,0 ghosts
  # then what the rockets wait for: fuel, a minute and a half to the piece, and the structures
  when built rparts and have speed-module >= 3
  msp2: paste out/m_plast2.fkp @0,0 ghosts
  # (the platforms' ground: two makers for four hundred tiles)
  when built heavy and have speed-module >= 4
  msf2: paste out/m_found.fkp @0,0 ghosts
  when built red2 and have speed-module >= 16
  msa2: paste out/m_red2.fkp @0,0 ghosts
  when built rparts and have speed-module >= 12
  msl2: paste out/m_lds2.fkp @0,0 ghosts
  when built rfuel and have speed-module >= 12
  msr2: paste out/m_fuel2.fkp @0,0 ghosts
  when built rf2 and have speed-module >= 18
  msr: paste out/m_fuel.fkp @0,0 ghosts
  when built pu and have speed-module >= 4
  msl: paste out/m_lds.fkp @0,0 ghosts
]
# the spider's grid: its reactor recharges robots for a hundred and sixty parts a minute, so sixteen solar
# panels go in, and one more roboport with ten more robots
[ when research solar-panel-equipment and built adv and made speed-module >= 68
{swap(S1,'solar')}
  when made solar-panel >= 34
{swap(S1,'solareq')}
  when made solar-panel-equipment >= 16
{swap(S1,'labs32')}
]
# (its two chests are of the first that are made: the ones that stood there went to the military packs)
[ when research logistic-system
  paste out/p_mpoles.fkp @12,11 ghosts
]
[ when made construction-robot >= 10
  carry construction-robot 10 in @75,29 --inventory roboport_robot
  when made construction-robot >= 20
  carry construction-robot 10 in @75,29 --inventory roboport_robot
  when made construction-robot >= 30
  carry construction-robot 10 in @18,57 --inventory roboport_robot
  when made construction-robot >= 40
  carry construction-robot 10 in @18,57 --inventory roboport_robot
  when made construction-robot >= 50
  carry construction-robot 10 in @24,7 --inventory roboport_robot
  when made construction-robot >= 60
  carry construction-robot 10 in @24,7 --inventory roboport_robot
  when made construction-robot >= 70
  carry construction-robot 10 in @75,29 --inventory roboport_robot
  when made construction-robot >= 80
  carry construction-robot 10 in @52,-15 --inventory roboport_robot
  when made construction-robot >= 90
  carry construction-robot 10 in @75,29 --inventory roboport_robot
  when made construction-robot >= 100
  carry construction-robot 10 in @52,-15 --inventory roboport_robot
  # (and on, out along the eastern road where the work is: a hundred and ten lay in chests at 118m, and the steel works took a quarter of an hour)
  when made construction-robot >= 120
  carry construction-robot 20 in @125,20 --inventory roboport_robot
  when made construction-robot >= 140 and built rea1
  carry construction-robot 20 in @168,-12 --inventory roboport_robot
  when made construction-robot >= 160 and built rea2
  carry construction-robot 20 in @217,-33 --inventory roboport_robot
  when made construction-robot >= 180 and built rea3
  carry construction-robot 20 in @261,-24 --inventory roboport_robot
  when made construction-robot >= 200 and built rea2
  carry construction-robot 20 in @217,-33 --inventory roboport_robot
  when made construction-robot >= 220 and built rea4
  carry construction-robot 20 in @308,-26 --inventory roboport_robot
  when made construction-robot >= 240 and built rea3
  carry construction-robot 20 in @261,-24 --inventory roboport_robot
]
# -- the rocket's parts, small and early
[ when built adv and research processing-unit and made passive-provider-chest >= 6
  rkt: paste out/b_rkt.fkp @0,0 ghosts
]
# the copper requester at the mall's head went idle when its belt came: the green packs' belt has it
[ when built mall2 and built cu1
  decon 7,47,7,47
]
[ when built packs and research low-density-structure
  paste out/b_fuelc.fkp @0,0 ghosts
]
# the silo's maker fills up while its technology is still in the labs; the first labs' hub and the
# military pair give their requesters
# (not behind the east's steel: the home's two hundred bars lay in the chests, and nothing asked for them from 89 to 107m)
# (once the spider is loaded for the copper: its pipes and bricks for a hundred and fifty tiles' flight had half the carriers, and the spider left with
# half its belts)
[ when built adv and have passive-provider-chest >= 8 and built cswggo7 or built adv and time >= 96m
  decon 12,3,12,3
  heavy: paste out/b_heavy.fkp @0,0 ghosts
  when research rocket-silo
  # (two programs at the mall's west end have asked for chests again since: the silos' come from there)
  decon 12,3,12,3
  decon 12,7,12,7
  silo: paste out/b_silo.fkp @0,0 ghosts
  when built silo and have productivity-module >= 4 or built silo and made rocket-part >= 20
  paste out/m_silo.fkp @0,0 ghosts
]
# a second silo behind the first, on the second field's circuits; then the maker goes on to a landing pad, and its asking chest is the second silo's
[ when made rocket-silo >= 2
  request @158,6 requester-chest processing-unit=10
  recipe @155,6 assembling-machine-2 cargo-landing-pad
  at +50s
  decon 158,6,158,6
  when have requester-chest >= 1 and have rocket-silo >= 1
  silo2: paste out/b_silo2.fkp @0,0 ghosts
  when built silo2 and have productivity-module >= 4 or built silo2 and time >= 200m
  paste out/m_silo2.fkp @0,0 ghosts
]
# a second pair for grenades and military packs off the same belt: one pair made nine a minute, and the mines, a hundred packs behind
# it, came at 61m with the swarm of 68m already on its way
[ when built mil and have requester-chest >= 1
  mil2: paste out/b_mil2.fkp @0,0 ghosts
  when built mil2 and made assembling-machine-2 >= 8
  upgrade @17,51 assembling-machine-1 assembling-machine-2
  upgrade @21,51 assembling-machine-1 assembling-machine-2
]
# the military chests are free once the mines are known: they are the heavy yard's two, and no other can be made
[ when research land-mine and built insreq
  decon 11,47,11,47
  decon 76,-10,76,-10
]
# the science row's road leaves the southern trunk when the east's plates come down it, two hundred seconds behind the last drill
# (as soon as the spider has its own share aboard: the base's robots have nothing else to do till the second assemblers come at 50m)
[ when built efsgo1 and have transport-belt >= 220 and have inserter >= 98 and have stone-furnace >= 50 or time >= 50m
  efb1: paste out/efb_1.fkp @0,0 ghosts
  game --file clear_g.lua 44,58,80,112
  game --file clear_g.lua 80,64,180,80
]
[ when built {EFSN} or built {EFSN}t
  # (its line ends at a pole that waits for one of the yard's: the mines stood dark from 52 to 61m. A wire to the port's own line)
  at +5s
  wire @119,18 medium-electric-pole @117,16 small-electric-pole copper
  at +50s
  wire @119,18 medium-electric-pole @117,16 small-electric-pole copper
  # rounds and turrets off the same road (b_arms): by order they kept all fifty carriers in the air from 48 to 80m
  # (its two chests are those of the piercing rounds' maker, which goes on at the poles' one: none of the kind
  # can be made before 80m. Ordered at 60m, behind the second circuits, it waited eight minutes for seven fast hands)
  when made piercing-rounds-magazine >= 108 or time >= 55m
  decon -10,7,-10,7
  decon -4,7,-4,7
  decon 67,56,67,56
  at +12s
  arms: paste out/b_arms.fkp @0,0 ghosts
  at +25s
  paste out/b_arms.fkp @0,0 ghosts
  # (it stood on a net of its own for want of two poles on the long way round: to the steel works' pole, six tiles south)
  at +15s
  wire @59,47 small-electric-pole @59,53 small-electric-pole copper
  at +40s
  wire @59,47 small-electric-pole @59,53 small-electric-pole copper
  when built efb1 or time >= 80m
  at +3m
  decon 67,67,67,67
  # and half of it for the mall, by the splitter at the road's end (see b_mallfe)
  at +20s
  decon 30,34,30,34
  at +12s
  mallfe: paste out/b_mallfe.fkp @0,0 ghosts
  at +25s
  paste out/b_mallfe.fkp @0,0 ghosts
]
[ when built heavy or time >= 110m
  # (its one asking chest and the silo's are the pole makers' two: none can be made before the packs from orbit)
  decon 12,7,12,7
  pu: paste out/b_pu.fkp @0,0 ghosts
  # (the second pair of its foil machines asks once chests that ask can be made)
  when research logistic-system
  paste out/lds2req.fkp @0,0 ghosts
]
on brickfuel repeat 3m when built brick do paste out/f_brick.fkp @0,0 ghosts
on msteelfuel repeat 3m when built msteel do paste out/f_msteel.fkp @0,0 ghosts
# what a swarm broke leaves no ghost before construction robotics is known: until then the outer parts are ordered again as they were
on mendfe repeat 2m when built packs and alert lost >= 1 do paste out/b_fem.fkp @0,0 ghosts
on mendwfe repeat 2m when built packs and alert lost >= 1 do paste out/b_wfe.fkp @0,0 ghosts
on mendwest repeat 2m when built west2 and alert lost >= 1 do paste out/b_west.fkp @0,0 ghosts
on mendne repeat 2m when built negun2 and alert lost >= 1 do paste out/b_neguns2.fkp @0,0 ghosts
on sample repeat 15s when time >= 3m20s do game --file mk.lua
# (what is new goes below: a play resumes only where every block that has begun keeps its place)
# fourteen laboratories behind the two rows: from blue science on they are what the rockets wait for
# (each laboratory keeps two packs of a kind for itself: with forty-eight of them a hundred and eight military packs were not
# enough for a hundred. They wait for the blue ones, which they are for)
[ when built labs30 and built blue and made chemical-science-pack >= 1
  labs48: paste out/b_labs3.fkp @0,0 ghosts
]
# the block's iron comes first at its splitter as soon as the western ore is in: every furnace of the copper stood full at 55m,
# for a hundred and thirteen circuits a minute
[ when built wfe5 and built sci and time >= 43m
  paste out/cirprio.fkp @0,0 ghosts
]
# -- the rockets. Their parts pile up in chests from the hour their recipes open; the makers by the reactor turn to what goes up
[ when research rocket-silo and have space-platform-foundation >= 60 and made passive-provider-chest >= 32
{swap(S2,'spack')}
  when made space-platform-starter-pack >= 2 and research space-platform
{swap(S2,'crush')}
  when made crusher >= 6
{swap(S2,'thrust')}
]
[ when research space-platform
{swap(S1,'collect')}
  when made asteroid-collector >= 6
{swap(S1,'efurn')}
]
{STATION}
# the two cable makers of the advanced circuits put down by four plain hands two hundred cables a minute, for fifty circuits, where the
# blue packs and the robots eat eighty
[ when built blue2 and have fast-inserter >= 4
  upgrade @88,25 inserter fast-inserter
  upgrade @87,25 inserter fast-inserter
  upgrade @91,25 inserter fast-inserter
  upgrade @90,25 inserter fast-inserter
  when have fast-inserter >= 1 and have assembling-machine-2 >= 1
  cab3: paste out/b_cab3.fkp @0,0 ghosts
  # and the plastic's: one plain hand brings each plant fifty coal a minute, for a hundred of plastic
  when have fast-inserter >= 2
  upgrade @91,33 inserter fast-inserter
  upgrade @91,37 inserter fast-inserter
]
# -- the engine row's own gears
# (with the row's own belts, before the yard's five hundred ghosts: behind them it stood at 64m, and the engines at a third of their pace)
[ when built blue or time >= 68m
  eg: paste out/b_eg.fkp @0,0 ghosts
]
# one belt between the blue packs' road and the laboratories that no part had ever drawn (three hundred packs stood behind it from
# 60m)
[ when built blue and time >= 48m
  paste transport-belt @77,-5 W ghosts
]
# -- iron where it is short: the mall before the science row from 50m on. What the rockets wait for is the blue packs, two and a half
# thousand of them, and red and green ones were made three to one against them, while pumps, chemical plants, turrets and the
# engines' steel had no iron (two rules that put the science row first, steel at thirty-seven a minute, blue packs at sixteen)
[ when built cswg23 and built sci2 or time >= 51m
  paste out/ma2.fkp @0,0 ghosts
]
# the science row's own belts: one plain hand behind their maker gave fifty a minute, and fifty green packs a minute was all it ever made
[ when built sci2 and have fast-inserter >= 4
  upgrade @48,10 inserter fast-inserter
  paste out/b_g51.fkp @0,0 ghosts
]
# (the cable machines' belt turns round only when plates come from the west: turned with the rest of it, it cost a third of the
# circuits for a quarter of an hour)
[ when built cuh or built cuht
  # (its own ore is there at once: fourteen furnaces of the northern column stood full behind the unturned belt from 86m on, and five of the eight
  # cable machines empty in front of it)
  at +100s
  ncwc: paste out/ncwc.fkp @0,0 ghosts
  # (its ore first at the splitter: plates of that column go to the circuits, the other's to everything else)
  paste out/oreprio.fkp @0,0 ghosts
]
[ when built blue and made assembling-machine-2 >= 14
  paste out/b_blue3.fkp @0,0 ghosts
]
# the engines go to the blue packs first: half of them filled the belt to the robots' row, three hundred and eighty before it was
# full, and as many blue packs were not made from 60 to 84m
[ when built blue
  paste out/bluprio.fkp @0,0 ghosts
  when research electric-engine
  paste out/bluprio0.fkp @0,0 ghosts
]
# -- the north's second row, and rounds for the first one again: five and two a gun were left of its eight at 118m
[ when built cswggo7 and have gun-turret >= 22
  north2: paste out/b_north2.fkp @0,0 ghosts
  game --file clear_g.lua -36,-54,24,-40
  at +50s
{round_('b_north2',10)}
  at +4m
  when have firearm-magazine >= 120
{round_('b_nmid',8)}
  at +14m
  when have firearm-magazine >= 200
{round_('b_nmid',8)}
{round_('b_north2',6)}
]
# -- the perimeter, the side with the refineries first, then their north and the reactor's, then the south
# (once the home's robots have hands free: two hundred and forty mines had all sixty-five of them while ten iron lines stood as ghosts)
[ when made land-mine >= 60 and robots construction idle >= 12
  ringe: paste out/b_ringe.fkp @0,0 ghosts
  game --file clear_g.lua 156,-38,176,68
  when built ringe or made land-mine >= 520
  ringn: paste out/b_ringn.fkp @0,0 ghosts
  game --file clear_g.lua -44,-52,154,-30
  when built ringn and made land-mine >= 1000
  rings: paste out/b_rings.fkp @0,0 ghosts
  game --file clear_g.lua -36,97,118,105
]
# the mall's gear makers half as fast again: drills, turrets, belts and hands all wait for gears
[ when made assembling-machine-2 >= 8
  upgrade @9,39 assembling-machine-1 assembling-machine-2
  upgrade @13,39 assembling-machine-1 assembling-machine-2
  upgrade @17,39 assembling-machine-1 assembling-machine-2
]
# -- the spider's route goes on, a block to each far work: each begins where the one before it is done, and a change to a later one leaves
# every checkpoint before it good
# -- what the chain of ports covers the home's own robots build, a hundred and thirty of them that had nothing to do from 90 to 140m: steam over
# the northern end of the east's coal, thirty-six megawatts, then the east's iron and coal and two lines from ore to steel, for the silo and the
# platforms' ground (five thousand bars, an hour of the home furnaces' ninety a minute)
[ when built rea3
  est: paste out/b_est.fkp @0,0 ghosts
  esguard2: paste out/b_esguard.fkp @0,0 ghosts
  game --file clear_g.lua 150,-90,280,20
  game --file clear_g.lua 280,-160,410,-20
  at +90s
{round_('b_esguard',10)}
]
[ when built reachn
  pw: paste out/b_pw.fkp @0,0 ghosts
  pwguard: paste out/b_pwguard.fkp @0,0 ghosts
  pwguard2: paste out/b_pwguard2.fkp @0,0 ghosts
  game --file clear_g.lua 365,-225,425,-130
  at +90s
{round_('b_pwguard',10)}
{round_('b_pwguard2',10)}
]
[ when built westdone
  # the spider's grid: more power for its robots, one more roboport
  game --file spider.lua go 130,38
  when arrived kit-spider and made solar-panel-equipment >= 16 and made personal-roboport-equipment >= 1 or arrived kit-spider and time >= 100m
  game --file spider.lua equip fission-reactor-equipment personal-roboport-equipment personal-roboport-equipment personal-roboport-equipment {' '.join(['solar-panel-equipment']*16)}
  game --file spider.lua go 60,20
]
# (the sites' clocks last: their number changes with every new site, and a play resumes only where what has begun keeps its place)
{clocks()}
# (new blocks from here on: nothing begun before them moves)
# eight more drills at the head of the yard's coal, and quick hands behind the plastic: a hundred and fifty bars a minute became two hundred
# and forty on the bench, and the advanced circuits went from forty-five to a hundred
[ when built blue2 and have electric-mining-drill >= 10 and have fast-inserter >= 2 and time >= 60m
  coal4: paste out/b_coal4.fkp @0,0 ghosts
  upgrade @87,33 inserter fast-inserter
  upgrade @87,37 inserter fast-inserter
]
# the eastern copper goes to the circuits first at its splitter
[ when built ecidone
  paste out/eciprio.fkp @0,0 ghosts
]
# four more makers of rocket fuel beside the three
[ when built adv and built ports and research rocket-fuel and have passive-provider-chest >= 4
  rf2: paste out/b_rf2.fkp @0,0 ghosts
]
# the plates of the middle column pass beside the circuit block's belt: its own twelve furnaces were two hundred and twenty-five circuits a
# minute for the whole base, and five of its eight makers stood without a plate
[ when built {EFSN} or built {EFSN}t
  paste out/cirprio2.fkp @0,0 ghosts
]
# -- ports outward: the base's robots finish and mend what the spider's walks leave (one wooden pole that it walked away from kept
# thirty-two coal drills and the power plant dark for an hour)
[ when built ports
  # (one westward, for the rounds of the guns by the south-western smelter; then the eastern road, the steel works' ground after three, and the northern
  # arm with the coal for the steel works and the power plant: forty-eight furnaces stood there without fuel from 106m on)
  res1: paste out/reachs_1.fkp @0,0 ghosts
{portcut.plan('b_reache','rea',part=(1,5))}
{portcut.plan('b_reachn','ren')}
  # (the eastern road's last one before the west's three: ports are forty-five advanced circuits each and ran out at sixteen, and the eastern circuits stood
  # complete from 134m with their road home open at one place till 142)
{portcut.plan('b_reache','rea',part=(6,6))}
  # (then the west to its iron: ground where nothing that falls stands up again)
{portcut.plan('b_reachs','rest_',part=(2,4))}
{portcut.plan('b_reachs','rest_',part=(5,11))}
]
# -- the station's hub on the red wire that its hands read, as soon as it stands; the pad for its packs, and the hand at its foot
[ when built p1a
  wire @0,0 space-platform-hub @-1,-5 fast-inserter red on platform-1
]
[ when have cargo-landing-pad >= 1 and research land-mine
  decon 78,-6,78,-6
  at +25s
  pad: paste out/b_pad.fkp @0,0 ghosts
  when built pad
  request @78,-22 cargo-landing-pad space-science-pack=400
]
# -- research between the silo and the first packs from orbit, then the engine, Vulcanus and chests that ask
on research3 repeat 10s when alert no-research and research rocket-silo do research research-speed-1 mining-productivity-1 research-speed-3 mining-productivity-2 worker-robots-speed-3 worker-robots-storage-2 bulk-inserter
[ when research space-science-pack
  game --file front.lua space-platform-thruster
  when research space-platform-thruster
  game --file front.lua planet-discovery-vulcanus
  when research planet-discovery-vulcanus
  game --file front.lua logistic-system
]
# -- what a ship and a landing need and no belt carries, one thing after another off one maker
[ when research space-platform and made electric-furnace >= 1
{swap(S1,'tank')}
  when made storage-tank >= 3
{swap(S1,'turb')}
  when made steam-turbine >= 4
{swap(S1,'opump')}
  when made offshore-pump >= 1
{swap(S1,'barrel')}
  when made barrel >= 70
{swap(S1,'stor')}
  when made storage-chest >= 8
{swap(S1,'reqc')}
]
# water, refined concrete and lubricant for the way: three makers that robots fill by order, sixty barrels of water first
[ when built heavy and have passive-provider-chest >= 3 and have assembling-machine-2 >= 3
  goods: paste out/b_goods.fkp @0,0 ghosts
  when built goods and have barrel >= 60
  carry barrel 60 in @133,55 --name assembling-machine-2
]
[ when built goods and have concrete >= 160 and have iron-stick >= 64 and research concrete and time >= 2h
  carry concrete 100 in @138,43 --name assembling-machine-2
  carry iron-stick 64 in @138,43 --name assembling-machine-2
  carry steel-plate 8 in @138,43 --name assembling-machine-2
  when made refined-concrete >= 40
  carry concrete 60 in @138,43 --name assembling-machine-2
]
[ when built goods and have barrel >= 6 and made water-barrel >= 50
  carry barrel 6 in @142,24 --name assembling-machine-2
]
# -- Vulcanus
{VULC}
# -- carriers: the kit's fifty had every load of the spider's four minutes long, and each new yard made it longer
# (as soon as the technology is in: at 100m a hundred and fifty builders stood idle, and the spider six minutes at the dock behind fifty carriers)
[ when research logistic-robotics and made construction-robot >= 40
  recipe @96,30 assembling-machine-2 logistic-robot
  carry advanced-circuit 80 in @96,30 --name assembling-machine-2
  when made logistic-robot >= 20
  carry logistic-robot 20 in @75,29 --name roboport --inventory roboport_robot
  when made logistic-robot >= 40
  carry logistic-robot 20 in @88,47 --name roboport --inventory roboport_robot
  recipe @96,30 assembling-machine-2 construction-robot
]
# -- blue science first at the yard's splitter again, once the first ports are out: at an even split it had forty-one advanced circuits of eighty-two, while
# two hundred lay full in the network, and thirty packs a minute were an hour for the silo's thousand
[ when made roboport >= 19 or time >= 126m
  paste out/bluprio.fkp @0,0 ghosts
]
# -- the eastern circuits as a whole for the home's robots, a hundred and fifty with nothing to do, as soon as their ports reach it: the spider works
# through its pieces from the other end
# (the road of the eastern circuits first, which has no neighbours)
[ when built reache
  ecw1: paste out/eci_1.fkp @0,0 ghosts
  ecw2: paste out/eci_2.fkp @0,0 ghosts
  ecw3: paste out/eci_3.fkp @0,0 ghosts
  ecw4: paste out/eci_4.fkp @0,0 ghosts
  ecw5: paste out/eci_5.fkp @0,0 ghosts
  ecw6: paste out/eci_6.fkp @0,0 ghosts
  ecw7: paste out/eci_7.fkp @0,0 ghosts
  ecw8: paste out/eci_8.fkp @0,0 ghosts
  ecw9: paste out/eci_9.fkp @0,0 ghosts
  game --file clear_g.lua 180,-30,420,10
]
[ when built efdone and built reache or built efdone and time >= 118m
  ecx: paste out/b_eci.fkp @0,0 ghosts
  game --file clear_g.lua 380,-160,470,-30
  game --file clear_g.lua 470,-160,570,-30
]
# (the clock of the smelter's own ore)
[ when built cswg6 or built cswg6t
  at +100s
  cuht: paste out/nil.fkp @0,0 ghosts
]
# (two speed modules for the rocket maker, the first two there are: every raid waited for its rockets)
[ when built rkh and have speed-module >= 2
  paste out/m_rock.fkp @0,0 ghosts
]
# wooden poles go on when the pair's two asking chests have gone to the silo's and the foil's makers: copper and wood by order, straight into the two
# machines. (Not one was made from 85m on, the stock was gone at 120m, and the eastern circuits, the ports beyond them and every power line that a
# swarm had bitten through stood dark till the end)
[ when time >= 90m
  carry copper-plate 50 in @15,3 --name assembling-machine-1
  carry wood 50 in @15,7 --name assembling-machine-1
  when made small-electric-pole >= 935
  carry copper-plate 50 in @15,3 --name assembling-machine-1
  carry wood 50 in @15,7 --name assembling-machine-1
  when made small-electric-pole >= 1030
  carry copper-plate 50 in @15,3 --name assembling-machine-1
  carry wood 50 in @15,7 --name assembling-machine-1
  when made small-electric-pole >= 1125
  carry copper-plate 50 in @15,3 --name assembling-machine-1
  carry wood 50 in @15,7 --name assembling-machine-1
  when made small-electric-pole >= 1220
  carry copper-plate 50 in @15,3 --name assembling-machine-1
  carry wood 50 in @15,7 --name assembling-machine-1
  when made small-electric-pole >= 1315
  carry copper-plate 50 in @15,3 --name assembling-machine-1
  carry wood 50 in @15,7 --name assembling-machine-1
  when made small-electric-pole >= 1410
  carry copper-plate 50 in @15,3 --name assembling-machine-1
  carry wood 50 in @15,7 --name assembling-machine-1
  when made small-electric-pole >= 1505
  carry copper-plate 50 in @15,3 --name assembling-machine-1
  carry wood 50 in @15,7 --name assembling-machine-1
  when made small-electric-pole >= 1600
  carry copper-plate 50 in @15,3 --name assembling-machine-1
  carry wood 50 in @15,7 --name assembling-machine-1
  when made small-electric-pole >= 1695
  carry copper-plate 50 in @15,3 --name assembling-machine-1
  carry wood 50 in @15,7 --name assembling-machine-1
  when made small-electric-pole >= 1790
  carry copper-plate 50 in @15,3 --name assembling-machine-1
  carry wood 50 in @15,7 --name assembling-machine-1
  when made small-electric-pole >= 1885
  carry copper-plate 50 in @15,3 --name assembling-machine-1
  carry wood 50 in @15,7 --name assembling-machine-1
  when made small-electric-pole >= 1980
  carry copper-plate 50 in @15,3 --name assembling-machine-1
  carry wood 50 in @15,7 --name assembling-machine-1
]
# the first plastics plant on the new refineries' gas, and the rocket's parts by the belt, while the silo is still in the labs
[ when time >= 90m
  when built adv
  gas2: paste out/b_gas2.fkp @0,0 ghosts
]
[ when time >= 90m
  when research low-density-structure and built rkh and built est or research low-density-structure and time >= 122m
  rparts: paste out/b_rparts.fkp @0,0 ghosts
  game --file clear_g.lua 128,44,156,74
  when research rocket-fuel
  rfuel: paste out/b_rfuel.fkp @0,0 ghosts
]
# with the silo out of the labs the advanced circuits go to the network first: the silo's own two hundred processing units, ports, modules
[ when time >= 90m
  when made chemical-science-pack >= 2960 or research rocket-silo
  paste out/blunet.fkp @0,0 ghosts
]
on farrounds repeat 12m when built efdone do paste out/f_farguns.fkp @0,0 ghosts
on westrounds repeat 12m when built rest_4 do paste out/f_westguns.fkp @0,0 ghosts
[ when time >= 100m
  when made small-electric-pole >= 900
  carry copper-plate 50 in @15,3 --name assembling-machine-1
  carry wood 50 in @15,7 --name assembling-machine-1
]
# the raids by turns
[ when time >= 100m
  when built ec2done
{arms(120,'y0','144m')}
{camp('y')}
{arms(120,'q1','150m')}
{camp('q')}
{arms(120,'y2','157m')}
{camp('y')}
{arms(120,'q3','164m')}
{camp('q')}
{arms(120,'y4','171m')}
{camp('y')}
{arms(120,'q5','178m')}
{camp('q')}
{arms(120,'y6','185m')}
{camp('y')}
{arms(120,'q7','192m')}
{camp('q')}
{arms(120,'y8','199m')}
{camp('y')}
{arms(120,'q9','206m')}
{camp('q')}
  raidsdone: paste out/nil.fkp @0,0 ghosts
]
# advanced circuits of the network's own, with the structures
[ when time >= 100m
  when built rparts or built est and time >= 118m
  red2: paste out/b_red2.fkp @0,0 ghosts
]
# the copper road to the structures' makers, by builders who have nothing to do from 105 to 118m. Behind the spider's back: ordered while it was on its
# western round, its own robots took thirty-five of the belts on their books in passing, went after it to (500,-160) for the belts in its trunk, and
# crept the way back without charge. A ghost that is on a robot's book is nobody else's, and a hundred idle builders left it alone for ten minutes
[ when time >= 100m
  when built efask or time >= 125m
  at +80s
  cur: paste out/b_cur.fkp @0,0 ghosts
  game --file clear_g.lua -72,-40,145,55
]
# robots stop at two hundred and forty until the silo is made: it takes two hundred electric engines, and every frame takes one. (Three hundred and
# twenty-five had been made at 144m, a hundred of them never out of the chest)
[ when time >= 100m
  when made construction-robot >= 240
  recipe @112,30 assembling-machine-2 logistic-robot
  when made rocket-silo >= 1
  recipe @112,30 assembling-machine-2 construction-robot
]
# (a copper requester nobody asks any more at the mall's head: its chest is the silo's)
[ when time >= 148m
  decon 7,47,7,47
]
{clocks()}
# a port beside the silo: its chest stood one tile past the refinery port's reach
[ when time >= 140m and have roboport >= 1
  sport: paste out/b_sport.fkp @0,0 ghosts
]
# the second steel works: a platform's ground is twenty bars a tile, and the base makes two hundred and thirty a minute for everything. The home's robots
# build all of it, two hundred and seventy of them with nothing to do from 137m: the road first, then the field through the ports that went out behind the raid
[ when built ecx and built rparts or time >= 136m
  found2: paste out/b_found2.fkp @0,0 ghosts
{pasteall('vstw','sd',1,12)}
  game --file clear_g.lua 195,-20,440,10
  game --file clear_g.lua 405,-150,445,0
  when built reachg or time >= 150m
{pasteall('vstw','sd',13)}
  game --file clear_g.lua 400,-225,560,-125
]
[ when built pu2 and have speed-module >= 12
  paste out/m_pu2.fkp @0,0 ghosts
]
# the ports go out over the far fields as soon as the raid has been there: port after port, each shows the ground for the next
[ when built efdone and built reache
{portcut.plan('b_reachf','rfa')}
{portcut.plan('b_reachg','rga')}
]
# then a second field of circuits and the units it is for
[ when built sd13 and built sd15 and built sd18 or time >= 165m
  when built sd12 and built sd21 or time >= 168m
{pasteall('ec2','ed',1)}
  game --file clear_g.lua 195,-20,440,10
  game --file clear_g.lua 400,-160,560,0
  pu2: paste out/b_pu2.fkp @0,0 ghosts
  game --file clear_g.lua 150,0,205,60
]
# what the second row leaves of its circuits goes to the eight makers of advanced circuits, and half of theirs comes back
[ when built pu2
  red3: paste out/b_red3.fkp @0,0 ghosts
]
# robots made after the first two hundred and forty go into the eastern ports, wherever the building is
on robots2 repeat 60s when time >= 155m and have construction-robot >= 30 do carry construction-robot 25 in @308,-26 --inventory roboport_robot
# (the second station's hub on the same red wire)
[ when built p2a
  wire @0,0 space-platform-hub @-1,-5 fast-inserter red on platform-2
]
# blue science gets its half of the advanced circuits back once the silos have their processing units (none was made from 156m on: forty-four of forty-six
# laboratories stood), and all it can eat when the packs from orbit begin: the engine and Vulcanus are fifteen hundred of each
[ when time >= 171m
  paste out/bluprio0.fkp @0,0 ghosts
  when research space-science-pack
  paste out/bluprio.fkp @0,0 ghosts
]
end +16m
'''
import latch
open('tern.plan','w',newline='\n').write(latch.latch(plan))