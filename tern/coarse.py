"""coarse.py WORLD X0 Y0 X1 Y1 [S]: what stands or is reserved, a letter per SxS tiles (. free, o built, ~ blocked)"""
import sys; from tern import *
a=sys.argv; W=load_world(a[1]); x0,y0,x1,y1=map(int,a[2:6]); S=int(a[6]) if len(a)>6 else 4
built=set(W.cells); res=set(getattr(W,'reserved',()))
print('x from',x0,'step',S)
for y in range(y0,y1,S):
    r=''
    for x in range(x0,x1,S):
        c=[(i,j) for i in range(x,x+S) for j in range(y,y+S)]
        n=sum(p in built for p in c); m=sum(p in res for p in c)
        r+='#' if n>S*S/2 else 'o' if n else '~' if m else '.'
    print(str(y).rjust(5),r)
