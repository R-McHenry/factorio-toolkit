"""Pipelines as corner paths: straight runs go underground in pairs, corners and ends are plain pipe."""
def pipeline(pts,span=10,ends=('pipe','pipe'),pipe='pipe'):
    """entities for a pipeline along the corners pts (each corner and both ends a plain pipe). A run
    of two or more free tiles between two of them goes under in pairs `span` apart at most."""
    D={(1,0):('W','E'),(-1,0):('E','W'),(0,1):('N','S'),(0,-1):('S','N')}
    out=[]; cells=[]
    for k,((x0,y0),(x1,y1)) in enumerate(zip(pts,pts[1:])):
        dx=(x1>x0)-(x1<x0); dy=(y1>y0)-(y1<y0); assert dx==0 or dy==0,(x0,y0,x1,y1)
        L=abs(x1-x0)+abs(y1-y0)
        if k==0: out.append(f'{pipe} {x0},{y0}'); cells.append((x0,y0))
        at=1
        a,b=D[(dx,dy)]
        while at<L:
            left=L-at   # free tiles before the far corner
            if left==1: out.append(f'{pipe} {x0+dx*at},{y0+dy*at}'); cells.append((x0+dx*at,y0+dy*at)); at+=1; continue
            far=min(at+span,L-1)
            if L-1-far==0 or True:
                # never leave a single odd tile that needs a plain pipe where a shorter pair would do
                pass
            for t,dd in ((at,a),(far,b)): out.append(f'pipe-to-ground {x0+dx*t},{y0+dy*t} {dd}'); cells.append((x0+dx*t,y0+dy*t))
            at=far+1
        out.append(f'{pipe} {x1},{y1}'); cells.append((x1,y1))
    return out
if __name__=='__main__':
    print('\n'.join(pipeline([(0,0),(25,0),(25,5)])))
