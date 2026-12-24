"""Where a spider full of parts stands to build a layout, and for how long: stops that cover every piece
within the reach of its robots, in a short walk, dwelling by the number of pieces each stop adds."""
from fk.api import *
def cells_of(name):
    l=read_layout(f'out/{name}.fkp')
    return [tuple(l.xy(e)) for k,e in l.entities.items() if not k.startswith('+stands')]
def tour(names,start,reach=17,rate=3.6,least=5,most=60,grid=6,avoid=()):
    """names: layouts; start: where the walk begins; rate: pieces a second (twenty robots place 3.6)."""
    P=set(); [P.update(cells_of(n) if isinstance(n,str) else [n]) for n in ([names] if isinstance(names,str) else names)]
    xs=[p[0] for p in P]; ys=[p[1] for p in P]
    C=[(x,y) for x in range(min(xs)//grid*grid,max(xs)+grid,grid) for y in range(min(ys)//grid*grid,max(ys)+grid,grid) if not any(a<=x<=c and b<=y<=d for a,b,c,d in avoid)]
    left=set(P); picked=[]
    B={}
    for p in P: B.setdefault((p[0]//8,p[1]//8),[]).append(p)
    def near(c):
        out=[]
        for i in range((c[0]-reach)//8,(c[0]+reach)//8+1):
            for j in range((c[1]-reach)//8,(c[1]+reach)//8+1):
                out+=[p for p in B.get((i,j),()) if abs(p[0]-c[0])<=reach and abs(p[1]-c[1])<=reach]
        return out
    N={c:near(c) for c in C}
    while left:
        c=max(C,key=lambda c:(sum(p in left for p in N[c]),-abs(c[0]-start[0])-abs(c[1]-start[1])))
        got=[p for p in N[c] if p in left]
        if not got: break
        picked.append((c,len(got))); left-=set(got)
    out=[]; at=start; rest=picked[:]
    while rest:
        k=min(rest,key=lambda q:abs(q[0][0]-at[0])+abs(q[0][1]-at[1])); rest.remove(k); at=k[0]
        out.append((at[0],at[1],int(min(most,max(least,k[1]/rate+4)))))
    # two-opt over the open walk
    d=lambda a,b:((a[0]-b[0])**2+(a[1]-b[1])**2)**.5
    better=True
    while better:
        better=False
        for i in range(len(out)-1):
            for j in range(i+1,len(out)):
                a=start if i==0 else out[i-1]; b=out[i]; c=out[j]; e=out[j+1] if j+1<len(out) else None
                if d(a,c)+(d(b,e) if e else 0)+1e-6<d(a,b)+(d(c,e) if e else 0):
                    out[i:j+1]=reversed(out[i:j+1]); better=True
    return out
if __name__=='__main__':
    import sys
    t=tour(sys.argv[1].split(','),(int(sys.argv[2]),int(sys.argv[3]))); print(len(t),sum(q[2] for q in t),t)
