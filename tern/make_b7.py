from tern import *
force(research="none")
# the same rows with the second assembler: pasted over what stands, each machine becomes an upgrade
def second(src,out,**params):
    d=elaborate(src,params or {'mk':'assembling-machine-2'}); l=standing_layout(d); write_layout(l,f'out/{out}.fkp'); print(out,bill(l).get('assembling-machine-2'))
for n in ('b_sci','b_blue','b_packs','b_bots'): second(n+'.fk',n+'2')
second('b_cir.fk','b_cir2',mk='assembling-machine-2',hd='fast-inserter')   # and fast hands for the cable
second('b_steel.fk','b_steel2',l_tap=3000,h_tap='fast-inserter')
W=load_world('b6')
old=set(cells(standing_layout(elaborate('b_adv.fk'))))
for n in LATE[LATE.index('b_rkt'):]: W.part(n,n+'.fk',pole='small-electric-pole',free=W.reserved,keep=later(n),over=old)
save_world(W,'b7')
