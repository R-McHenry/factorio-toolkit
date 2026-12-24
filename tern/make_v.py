"""the works on Vulcanus, each part on the ground read there (ground_v.txt) and on what stands"""
import tern, time, sys
from tern import *
V=read_terrain(os.path.join(HERE,'ground_v.txt'))
tern.WATER=frozenset(V.blocking())|frozenset(V.cliffs); tern.TREES=frozenset(); tern.ROCKS=frozenset()   # the rocks are taken up first: they hold the tungsten
force(research="none")
def fresh():
    W=World.__new__(World); W.cells=set(); W.poles=[]; W.ports=[]; W.reserved=set(); W.bills={}; W.parts={}; W.wires=set(); W.hidden=set(); return W
if __name__=='__main__':
    t=time.time(); W=fresh()
    W.part('b_v1','b_v1.fk',effort=Effort(ground=True))
    print('seconds',round(time.time()-t)); save_world(W,'v1')
