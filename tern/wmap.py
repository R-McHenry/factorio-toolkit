"""wmap.py WORLD X0 Y0 X1 Y1 STEP: how full the world's ground is, one sign a square (. free, 1-9 tenths, # full)"""
import sys; sys.path.insert(0,'C:/fk/tern')
from tern import *
W=load_world(sys.argv[1]); x0,y0,x1,y1,s=map(int,sys.argv[2:7])
C=set(W.cells); 
try: R=set(W.reserved)
except Exception: R=set()
print('      '+''.join(str((x//10)%10) if x%10<s else ' ' for x in range(x0,x1,s)))
for y in range(y0,y1,s):
    r=''
    for x in range(x0,x1,s):
        n=sum((a,b) in C for a in range(x,x+s) for b in range(y,y+s)); m=sum((a,b) in R for a in range(x,x+s) for b in range(y,y+s))
        r+='.' if n+m==0 else ('~' if n==0 else ('#' if n==s*s else str(max(1,n*10//(s*s)))))
    print(f'{y:5} {r}')
