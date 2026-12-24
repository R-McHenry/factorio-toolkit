"""Writes the plan's repetitive lines (fuel, ore loads) from the layouts, so coordinates never drift."""
from fk.api import *
import sys
from camp import camp
from east import site,CLOCKS
EFE=4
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
    return f'{ind}paste out/p_{name}.fkp {m} ghosts\n{ind}at +1s\n{ind}turn {HAND[m]} E\n{ind}at +3s\n{ind}turn {HAND[m]} W'
def rounds(name,t0,t1,step):
    return ''.join(f'\n  at {t//60}m{t%60:02d}s\n  paste out/{name}.fkp @0,0 ghosts' for t in range(t0,t1+1,step))
from fk.layout import text as _t
def bill(name):
    from scripts.bill import bill_of
    l=read_layout(f'out/{name}.fkp')      # what the part brings, not the standing poles its wires name
    l=l._replace(entities={k:e for k,e in l.entities.items() if not k.startswith('+stands')},wires=())
    return {l.item:l.count for l in bill_of(l).lines}
STACK={'transport-belt':100,'inserter':50,'long-handed-inserter':50,'stone-furnace':50,'small-electric-pole':50,'pipe':100,'pipe-to-ground':50}
def truck(name,*stops,load=45,share=0.8,only=None):
    """the spider as a truck: loads at the mall, where the logistic robots' trips are short, four fifths of
    a part's bill, walks to the site and lets its twenty robots build out of its trunk"""
    skip=('roboport','passive-provider-chest','storage-chest','requester-chest')
    want=' '.join(f"{k}={max(1,int(v*share))}" for k,v in (only or bill(name)).items() if k not in skip)
    out=f"""  game --file spider.lua requests clear trash=yes construction-robot=20 {want}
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
# (until the electric columns carry the iron)
[{rounds('f_line_d',205,1500,105)}
]
[{rounds('f_line_f',200,1500,175)}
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
  # pipes: three hundred undergrounds and as many plain ones for the oil, five pipes in each
  when made lab >= 30 or made lab >= 24 and time >= 40m
{swap(M1,'pipe')}
  # refineries, its chests filled before their technology is in
  when research oil-gathering
{swap(M1,'refinery')}
]
# red packs have nothing left to buy until green ones come: the two robot-fed machines go over to pipes
[ when research stone-wall and built cir
  paste out/p_pipes.fkp @12,11 ghosts
]
[ when built sci
  pipes: paste out/b_pipes.fkp @0,0 ghosts
]
[ when built mall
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
  when made splitter >= 9
{swap(M3,'ug')}
  when made underground-belt >= 14
  # the south's and the steel's, and then on for the east's hundred and ninety: stone lies idle
{swap(M3,'furn200')}
]
on research repeat 10s when alert no-research do research automation electric-mining-drill logistics logistic-science-pack fast-inserter steel-processing stone-wall military gun-turret heavy-armor military-2 military-science-pack engine automation-2 fluid-handling oil-gathering sulfur-processing explosives plastics advanced-circuit chemical-science-pack battery electric-energy-distribution-1 heavy-armor modular-armor research-speed-1 solar-energy solar-panel-equipment advanced-oil-processing lubricant electric-engine robotics construction-robotics worker-robots-speed-2 personal-roboport-equipment processing-unit low-density-structure research-speed-2 flammables rocket-fuel concrete modules speed-module rocket-silo
# (oil processing opens when the first well flows, not in a laboratory: the queue made before it holds only what
# did not wait for it)
[ when research oil-processing
  research sulfur-processing explosives plastics advanced-circuit chemical-science-pack battery electric-energy-distribution-1 heavy-armor modular-armor research-speed-1 solar-energy solar-panel-equipment advanced-oil-processing lubricant electric-engine robotics construction-robotics worker-robots-speed-2 personal-roboport-equipment processing-unit low-density-structure research-speed-2 flammables rocket-fuel concrete modules speed-module rocket-silo
]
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
  stone: paste out/o_stone.fkp @0,0 ghosts
  fe1: paste out/b_fe1.fkp @0,0 ghosts
  at +40s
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
# ten more robots for the spider, once it goes out with trucks of parts: there each places twelve a minute,
# from a port one or two. They leave the ports in the first lull that finds them docked
[ when built fe1w and robots construction idle >= 20
  carry construction-robot 5 out @18,57 --inventory roboport_robot
  carry construction-robot 5 out @24,7 --inventory roboport_robot
  at +20s
  when robots construction idle >= 20
  carry construction-robot 4 out @8,8 --inventory roboport_robot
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
  # a site of its own: the northern copper, mine, road and smelter, all out of its trunk, then its coal
  # In two walks, belts and furnaces before hands and drills: the home columns want every drill of the first
  # eighty-two (five that went out with the spider cost three hundred plates a minute), and three hands it had not
  # got held it at one spot for six minutes
{truck('b_blue',(90,2,40),(88,30,45),(98,56,35),load=70)}
  bluet: paste out/nil.fkp @0,0 ghosts
{truck('b_yard',(95,38,40),(118,40,40),load=45)}
{site('ncu','b_ncu',parts=(1,4),first=True,unless='time >= 41m')}
  coal3: paste out/b_coal3.fkp @0,0 ghosts
  # the eastern iron before the copper: copper stands three hundred in the chests from 36m, iron buys everything
{site('efe','b_efe',parts=(0,EFE),unless='time >= 45m')}
  # the three northern nests, before the first of them sends settlers (they came at 60m, and by 78m there was no base)
  game --file spider.lua go 28,33
  when arrived kit-spider and made land-mine >= 115
  game --file spider.lua requests clear trash=yes construction-robot=20 land-mine=120
  at +40s
  game --file spider.lua go 87,-200
{camp('abc')}
{site('efe','b_efe',parts=(EFE,99),unless='time >= 66m')}
{site('efeh','b_efe',unless='time >= 70m')}
  # the oil field: seven wells and their trunk
  when made pumpjack >= 10 and have pipe-to-ground >= 48 or made pumpjack >= 10 and time >= 62m
  game --file spider.lua requests clear trash=yes construction-robot=20 pumpjack=7 pipe-to-ground=50 pipe=25 small-electric-pole=45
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
  game --file spider.lua go 60,20
  # the nests within the base's reach, one after another, before its smoke is
  game --file spider.lua go 28,33
  when arrived kit-spider
  # the eastern iron's roads and mine
{site('ncu','b_ncu',parts=(4,99),unless='time >= 70m')}
{site('ncu','b_ncu',parts=(0,1),unless='time >= 70m')}
{site('ncuh','b_ncu',unless='time >= 75m')}
  # the landmine campaign: six nests in one walk, thirty mines and twenty robots at each, and nothing else
  # in the robots' reach while they are at it
  game --file spider.lua go 28,33
  when arrived kit-spider and made land-mine >= 230 and time >= 60m
  game --file spider.lua requests clear trash=yes construction-robot=20 land-mine=300
  at +50s
  game --file spider.lua go 87,-200
{camp('hfe')}
  # the spider's grid: more power for its robots, one more roboport
  game --file spider.lua go 28,33
  when arrived kit-spider and made solar-panel-equipment >= 16 and made personal-roboport-equipment >= 1 or arrived kit-spider and time >= 100m
  game --file spider.lua equip fission-reactor-equipment personal-roboport-equipment personal-roboport-equipment personal-roboport-equipment {' '.join(['solar-panel-equipment']*16)}
  # the east: a hundred and forty drills into a hundred and ninety-two furnaces, iron and copper
{site('ew','b_ew',robots=30)}
  # fifty megawatts of steam on its own coal, by the northern lake
{site('pw','b_pw',robots=30,load=60)}
  # the second science district, fed by the east
{site('d2','b_d2',robots=30)}
  game --file spider.lua go 60,20
]
# -- the south field (b2): the burner line and its road give way to two iron columns and the steel. Its
# last fuel is burnt by 22m: it digs nothing more, and empty machines are one trip each to take up
[ when built fe1w and time >= 21m40s
  brick: paste out/b_brick.fkp @0,0 ghosts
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
  # steel when it is about to be wanted: the three furnaces by the mall make what the first jacks take, and
  # twenty-four at it from 33m ate a fifth of the iron for a store nobody drew on before 45m
  when built fe4 and research fluid-handling or built fe4 and time >= 43m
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
# (walls from 31m: fifty robots stand idle until 37, and the bricks have been piling up since 26)
[ when made stone-furnace >= 244 and have stone-brick >= 100
{swap(M3,'wall')}
  when made stone-wall >= 104 and research fluid-handling and made steel-plate >= 40 or research fluid-handling and time >= 48m
{swap(M3,'pumpjack')}
  when made pumpjack >= 10
{swap(M3,'chem')}
]
[ when built port7 and made pipe-to-ground >= 60 or built port7 and research oil-gathering
  oil: paste out/b_oil.fkp @0,0 ghosts
  game --file clear_g.lua -30,-45,130,64
]
[ when made lab >= 34 or made lab >= 24 and time >= 40m
{swap(M2,'ptg')}
  # the second makes assemblers of the second kind once there is steel for them, and they take over the
  # science row: half as many packs again off the same belts
  when research automation-2 and made steel-plate >= 120 and made pipe-to-ground >= 90 or research automation-2 and time >= 52m
{swap(M2,'am2')}
]
[ when built labs20
  labs30: paste out/b_labs2.fkp @0,0 ghosts
]
# (a machine keeps a recipe that is still locked, so the rows stand and wait for it)
[ when built sci
  blue: paste out/b_blue.fkp @0,0 ghosts
  packs: paste out/b_packs.fkp @0,0 ghosts
  game --file clear_g.lua 70,-12,130,75
]
# -- the far field (b4): the base's robots build the refineries, the spider the wells and the trunk
[ when built oil and research oil-processing
  ref: paste out/b_ref.fkp @0,0 ghosts
]
# -- the yard (b5): batteries, explosives and landmines, the robots' own row
[ when built blue or built bluet
  yard: paste out/b_yard.fkp @0,0 ghosts
  ports: paste out/b_port2.fkp @0,0 ghosts
  game --file clear_g.lua 78,20,130,64
]
[ when built yard and made assembling-machine-2 >= 13
  bots: paste out/b_bots.fkp @0,0 ghosts
]
[ when built ref and built yard and research advanced-oil-processing
  adv: paste out/b_adv.fkp @0,0 ghosts
]
# -- the mall's chests: three thousand belts and a hundred and eighty drills for the next doubling
[ when built sci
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
  upgrade @15,11 assembling-machine-1 assembling-machine-2
  upgrade @21,11 assembling-machine-1 assembling-machine-2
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
# -- military: the pair by the makers turns from circuits to grenades and packs, a hundred in all; they
# go into the labs by hand order, three each, and the landmine jumps the queue for as long as it takes
[ when built sci or time >= 34m
{swap(M6,'mag60')}
  when made firearm-magazine >= 54 and research military-2
{swap(M6,'pierce')}
  # a dozen guns along the north until the nests are cleared, and ten rounds each
  when made piercing-rounds-magazine >= 51
{swap(M6,'turret12')}
  guns: paste out/b_guns.fkp @0,0 ghosts
  game --file clear_g.lua 0,-34,132,0
  when built guns
  # its maker of rounds goes on with furnaces for the east
{swap(M6,'mag60')}
  carry firearm-magazine 5 in @3,-16 --name gun-turret
  carry firearm-magazine 5 in @10,-17 --name gun-turret
  carry firearm-magazine 5 in @18,-17 --name gun-turret
  carry firearm-magazine 5 in @24,-16 --name gun-turret
  carry firearm-magazine 5 in @52,-30 --name gun-turret
  carry firearm-magazine 5 in @58,-32 --name gun-turret
  carry firearm-magazine 5 in @65,-32 --name gun-turret
  carry firearm-magazine 5 in @72,-30 --name gun-turret
  carry firearm-magazine 5 in @110,-3 --name gun-turret
  carry firearm-magazine 5 in @116,-4 --name gun-turret
  carry firearm-magazine 5 in @123,-4 --name gun-turret
  carry firearm-magazine 5 in @130,-3 --name gun-turret
  at +2m
  carry firearm-magazine 5 in @3,-16 --name gun-turret
  carry firearm-magazine 5 in @10,-17 --name gun-turret
  carry firearm-magazine 5 in @18,-17 --name gun-turret
  carry firearm-magazine 5 in @24,-16 --name gun-turret
  carry firearm-magazine 5 in @52,-30 --name gun-turret
  carry firearm-magazine 5 in @58,-32 --name gun-turret
  carry firearm-magazine 5 in @65,-32 --name gun-turret
  carry firearm-magazine 5 in @72,-30 --name gun-turret
  carry firearm-magazine 5 in @110,-3 --name gun-turret
  carry firearm-magazine 5 in @116,-4 --name gun-turret
  carry firearm-magazine 5 in @123,-4 --name gun-turret
  carry firearm-magazine 5 in @130,-3 --name gun-turret
  when made firearm-magazine >= 175 or time >= 62m
{swap(M6,'furn200')}
]
[ when research military-2 and built brick
  # the pair's hands may hold cable and wood, which the new machines would not take: out and in again
  decon 13,3,13,3
  decon 14,5,14,5
  decon 16,5,16,5
  decon 13,7,13,7
  decon 19,11,19,11
  at +15s
  paste out/p_mil.fkp @12,3 ghosts
  paste out/p_mil2.fkp @12,11 ghosts
]
[ when made military-science-pack >= 102 and research explosives and built labs30
  carry military-science-pack 3 in @24,-7
  carry military-science-pack 3 in @24,-1
  carry military-science-pack 3 in @27,-4
  carry military-science-pack 3 in @21,-4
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
  at +60s
  research land-mine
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
  carry construction-robot 10 in @50,-15 --inventory roboport_robot
  when made construction-robot >= 90
  carry construction-robot 10 in @75,29 --inventory roboport_robot
  when made construction-robot >= 100
  carry construction-robot 10 in @50,-15 --inventory roboport_robot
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
[ when built adv and built efeh4 and made military-science-pack >= 102 or built adv and built efeh4 and time >= 100m or built adv and built efeh4t and time >= 100m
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
  when built rib and built efeh4 or built rib and built efeh4t or robots construction idle >= 28 and built rib
  ecir: paste out/b_ecir.fkp @0,0 ghosts
  game --file clear_g.lua 126,-16,175,36
]
{chr(10).join(CLOCKS)}
end +16m
'''
open('tern.plan','w',newline='\n').write(plan)
