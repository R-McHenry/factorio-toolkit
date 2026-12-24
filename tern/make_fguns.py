"""out/f_guns.fkp: every gun of the home with ten rounds ordered into it. Pasted again and again, it fills up what has been shot, and a
gun that fell stands as a ghost again"""
from tern import *
force(research="none")
P=['b_neguns','b_neguns2','b_plguns','b_gsouth','b_ginner','b_nmid']; tot=0
for i,n in enumerate(P):
    l=read_layout(f'out/{n}.fkp'); q=fuel_paste(l,'f_'+n[2:],{'gun-turret':[('firearm-magazine',10,1)]}); tot+=len(q.entities)
print('guns',tot)
# the far works' guns: five rounds each, again and again. (At 150m three of the steel works' four stood empty, two hundred hits behind them)
import re
def far(name,parts):
    o=[]
    for n in parts:
        fuel_paste(read_layout(f'out/{n}.fkp'),'f_far',{'gun-turret':[('firearm-magazine',10,1)]})
        for l in open('out/f_far.fkp',encoding='utf-8'):
            if l.startswith('e '): o.append(re.sub(r'^e \S+',f'e g{len(o)}',l.rstrip()))
    open(f'out/{name}.fkp','w',encoding='utf-8',newline='\n').write(f'fkp 3 {name}\n'+'\n'.join(o)+'\n'); print(name,len(read_layout(f'out/{name}.fkp').entities))
far('f_farguns',('b_esguard','b_pwguard','b_pwguard2','b_ecguard','b_ednguard','b_csguard','b_north2')); far('f_westguns',('b_wguard','b_wguard2','b_smguard'))
