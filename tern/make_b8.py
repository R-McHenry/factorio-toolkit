from tern import *
force(research="none")
W=load_world('b7')
W.part('b_plant2','b_plant2.fk',pole='small-electric-pole',free=W.reserved,effort=Effort(ground=True))
gone={(x,y) for x in range(-55,-42) for y in range(19,31)}-{(-47,23)}
W.part('b_cu2m','b_cu2m.fk',pole='small-electric-pole',free=W.reserved,over=gone)
W.part('b_ncu','b_ncu.fk',pole='small-electric-pole',free=W.reserved)
save_world(W,'b8')
