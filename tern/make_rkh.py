"""the rocket maker's hand"""
from tern import *
force(research="none")
W=load_world('b26'); W.part('b_rkh','b_rkh.fk',pole='small-electric-pole',poles=False,free=W.reserved,over={(109,41)}); save_world(W,'b27')
