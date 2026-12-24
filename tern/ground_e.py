from fk.api import *
from fk.planner import game as pg
g=pg.attach(r'C:\fk\.game\tern-bench')
t=terrain_from_game(g,(200,-180,585,60)); write_terrain(t,'ground_e.txt'); print(len(t.cliffs),len(t.trees),sum(len(v) for v in t.rocks.values()))
