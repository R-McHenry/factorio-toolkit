"""lat.py [WORD]: the latched blocks, their minute and first wait"""
import json,sys,os
os.chdir('C:/fk/tern'); L=open('tern.plan').read().split('\n')
for i,l in enumerate(L):
    if l.startswith('[ when time >= ') and l.endswith('m') and '99h' not in L[i+1] and (len(sys.argv)<2 or sys.argv[1] in L[i+1]): print(i+1,l[15:],L[i+1][:120])
