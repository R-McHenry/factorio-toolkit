from tern import *
force(research="none")
W=load_world('b1'); S='small-electric-pole'
# the burner line and its road are gone by the time these are pasted
GONE=rect(-15,67,5,88)|rect(-14,65,5,66)|rect(-9,64,-7,64)|rect(-6,59,-6,64)|{(-3,64)}|rect(32,55,37,61)|rect(38,57,44,63)|{(2,63),(2,64)}
print('poles gone',W.gone(GONE)); W.join('l_b2')
W.reserved|=rect(-16,64,75,95)|rect(34,54,44,67)|rect(67,34,67,67)|rect(28,31,28,34)|rect(28,34,67,34)|rect(48,28,65,33)|rect(55,-21,73,-15)
PARTS=['b_brick','b_furn','b_fe3','b_fe4','b_steel','b_fes','b_mil','b_wfe','b_ug']
MINE={n:set(cells(standing_layout(elaborate(n+'.fk')))) for n in PARTS}
for i,n in enumerate(PARTS):
    W.part(n,n+'.fk',pole=S,free=W.reserved,keep=set().union(*[MINE[m] for m in PARTS[i+1:]]))
save_world(W,'b2')
fuel_paste(W.parts['b_brick'],'f_brick',{'stone-furnace':[('coal',5,1)]})
