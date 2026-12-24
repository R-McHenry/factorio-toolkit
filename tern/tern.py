"""Shared steps of this run's make scripts: one World that knows what every earlier part stands on."""
import os, sys, json, dataclasses
from fk.api import *
from scripts.bill import bill_of
HERE=os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(HERE,'out'),exist_ok=True)
GROUND=read_terrain(os.path.join(HERE,'ground.txt'))
CAT=Catalog.load()
WATER=frozenset(GROUND.blocking())|frozenset(GROUND.cliffs)
TREES=frozenset(GROUND.trees)
ROCKS=frozenset(c for v in GROUND.rocks.values() for c in v)
def rect(x0,y0,x1,y1): return {(x,y) for x in range(x0,x1+1) for y in range(y0,y1+1)}
def cells(layout):
    out=set()
    for e in layout.entities.values(): out|=set(layout.cells(CAT,e))
    return out
def bill(layout):
    return {l.item:l.count for l in bill_of(layout).lines}
def show(j,limit=25):
    v=j.verdict; n=0
    for f in j.findings:
        if not f.warning:
            n+=1
            if n<=limit: print('  ',f.code,f.where,f.msg[:220])
    print('  verdict',('complete' if v.complete else v), n,'findings')
    return n
def write_exact(layout,path):
    """write_layout without its own copper: that wires every pole in the file into one grid, and
    this run keeps two apart for its first minutes"""
    from fk.layout import text
    t=text.dumps(layout,CAT)      # first, so that a refused layout leaves the last good file standing
    with open(path,'w',encoding='utf-8',newline='\n') as f: f.write(t)
# drills that would stand on no ore (noore.lua on the bench): the game refuses them, the piece never counts as built, and the spider
# waits for its clock
NOORE=set(open(os.path.join(HERE,'noore.txt')).read().split())
def trim(lay,reach=12):
    """of the standing poles a layout names, only those near its own poles or wired to them: a paste is
    refused whole when any cell it names, a standing pole's too, lies in a chunk the map has not made"""
    lay=lay._replace(entities={k:e for k,e in lay.entities.items() if not (e.name=='electric-mining-drill' and '%d,%d'%tuple(lay.xy(e)) in NOORE)})   # drills no player could place
    if getattr(trim,'off',False): return lay      # the opening's first paste brings the plant's pole lines
    st=[k for k in lay.entities if k.startswith('+stands')]
    own=[lay.xy(e) for k,e in lay.entities.items() if 'electric-pole' in e.name and not k.startswith('+stands')]
    tied={k for w in lay.wires for k,o in ((w.a,w.b),(w.b,w.a)) if not o.startswith('+stands')}
    near=lambda p: any(abs(p[0]-x)<=reach and abs(p[1]-y)<=reach for x,y in own)
    fresh=getattr(trim,'keep',set())
    keep={k for k in st if k in tied or k in fresh or near(lay.xy(lay.entities[k]))}
    gone=set(st)-keep
    return lay._replace(entities={k:e for k,e in lay.entities.items() if k not in gone},wires=tuple(w for w in lay.wires if w.a not in gone and w.b not in gone))
class World:
    """What stands or will stand: cells taken, poles to join, areas kept free of poles and routes."""
    def __init__(self,start='start.json'):
        self.cells=set(); self.poles=[]; self.ports=[]; self.reserved=set(); self.bills={}; self.parts={}; self.wires=set(); self.hidden=set()
        r=read_reading(os.path.join(HERE,start)); kx={}
        for e in r.layout.entities.values():
            if e.name=='spidertron': continue
            self.cells|=set(r.layout.cells(CAT,e))
            x,y=r.layout.xy(e)
            if 'electric-pole' in e.name: kx[e.key]=len(self.poles); self.poles.append((e.name,x,y))
            if e.name=='roboport': self.ports.append((x,y))
        for w in r.layout.wires:
            if w.colour=='copper' and w.a in kx and w.b in kx: self.wires.add((kx[w.a],kx[w.b]))
    def part(self,name,src,params=None,pole='medium-electric-pole',poles=True,effort=None,free=(),standing=True,over=(),keep=(),out=None,overlap_ok=False,quiet=False,alone=False):
        """compile one source to out/NAME.fkp on what stands. free: reserved cells it may use;
        alone: its poles join each other and nothing that stands (a later part joins them)."""
        d=elaborate(os.path.join(HERE,src),params)
        for f in d.findings:
            if not f.warning: print('  ELAB',f.code,f.where,f.msg[:200])
        t=asks(d); base=standing_layout(d)
        mine=cells(base)
        hit=mine&((self.cells-set(over))|WATER)
        if hit and not overlap_ok: print('  OVERLAP',name,len(hit),sorted(hit)[:12])
        off=frozenset((self.cells|WATER|(self.reserved-set(free))|set(keep))-mine)
        opt=Options(keep_off=off|TREES|ROCKS,effort=Scoped(effort)) if effort else Options(keep_off=off|TREES|ROCKS)
        r=route(d,base,t,options=opt)
        for _ in range(6):
            bad=(self.cuts(r.layout)|self.ugcuts(r.layout))-mine
            if not bad: break
            print('  pipes or tunnels re-routed off',sorted(bad)); off=off|bad
            r=route(d,base,t,options=opt._replace(keep_off=off|TREES|ROCKS) if hasattr(opt,'_replace') else __import__('dataclasses').replace(opt,keep_off=off|TREES|ROCKS))
        if self.cuts(r.layout): print('  CUT',name,sorted(self.cuts(r.layout)))
        if self.ugcuts(r.layout): print('  TUNNEL',name,sorted(self.ugcuts(r.layout)))
        j=judge(d,r.layout,t,routed=r)
        print(name); show(j)
        w=place_wires(d,r.layout,keep_off=off)
        for f in w.findings:
            if not f.warning: print('  WIRE',f.code,f.where,f.msg[:200])
        lay=w.layout
        if poles:
            # the placer sees only the poles it may join (none for a part that stands alone); the file
            # then takes every standing pole with its wires, since a pasted pole joins on its own any
            # pole its blueprint leaves out
            seen=set() if (alone or not standing) else set(range(len(self.poles)))-self.hidden
            key=lambda i: f'+stands/p{i}'
            from fk.layout.record import WireRec
            wires=lambda only: tuple(WireRec('0','copper',key(a),key(b)) for a,b in sorted(self.wires) if only is None or (a in only and b in only))
            ent=lambda i: lay.entity(key(i),*self.poles[i])
            cov=tuple(lay.covers)+(('stands',) if self.poles else ())
            l2=lay.with_entities(add=[ent(i) for i in sorted(seen)])._replace(covers=cov,wires=tuple(lay.wires)+wires(seen))
            own=[k for k,e in lay.entities.items() if 'electric-pole' in e.name]
            c=place_poles(l2,pole=pole,standing=[key(i) for i in sorted(seen)]+own,keep_off=frozenset((off|TREES|ROCKS)-mine))
            for f in c.findings:
                if not f.warning: print('  POLE',f.code,f.where,f.msg[:200])
            l3=merge(l2,c.layout); rest=[i for i in range(len(self.poles)) if i not in seen]
            have={(w.a,w.b) for w in l3.wires}
            lay=l3.with_entities(add=[ent(i) for i in rest])._replace(covers=tuple(dict.fromkeys(tuple(l3.covers)+cov)),wires=tuple(l3.wires)+tuple(w for w in wires(None) if (w.a,w.b) not in have and (w.b,w.a) not in have)) if standing else l3
        fn=os.path.join(HERE,'out',(out or name)+'.fkp')
        write_exact(trim(lay),fn)
        before=len(self.poles); self.add(lay)
        if alone: self.hidden|=set(range(before,len(self.poles)))   # nothing joins it until hidden is cleared
        elif standing and poles:
            # one grid: the shortest wires that tie in whatever the pole pass left apart, in this file too
            old=set(self.wires); left=self.join()
            if self.wires-old:
                from fk.layout.record import WireRec
                at={tuple(lay.xy(e)):k for k,e in lay.entities.items() if 'electric-pole' in e.name}
                new=[(at[self.poles[a][1:]],at[self.poles[b][1:]]) for a,b in self.wires-old]
                lay=lay._replace(wires=tuple(lay.wires)+tuple(WireRec('0','copper',a,b) for a,b in new))
                trim.keep={k for w in new for k in w}; write_exact(trim(lay),fn); trim.keep=set()
            if len(left)>1: print('  APART',name,[v[:4] for v in left])
        self.bills[name]=bill(lay.with_entities(drop=[k for k in lay.entities if k.startswith('+stands')])) if 0 else bill_new(lay); self.parts[name]=lay
        if not quiet: print('  bill',self.bills[name])
        return lay
    def gone(self,area):
        """what stands in `area` (a set of cells) is ordered out by the plan: its cells and poles are free"""
        keep=[i for i,(n,x,y) in enumerate(self.poles) if (x,y) not in area]; new={o:k for k,o in enumerate(keep)}
        lost=[self.poles[i][1:] for i in range(len(self.poles)) if i not in new]
        self.wires={(new[a],new[b]) for a,b in self.wires if a in new and b in new}
        self.poles=[self.poles[i] for i in keep]; self.hidden={new[i] for i in self.hidden if i in new}
        self.cells-=set(area); return lost
    def line(self,name,pts,pole='medium-electric-pole'):
        """out/NAME.fkp: poles at pts, each wired to the one before it (a point that stands is used)"""
        ids=[]
        for x,y in pts:
            at=[i for i,p in enumerate(self.poles) if p[1:]==(x,y)]
            if at: ids.append(at[0]); continue
            if (x,y) in self.cells|WATER: print('  LINE',name,(x,y),'is taken')
            ids.append(len(self.poles)); self.poles.append((pole,x,y)); self.cells.add((x,y))
        for a,b in zip(ids,ids[1:]):
            d=((self.poles[a][1]-self.poles[b][1])**2+(self.poles[a][2]-self.poles[b][2])**2)**.5
            if d>9: print('  LINE',name,self.poles[a],self.poles[b],'too far',round(d,1))
            self.wires.add(tuple(sorted((a,b))))
        self.stands(name); return ids
    def stands(self,name):
        """out/NAME.fkp: every pole so far with every wire"""
        from fk.layout.record import WireRec
        any_=next(iter(self.parts.values()))
        l=any_.with_entities(remove=list(any_.entities))
        l=l.with_entities(add=[l.entity(f'+stands/p{i}',n,x,y) for i,(n,x,y) in enumerate(self.poles)])
        l=l._replace(insts={},covers=('stands',),wires=tuple(WireRec('0','copper',f'+stands/p{a}',f'+stands/p{b}') for a,b in sorted(self.wires)))
        write_exact(l,os.path.join(HERE,'out',name+'.fkp'))
    def join(self,name=None,reach=9.0):
        """out/NAME.fkp: every pole so far with every wire, and the shortest wires that make one grid"""
        import math
        par=list(range(len(self.poles)))
        def f(a):
            while par[a]!=a: a=par[a]
            return a
        for a,b in self.wires: par[f(a)]=f(b)
        pairs=sorted((math.dist(self.poles[a][1:],self.poles[b][1:]),a,b) for a in range(len(par)) for b in range(a))
        far={'small-electric-pole':7.5,'medium-electric-pole':9.0}
        for d,a,b in pairs:
            if a in self.hidden or b in self.hidden: continue
            if d<=min(far.get(self.poles[a][0],reach),far.get(self.poles[b][0],reach)) and f(a)!=f(b): par[f(a)]=f(b); self.wires.add((b,a)); print('  join',self.poles[a][1:],self.poles[b][1:],round(d,1))
        groups={}
        for i in range(len(par)): groups.setdefault(f(i),[]).append(self.poles[i][1:])
        if name is None: return [v for k,v in groups.items() if not any(self.poles.index(q) in self.hidden for q in self.poles if q[1:] in v)]
        if len(groups)>1: print('  JOIN',name,'still apart:',[v[:3] for v in groups.values()])
        from fk.layout.record import WireRec
        any_=next(iter(self.parts.values()))
        l=any_.with_entities(remove=list(any_.entities))
        l=l.with_entities(add=[l.entity(f'+stands/p{i}',n,x,y) for i,(n,x,y) in enumerate(self.poles)])
        l=l._replace(insts={},covers=('stands',),wires=tuple(WireRec('0','copper',f'+stands/p{a}',f'+stands/p{b}') for a,b in sorted(self.wires)))
        write_exact(l,os.path.join(HERE,'out',name+'.fkp')); return l
    def pipeguard(self,but=()):
        """cells a foreign pipe would join or cut: beside every standing pipe, before every mouth"""
        D={0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}; out=set(); ptg={}
        for n,l in self.parts.items():
            if n in but: continue
            for k,e in l.entities.items():
                if k.startswith('+stands'): continue
                x,y=l.xy(e)
                if e.name=='pipe': out|={(x+1,y),(x-1,y),(x,y+1),(x,y-1)}
                if e.name=='pipe-to-ground': d=int(l.dir(e) or 0); ptg[x,y]=d
        return out
    def cuts(self,lay):
        """cells of `lay` where one of its pipe mouths stands in line inside a standing underground span, or
        whose own span passes over a standing mouth in line: the game would join the nearest two"""
        D={0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}
        def mouths(l): return {tuple(l.xy(e)):int(l.dir(e) or 0) for k,e in l.entities.items() if e.name=='pipe-to-ground' and not k.startswith('+stands')}
        old={}; new=mouths(lay)
        for n,l in self.parts.items(): old.update(mouths(l))
        bad=set()
        for A,B in ((old,new),(new,old)):
            for (x,y),d in A.items():
                dx,dy=D[d]
                for i in range(1,11):
                    q=(x-dx*i,y-dy*i)
                    if A.get(q)==(d+8)%16: break
                    if B.get(q) in (d,(d+8)%16): bad.add(q if B is new else (x,y)); break
        plain=lambda l: {tuple(l.xy(e)) for k,e in l.entities.items() if e.name=='pipe' and not k.startswith('+stands')}
        np=plain(lay); front=lambda q,d: (q[0]+D[d][0],q[1]+D[d][1])
        for q,d in old.items():
            f=front(q,d)
            if f in np or (f in new and new[f]==(d+8)%16): bad.add(f)
        return bad
    def ugcuts(self,lay):
        """cells of `lay` where one of its underground belts stands in line inside a standing pair, or whose own pair spans a standing one: the
        game joins the nearest two that look the same way. (The copper road's entrance stood right before the steel line's exit: the structures got
        copper for steel, and six makers stood from 135m on)"""
        D={0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}
        def ug(l): return {tuple(l.xy(e)):(int(l.dir(e) or 0),dict(e.attrs).get('ug')) for k,e in l.entities.items() if e.name=='underground-belt' and not k.startswith('+stands')}
        old={}; new=ug(lay)
        for n,l in self.parts.items(): old.update(ug(l))
        bad=set()
        for A,B in ((old,new),(new,old)):
            for (x,y),(d,u) in A.items():
                g=1 if u=='in' else -1; dx,dy=D[d]
                for i in range(1,6):
                    q=(x+dx*i*g,y+dy*i*g)
                    if A.get(q,(None,))[0]==d: break
                    if B.get(q,(None,))[0]==d: bad.add(q if B is new else (x,y)); break
        return bad
    def pole(self,x,y): return [i for i,p in enumerate(self.poles) if p[1:]==(x,y)][0]
    def cut(self,a,b): self.wires.discard(tuple(sorted((self.pole(*a),self.pole(*b)))))
    def wire(self,a,b): self.wires.add(tuple(sorted((self.pole(*a),self.pole(*b)))))
    def add(self,lay):
        idx={}
        for k,e in lay.entities.items():
            if k.startswith('+stands/p'): idx[k]=int(k[9:]); continue
            self.cells|=set(lay.cells(CAT,e))
            x,y=lay.xy(e)
            if 'electric-pole' in e.name: idx[k]=len(self.poles); self.poles.append((e.name,x,y))
            if e.name=='roboport': self.ports.append((x,y))
        for w in lay.wires:
            if w.colour=='copper' and w.a in idx and w.b in idx: self.wires.add(tuple(sorted((idx[w.a],idx[w.b]))))
def bill_new(lay):
    b=bill(lay); n=sum(1 for k in lay.entities if k.startswith('+stands'))
    for k,e in lay.entities.items():
        if k.startswith('+stands'):
            b[e.name]-=1
            if not b[e.name]: del b[e.name]
    return b
def fuelled(lay,names=('stone-furnace','burner-mining-drill')):
    return [(e.name,)+tuple(lay.xy(e)) for e in lay.entities.values() if e.name in names]
def with_items(lay,want,under=''):
    """the layout with items ordered into its machines' slots, as a blueprint's: want = {entity name:
    [(item, count, inventory number)]}. Pasted over what stands it orders them again (refuel)."""
    ents=[]
    for k,e in lay.entities.items():
        if e.name in want and k.startswith(under) and not k.startswith('+stands'):
            v=[{"id":{"name":i},"items":{"in_inventory":[{"inventory":inv,"stack":0,"count":n}]}} for i,n,inv in want[e.name]]
            a=dict(e.attrs); a['items']=json.dumps(v,separators=(',',':'))
            ents.append(dataclasses.replace(e,attrs=tuple(sorted(a.items()))))
    return ents
def fuel_paste(lay,name,want,under=''):
    """out/NAME.fkp: only the machines of `lay` that take fuel or ore, each with its order"""
    ents=with_items(lay,want,under); keys={e.key for e in ents}
    l=lay.with_entities(add=ents,remove=[k for k in lay.entities if k not in keys])._replace(wires=())
    write_exact(l,os.path.join(HERE,'out',name+'.fkp')); return l
import pickle
def save_world(W,name): pickle.dump(W,open(os.path.join(HERE,'out',name+'.world'),'wb'))
def load_world(name): return pickle.load(open(os.path.join(HERE,'out',name+'.world'),'rb'))

# the parts still to come, in the order they are compiled: an earlier part's poles and routes keep off them
LATE=['b_ref','b_field','b_yard','b_bots','b_adv','b_rkt','b_port2','b_fuelc','b_silo']
def later(after):
    if after==LATE[-1]: return set()
    names=LATE[LATE.index(after)+1:] if after else LATE
    return set().union(*[set(cells(standing_layout(elaborate(n+'.fk')))) for n in names])
def mouths(W,but=()):
    """the free cells that standing belts point at: a road laid there is fed by them (a steel line's feed ended a tile short of its
    box, and its coal rode home on the circuits' lane)"""
    D={0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}; out=set()
    for n,l in W.parts.items():
        for k,e in l.entities.items():
            if k.startswith('+stands') or e.name not in ('transport-belt','underground-belt','splitter'): continue
            if e.name=='underground-belt' and dict(e.attrs or ()).get('ug','in')=='in': continue
            x,y=l.xy(e); d=D.get(int(str(e.piece).split(',')[2])) if str(e.piece).split(',')[2].strip().isdigit() else None
            if d: out.add((x+d[0],y+d[1]))
    return out-set(W.cells)-set(but)
def planned(but=(),plan='tern.plan'):
    """every cell the plan's files take at the origin: a world saved before a later upgrade does not know that part"""
    import re
    out=set()
    for n in set(re.findall(r'paste out/([\w.]+)\.fkp @0,0 ghosts\n',open(os.path.join(HERE,plan)).read())):
        if n.startswith(tuple(but)) or not os.path.exists(os.path.join(HERE,'out',n+'.fkp')): continue
        l=read_layout(os.path.join(HERE,'out',n+'.fkp'))
        out|={c for k,e in l.entities.items() if not k.startswith('+st') for c in l.cells(CAT,e)}
    return out
