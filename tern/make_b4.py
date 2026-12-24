from tern import *
force(research="none")
W=load_world('b3'); M='medium-electric-pole'
LATER=later('b_field')
YARD=LATER|rect(93,26,127,51)|rect(127,-24,127,51)|rect(81,42,93,50)
MINE=set(cells(standing_layout(elaborate('b_ref.fk'))))|set(cells(standing_layout(elaborate('b_field.fk'))))
W.reserved|=rect(94,36,131,75)|YARD
W.part('b_ref','b_ref.fk',pole='small-electric-pole',free=W.reserved-(YARD-MINE))
W.part('b_field','b_field.fk',pole='small-electric-pole',free=W.reserved-(YARD-MINE))
save_world(W,'b4')
