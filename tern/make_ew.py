import tern
from tern import *
force(research="none")
E=read_terrain(os.path.join(HERE,'ground_e.txt'))
tern.WATER=WATER|frozenset(E.blocking())|frozenset(E.cliffs); tern.TREES=TREES|frozenset(E.trees); tern.ROCKS=ROCKS|frozenset(c for v in E.rocks.values() for c in v)
W=load_world('b9')
W.part('b_ew','b_ew.fk',pole='medium-electric-pole',free=W.reserved)
save_world(W,'ew')
