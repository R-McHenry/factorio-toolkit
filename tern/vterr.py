"""vterr.py SURFACE x0,y0,x1,y1 FILE: the ground of any surface of the bench game"""
import sys
from fk.api import *
import inspect
from fk.planner import game as pg
g=pg.attach('C:/fk/.game/tern-bench')
s,b,f=sys.argv[1:4]
t=terrain_from_game(g,tuple(map(int,b.split(','))),surface=s); write_terrain(t,f); print(t.surface,t.box,{k:len(v) for k,v in t.blocked.items()},{k:len(v) for k,v in t.resources.items()},len(t.cliffs))
