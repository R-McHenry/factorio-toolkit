"""Belt roads written as paths: road('name', [(x,y),...]) writes ents/name.ent and returns a module line."""
import os
HERE=os.path.dirname(os.path.abspath(__file__))
D={(1,0):'E',(-1,0):'W',(0,1):'S',(0,-1):'N'}
def steps(pts):
    out=[]
    for (x0,y0),(x1,y1) in zip(pts,pts[1:]):
        dx=(x1>x0)-(x1<x0); dy=(y1>y0)-(y1<y0)
        assert dx==0 or dy==0,(x0,y0,x1,y1)
        x,y=x0,y0
        while (x,y)!=(x1,y1):
            out.append((x,y,D[(dx,dy)])); x+=dx; y+=dy
    return out,(D[(dx,dy)])
def path(pts,belt='transport-belt',last=None,tunnels=(),skip_last=False):
    """belts along the corners pts; last: the direction of the final cell (default straight on);
    tunnels: [(from cell, to cell)] pairs on the path that go underground"""
    st,d=steps(pts); 
    if not skip_last: st.append((*pts[-1],last or d))
    inside=set(); ends={}
    for a,b in tunnels:
        i=[k for k,s in enumerate(st) if s[:2]==a][0]; j=[k for k,s in enumerate(st) if s[:2]==b][0]
        assert i<j and st[i][2]==st[j][2],(a,b)
        ends[a]='in'; ends[b]='out'; inside|={st[k][:2] for k in range(i+1,j)}
    ug=belt.replace('transport-belt','underground-belt'); lines=[]
    for x,y,dd in st:
        if (x,y) in inside: continue
        if (x,y) in ends: lines.append(f'{ug} {x},{y} {dd} ug={ends[(x,y)]}')
        else: lines.append(f'{belt} {x},{y} {dd}')
    return lines
def write(name,lines):
    seen={}
    for l in lines:
        n,c=(l.split(None,1)[1] if l.split()[0].endswith(':') else l).split()[:2]
        if c in seen: print('  DUP',name,c,seen[c],'|',l)
        seen[c]=l
    open(os.path.join(HERE,'ents',name+'.ent'),'w').write('\n'.join(lines)+'\n')
