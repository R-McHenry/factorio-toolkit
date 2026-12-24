"""district two (x 200..321, y -67..40), west of the east works: five belts in from the north-east, a second
science block (the first one's rows, 190 tiles east) and eight circuit cells of its own"""
from roads import *
import re
from pipes import pipeline
DX=190
def w(n,l): write('d2_'+n,l)
def pipes(*runs):
    out=[]
    for r in runs: out+=[l for l in pipeline(r) if l not in out]
    return out
# the five roads: coal, two copper, two iron; south beside each other, then west in the same order
w('coal',path([(321,-67),(317,-67),(317,38),(282,38),(282,32)],tunnels=[((317,-43),(317,-38))]))
w('cu1',path([(321,-66),(318,-66),(318,-42),(227,-42),(227,-24),(230,-24)]))
w('cu2',path([(321,-65),(319,-65),(319,-41),(216,-41),(216,1),(217,1)],tunnels=[((228,-41),(226,-41))]))
w('fe1',path([(321,-64),(320,-64),(320,-40),(229,-40),(229,-35),(230,-35)]))
w('fe2',[l for l in path([(321,-63),(321,-39),(221,-39),(221,13),(223,13),(223,14)],tunnels=[((230,-39),(226,-39))],last='S') if l.split()[1]!='272,-39']+['transport-belt 222,15 E','transport-belt 223,15 E'])
# circuits west out of the cells and south to the science row's second belt, copper on its other lane
w('cir',path([(230,-34),(219,-34),(219,1)],tunnels=[((230,-34),(226,-34)),((222,-34),(220,-34))],last='W')+path([(218,0),(218,16),(223,16)]))
# what iron the cells leave goes on to the engines' end of the first belt, from the north
w('fe3',path([(255,-35),(270,-35)],last='E')+['splitter 272,-39 W']+path([(271,-38),(271,10)],tunnels=[((271,-17),(271,-15)),((271,-10),(271,-7)),((271,3),(271,5))]))
# steel: a branch of the eastern columns', under the ore roads and round the block's south side
w('steel',['splitter 184,6 N']+path([(184,5),(186,5),(186,36),(274,36),(274,9),(276,9)],tunnels=[((189,36),(193,36)),((274,25),(274,21)),((274,18),(274,16)),((274,12),(274,10))],last='S')
  +['transport-belt 275,10 E']+path([(276,10),(312,10)]))
w('gas',pipes([(108,-16),(214,-16),(268,-16),(268,-12),(268,31),(278,31),(281,31),(281,35),(280,35)],[(268,-16),(297,-16),(297,-8)]))
w('water',pipes([(128,-24),(214,-24),(214,-20),(295,-20),(295,-8)]))
w('hands',['inserter 281,33 E','inserter 281,37 E']+[f'inserter 277,{y} E' for y in (32,33,34,36,37,38)]+['inserter 296,-4 N']+path([(276,38),(276,35)]))
def shift(name,files):
    src=''.join(open(f).read() for f in files)
    imp={}
    for l in re.findall(r'^import .*$',src,re.M):
        names,f=re.match(r'import (.*) from (".*")',l).groups(); imp.setdefault(f,[]); imp[f]+=[n.strip() for n in names.split(',') if n.strip() not in imp[f]]
    return imp
def body(f,skip=(),pre=''):
    out=[]
    for l in open(f).read().split('\n'):
        if l.startswith(('import','param','#')) or not l.strip(): continue
        n=re.match(r'(?:set )?(\w+)',l).group(1)
        if n in skip: continue
        l=re.sub(r'@\((-?\d+), ',lambda m:f'@({int(m[1])+DX}, ',l)
        l=re.sub(r'^(set )?(\w+)',lambda m:(m[1] or '')+pre+m[2],l); l=l.replace('$mk','assembling-machine-2')
        out.append(l)
    return '\n'.join(out)
n=lambda s,k: s.replace('$n',str(k))
S=['# district two: written by ents_d2.py from the first science block (b_sci, b_blue, b_packs, b_labs, b_labs2)',
 'import Gear3, RowMake, RowMake2, RowBare, FarNear, One, BeltE, LabTwo, CirCell from "science.fk"','import ChemPlant from "machines.fk"',
 body('b_sci.fk',('inn',),'s_'),n(body('b_blue.fk',('i','s'),'b_'),11),n(body('b_packs.fk',(),'p_'),6),n(body('b_labs.fk',(),'l_'),10),n(body('b_labs2.fk',(),'k_'),5),
 'cells = Stack<cell=CirCell, entity=assembling-machine-2, hand=fast-inserter, n=8, along=o> @(232, -31, rot 2)',
 'su = ChemPlant<recipe=sulfur> @(296, -6)','pl1 = ChemPlant<recipe=plastic-bar> @(279, 33)','pl2 = ChemPlant<recipe=plastic-bar> @(279, 37)']
S+=[f'{k} = Literal<file="ents/d2_{k}.ent"> @(0, 0)' for k in ('coal','cu1','cu2','fe1','fe2','cir','fe3','steel','gas','water','hands')]
open('b_d2.fk','w').write('\n'.join(S)+'\n')
