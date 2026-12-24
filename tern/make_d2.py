import tern
from tern import *
force(research="none")
E=read_terrain(os.path.join(HERE,'ground_e.txt'))
tern.WATER=WATER|frozenset(E.blocking())|frozenset(E.cliffs); tern.TREES=TREES|frozenset(E.trees); tern.ROCKS=ROCKS|frozenset(c for v in E.rocks.values() for c in v)
W=load_world('pw')
W.part('b_d2','b_d2.fk',pole='medium-electric-pole',free=W.reserved,over={(183,6)})
save_world(W,'d2')
