"""rounds and turrets off a belt of iron"""
from tern import *
from tern import mouths
force(research="none")
W=load_world('b23')
K=(set(W.cells)|mouths(W)|W.pipeguard())-{(67,56),(68,56)}
W.part('b_arms','b_arms.fk',pole='small-electric-pole',free=W.reserved,over={(67,56)},keep=K,effort=Effort(ground=True))
save_world(W,'b24')
