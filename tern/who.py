"""who.py X0 Y0 X1 Y1: which layouts have something in that box"""
import sys,glob,os
sys.path.insert(0,'C:/fk/tern')
from tern import *
x0,y0,x1,y1=map(int,sys.argv[1:5])
for fn in sorted(glob.glob('out/[bo]_*.fkp')):
    try: l=read_layout(fn)
    except Exception: continue
    q=[(e.name[:14],)+tuple(l.xy(e)) for k,e in l.entities.items() if not k.startswith('+stands') and x0<=l.xy(e)[0]<=x1 and y0<=l.xy(e)[1]<=y1]
    if q: print(os.path.basename(fn)[:-4],len(q),q[:8])
