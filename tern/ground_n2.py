from fk.api import *
from fk.planner import game as pg
g=pg.attach(r'C:\fk\.game\tern-bench')
t=terrain_from_game(g,(330,-245,525,-110)); write_terrain(t,'ground_n2.txt'); print(len(t.cliffs),len(t.trees),sum(len(v) for v in t.rocks.values()))
