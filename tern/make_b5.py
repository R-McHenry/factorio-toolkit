from tern import *
force(research="none")
W=load_world('b4'); M='small-electric-pole'
W.reserved|=rect(93,26,127,51)
ADV=rect(113,43,126,48)|rect(94,61,125,71)
W.reserved|=ADV
W.part('b_yard','b_yard.fk',pole=M,free=W.reserved-ADV,effort=Effort(ground=True),keep=later('b_yard')|W.pipeguard())
W.part('b_bots','b_bots.fk',pole=M,free=W.reserved-ADV,keep=later('b_bots')|W.pipeguard())
save_world(W,'b5')
