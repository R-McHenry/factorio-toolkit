"""the idle asking chest at the mall's head goes out of every paste that would put it back, and the second foil pair's into a file of its own"""
from tern import *
import sys
for n in ('o_mall_a3','o_mall_a4','o_mall_a6'):
    l=read_layout(f'out/{n}.fkp'); k=[k for k,e in l.entities.items() if e.name=='requester-chest' and l.xy(e)==(7,47)]
    if k: write_exact(l.with_entities(remove=k),f'out/{n}.fkp')
    print(n,len(k))
l=read_layout('out/b_pu.fkp'); k=[k for k,e in l.entities.items() if e.name=='requester-chest' and l.xy(e)==(168,25)]; print('pu',k)
if k:
    write_exact(l.with_entities(remove=[q for q in l.entities if q not in k])._replace(wires=()),'out/lds2req.fkp'); write_exact(l.with_entities(remove=k),'out/b_pu.fkp')
