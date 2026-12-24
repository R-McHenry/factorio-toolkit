"""Writes the plan's repetitive lines (fuel, ore loads) from the layouts, so coordinates never drift."""
from fk.api import *
import sys
from camp import camp
from east import site,CLOCKS
EFE=4
EAST=(146,22)      # beside the depot's chests
def origins(fkp,*names):
    l=read_layout(f'out/{fkp}.fkp'); return [(e.name,)+tuple(l.xy(e)) for e in l.entities.values() if e.name in names]
def load(fkp,item,n,*names,ind='  '):
    return '\n'.join(f'{ind}carry {item} {n} in @{x},{y}' for _,x,y in sorted(origins(fkp,*names),key=lambda t:(t[2],t[1])))
F,B='stone-furnace','burner-mining-drill'
M1,M2,M3='@12,-7','@12,-4','@12,-1'
M6='@-10,7'
HAND={M1:'@13,-7 fast-inserter',M2:'@13,-4 fast-inserter',M3:'@13,-1 fast-inserter',M6:'@-9,7 inserter'}
def swap(m,name,ind='  '):
    """another program on a maker. Its hand may hold the last recipe's item, which would stop it for
    good: turned round once the new recipe is in, it puts that back in the chest (before, it would only
    fetch the old product out of the machine), and then turns back."""
    # (the changed machine keeps what was in it, and the turned hand fetches that too: from the bigger recipes on it stays
    # turned until the machine is empty. Turned back after two seconds the rounds' hand held a plate for good, and with it
    # the military packs, from 37m)
    back=0 if name not in LATE else 28 if m==M6 else 16
    return f'{ind}paste out/p_{name}.fkp {m} ghosts\n{ind}at +1s\n{ind}turn {HAND[m]} E\n{ind}at +{back or 3}s\n{ind}turn {HAND[m]} W'
LATE='fast2 furn200b gear2 refinery mag60 pierce turret12 furn200 am2 pumpjack chem schest pass port engine boil40 solar solareq labs32 proboport labs spack collect crush efurn thrust'.split()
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
  # the network's own row makes the gears from here, and the walls are made beside the bricks: refineries, its chests
  # filled before their technology is in
  when built net and made steel-plate >= 60 or time >= 48m
{swap(M1,'refinery')}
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
on research repeat 10s when alert no-research do research automation electric-mining-drill logistics logistic-science-pack fast-inserter steel-processing stone-wall military automation-2 military-2 military-science-pack engine fluid-handling oil-gathering gun-turret
# (oil processing opens when the first well flows, not in a laboratory. Red circuits first: their row fills while the rest is read)
[ when research oil-processing
  # (sulfur and explosives first: the mines are what stands between the base and the swarms of 63 and 68m, and the rest of the
  # red and green packs are spent on the same seven names either way)
  research sulfur-processing explosives plastics advanced-circuit chemical-science-pack
]
on research2 repeat 10s when alert no-research and research explosives do research battery advanced-oil-processing lubricant electric-engine robotics construction-robotics worker-robots-speed-2 research-speed-1 electric-energy-distribution-1 logistic-robotics heavy-armor modular-armor solar-energy solar-panel-equipment personal-roboport-equipment processing-unit low-density-structure research-speed-2 flammables rocket-fuel concrete modules speed-module rocket-silo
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
  # the eastern iron's ore road and mine: what lies past the reach of the port that the network's robots build its furnaces from
{site('efs','b_efe',parts=(0,4),unless='time >= 52m')}
  # the oil field: seven wells and their trunk, while the mines are being made (the spider stood from 50 to 62m, and the seven
  # refineries had three wells' oil: sulfur and plastic for a third of the packs)
  when made pumpjack >= 10 and have pipe-to-ground >= 48 or made pumpjack >= 10 and time >= 62m
  game --file spider.lua requests clear trash=no construction-robot=20 pumpjack=7 pipe-to-ground=50 pipe=25 small-electric-pole=45
  game --file spider.lua go 60,20
  when arrived kit-spider
  at +60s
  game --file spider.lua go 181,238
  when arrived kit-spider
  at +5s
  field: paste out/b_field.fkp @0,0 ghosts
  game --file clear_g.lua 115,60,200,250
  at +50s
  game --file spider.lua go 168,238
  when arrived kit-spider
  at +40s
  game --file spider.lua go 146,236
  when arrived kit-spider
  at +20s
  game --file spider.lua go 128,228
  when arrived kit-spider
  at +20s
  game --file spider.lua go 125,204
  when arrived kit-spider
  at +15s
  game --file spider.lua go 125,180
  when arrived kit-spider
  at +15s
  game --file spider.lua go 125,156
  when arrived kit-spider
  at +15s
  game --file spider.lua go 125,132
  when arrived kit-spider
  at +15s
  game --file spider.lua go 125,108
  when arrived kit-spider
  at +15s
  game --file spider.lua go 125,86
  when arrived kit-spider
  at +15s
  # and from the depot's end on to the eastern iron while the mines are made: the spider stood at the mall from 56 to 66m over two
  # thousand belts and nearly two hundred drills
{site('efs','b_efe',parts=(4,6),unless='time >= 62m',dock=EAST)}
  # the western nest first, and its neighbour: the western ore's smoke reached it at 60m, thirty-seven came at 65 and by 68
  # the reactor was gone
  game --file spider.lua go 130,38
  when arrived kit-spider and have land-mine >= 80
  game --file spider.lua requests clear trash=no construction-robot=20 land-mine=80
  at +30s
{camp('wd')}
{site('efs','b_efe',parts=(6,99),unless='time >= 66m',dock=EAST)}
  efeh4: paste out/nil.fkp @0,0 ghosts
  # the three northern nests, before the first of them sends settlers (they came at 60m, and by 78m there was no base)
  game --file spider.lua go 130,38
  when arrived kit-spider and have land-mine >= 140
  game --file spider.lua requests clear trash=no construction-robot=20 land-mine=140
  at +40s
  game --file spider.lua go 87,-200
{camp('abc')}
{site('ncu','b_ncu',parts=(1,4),first=True,unless='time >= 41m',dock=EAST)}
{site('ncu','b_ncu',parts=(4,99),unless='time >= 74m',dock=EAST)}
{site('ncu','b_ncu',parts=(0,1),unless='time >= 76m',dock=EAST)}
{site('ncuh','b_ncu',unless='time >= 78m',dock=EAST)}
  # the landmine campaign: six nests in one walk, thirty mines and twenty robots at each, and nothing else
  # in the robots' reach while they are at it
  game --file spider.lua go 130,38
  when arrived kit-spider and have land-mine >= 200
  game --file spider.lua requests clear trash=no construction-robot=20 land-mine=200
  at +50s
  game --file spider.lua go 87,-200
{camp('hfe')}
  # the spider's grid: more power for its robots, one more roboport
  game --file spider.lua go 130,38
  when arrived kit-spider and made solar-panel-equipment >= 16 and made personal-roboport-equipment >= 1 or arrived kit-spider and time >= 100m
  game --file spider.lua equip fission-reactor-equipment personal-roboport-equipment personal-roboport-equipment personal-roboport-equipment {' '.join(['solar-panel-equipment']*16)}
  # the east: a hundred and forty drills into a hundred and ninety-two furnaces, iron and copper
{site('ew','b_ew',robots=30,dock=EAST)}
  # fifty megawatts of steam on its own coal, by the northern lake
{site('pw','b_pw',robots=30,load=60,dock=EAST)}
  # the second science district, fed by the east
{site('d2','b_d2',robots=30,dock=EAST)}
  game --file spider.lua go 60,20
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
{swap(M3,'pumpjack')}
  when made pumpjack >= 4
{swap(M3,'chem')}
  # (the other seven are the far field's)
  when made chemical-plant >= 8
{swap(M3,'pumpjack')}
  when made pumpjack >= 11
{swap(M3,'chem')}
]
# (fifty robots place a hundred and fifty parts a minute. Seven sites ordered at once, eleven hundred ghosts, had the steel
# without its coal and the grenades without their machine for a quarter of an hour: they are ordered one after another,
# by what each brings, and blue science, which nothing feeds before 55m, last)
[ when built port7 and built steel and made pipe-to-ground >= 60 or built port7 and time >= 40m
  oil: paste out/b_oil.fkp @0,0 ghosts
  game --file clear_g.lua -30,-45,130,64
]
[ when made lab >= 34 or made lab >= 24 and time >= 40m
  # assemblers of the second kind: they take over the science row, half as many packs again off the same belts
  when research automation-2
{swap(M2,'am2')}
  # sixteen for the science row, and then a pause: seventy-nine took every plate of steel there was from the wells and
  # the refineries, and half the robots for their gears
  when made assembling-machine-2 >= 16
{swap(M2,'labs')}
  when made steel-plate >= 280 and have steel-plate >= 60 or built steel and time >= 55m
{swap(M2,'am2')}
  # forty are the science row's and the yard's; the rows of blue science take the next at an hour
  when made assembling-machine-2 >= 44
{swap(M2,'labs')}
  when time >= 58m
{swap(M2,'am2')}
]
[ when built labs20
  labs30: paste out/b_labs2.fkp @0,0 ghosts
]
# (a machine keeps a recipe that is still locked, so the rows stand and wait for it)
[ when built oil and built sci2 or built mil and built steel and robots construction idle >= 30 and time >= 40m or built sci and time >= 45m
  blue: paste out/b_blue.fkp @0,0 ghosts
  game --file clear_g.lua 70,-12,130,75
  when built blue or time >= 51m
  packs: paste out/b_packs.fkp @0,0 ghosts
]
# -- the far field (b4): the base's robots build the refineries, the spider the wells and the trunk
[ when built oil and research oil-processing
  ref: paste out/b_ref.fkp @0,0 ghosts
]
# -- the yard (b5): batteries, explosives and landmines, the robots' own row
# the yard's mine maker before the rest: sulfur, explosives and mines, with coal and steel for two hundred carried in by hand
[ when built ref or time >= 50m
  yardm: paste out/yardm.fkp @0,0 ghosts
  when built yardm or time >= 53m
  carry coal 50 in @108,46 --name chemical-plant
  carry steel-plate 50 in @112,45 --name assembling-machine-1
  # a field along the west edge, where the ports' robots reach it and set again what goes off
  when made land-mine >= 60
  mwest: paste out/mwest.fkp @0,0 ghosts
]
[ when built packs and built road or built blue and time >= 53m
  yard: paste out/b_yard.fkp @0,0 ghosts
  game --file clear_g.lua 78,20,130,64
  coal3: paste out/b_coal3.fkp @0,0 ghosts
]
# the western port has nothing left to build once the west stands, and there is no other before construction robotics: it goes
# to the east end of the bus. From there the network's forty robots build the eastern iron's furnaces at a hundred and fifty
# parts a minute out of the chests; the spider made sixty-five of it, after three minutes of loading for each trip
[ when built blue and built wfe5 or built blue and time >= 49m
  decon -40,18,-37,21
  at +12s
  port8: paste out/port8_1.fkp @0,0 ghosts
  when built port8 and have logistic-robot >= 1
  carry logistic-robot 20 in @125,20 --name roboport --inventory roboport_robot
]
[ when built port8 and have construction-robot >= 1
  carry construction-robot 20 in @125,20 --name roboport --inventory roboport_robot
]
[ when built port8 and built yard or built port8 and time >= 54m
  when made military-science-pack >= 102 and have military-science-pack <= 2 and built roadin or time >= 60m
  efn1: paste out/efn_1.fkp @0,0 ghosts
  game --file clear_g.lua 126,-34,181,75
  when built efn1 or robots construction idle >= 20
  efn2: paste out/efn_2.fkp @0,0 ghosts
  when built efn2 or robots construction idle >= 20
  efn3: paste out/efn_3.fkp @0,0 ghosts
  when built efn3 or robots construction idle >= 20
  efn4: paste out/efn_4.fkp @0,0 ghosts
  when built efn4 or time >= 70m
  ports: paste out/b_port2.fkp @0,0 ghosts
]
[ when built yard and made assembling-machine-2 >= 13
  bots: paste out/b_bots.fkp @0,0 ghosts
]
[ when built ref and built yard and research advanced-oil-processing
  adv: paste out/b_adv.fkp @0,0 ghosts
]
# -- the mall's chests: three thousand belts and a hundred and eighty drills for the next doubling
# (not at 35m, as it was: until the western ore comes every plate that goes into a store is a gear the science row lacks)
[ when built wfe5 or time >= 50m
  paste out/o_mall_a3.fkp @0,0 ghosts
  paste out/o_mall_b3.fkp @0,0 ghosts
]
# -- the makers themselves half as fast again
[ when built sci2 and made assembling-machine-2 >= 22
  upgrade @15,-7 assembling-machine-1 assembling-machine-2
  upgrade @15,-4 assembling-machine-1 assembling-machine-2
  upgrade @15,-1 assembling-machine-1 assembling-machine-2
  upgrade @-7,7 assembling-machine-1 assembling-machine-2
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
[ when built sci and made assembling-machine-2 >= 14
  sci2: paste out/b_sci2.fkp @0,0 ghosts
]
[ when built packs and built blue and built bots and made assembling-machine-2 >= 46
  packs2: paste out/b_packs2.fkp @0,0 ghosts
  when built packs2
  blue2: paste out/b_blue2.fkp @0,0 ghosts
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
  when made assembling-machine-2 >= 60 and have fast-inserter >= 30 and have assembling-machine-2 >= 12
  cir2: paste out/b_cir2.fkp @0,0 ghosts
]
# -- military: the pair by the makers turns from circuits to grenades and packs, a hundred in all; they
# go into the labs by hand order, three each, and the landmine jumps the queue for as long as it takes
[ when built sci or time >= 34m
{swap(M6,'mag60')}
  when made firearm-magazine >= 54 and research military-2
{swap(M6,'pierce')}
  # a dozen guns until the nests are cleared, ten rounds each: round the copper mine and west of the plant, three in the north.
  # (Eighteen small biters came to the hot reactor at 61m, and it went up and took the boilers, the pump and a row of drills with
  # it; with six guns there the next sixty-four came past them by the copper mine)
  when made piercing-rounds-magazine >= 51
{swap(M6,'turret12')}
  guns: paste out/b_guns.fkp @0,0 ghosts
  game --file clear_g.lua 0,-34,132,0
  when built guns
  # its maker of rounds goes on with furnaces for the east
{swap(M6,'mag60')}
  carry firearm-magazine 5 in @-46,16 --name gun-turret
  carry firearm-magazine 5 in @-42,16 --name gun-turret
  carry firearm-magazine 5 in @-46,13 --name gun-turret
  carry firearm-magazine 5 in @-43,13 --name gun-turret
  carry firearm-magazine 5 in @-44,39 --name gun-turret
  carry firearm-magazine 5 in @-37,-20 --name gun-turret
  carry firearm-magazine 5 in @-37,-14 --name gun-turret
  carry firearm-magazine 5 in @-37,-6 --name gun-turret
  carry firearm-magazine 5 in @-37,2 --name gun-turret
  carry firearm-magazine 5 in @10,-17 --name gun-turret
  carry firearm-magazine 5 in @52,-30 --name gun-turret
  carry firearm-magazine 5 in @72,-30 --name gun-turret
  at +2m
  carry firearm-magazine 5 in @-46,16 --name gun-turret
  carry firearm-magazine 5 in @-42,16 --name gun-turret
  carry firearm-magazine 5 in @-46,13 --name gun-turret
  carry firearm-magazine 5 in @-43,13 --name gun-turret
  carry firearm-magazine 5 in @-44,39 --name gun-turret
  carry firearm-magazine 5 in @-37,-20 --name gun-turret
  carry firearm-magazine 5 in @-37,-14 --name gun-turret
  carry firearm-magazine 5 in @-37,-6 --name gun-turret
  carry firearm-magazine 5 in @-37,2 --name gun-turret
  carry firearm-magazine 5 in @10,-17 --name gun-turret
  carry firearm-magazine 5 in @52,-30 --name gun-turret
  carry firearm-magazine 5 in @72,-30 --name gun-turret
  when made firearm-magazine >= 175 or time >= 62m
{swap(M6,'fast2')}
]
[ when research military-2 and built brick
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
# (its technology goes to the front of the queue: behind seven others it was refused, and the labs stood six minutes over blue
# packs that were not there yet, with the military ones in their slots)
# (robots take orders about as they were given: asked for at 52m, behind the yard's five hundred ghosts, the packs were in the
# labs at 58m. So the order goes out before the yard's, for packs that are partly still to be made)
[ when made military-science-pack >= 100 and built labs30 or made military-science-pack >= 70 and time >= 49m
  # (thirty labs: the four of the first hub get red alone, and the twelve packs that lay in them were the last tenth of the
  # landmine: the labs stood over it from 53m until I looked)
  carry military-science-pack 3 in @48,-1
  carry military-science-pack 3 in @51,-1
  carry military-science-pack 3 in @54,-1
  carry military-science-pack 3 in @57,-1
  carry military-science-pack 3 in @60,-1
  carry military-science-pack 3 in @63,-1
  carry military-science-pack 3 in @66,-1
  carry military-science-pack 3 in @69,-1
  carry military-science-pack 3 in @72,-1
  carry military-science-pack 3 in @75,-1
  carry military-science-pack 3 in @48,-8
  carry military-science-pack 3 in @51,-8
  carry military-science-pack 3 in @54,-8
  carry military-science-pack 3 in @57,-8
  carry military-science-pack 3 in @60,-8
  carry military-science-pack 3 in @63,-8
  carry military-science-pack 3 in @66,-8
  carry military-science-pack 3 in @69,-8
  carry military-science-pack 3 in @72,-8
  carry military-science-pack 3 in @75,-8
  carry military-science-pack 3 in @33,-1
  carry military-science-pack 3 in @36,-1
  carry military-science-pack 3 in @39,-1
  carry military-science-pack 3 in @42,-1
  carry military-science-pack 3 in @45,-1
  carry military-science-pack 3 in @33,-8
  carry military-science-pack 3 in @36,-8
  carry military-science-pack 3 in @39,-8
  carry military-science-pack 3 in @42,-8
  carry military-science-pack 3 in @45,-8
  carry military-science-pack 1 in @48,-1
  carry military-science-pack 1 in @51,-1
  carry military-science-pack 1 in @54,-1
  carry military-science-pack 1 in @57,-1
  carry military-science-pack 1 in @60,-1
  carry military-science-pack 1 in @63,-1
  carry military-science-pack 1 in @66,-1
  carry military-science-pack 1 in @69,-1
  carry military-science-pack 1 in @72,-1
  carry military-science-pack 1 in @75,-1
  carry military-science-pack 1 in @48,-8
  carry military-science-pack 1 in @51,-8
  # (to the front only once they are in the labs: every robot was out felling trees for the eastern furnaces, the packs lay in
  # their chest from 52m to 59m, and red circuits and blue science stood behind a landmine that nobody could read)
  when made military-science-pack >= 102 and have military-science-pack <= 2 and research explosives
  at +10s
  game --file front.lua land-mine
]
# -- robots: chests, ports and the robots themselves, as fast as the frames come
[ when research construction-robotics and made chemical-plant >= 14
{swap(M3,'schest')}
  when made steel-chest >= 14
{swap(M3,'pass')}
  when made passive-provider-chest >= 10
{swap(M3,'port')}
  # steam for the east: fifty-six engines, twenty-eight boilers
  when made roboport >= 4
{swap(M3,'engine')}
  when made steam-engine >= 58
{swap(M3,'boil40')}
]
# the spider's grid: its reactor recharges robots for a hundred and sixty parts a minute, so sixteen solar
# panels go in, and one more roboport with ten more robots
[ when research solar-panel-equipment and built bots
{swap(M1,'solar')}
  when made solar-panel >= 18
{swap(M1,'solareq')}
  when made solar-panel-equipment >= 16
{swap(M1,'labs32')}
]
[ when research personal-roboport-equipment and made military-science-pack >= 102
{swap(M2,'proboport')}
  when made personal-roboport-equipment >= 1
{swap(M2,'am2')}
]
[ when built adv or time >= 80m
  decon 11,47,11,47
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
]
# -- the rocket's parts, small and early
[ when built bots and research processing-unit and made passive-provider-chest >= 6
  rkt: paste out/b_rkt.fkp @0,0 ghosts
]
# the copper requester at the mall's head went idle when its belt came: the low density structures want it
[ when built mall2 and built cu1
  decon 7,47,7,47
]
[ when built packs and research low-density-structure
  paste out/b_fuelc.fkp @0,0 ghosts
]
# the silo's maker fills up while its technology is still in the labs; the first labs' hub and the
# military pair give their requesters
[ when built adv and built efeh4 and made military-science-pack >= 102 or built adv and built efeh4 and time >= 100m
  decon 12,3,12,7
  decon 24,-4,24,-4
  heavy: paste out/b_heavy.fkp @0,0 ghosts
  when research rocket-silo
  silo: paste out/b_silo.fkp @0,0 ghosts
  # one is enough: the maker goes on to landing pads, which the silo's parts are not kept from
  when made rocket-silo >= 1
  request @158,6 requester-chest processing-unit=10
  recipe @155,6 assembling-machine-2 cargo-landing-pad
]
on brickfuel repeat 3m when built brick do paste out/f_brick.fkp @0,0 ghosts
on msteelfuel repeat 3m when built msteel do paste out/f_msteel.fkp @0,0 ghosts
# -- density structures: the rib between the northern copper's plates and the plastic and steel
[ when built ncuh2 and built packs and research low-density-structure or built ncuh2t and built packs and research low-density-structure
  rib: paste out/b_rib.fkp @0,0 ghosts
  # the second circuit block, on the eastern iron's first column: the processing units' own
  when built rib and built efeh4 or robots construction idle >= 28 and built rib
  ecir: paste out/b_ecir.fkp @0,0 ghosts
  game --file clear_g.lua 126,-16,175,36
]
{chr(10).join(CLOCKS)}
on sample repeat 15s when time >= 3m20s do game --file mk.lua
# (what is new goes below: a play resumes only where every block that has begun keeps its place)
# fourteen laboratories behind the two rows: from blue science on they are what the rockets wait for
[ when built labs30 and made assembling-machine-2 >= 44 and time >= 48m
  labs48: paste out/b_labs3.fkp @0,0 ghosts
]
# the block's iron comes first at its splitter as soon as the western ore is in: every furnace of the copper stood full at 55m,
# for a hundred and thirteen circuits a minute
[ when built wfe5 and built sci and time >= 43m
  paste out/cirprio.fkp @0,0 ghosts
]
# -- the rockets. Their parts pile up in chests from the hour their recipes open; the makers by the reactor turn to what goes up
[ when research rocket-silo and have space-platform-foundation >= 60
{swap(M3,'spack')}
  when made space-platform-starter-pack >= 1 and research space-platform
{swap(M3,'crush')}
  when made crusher >= 3
{swap(M3,'thrust')}
]
[ when research space-platform
{swap(M1,'collect')}
  when made asteroid-collector >= 2
{swap(M1,'efurn')}
]
[ when built silo and made rocket-part >= 50 and have space-platform-starter-pack >= 1
  at +40s
  carry space-platform-starter-pack 1 in @105,78 --name rocket-silo --inventory rocket_silo_attached_cargo_unit
  at +40s
  game --file platform.lua launch name=P1 x=105 y=78
  # its station first, and the ground under it: everything but the poles in one rocket
  when made rocket-part >= 100 and have asteroid-collector >= 2 and have crusher >= 3 and have electric-furnace >= 1
  at +40s
  carry asteroid-collector 2 in @105,78 --name rocket-silo --inventory rocket_silo_attached_cargo_unit
  carry crusher 3 in @105,78 --name rocket-silo --inventory rocket_silo_attached_cargo_unit
  carry assembling-machine-2 3 in @105,78 --name rocket-silo --inventory rocket_silo_attached_cargo_unit
  carry electric-furnace 1 in @105,78 --name rocket-silo --inventory rocket_silo_attached_cargo_unit
  carry solar-panel 4 in @105,78 --name rocket-silo --inventory rocket_silo_attached_cargo_unit
  carry inserter 14 in @105,78 --name rocket-silo --inventory rocket_silo_attached_cargo_unit
  at +50s
  game --file spider.lua launch x=105 y=78 platform=P1
  orbit: paste out/b_orbit.fkp @0,0 ghosts on platform-1
  when made rocket-part >= 150 and have space-platform-foundation >= 45
  at +40s
  carry space-platform-foundation 43 in @105,78 --name rocket-silo --inventory rocket_silo_attached_cargo_unit
  carry inserter 7 in @105,78 --name rocket-silo --inventory rocket_silo_attached_cargo_unit
  at +50s
  game --file spider.lua launch x=105 y=78 platform=P1
  when made rocket-part >= 200 and have space-platform-foundation >= 45
  at +40s
  carry space-platform-foundation 43 in @105,78 --name rocket-silo --inventory rocket_silo_attached_cargo_unit
  carry medium-electric-pole 6 in @105,78 --name rocket-silo --inventory rocket_silo_attached_cargo_unit
  at +50s
  game --file spider.lua launch x=105 y=78 platform=P1
  when made rocket-part >= 250 and have space-platform-foundation >= 50
  at +40s
  carry space-platform-foundation 50 in @105,78 --name rocket-silo --inventory rocket_silo_attached_cargo_unit
  at +50s
  game --file spider.lua launch x=105 y=78 platform=P1
  when built orbit
  wire @0,0 space-platform-hub @-4,-5 inserter red on platform-1
  wire @0,0 space-platform-hub @-1,-5 inserter red on platform-1
  wire @0,0 space-platform-hub @2,-5 inserter red on platform-1
  wire @0,0 space-platform-hub @-5,-3 inserter red on platform-1
  wire @0,0 space-platform-hub @4,-4 inserter red on platform-1
  wire @0,0 space-platform-hub @4,-3 inserter red on platform-1
  wire @0,0 space-platform-hub @4,-2 inserter red on platform-1
  wire @0,0 space-platform-hub @4,1 inserter red on platform-1
  wire @0,0 space-platform-hub @4,2 inserter red on platform-1
  wire @0,0 space-platform-hub @4,3 inserter red on platform-1
]
# -- the engine row's own gears
[ when built blue and time >= 45m
  eg: paste out/b_eg.fkp @0,0 ghosts
]
# one belt between the blue packs' road and the laboratories that no part had ever drawn (three hundred packs stood behind it from
# 60m)
[ when built blue and time >= 48m
  paste transport-belt @77,-5 W ghosts
]
# -- the depot: what the mall makes rides to chests in the middle of the east, by the port that builds there
[ when built port8
  road: paste out/b_road.fkp @0,0 ghosts
  depot: paste out/b_depot.fkp @0,0 ghosts
  game --file clear_g.lua 66,33,146,88
  when built road
  decon 21,36,21,36
  decon 25,36,25,36
  decon 33,36,33,36
  at +15s
  roadin: paste out/b_roadin.fkp @0,0 ghosts
]
# (fifty packs for a third more speed, before the three hundred and fifty of the robots' own: the forty that fly gain by it at once)
[ when research robotics
  at +2s
  game --file front.lua worker-robots-speed-1
]
end +16m
'''
open('tern.plan','w',newline='\n').write(plan)
