from tern import *
W=load_world('b29')
W.part('b_sport','b_sport.fk',pole='medium-electric-pole',free=W.reserved)
save_world(W,'b30')
