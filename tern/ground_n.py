from fk.api import *
from fk.planner import game as pg
g=pg.attach(r'C:\fk\.game\tern-bench')
t=terrain_from_game(g,(320,-240,430,-165)); write_terrain(t,'ground_n.txt'); print(len(t.cliffs),len(t.trees),sum(len(v) for v in t.rocks.values()))
from fk.api import pump_places
P=pump_places(t); print(len(P),P[:3]); print([p for p in P if 375<=p[0]<=400][:20] if isinstance(P[0],tuple) else '')
print(sorted(t.cliffs)[:40])
