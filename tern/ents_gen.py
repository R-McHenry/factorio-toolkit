import json
from roads import *
# (the splitter's north half waits for row y=32, which then feeds the mall as well)
write('ironroad', [l for l in path([(-9,66),(-9,64),(-6,64),(-6,33),(7,33),(7,41)]) if l.split()[1]!='-4,33']+['splitter -4,33 E'])
write('mallhead', ['transport-belt 6,42 E','transport-belt 7,42 E','transport-belt 6,43 E','transport-belt 7,43 E',
  'transport-belt 7,45 N','transport-belt 7,44 N',"hand: fast-inserter 7,46 S"])

# -- the belt cell: gears and belts straight off the first iron column's east belt, before the road: the
# lines of the next columns wait for nothing else, and robots cannot carry their iron
# (four hands lift the iron over: a splitter laid across the running belt would cut the column until it stands)
_c=[f'transport-belt -4,{y} N' for y in range(44,37,-1)]+[f'inserter -5,{y} W' for y in (39,41,43,44)]
_c+=['assembling-machine-1 -1,42 recipe=iron-gear-wheel','assembling-machine-1 -1,38 recipe=transport-belt','fast-inserter -1,40 S','small-electric-pole -3,40']
_c+=['inserter -3,41 W','inserter -3,42 W','inserter -3,43 W','inserter -3,38 W']
_c+=['inserter 0,36 S connect_to_logistic_network=true logistic_condition=\'{"first_signal":{"type":"item","name":"transport-belt"},"comparator":"<","constant":300}\'']
write('beltcell',_c)
# -- the first steel, for pumpjacks and refineries, a quarter of an hour before the steel column: three
# furnaces off the same belt, their plates round to the makers' chest
write('msteel',['small-electric-pole -5,49','small-electric-pole -2,51','small-electric-pole 1,37']+[f'inserter {x},{y} W' for y in (48,50,52) for x in (-5,-2)]+path([(-1,52),(-1,45),(2,45),(2,35)])+
  ['inserter 1,35 E connect_to_logistic_network=true logistic_condition=\'{"first_signal":{"type":"item","name":"steel-plate"},"comparator":"<","constant":150}\''])

# -- the permanent raw stage (grow.fk): coal trunk, ore roads
SPL=lambda x,y,d,belt='splitter': f'{belt} {x},{y} {d}'
coal=path([(37,53),(14,53),(14,62),(-10,62)],tunnels=[((-5,62),(-7,62))])
coal=[l for l in coal if l.split()[1] not in ('14,58','29,53','36,53')]+['splitter 14,58 S','splitter 29,53 W','splitter 36,53 W']
coal=[l for l in coal if not l.startswith('transport-belt -9,62')]
# a splitter off the trunk for the column at x=-11: its south half on the trunk, its north half
# turns up and meets the feed belt from the east
coal+=['splitter -9,61 W','transport-belt -10,61 N','transport-belt -10,60 W']
write('coaltrunk',coal)
write('orein11',path([(-20,67),(-20,64),(-17,64),(-17,60),(-12,60)],tunnels=[((-17,63),(-17,61))])+['transport-belt -11,60 N','transport-belt -11,59 N'])
# (the splitter at x=18 waits for the mall's second iron feed)
write('fe32',[l for l in path([(-16,34),(-16,32),(23,32)]) if l.split()[1] not in ('-4,32','18,32')]+['splitter 18,33 E'])
# iron again after the mall's three gear machines, which take most of belt A's iron lane at its head:
# down the gap at x=19 and onto the same lane from the north
write('mall_inj',path([(19,33),(19,41)]))

# -- second iron column (feed x=-21) and the copper column (feed x=-32) on the same trunk
trunk2=[l for l in path([(-11,62),(-31,62)]) if l.split()[1] not in ('-19,62','-31,62')]
trunk2+=['splitter -19,61 W','transport-belt -20,61 N','transport-belt -20,60 W','transport-belt -31,62 N','transport-belt -31,61 N','transport-belt -31,60 W']
write('coaltrunk2',trunk2)
write('orein21',path([(-27,67),(-27,60),(-22,60)],tunnels=[((-27,63),(-27,61))])+['transport-belt -21,60 N','transport-belt -21,59 N'])
write('fe31',[l for l in path([(-26,34),(-26,31),(23,31)]) if l.split()[1]!='-12,31']+['splitter -12,31 E'])
write('orein32',path([(-39,34),(-39,60),(-33,60)])+['transport-belt -32,60 N','transport-belt -32,59 N'])
bal=lambda *c:[f'splitter {x},{y} E' for x,y in c]
drop=lambda ls,*c:[l for l in ls if l.split()[1] not in c]
write('cu2627',drop(path([(-27,34),(-27,27),(31,27)]),'-14,27','27,27')+drop(path([(-15,26),(31,26)]),'-14,26','27,26','-11,26','10,26')+bal((-14,27),(27,27),(-11,26),(10,26)))
# circuits: iron and copper taps to the block, circuits out to the bus and down to the mall
write('cir_in',path([(-11,30),(-10,30),(-10,20)],tunnels=[((-10,29),(-10,24))])[:-1]+['transport-belt -10,20 W']
  +path([(-10,25),(-8,25),(-8,9)])[:-1]+['transport-belt -8,9 W','transport-belt -9,9 W','transport-belt -10,9 W','transport-belt -11,9 W','transport-belt -11,20 W'])
write('cir_out',drop(path([(-11,19),(-6,19),(-6,29),(7,29),(7,28),(28,28)],tunnels=[((12,28),(14,28)),((-11,19),(-7,19)),((-6,23),(-6,28))]),'8,28'))
write('cir_mall',['splitter 8,29 E']+path([(9,29),(10,29),(10,35),(5,35),(5,43)],tunnels=[((10,30),(10,33)),((8,35),(6,35))],last='E')+['transport-belt 5,34 S'])
# -- the science row's heads: iron on belt A's north lane, circuits | copper on belt B
# (and iron once more past the three gear machines, which leave the makers of belts and inserters a third of what they eat)
write('sci_in',['splitter 24,32 E','transport-belt 25,31 E','transport-belt 25,32 E','splitter 26,31 E','splitter 32,26 E']
  +drop(path([(27,30),(28,30),(28,13),(33,13),(33,14)],tunnels=[((28,29),(28,24))],last='S'),'31,13')
  +['splitter 31,13 E','medium-electric-pole 42,14','medium-electric-pole 50,12']+path([(32,12),(32,10),(46,10),(46,14)],last='S')+['transport-belt 32,15 E','transport-belt 33,15 E']
  +['transport-belt 29,28 S','transport-belt 29,29 E']+path([(30,29),(30,21)],tunnels=[((30,28),(30,25))],last='E')
  +path([(33,25),(33,21),(32,21)])+path([(31,21),(31,16),(33,16)]))
write('sci_g',['transport-belt 48,9 N']+path([(47,8),(74,8)]))
red_end=36+3*10+2
write('sci_out',path([(red_end,22),(77,22),(77,-4)],last='W')+path([(74,14),(76,14)])+path([(71,2),(76,2)]))
write('cu26w',path([(-37,34),(-37,26),(-16,26)]))

# -- the south field: two more iron columns (feeds x=16, 26), steel (feed x=41), rows y=67 (iron to
# steel), y=68 (iron to the east bus), y=70 (steel)
# (a splitter at its head lends the first column what this road's drills have over)
def branch(lines,splitter,*cells):
    out=[l for l in lines if l.split()[1] not in cells]; assert len(out)==len(lines)-len(cells),cells
    return out+[splitter]
write('fe3_in',['transport-belt -13,66 N','splitter -13,65 N']+path([(-14,64),(-16,64)])+path([(-13,64),(15,64)])+path([(16,64),(16,70)])+path([(15,59),(15,63),(17,63),(17,64)],last='W'))
write('fe4_in',path([(-6,66),(-6,65),(25,65)],tunnels=[((14,65),(19,65))])+path([(26,65),(26,70)])+path([(27,54),(27,64)])+['transport-belt 28,54 W','transport-belt 27,65 W'])
# (one splitter between the two at x=32, half and half: with the science road first the steel made fifteen a minute at 45m)
write('fe_p1',drop(path([(21,70),(21,67),(40,67)],tunnels=[((25,67),(27,67))]),'32,67'))
write('fe_p2',branch(path([(11,70),(11,68),(75,68)],tunnels=[((15,68),(17,68)),((20,68),(22,68)),((25,68),(27,68)),((40,68),(42,68))]),'splitter 66,68 E','66,68','32,68')+['splitter 32,68 E','transport-belt 31,70 N','transport-belt 31,69 N'])
# the south's iron to the science row: off the east bus at x=66, north and west, and in from below where the
# iron road's own branch comes; that then only fills the gaps, and the mall has the road to itself
write('fes',path([(67,67),(67,34),(28,34),(28,30)],tunnels=[((67,61),(67,59))])[:-1])
write('steel_in',path([(41,67),(41,70)])+path([(35,54),(35,64),(43,64),(43,67),(42,67)]))
write('steel_out',path([(36,70),(75,70)],tunnels=[((40,70),(42,70))]))

# copper by belt to the mall's belt B: a branch of row y=26, under the circuits and the iron, west
# over the mall's head and in from the south at (7,45)
write('cu_mall',['transport-belt 11,25 E']+path([(12,25),(12,24),(13,24),(13,34),(3,34),(3,45),(6,45)],tunnels=[((13,25),(13,29)),((13,30),(13,33)),((11,34),(9,34)),((8,34),(4,34))],last='E'))

# a splitter in place of a road's belts, where a later part branches off; till then its far side is shut
# -- blue science, east of the red and green row (b3). Belts A and B carry on under the pack road
# (x=77): A (iron north | gears south) goes up to y=11, B (circuits north | copper south) down to y=23
# (its splitter stops the western iron there, so that the circuits keep it: gears pass, and the iron
# east of it is row y=68's)
write('blue_a',[l for l in path([(72,15),(79,15),(79,11),(122,11)],tunnels=[((74,15),(78,15))]) if l!='transport-belt 79,13 N']+['fs: splitter 79,13 N'])
write('blue_b',path([(72,16),(79,16),(79,23),(122,23)],tunnels=[((74,16),(78,16))]))
# iron from row y=68 up x=80, under both, to top A's iron lane up from the north at x=81
write('blue_i',branch(path([(76,68),(80,68),(80,7),(81,7),(81,10)],tunnels=[((80,25),(80,21)),((80,18),(80,16)),((80,12),(80,9))]),'splitter 81,50 N','80,50'))
# steel from row y=70 up x=84 to belt N2 (y=10), on its north lane; a dummy behind makes the side-load
write('blue_s',branch(path([(76,70),(84,70),(84,9),(86,9)],tunnels=[((84,25),(84,21)),((84,18),(84,16)),((84,12),(84,10))],last='S')+['transport-belt 85,10 E']+path([(86,10),(122,10)]),'splitter 85,50 N','84,50'))
# coal of its own from (56,60) under both roads to the plastics plant's hand at x=92
write('blue_c',branch(branch(path([(56,60),(92,60),(92,32)],tunnels=[((79,60),(81,60)),((83,60),(85,60))]),'splitter 93,41 N','92,41'),'splitter 60,61 E','60,60'))
# plastic up x=86 to belt S2 (y=24), on its south lane
write('blue_p',path([(86,34),(86,25)])+['transport-belt 85,24 E']+path([(86,24),(122,24)]))
# the middle belt M (advanced circuits | engines) west along y=17, up x=82, east along y=-2
write('blue_m',branch(path([(89,17),(82,17),(82,-2),(103,-2)],tunnels=[((84+0,17),(83,17))] if False else [((82,12),(82,9))]),'splitter 83,17 W','83,17'))
# sulfur from its plant's hand at (106,-4) west along y=-3; packs home on both sides to (80,-5)
write('blue_u',path([(106,-3),(85,-3)]))
write('blue_o',path([(84,-9),(80,-9),(80,-5),(78,-5)])+path([(84,4),(79,4),(79,-7)],tunnels=[((83,4),(81,4)),((79,-4),(79,-6))],last='E'))

# -- oil (b3): crude from the wells at y=-10 along y=-28 to two refineries (turned round: crude and
# water in from the north, gas out to the south), gas along y=-16 to sulfur and down x=78 to plastics
from pipes import pipeline
def pipes(*runs):
    out=[]
    for r in runs: out+=[l for l in pipeline(r) if l not in out]
    return out
write('oil_crude',pipes([(7,-12),(12,-12),(17,-12),(17,-28),(89,-28),(89,-25)],[(89,-28),(97,-28),(97,-25)]))
write('oil_gas',pipes([(107,-8),(107,-16),(96,-16),(88,-16),(78,-16),(78,-12),(78,31),(88,31)],[(88,-19),(88,-16)],[(96,-19),(96,-16)]))
write('chemhands',['inserter 91,33 E','inserter 87,32 E','inserter 87,33 E','inserter 87,34 E','inserter 106,-4 N'])
# water for the sulfur from a second pump on the lake's east shore, along y=-40
write('oil_water',['offshore-pump -23,-42 W']+pipes([(-22,-42),(-22,-40),(105,-40),(105,-24),(105,-8)]))

# -- the far field (b4): seven wells round (180,238), one trunk west and up x=126 to the refineries
trunk=pipes([(190,237),(190,238),(187,238),(185,238),(177,238),(175,238),(174,238),(172,238),(172,236),(169,236),(126,236),(126,60)],[(185,236),(185,238)],[(177,239),(177,238)],[(174,242),(174,238)],[(169,237),(169,236)])
write('field_pipe',[l for l in trunk if l!='pipe 126,60'])
write('field_poles',[f'small-electric-pole 124,{y}' for y in [*range(62,234,7),234]]+[f'small-electric-pole {x},234' for x in range(131,169,7)])
# five refineries at x=97+7k, y=56: crude header y=60 (tees at c+1), gas header y=52 (tees at c+2)
R=[97+7*k for k in range(5)]
write('ref_pipe',pipes([(R[0]+1,59),(R[0]+1,60)]+[(c+1,60) for c in R[1:]],*[[(c+1,59),(c+1,60)] for c in R[1:]],
   [(c+2,52) for c in R[::-1]]+[(90,52),(90,39)],*[[(c+2,53),(c+2,52)] for c in R]))
write('plast2_hands',['inserter 91,37 E']+[f'inserter 87,{y} E' for y in (36,37,38)]+path([(86,38),(86,35)],last='N'))

# -- the yard (b5), x 93..126, y 26..50, south of the advanced circuits: batteries, acid, sulfur,
# explosives, landmines, robot frames and robots. Roads in from the west: steel, engines, iron, coal
write('yard_p',path([(123,23),(125,23),(125,24)],last='S')+['splitter 125,25 S']+path([(125,26),(125,27),(96,27)])+path([(126,26),(126,40),(99,40)]))
write('yard_m',path([(82,18),(82,43),(95,43),(95,34),(120,34)],tunnels=[((82,22),(82,24)),((83,43),(86,43)),((91,43),(93,43))]))
write('yard_i',path([(81,49),(81,44),(97,44),(97,42)],tunnels=[((83,44),(86,44)),((91,44),(93,44))],last='N')+path([(96,41),(109,41)]))
write('yard_s',path([(85,49),(85,42),(94,42),(94,34)],tunnels=[((91,42),(93,42))],last='N')+path([(93,33),(125,33),(125,42),(111,42)],tunnels=[((95,33),(99,33)),((110,33),(114,33)),((125,39),(125,41))]))
write('yard_k',path([(123,41),(114,41)]))
write('yard_c',['transport-belt 93,40 N']+path([(93,39),(97,39),(97,40)],tunnels=[((93,39),(96,39))],last='S'))
write('yard_w',[l for l in pipes([(105,-24),(127,-24),(127,4),(127,45),(127,49)]) if l!='pipe 105,-24'])

# -- northern copper (b8): two mining belts south, one road down x=28, east along y=-60, south along x=142
# to a smelter column at x=134 beside the yard; coal of its own from the mine at (56,60) along y=84;
# plates up x=129 and in at the yard's copper splitter
write('ncu_ore',path([(21,-205),(21,-203),(27,-203)])+path([(28,-205),(28,-60),(145,-60),(145,62),(138,62)])+['transport-belt 137,62 N','transport-belt 137,61 N'])
write('ncu_coal',branch(path([(61,61),(62,61),(62,84),(136,84),(136,62)],tunnels=[((62,67),(62,71)),((125,84),(128,84))],last='E'),'splitter 137,71 N','136,71'))
write('ncu_out',path([(142,36),(142,35),(133,35)])+path([(132,36),(132,25)])+['splitter 132,24 N']+path([(131,23),(131,22),(126,22),(126,23)]))
write('ncu_poles',[f'small-electric-pole 30,{y}' for y in range(-198,-12,7)])

# -- eastern iron (b9): three mining rows of the patch at (290,-55), nested roads west, south and west to
# three columns at x=152, 165, 178 beside the northern copper's; the last two hand their plates straight
# on to steel columns above them. Coal along y=70, a riser at x=F-6 under the ore rows for each column
A=190; F1,F2,F3=152,165,178
write('efe_ore',path([(280,-63),(A,-63),(A,65),(F3+2,65),(F3+2,62),(F3+1,62)])+path([(276,-56),(A+1,-56),(A+1,66),(F2+2,66),(F2+2,62),(F2+1,62)])
  +path([(275,-49),(A+2,-49),(A+2,67),(F1+2,67),(F1+2,62),(F1+1,62)])+[f'transport-belt {F},{y} N' for F in (F1,F2,F3) for y in (62,61)])
co=[]
for F in (F1,F2,F3): co+=[f'transport-belt {F-6},69 N',f'underground-belt {F-6},68 N ug=in',f'underground-belt {F-6},64 N ug=out']+path([(F-5,62),(F-1,62)])
for F in (F1,F2,F3): co+=[f'splitter {F-5},63 N'] if F!=F1 else [f'transport-belt {F-6},63 N',f'transport-belt {F-6},62 E']
for F in (F2,F3): co+=path([(F-6,62),(F-6,34),(F-1,34)])
bus=path([(137,70),(F3-7,70)])
co+=[l for l in bus if l.split()[1] not in (f'{F1-7},70',f'{F2-7},70')]+[f'splitter {F1-7},70 E',f'splitter {F2-7},70 E',f'transport-belt {F3-6},70 N']
write('efe_coal',co)
plates=[]
for F in (F2,F3): plates+=path([(F-5,36),(F+4,36)],tunnels=[((F-1,36),(F+1,36))])+path([(F+5,36),(F+5,34),(F+1,34)])+[f'transport-belt {F},34 N']
# (the first column's plates gather west, for the second circuit block)
plates+=path([(F1+5,36),(F1-4,36)],tunnels=[((F1+1,36),(F1-1,36))])+[f'transport-belt {F1-5},36 N']
write('efe_out',plates)
st=[]
for F in (F2,F3): st+=path([(F-5,9),(F-5,8),(F+4,8)])+path([(F+5,9),(F+5,4)])
st+=path([(F3+5,3),(F2+6,3)])
write('efe_steel',st)
write('efe_poles',[f'small-electric-pole {A-2},{y}' for y in range(-59,64,7)]+[f'small-electric-pole {x},-59' for x in range(A+5,274,7)]+['small-electric-pole 275,-58','small-electric-pole 161,47','small-electric-pole 174,41'])

# -- the density structure rib (b9), x 130..139, y 1..34, between the northern copper's plate line and its
# ore road: copper up x=132, plastic (the blue row's belt carried on, west lane) and steel (from the
# eastern columns, east lane) down x=138, six machines between them, a chest to each two
write('rib_cu',path([(132,23),(132,5)]))
write('rib_pl',['fs: splitter 130,19 N']+[l for l in path([(123,24),(130,24),(130,2),(138,2),(138,33)],tunnels=[((124,24),(129,24)),((130,23),(130,20))]) if l!='transport-belt 130,19 N'])
write('rib_st',path([(170,3),(139,3)],tunnels=[((148,3),(144,3))]))
h=[]
for y in (8,17,26):
    for m,o,f in ((y,y+2,'N'),(y+6,y+4,'S')): h+=[f'fast-inserter 133,{m} W',f'inserter 137,{m} E',f'inserter 135,{o} {f}']
write('rib_hands',h)

# -- the coal field's northern half: seven drills on y=46, down x=63 and into the east's coal line
write('coal3',path([(46,46),(63,46),(63,64)],tunnels=[((63,59),(63,62))],last='W')+[f'electric-mining-drill {x},44 S' for x in (48,52,55)]+[f'electric-mining-drill {x},48 N' for x in (48,52,55,59)]
  +[f'transport-belt {x},60 E' for x in range(43,49)]+[f'electric-mining-drill {x},58 S' for x in (44,47)]+[f'electric-mining-drill {x},62 N' for x in (44,47)])

# water for the five refineries: down x=129 from the yard's trunk, west along y=61 under the crude trunk
write('adv_water',pipes([(128,49),(129,49),(129,61),(124,61),(117,61),(110,61),(103,61),(96,61)],*[[(x,61),(x,59)] for x in (124,117,110,103,96)]))

# -- the second circuit block (b9), x 149..166, y -12..-1: iron from the eastern first column up x=147,
# copper on past the density structures up x=132; circuits west and down x=128 onto the belt that feeds
# the processing units, on its circuits' lane
write('ecir',path([(147,35),(147,-12),(149,-12)])[:-1]
  +path([(132,4),(132,-1),(149,-1)],tunnels=[((132,3),(132,1)),((144,-1),(148,-1))])[:-1]
  +path([(148,-11),(128,-11),(128,30),(127,30)],tunnels=[((148,-11),(144,-11)),((128,3),(128,5)),((128,21),(128,23))],last='W'))

# -- the heavy yard (b9), x 149..169, y 4..14, under the eastern steel road (y=3): the silo's maker with
# the concrete machine handing straight into it, and platform tiles with their own cable; steel by hand off
# the road, copper on past the circuit block's end
FULL=lambda item,n: f"""logistic_condition='{{"first_signal":{{"type":"item","name":"{item}"}},"comparator":"<","constant":{n}}}' connect_to_logistic_network=true"""
RQ=lambda x,y,**kw: f"requester-chest {x},{y} request_filters='"+json.dumps({"sections":[{"index":1,"filters":[{"index":i+1,"name":k.replace('_','-'),"quality":"normal","comparator":"=","count":n} for i,(k,n) in enumerate(kw.items())]}]},separators=(',',':'))+"'"
write('heavy',path([(167,-1),(169,-1),(169,6)],tunnels=[((169,2),(169,4))])+[
 'fast-inserter 155,4 N','inserter 153,6 W','inserter 155,8 N','fast-inserter 157,6 E',RQ(158,6,processing_unit=200,electric_engine_unit=200,pipe=100),
 'fast-inserter 150,8 S',RQ(150,9,stone_brick=100,iron_ore=20),'inserter 151,8 N '+FULL('concrete',400),
 'fast-inserter 162,4 N','inserter 164,6 E','fast-inserter 168,6 E','inserter 160,6 E '+FULL('space-platform-foundation',300)])

# the west mine's belt, round to the second column's road
write('fem',path([(-34,70),(-34,67),(-28,67)],last='E'))
# the tail of the mall's iron lane, fed from its end: the makers of undergrounds and pipes stood last on it and made two a
# minute between them, and fifteen undergrounds and thirty pipes kept oil and blue science waiting from 47m to 60m
write('malltail',['splitter 44,34 W']+path([(43,35),(43,42),(38,42)]))
# stone furnaces beside the stone: five hundred robot trips of stone to the makers, one in four of all they flew from 34 to 42m
write('furnmk',['in: long-handed-inserter 59,-16 E','out: inserter 56,-18 S']+path([(56,-19),(56,-21),(72,-21)])+['small-electric-pole 57,-18','to: inserter 72,-20 N'])
