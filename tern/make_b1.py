from tern import *
force(research="none")
W=load_world('opening'); S='small-electric-pole'
BUS=rect(-40,24,200,33)
W.reserved|=BUS|rect(-34,8,-5,22)|rect(28,-10,78,23)|rect(-40,34,-12,63)
PARTS=[('b_coal',set()),('b_cu1',rect(-40,24,4,63)|BUS),('b_fe1',rect(-36,34,4,63)),('b_fe1w',rect(-36,34,4,63)|BUS),('b_cell',set()),('b_msteel',set()),('b_coal2',set()),('b_fe2',rect(-40,34,4,63)|BUS),('b_fem',rect(-40,34,4,63)),
 ('b_cu1w',rect(-40,24,4,63)|BUS),('b_cir',rect(-34,8,-5,22)|BUS|rect(4,28,10,47)),('b_sci',rect(28,-3,78,23)|BUS),('b_labs',rect(28,-10,78,2)),('b_labs2',rect(28,-10,78,2)),('b_pipes',rect(38,34,46,42)),('b_net',rect(28,27,56,33)|BUS)]
# a part's poles stay off the cells of the parts that come after it
MINE={n:set(cells(standing_layout(elaborate(n+'.fk')))) for n,_ in PARTS}
for i,(n,free) in enumerate(PARTS):
    W.part(n,n+'.fk',pole='medium-electric-pole' if n in ('b_coal','b_fe1') else S,free=free,keep=set().union(*[MINE[m] for m,_ in PARTS[i+1:]]))
fuel_paste(W.parts['b_msteel'],'f_msteel',{'stone-furnace':[('coal',5,1)]})
save_world(W,'b1')
