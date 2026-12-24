"""Ground services for launch, uranium and the midgame mall.
Run python -B kw_flightpath_build.py in ember with PYTHONPATH=C:/fk.
The three replacement stamps only change a junction in each existing run.
"""
from collections import Counter
from pathlib import Path
from heapq import heappop, heappush
from itertools import count
import re
from fk.api import Catalog,read_layout
from spine_build import Parts
from kw_masonry import terrain

B,U,P,T='transport-belt','underground-belt','pipe','pipe-to-ground'
D={'N':(0,-1),'E':(1,0),'S':(0,1),'W':(-1,0)}
OP=dict(zip('NESW','SWNE'))
old={'kw_metalway':'metal','kw_sour':'sour','kw_crude':'crude'}
prefix='kw_flightpath_'
cat=Catalog.load()

def step(q,d,n=1):
    x,y=q
    a,b=D[d]
    return x+a*n,y+b*n

def inputs():
    _,blocked,_,_=terrain()
    world={q:('ground','',None) for q in blocked}
    for line in Path('kilnway.plan').read_text().splitlines():
        if 'platform-' in line or line.strip().startswith('#'):
            continue
        m=re.search(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)',line)
        if not m:continue
        z,x,y=m.groups()
        if z.startswith(prefix) or z in old:continue
        l=read_layout(z+'.fkp')
        for e in l.entities.values():
            d='NESW'[(l.dir(e)or 0)//4]
            for a,b in l.cells(cat,e):
                world[a+int(x),b+int(y)]=z,e.name,d
    return world

class Site(Parts):
    def __init__(self,world,tag):
        super().__init__()
        self.tag=prefix+tag
        self.world=world
    def put(self,name,x,y,d=''):
        f=(d+' ').split(' ')[0] or 'N'
        dname=f if f in D else 'N'
        for q in cat.cells(name,(x,y),'NESW'.index(dname)*4):
            if q in self.world:
                raise ValueError(self.tag,q,name,self.world[q])
            self.world[q]=self.tag,name,dname
        super().put(name,x,y,d)
    def tube(self,x,y,d,amount):
        self.put(T,x,y,OP[d])
        self.put(T,*step((x,y),d,amount),d)
    def save(self):
        # The wrappers carry the FK nets for the factory interfaces.
        # Regenerating the equipment must preserve those declarations.
        wrapper=Path(self.tag+'.fk')
        super().save(self.tag,wrapper.read_text(encoding='utf8') if wrapper.exists() else None)
    def route(self,source,sink,face=None,exitdir=None,fluid=False,extra=14):
        # Join authored stubs, minimising turns and preserving all foreign
        # underground pairs. New pipes never touch a foreign fluid network.
        cells=self.world
        x0,x1=sorted((source[0],sink[0]))
        y0,y1=sorted((source[1],sink[1]))
        def free(p,opening=None):
            if p in cells or not (x0-extra<=p[0]<=x1+extra and y0-extra<=p[1]<=y1+extra):
                return False
            if fluid and p not in (source,sink):
                for d in D if not opening else (opening,):
                    n=step(p,d)
                    if n in cells:
                        _,what,f=cells[n]
                        if what==P or (what==T and f==OP[d]):return False
            return True
        def h(p):
            return abs(p[0]-sink[0])+abs(p[1]-sink[1])
        heap=[];seen={};todo=count()
        def push(cost,p,d,route):
            if seen.get((p,d),1e10)<=cost:return
            seen[p,d]=cost
            heappush(heap,(cost+h(p)*.97,next(todo),cost,p,d,route))
        push(0,source,None,[])
        while heap:
            _,_,cost,p,prev,path=heappop(heap)
            if cost!=seen[p,prev]:continue
            if p==sink:
                path=path+[(P if fluid else B,p,'' if fluid else exitdir)]
                for name,q,d in path:self.put(name,*q,d)
                print(self.tag,source,sink,len(path))
                return
            busy={q for _,q,_ in path}
            for d in D:
                if not prev and face and face!=d or prev==OP[d]:continue
                if p in busy:continue
                bend=2 if prev and prev!=d else 0
                end=step(p,d)
                if free(p) and free(end) and end not in busy:
                    push(cost+1+bend,end,d,path+[(P if fluid else B,p,'' if fluid else d)])
                if prev and prev!=d or (fluid and not prev and source!=(195,102)):continue
                if not free(p,OP[d]):continue
                for n in range(1,11 if fluid else 6):
                    far=step(p,d,n)
                    _,kind,orient=cells.get(far,('','',None))
                    if kind==(T if fluid else U) and orient in (d,OP[d]):break
                    if n==1 or far in busy or not free(far,d):continue
                    end=step(far,d)
                    if end in busy or not free(end):continue
                    if fluid:
                        pair=[(T,p,OP[d]),(T,far,d)]
                    else:
                        pair=[(U,p,d+' ug=in'),(U,far,d+' ug=out')]
                    push(cost+(2+.8*n if fluid else 4.2+.32*n),end,d,path+pair)
        raise ValueError('cannot join',source,sink,cells.get(source),cells.get(sink))

def replacements(w):
    changes={
        'kw_metalway':{(296,103):('splitter',296,103,'W')},
        'kw_crude':{(159,165):(T,159,164,'S')},
        'kw_sour':{(195,101):(T,194,101,'E'),(212,37):(T,212,36,'S')}}
    for name,edits in changes.items():
        p=Site(w,old[name])
        l=read_layout(name+'.fkp')
        for e in l.entities.values():
            x,y=l.xy(e)
            if (x,y) in edits:
                p.put(*edits.pop((x,y)))
                continue
            attrs=' '.join(k+'='+str(v)for k,v in dict(e.attrs).items())
            p.put(e.name,x,y,('NESW'[(l.dir(e)or 0)//4]+' '+attrs).strip())
        assert not edits
        if name=='kw_metalway':
            p.col(295,104,104)
            p.row(295,297,105)
        if name=='kw_crude':p.put(P,159,165)
        if name=='kw_sour':
            p.put(P,195,101)
            p.put(P,212,37)
        p.save()

def ground(w):
    # North and east arms serve a discrete shipment of launch hardware.
    p=Site(w,'docks')
    for y in (103,105,108,111):
        p.put('steel-chest',359,y)
        p.put('fast-inserter',358,y,'E')
    for y in (103,108,112):p.pole(360,y)
    p.pole(360,119)
    p.save()
    # Fresh wire production is independent of the mall green-circuit feed.
    p=Site(w,'wire')
    p.row(293,304,198)
    for x in (298,304):
        p.put('assembling-machine-2',x,195,'recipe=copper-cable')
        p.put('fast-inserter',x,197,'S')
        for a in (x-1,x+1):p.put('fast-inserter',a,193,'S')
        p.pole(x,193)
        p.pole(x+1,197)
    p.row(297,369,192)
    p.col(370,114,192,'N')
    p.row(358,370,113,'W')
    p.save()
    p=Site(w,'paving')
    for x in (278,282,286):
        p.put('assembling-machine-2',x,110,'recipe=concrete')
        p.put('long-handed-inserter',x-1,108,'N')
        p.put('inserter',x+1,108,'N')
        p.put('fast-inserter',x,112,'N')
        p.pole(x-2,108)
        p.pole(x-2,112)
        p.tube(x,105,'S',3)
    for x in range(278,287):p.put(P,x,104)
    p.pole(289,108)
    p.row(274,287,106)
    p.row(274,287,107)
    p.row(270,286,113,'W')
    p.col(288,107,113)
    p.row(275,288,114,'W')
    p.put(U,274,114,'W ug=in')
    p.put(U,271,114,'W ug=out')
    p.save()
    return p

def oil(w):
    p=Site(w,'refine')
    # Three refineries, one cracker. Gas goes to the sulfur and plastic
    # manifold. Cracking consumes all the heavy oil at full production.
    for x in (175,182,189):
        p.put('oil-refinery',x,154,'recipe=advanced-oil-processing')
        p.tube(x-2,151,'N',7)
        p.tube(x+2,151,'N',4)
        p.put(P,x,151)
        p.put(P,x,150)
        p.tube(x-1,157,'S',3)
        p.put(P,x+1,157)
        p.pole(x,157)
        p.pole(x-1,151)
    for a,b,y in [(168,187,143),(177,195,146),(168,191,149),(160,190,158),(166,188,161)]:
        for x in range(a,b+1):
            if 169<=x<=173 and y==158:continue
            p.put(P,x,y)
    p.tube(169,158,'E',4)
    p.put('chemical-plant',167,145,'recipe=heavy-oil-cracking')
    p.pole(169,145)
    p.put(P,168,147)
    p.put(P,168,148)
    p.put(P,166,143)
    p.put(P,165,143)
    p.tube(165,144,'S',9)
    p.tube(165,154,'S',6)
    p.put(P,165,161)
    for y in range(159,166):p.put(P,160,y)
    p.save()

def build():
    w=inputs()
    replacements(w)
    ground(w)
    oil(w)
    p=Site(w,'ramp')
    p.col(269,113,114)
    p.col(270,114,114)
    p.row(304,305,183,'W')
    p.row(304,305,184,'W')
    p.route((269,115),(306,183),face='S',exitdir='W')
    p.route((270,115),(306,184),face='S',exitdir='W')
    p.save()
    p=Site(w,'stock')
    p.put('fast-inserter',225,108,'N')
    p.pole(226,108)
    p.put('inserter',239,-1,'N')
    p.pole(240,-1)
    p.pole(246,0)
    p.row(272,273,106)
    p.route((225,109),(273,107),exitdir='E')
    p.route((239,0),(271,106),exitdir='E')
    p.save()
    p=Site(w,'hoses')
    p.route((195,102),(195,145),fluid=True)
    p.route((191,148),(284,69),fluid=True)
    p.route((213,37),(277,104),fluid=True)
    p.route((211,37),(166,162),fluid=True)
    p.save()

if __name__=='__main__':
    build()
