import re
src=open('make_plan.py').read()
W=lambda *a: ' '.join(a)
areas=[m for m in re.findall(r'decon (-?\d+,-?\d+,-?\d+,-?\d+)',open('tern.plan').read().split('# -- copper: the burner line')[1].split(']')[0])]
L=['# bench.plan: everything after the first forty-eight minutes, at once and free (test bench only)','from bench1']
L+=['remove '+a for a in areas]
L+=['remove 1,2,4,5']
for n in ('b_port','b_plant2','b_cu2m','b_cu1w','b_ncu','b_oil','b_blue','b_packs','b_ref','b_field','b_yard','b_port2','b_bots','b_adv'): L.append(f'{n}: paste out/{n}.fkp @0,0')
L.insert(2,'['); L+=['at +20s']
for n in ('b_rkt','b_fuelc','b_rib','b_sci2','b_packs2','b_blue2','b_cir2','b_ecir','b_coal3','b_efe'): L.append(f'{n}: paste out/{n}.fkp @0,0')
L+=['remove 12,3,12,7','remove 24,-4,24,-4','remove 7,47,7,47','b_heavy: paste out/b_heavy.fkp @0,0','b_silo: paste out/b_silo.fkp @0,0']
L+=[']','research advanced-material-processing-2 productivity-module electric-energy-distribution-1 kovarex-enrichment-process laser','end +32m']
open('bench.plan','w').write('\n'.join(L)+'\n')
