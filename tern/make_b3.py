from tern import *
force(research="none")
W=load_world('b2'); S='small-electric-pole'
W.reserved|=rect(72,-30,126,30)|rect(56,56,93,70)
LATER=later(None)
W.reserved|=LATER
PARTS=['b_port','b_oil','b_blue','b_packs']
MINE={n:set(cells(standing_layout(elaborate(n+'.fk')))) for n in PARTS}
for i,n in enumerate(PARTS):
    W.part(n,n+'.fk',pole='medium-electric-pole' if n=='b_blue' else S,free=W.reserved-LATER,keep=set().union(*[MINE[m] for m in PARTS[i+1:]]))
save_world(W,'b3')
