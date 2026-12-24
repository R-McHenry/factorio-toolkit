from tern import *
trim.off=True
force(research="none")
W=World()
W.reserved|=rect(-40,24,200,27)|rect(-40,30,200,33)|rect(-36,34,4,63)|rect(-34,9,-5,29)|rect(6,34,44,49)|rect(-3,-16,5,0)|rect(20,-8,28,0)|rect(6,-12,18,-9)|rect(4,28,5,47)|rect(-37,59,14,64)|rect(28,-10,78,23)
# Until the reactor is warm there are two grids, each with half the solar panels and one boiler: the
# roboport's, whose chargers take all they are given, and the makers', which would starve beside it
SPLIT=[((10,14),(14,14)),((10,18),(14,18))]
for a,b in SPLIT: W.cut(a,b)
PORT=rect(2,2,13,22); W.reserved|=PORT
W.part('o_plant','o_plant.fk',poles=False)
PORTGRID=W.line('l_port',[(-25,-33),(-21,-25),(-17,-20),(-11,-14),(-6,-7),(-2,1),(4,6),(8,11)])
MAKERGRID=W.line('l_makers',[(-28,-25),(-28,-17),(-25,-11),(-17,-9),(-8,-9),(0,-8)])
W.hidden|=set(PORTGRID)|{W.pole(10,14),W.pole(10,18)}
W.part('o_makers','o_makers.fk')
W.part('o_kilns','o_kilns.fk',free=rect(-3,-16,5,0))
W.part('o_lab','o_lab.fk',free=rect(20,-8,28,0))
# alone: its twenty hands stay off the solar grid until the mall's poles reach them
W.part('o_south','o_south.fk',alone=True)
W.part('o_kilnline','o_kilnline.fk',free=rect(-15,33,4,89)|rect(-9,33,7,41)|rect(-9,59,-6,64),keep=rect(-37,59,14,63),alone=True)
# one grid again, once there is steam: any later paste carries this wire
for a,b in SPLIT: W.wire(a,b)
W.join()
W.hidden.clear(); W.reserved-=PORT
W.part('o_ports','o_ports.fk')
W.part('o_spine','o_spine.fk')
W.part('o_stone0','o_stone0.fk',pole='medium-electric-pole')
W.line('l_west',[(-25,-11),(-30,-4),(-34,4),(-36,12),(-36,17)])
W.part('o_west','o_west.fk')
W.part('o_makers2','o_makers2.fk',free=PORT)
W.part('o_makers3','o_makers3.fk',free=PORT)
W.hidden.clear(); W.reserved-=PORT
MALLB=cells(standing_layout(elaborate('o_mall_b.fk')))
W.part('o_mall_a','o_mall_a.fk',free=rect(6,34,44,49),keep=MALLB)
W.part('o_mall_b','o_mall_b.fk',free=rect(6,34,47,49)|rect(2,24,13,47))
W.part('o_stone','o_stone.fk',pole='small-electric-pole')

# the same row with more of everything kept in stock
def restock(name,src,**params):
    write_exact(standing_layout(elaborate(src,params)),f'out/{name}.fkp')
# while the raw columns go up nothing waits in a chest that a column could be using
restock('o_mall_a2','o_mall_a.fk',l_drill=40,l_belt=200,l_am=8,l_ins=60,am_near='fast-inserter')
restock('o_mall_a4','o_mall_a.fk',l_drill=24,l_belt=400,l_am=30,l_ins=100,am_near='fast-inserter')
restock('o_mall_b4','o_mall_b.fk',r_am2='electric-mining-drill',l_am2=60)
# drills enough for the columns: its second maker of them goes over to turrets
restock('o_mall_b4t','o_mall_b.fk',r_am2='gun-turret',l_am2=30)
# (three thousand belts and a hundred and eighty drills was the word here: robots place eighty belts a minute, seven hundred lay
# in the chests, and the two belt makers ate every gear while eight turrets waited for ten each)
restock('o_mall_a3','o_mall_a.fk',l_drill=50,l_belt=450,l_am=30,l_ins=150,am_near='fast-inserter')
restock('o_mall_b3','o_mall_b.fk',l_ug=60,l_long=60,l_belt2=1000,l_ins2=250,r_am2='gun-turret',l_am2=30)
# the same with pipes to ground for undergrounds: fed by robots they came at six a minute, and the oil waits on eighty-four
restock('o_mall_b5','o_mall_b.fk',r_ug='pipe-to-ground',l_ug=160,l_long=100,l_belt2=3500,l_ins2=450,r_am2='gun-turret',l_am2=30)
# the big stock, for the eastern works, once turrets and pumps are out
restock('o_mall_a6','o_mall_a.fk',l_drill=90,l_belt=1500,l_am=30,l_ins=330,am_near='fast-inserter')
restock('o_mall_b6','o_mall_b.fk',l_ug=90,l_long=100,l_belt2=1000,l_ins2=330,r_am2='gun-turret',l_am2=40)
save_world(W,'opening')

# fuel and ore as blueprints: pasted over what stands, they order items into its slots
COAL5={'stone-furnace':[('coal',3,1)],'burner-mining-drill':[('coal',5,1)]}
fuel_paste(W.parts['o_kilnline'],'f_line',COAL5)
# (a robot carries two: four coal are two trips, and each machine is asked for them as often as it burns them)
for p,part in (('line','o_kilnline'),('west','o_west')):
    fuel_paste(W.parts[part],'f_'+p+'_d',{'burner-mining-drill':[('coal',4,1)]})
    fuel_paste(W.parts[part],'f_'+p+'_f',{'stone-furnace':[('coal',4,1)]})
fuel_paste(W.parts['o_south'],'f_pit',COAL5)
fuel_paste(W.parts['o_west'],'f_west',COAL5)
fuel_paste(W.parts['o_plant'],'f_boil_a',{'boiler':[('coal',40,1)]},under='ba')
fuel_paste(W.parts['o_plant'],'f_boil_b',{'boiler':[('coal',15,1)]},under='bb')
for n,ore in (('fe','iron-ore'),('cu','copper-ore')): fuel_paste(W.parts['o_kilns'],'f_kilns_'+n,{'stone-furnace':[('coal',2,1),(ore,25,2)]})
for n,ore,p in (('k1','iron-ore','k1'),('k2','copper-ore','k2')):
    fuel_paste(W.parts['o_kilns'],'f_'+n,{'stone-furnace':[('coal',4,1),(ore,50,2)]},under=p)

# the robot-fed makers' programs: pasted over a standing maker, one sets its recipe, what it asks
# for and how much of its product the network keeps, all at once
def program(name,recipe,limit,entity='assembling-machine-1',hand='fast-inserter',**req):
    fl=', '.join('{index: %d, name: %s, quality: normal, comparator: "=", count: %d}'%(i+1,k.replace('_','-'),n) for i,(k,n) in enumerate(req.items()))
    src=f'''# generated by make_opening.py: a maker's program
module Prog box (0, -1) (6, 1) {{
  h = Literal<file="ents/prog.ent", entity={entity}, recipe={recipe}, hand={hand}> @(0, 0)
  set req: request_filters = {{sections: [{{index: 1, filters: [{fl}]}}]}}
  set hout: connect_to_logistic_network = true
  set hout: logistic_condition = {{first_signal: {{type: item, name: {recipe}}}, comparator: "<", constant: {limit}}}
}}
p = Prog @(0, 0)
'''
    fn=f'prog_{name}.fk'; open(fn,'w').write(src)
    d=elaborate(fn)
    for f in d.findings: 
        if not f.warning: print(name,f.code,f.msg)
    write_layout(standing_layout(d),f'out/p_{name}.fkp')
program('boiler','boiler',2,stone_furnace=2,pipe=8)
program('gear','iron-gear-wheel',50,iron_plate=50)
program('cable','copper-cable',200,copper_plate=40)
program('circuit','electronic-circuit',80,copper_cable=90,iron_plate=20)
program('furnace','stone-furnace',30,stone=50)
program('burner','burner-mining-drill',26,iron_plate=12,iron_gear_wheel=12,stone_furnace=4)
program('lab','lab',4,iron_gear_wheel=20,electronic_circuit=20,transport_belt=8)
program('red','automation-science-pack',50,iron_gear_wheel=10,copper_plate=10)
program('pole','small-electric-pole',60,hand='inserter',wood=20,copper_cable=40)
program('ins3','inserter',60,electronic_circuit=20,iron_gear_wheel=20,iron_plate=20)
program('labs','lab',4,iron_gear_wheel=40,electronic_circuit=40,transport_belt=16)
program('ins','inserter',30,iron_plate=12,iron_gear_wheel=12,electronic_circuit=12)
program('fast','fast-inserter',30,hand='inserter',inserter=8,iron_plate=16,electronic_circuit=16)
program('cablep','copper-cable',60,copper_plate=40)
program('split','splitter',6,electronic_circuit=10,iron_plate=10,transport_belt=8)
program('ug','underground-belt',40,iron_plate=20,transport_belt=10)
program('mag2','firearm-magazine',420,iron_plate=60)
program('turret','gun-turret',16,iron_plate=40,iron_gear_wheel=20,copper_plate=20)
program('gear2','iron-gear-wheel',150,iron_plate=80)
program('mag','firearm-magazine',30,hand='inserter',iron_plate=40)
program('pierce','piercing-rounds-magazine',30,hand='inserter',firearm_magazine=8,steel_plate=6,copper_plate=10)
program('wall','stone-wall',110,stone_brick=150)
program('schest','steel-chest',40,steel_plate=32)
program('pass','passive-provider-chest',24,steel_chest=4,electronic_circuit=12,advanced_circuit=6)
program('port','roboport',6,steel_plate=90,iron_gear_wheel=90,advanced_circuit=90)
program('am2','assembling-machine-2',50,assembling_machine_1=6,steel_plate=8,iron_gear_wheel=20,electronic_circuit=12)
program('pumpjack','pumpjack',10,steel_plate=10,iron_gear_wheel=20,electronic_circuit=10,pipe=20)
program('refinery','oil-refinery',5,steel_plate=30,iron_gear_wheel=20,electronic_circuit=20,pipe=20,stone_brick=20)
program('chem','chemical-plant',5,steel_plate=10,iron_gear_wheel=10,electronic_circuit=10,pipe=10)
program('ptg','pipe-to-ground',60,pipe=40,iron_plate=20)
program('pipe','pipe',100,iron_plate=40)
program('cable3','copper-cable',200,hand='inserter',copper_plate=60)
program('cable2','copper-cable',60,hand='inserter',copper_plate=40)
program('burner2','burner-mining-drill',26,hand='inserter',iron_plate=12,iron_gear_wheel=12,stone_furnace=4)
program('red2','automation-science-pack',60,hand='inserter',iron_gear_wheel=10,copper_plate=10)
program('am1','assembling-machine-1',16,iron_plate=30,iron_gear_wheel=20,electronic_circuit=12)
# the two-machine maker (reds) with two other recipes, once a belt makes the red packs
def duo(name,rw,re,lw,le,**req):
    fl=', '.join('{index: %d, name: %s, quality: normal, comparator: "=", count: %d}'%(i+1,k.replace('_','-'),n) for i,(k,n) in enumerate(req.items()))
    cond=lambda r,l: '{first_signal: {type: item, name: %s}, comparator: "<", constant: %d}'%(r,l)
    src=f'''# generated by make_opening.py: a two-machine maker's program
import Assembler from "machines.fk"
module Prog2 box (0, -1) (12, 1) {{
  h = Literal<file="ents/duo2.ent"> @(0, 0)
  w = Assembler<entity=assembling-machine-1, recipe={rw}> @(3, 0)
  e = Assembler<entity=assembling-machine-1, recipe={re}> @(9, 0)
  set ra: request_filters = {{sections: [{{index: 1, filters: [{fl}]}}]}}
  set how: connect_to_logistic_network = true
  set how: logistic_condition = {cond(rw,lw)}
  set hoe: connect_to_logistic_network = true
  set hoe: logistic_condition = {cond(re,le)}
}}
p = Prog2 @(0, 0)
'''
    fn=f'prog_{name}.fk'; open(fn,'w').write(src)
    d=elaborate(fn)
    for f in d.findings:
        if not f.warning: print(name,f.code,f.msg)
    write_layout(standing_layout(d),f'out/p_{name}.fkp')
duo('pipes','pipe','pipe-to-ground',120,60,iron_plate=60,pipe=40)
# the cable-circuit pair, once the circuit block feeds the network: grenades by hand into military packs
def pair(name,r1,q1,r2,q2,lim):
    f=lambda q: '{sections: [{index: 1, filters: ['+', '.join('{index: %d, name: %s, quality: normal, comparator: "=", count: %d}'%(i+1,k.replace('_','-'),n) for i,(k,n) in enumerate(q.items()))+']}]}'
    src=f'''# generated by make_opening.py: the pair's other program
import Assembler from "machines.fk"
module Prog3 box (0, -1) (6, 5) {{
  h = Literal<file="ents/ccp.ent"> @(0, 0)
  w = Assembler<entity=assembling-machine-1, recipe={r1}> @(3, 0)
  m = Assembler<entity=assembling-machine-1, recipe={r2}> @(3, 4)
  set rc: request_filters = {f(q1)}
  set rf: request_filters = {f(q2)}
  set hout: connect_to_logistic_network = true
  set hout: logistic_condition = {{first_signal: {{type: item, name: {r2}}}, comparator: "<", constant: {lim}}}
}}
p = Prog3 @(0, 0)
'''
    fn=f'prog_{name}.fk'; open(fn,'w').write(src)
    d=elaborate(fn)
    for x in d.findings:
        if not x.warning: print(name,x.code,x.msg)
    write_layout(standing_layout(d),f'out/p_{name}.fkp')
pair('pole2','copper-cable',dict(copper_plate=40),'small-electric-pole',dict(wood=30),240)
pair('mil','grenade',dict(coal=40,iron_plate=20),'military-science-pack',dict(piercing_rounds_magazine=4,stone_wall=8),120)
write_layout(standing_layout(elaborate('b_taps.fk')),'out/b_taps.fkp')
