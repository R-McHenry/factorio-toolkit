from tern import *
force(research="none")
W=load_world('b5')
beside=W.pipeguard()
d=elaborate('b_adv.fk'); own=set(cells(standing_layout(d)))
old=set(cells(standing_layout(elaborate('b_bots.fk'))))|set(cells(standing_layout(elaborate('b_ref.fk'))))
W.part('b_adv','b_adv.fk',pole='small-electric-pole',free=W.reserved,effort=Effort(ground=True),keep=beside|later('b_adv'),over=old,overlap_ok=True)
save_world(W,'b6')
