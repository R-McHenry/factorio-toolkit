"""turned.py: every cell that two parts of the world both draw a belt, splitter or hand on, facing different ways: the later paste turns
the earlier one's. In the order the plan pastes them (tern.plan), so the last line of a cell is what stands"""
import sys,re,collections,glob,os
from tern import *
P=open('tern.plan').read(); order=[]
for m in re.finditer(r'paste out/([a-zA-Z0-9_]+)\.fkp',P):
    if m[1] not in order and not m[1].startswith(('p_','f_','nil','mines','s_')): order.append(m[1])
S=collections.defaultdict(list)
for n in order:
    f=f'out/{n}.fkp'
    if not os.path.exists(f): continue
    l=read_layout(f)
    for k,e in l.entities.items():
        if k.startswith('+stands'): continue
        if e.name in('transport-belt','underground-belt','splitter','inserter','fast-inserter','long-handed-inserter'): S[tuple(l.xy(e))].append((n,'belt' if 'belt' in e.name or e.name=='splitter' else 'hand',e.name,int(l.dir(e) or 0)))
R=collections.defaultdict(list)
for p,v in S.items():
    if len(v)>1:
        for a,b in zip(v,v[1:]):
            if a[1]==b[1] and (a[3]!=b[3] or a[2]!=b[2] and a[1]=='belt'): R[a[0],b[0]].append((p,a[2][:4],a[3],b[2][:4],b[3]))
for k,v in R.items(): print(k,len(v),v[:4])
