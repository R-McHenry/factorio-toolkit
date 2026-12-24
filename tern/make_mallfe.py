"""the mall's second iron, off the science row's road"""
from tern import *
from tern import mouths
force(research="none")
W=load_world('b22')
K=(set(W.cells)|mouths(W)|W.pipeguard())-{(30,34),(30,33)}
W.part('b_mallfe','b_mallfe.fk',poles=False,free=W.reserved,over={(30,34)},keep=K,effort=Effort(ground=True))
save_world(W,'b23')
