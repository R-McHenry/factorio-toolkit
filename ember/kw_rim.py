"""Four offset, closed mine lines. Build FK modules off a recorded spider traverse.

Coordinates are Nauvis tiles. Adjacent sections share the endpoint interval.
Every relay has a surveyed 4x4 pad, a power route and a construction parent.
"""
from pathlib import Path
from math import dist, floor, ceil, hypot
from collections import Counter,defaultdict
import re,sys,json
from fk.api import Catalog,read_layout,read_reading
from spine_build import Parts
from kw_westmill import FORK,APPROACH

MAP=Path('kw_rim_survey.json')
P='small-electric-pole'
R='roboport'
M='land-mine'
# Clip the four outer corners and follow the dry bank south of the northern lake.
OUTLINE=[(-212,-332),(250,-332),(378,-204),(415,-204),(508,-297),(548,-297),
         (606,-239),(606,170),(510,266),(-210,266),(-310,166),(-310,-234)]
def pairs(path):
    return zip(path,path[1:]+path[:1])


def survey(name):
    with Path('../.game/ember/plays',name+'.jsonl').open() as f:
        s=next(json.loads(json.loads(l)['changed']['lines'][0]) for l in f
               if 'masonrySurvey' in l and 'changed' in l)
    data={k:sorted(s[k]) for k in ('chunks','water','cliffs','nests')}
    MAP.write_text(json.dumps(data,separators=(',',':'))+'\n')


def terrain():
    s=json.loads(MAP.read_text())
    chunks=set(map(tuple,s['chunks']))
    blocked={(x,y) for a,y,b in s['water'] for x in range(a,b+1)}
    for x,y,a,b in s['cliffs']:
        blocked.update((i,j) for i in range(floor(x),ceil(a)) for j in range(floor(y),ceil(b)))
    return chunks,blocked,s['nests']


def inset(amount):
    def normal(p,q):
        x,y=q[0]-p[0],q[1]-p[1]
        return -y/hypot(x,y),x/hypot(x,y)
    path=[]
    for i,(v,q) in enumerate(pairs(OUTLINE)):
        a,b=normal(OUTLINE[i-1],v)
        c,d=normal(v,q)
        t=amount/(1+a*c+b*d)
        path.append((round(v[0]+t*(a+c)),round(v[1]+t*(b+d))))
    return path


def contains(x,y):
    return sum((b>y)!=(d>y) and x<a+(c-a)*(y-b)/(d-b)
               for (a,b),(c,d) in pairs(OUTLINE))%2==1


def loops():
    chunks,blocked,nests=terrain()
    rows=[]
    for r in range(4):
        path=[]
        for (x,y),(a,b) in pairs(inset(2*r)):
            length=max(abs(a-x),abs(b-y))
            step=2 if a!=x and b!=y else 3
            count=ceil(length/step)
            for i in range(count):
                t=(i+0.5*(r%2))/count
                path.append((floor(x+(a-x)*t+0.500001),floor(y+(b-y)*t+0.500001)))
        rows.append(path)
    for path in rows:
        bad=[p for p in path if p in blocked or (p[0]//32,p[1]//32) not in chunks]
        assert not bad,(len(bad),bad[:25])
        assert max(dist(a,b) for a,b in pairs(path))<=3.17
    assert len(set().union(*rows))==sum(map(len,rows))
    return rows


def existing(plan=None):
    cat=Catalog.load()
    if plan is None:plan=Path('kilnway.plan').read_text()
    cells={}
    ports=[]
    for stem,i,j,tail in [('base',0,0,'')]+re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',plan):
        if 'on platform' in tail or stem.startswith('kw_rim_'):continue
        l=read_reading('history90_layout.json').layout if stem=='base' else read_layout(stem+'.fkp')
        for e in l.entities.values():
            if e.name==R:
                x,y=l.xy(e)
                if stem!='base' or (x,y)!=(-33,34):ports.append((x+int(i),y+int(j)))
            for x,y in l.cells(cat,e):
                cells[x+int(i),y+int(j)]=e.name
    return cells,ports


def reach(q,c,r=55):
    return all(-r<=a-b<r for a,b in zip(q,c))


def pad(q):
    a,b=q
    return {(a+i,b+j) for i in range(-2,2) for j in range(-2,2)}

# Each branch starts on an already supplied line. The ends share logistic
# area with the next branch, so a single missing pole cannot strand the loop.
BRANCHES={
 'Quarry':('masonPost5',(-223,-194),(-226,-191),[(-263,-237),(-215,-285),(-166,-285),(-117,-285),(-68,-285),(-19,-285)]),
 'Ridge':('northTip',(49,-248),(49,-246),[(29,-285),(78,-285),(127,-285),(176,-285),(225,-285),(273,-258),(321,-210),(370,-175),(416,-175)]),
 'Lake':('frontTip',(514,-152),(517,-152),[(563,-201),(551,-250),(501,-231),(452,-185)]),
 'East':('frontTip',(514,-152),(517,-152),[(561,-151),(568,-101),(568,-51),(568,-1),(570,48),(591,97),(591,146),(568,192),(519,233)]),
 'South':('wellPorts',(174,229),(171,229),[(223,232),(272,232),(321,232),(370,232),(419,247),(469,241)]),
 'West':('westAnchor',FORK,APPROACH[-1],[(-206,26),(-256,26),(-270,75),(-270,124),(-262,173),(-213,222),(-164,228),(-115,228),(-66,228),(-17,228),(32,228),(81,228),(130,228)]),
 'Cliff':('masonPost5',(-223,-194),(-226,-191),[(-270,-166),(-270,-118),(-270,-70),(-270,-22)]),
 'Hollow':('westAnchor',FORK,APPROACH[-1],[(-156,-43),(-156,-92),(-156,-139)]),
}
# Reinforce the existing north, basin, iron and quarry volleys with
# independent concentrated attacks at the remaining surveyed positions.
RAIDS={
 'Hollow2':([(-135,-39),(-130,-36),(-108,-74),(-116,-62)],60),
 'Ridge4':([(223,-267),(223,-261),(226,-255)],64),
 'Lake3':([(472,-265),(472,-258),(478,-262),(478,-257),(478,-250),(484,-261)],100),
 'South5':([(438,294),(444,290)],50),
}
def route(root,end,free):
    # Breadth along a straight corridor, with a detour around any obstruction.
    from heapq import heappop,heappush
    queue=[(0,0,root)]
    parents={root:None}
    score={root:0}
    offsets=[(i,j,hypot(i,j)) for i in range(-7,8) for j in range(-7,8) if 1<=hypot(i,j)<=7.45]
    while queue:
        _,price,p=heappop(queue)
        if p==end:
            path=[]
            while p!=root:
                path.append(p)
                p=parents[p]
            return path[::-1]
        if price>score[p]:continue
        x,y=p
        for i,j,d in offsets:
            q=x+i,y+j
            if not free(q):continue
            new=price+d+5
            if new>=score.get(q,1e9):continue
            score[q]=new
            parents[q]=p
            h=dist(q,end)
            heappush(queue,(new+h+5*ceil(h/7.45),new,q))
    raise AssertionError((root,end))


def stations(name):
    # West and Hollow share their first station. Keep the remaining station
    # numbers stable so downstream sector files and interior ties stay intact.
    first=2 if name in ('West','Hollow') else 1
    return range(first,first+len(BRANCHES[name][3]))


def layout(rows,plan=None):
    cells,ports=existing(plan)
    chunks,blocked,nests=terrain()
    border=set().union(*rows)
    assert not cells.keys()&border,cells.keys()&border
    occupied=blocked|cells.keys()|border
    def dry(q):
        return q not in occupied and (q[0]//32,q[1]//32) in chunks
    def choose(q,r,allowed):
        a,b=q
        valid=[(a+i,b+j) for i in range(-r,r+1) for j in range(-r,r+1) if allowed((a+i,b+j))]
        return min(valid,key=lambda v:(dist(v,q),v)) if valid else None
    nodes={}
    for name,(parent,base,root,points) in BRANCHES.items():
        assert base in ports and cells[root]==P,(base,root)
        for i,goal in zip(stations(name),points):
            label=name+str(i)
            pos=choose(goal,9,lambda v:max(abs(x-y)for x,y in zip(v,base))<=50 and all(dry(p) and reach(p,base) for p in pad(v)))
            assert pos,(label,goal,base)
            occupied.update(pad(pos))
            x,y=pos
            endpoints=[(x+i,y+j) for i in range(-4,4) for j in range(-4,4)
                       if dry((x+i,y+j)) and reach((x+i,y+j),base)]
            end=min(endpoints,key=lambda p:(dist(p,root),p))
            path=route(root,end,lambda p:dry(p) and reach(p,base))
            occupied.update(path)
            nodes[label]=(parent,base,root,pos,path)
            parent,base,root='rim'+label,pos,end
    return nodes,occupied,cells,ports,nests

def sections(rows,nodes):
    groups=defaultdict(list)
    for row in rows:
        for q in row:
            close=[n for n,v in nodes.items() if reach(q,v[3])]
            # The west and cliff sections meet along a straight wall.
            # Split that overlap by height to give both crews equal sectors.
            if 'West3' in close and 'Cliff4' in close:
                name=min(close,key=lambda n:(abs(q[1]-nodes[n][3][1]),n))
            else:
                name=min(close,key=lambda n:(dist(q,nodes[n][3]),n))
            groups[name].append(q)
    return groups


def volley(targets,count,port,occupied):
    spots=set()
    for a,b in targets:
        for x in range(a-7,a+8):
            for y in range(b-7,b+8):
                if (x,y) in occupied or not reach((x,y),port):continue
                if all(max(abs(x-i),abs(y-j))>=3 for i,j in targets):spots.add((x,y))
    result=[]
    for i in range(count):
        p=targets[i%len(targets)]
        q=min(spots,key=lambda q:(dist(p,q),q))
        spots.remove(q)
        result.append(q)
    return result



def sync_patrol(rows,build):
    # The patrol counts exact FK positions in each row, excluding attack
    # packs. Compress each straight run as its first key, stride and length.
    def pack(row):
        keys=[x*4096+y for x,y in row]
        runs=[]
        i=0
        while i<len(keys):
            delta=keys[i+1]-keys[i] if i+1<len(keys) else 0
            j=i+1
            while j<len(keys) and keys[j]-keys[j-1]==delta:j+=1
            runs.append((keys[i],delta,j-i))
            i=j
        return runs
    script=Path('kw_patrol.lua')
    source=script.read_text()
    for name,value in [('hull',OUTLINE),('tiles',[pack(row) for row in rows])]:
        literal=json.dumps(value,separators=(',',':')).replace('[','{').replace(']','}')
        source,hits=re.subn('^local '+name+'=.*$','local '+name+'='+literal,source,flags=re.M)
        assert hits==1
    if build and source!=script.read_text():
        script.write_text(source,encoding='utf8')
    assert source==script.read_text(),'Rebuild the patrol coordinates with --build'


def compile_rim(build=False,plan=None):
    rows=loops()
    sync_patrol(rows,build)
    nodes,occupied,cells,ports,nests=layout(rows,plan)
    groups=sections(rows,nodes)
    assert set(groups)<=nodes.keys()
    waves={p for p,n in cells.items() if n==M}
    cat=Catalog.load()
    lines=['# Four connected mine rows. Each section draws from the same logistic network.']
    bill=Counter()
    def stamp(label,wait,items,tie=None):
        stem='kw_rim_'+label.lower()
        if build:
            p=Parts()
            for n,q in items:p.put(n,*q)
            if not Path(stem+'.fkp').exists() or Path(stem+'.ent').read_text().splitlines()!=p.lines:p.save(stem)
        l=read_layout(stem+'.fkp')
        assert Counter((e.name,l.xy(e))for e in l.entities.values())==Counter(items),label
        bill.update(e.name for e in l.entities.values())
        lines.extend(['[','  when '+wait,'  '+label+': paste '+stem+'.fkp @0,0 ghosts'+(' strict' if tie else '')])
        if tie:
            root,first=tie
            assert dist(root,first)<=7.5
            lines.append('  wire @%d,%d small-electric-pole @%d,%d small-electric-pole copper'%(*root,*first))
            live={first}
            for _ in items:
                for w in l.wires:
                    a,b=l.xy(l.entities[w.a]),l.xy(l.entities[w.b])
                    assert dist(a,b)<=7.5
                    if a in live or b in live:live.update((a,b))
            assert live=={q for n,q in items if n==P},(label,live)
            for n,q in items:
                if n==R:assert any(any(reach(v,(x+0.5,y+0.5),2.5) for v in pad(q)) for x,y in live)
        lines.append(']')
    for name,(anchor,base,root,points) in BRANCHES.items():
        # A two-port section gives the swarm its next pad and its power line.
        numbers=stations(name)
        for start in range(1,numbers.stop,2):
            labels=[name+str(i) for i in (start,start+1) if i in numbers]
            first=nodes[labels[0]]
            relay='rim'+name+str(start)
            previous=anchor if start==1 else 'rim'+name+str(start-2)
            supplies=[]
            border=[]
            for tag in labels:
                parent,source,tie,pos,path=nodes[tag]
                assert max(abs(x-y) for x,y in zip(pos,source))<=50
                assert all(reach(p,source) for p in pad(pos)|set(path))
                supplies.extend([(P,q) for q in path]+[(R,pos)])
                border.extend(groups[tag])
            wait='built '+previous
            if start==1:wait+=' and research land-mine'
            stamp(relay,wait,supplies,(first[2],first[4][0]))
            guard='built '+relay
            for tag in labels:
                if tag not in RAIDS:continue
                targets,n=RAIDS[tag]
                attack=volley(targets,n,nodes[tag][3],occupied)
                occupied.update(attack)
                waves.update(attack)
                stamp('raid'+tag,'built '+relay+' and free land-mine >= '+str(n)+' and ghosts land-mine <= 10 and robots construction idle >= 50',[(M,q)for q in attack])
                guard+=' and done raid'+tag
            if border:
                # The reserve buys a full 100-mine offensive even during deployment.
                stamp('line'+labels[0],guard+' and free land-mine >= '+str(100+len(border))+' and ghosts land-mine <= 30',[(M,q) for q in sorted(border)])
    lines.append('on perimeter repeat 15s when research land-mine do game --file kw_patrol.lua')
    inside=[(x,y) for x,y,n in nests if contains(x,y)]
    missed=[q for q in inside if not any(dist(q,p)<=7 for p in waves)]
    assert not missed,missed
    assert all(contains(*p)for p in cells)
    # Follow the charging loop by its actual 50x50 logistic squares.
    chain=['Quarry','Ridge','Lake','East','South','West','Cliff']
    seq=[]
    for name in chain:
        routepoints=[nodes[name+str(i)][3] for i in stations(name)]
        if name in ('Lake','South','West','Cliff'):routepoints.reverse()
        if name=='West':routepoints=routepoints[:-1]
        seq+=routepoints
        if name=='South':seq.append((174,229))
        if name=='Cliff':seq.append((-223,-194))
    assert all(max(abs(a-b) for a,b in zip(p,q))<=50 for p,q in pairs(seq)),[(p,q)for p,q in pairs(seq) if max(abs(a-b)for a,b in zip(p,q))>50]
    assert bill[M]==sum(map(len,rows))+sum(n for _,n in RAIDS.values())
    print('Closed rows',list(map(len,rows)),'total',sum(map(len,rows)),'west through east',len(seq),'connected stations')
    print('Inside',len(inside),'hostile sites with attack coverage. Full order',dict(bill))
    return '\n'.join(lines)


if __name__=='__main__':
    if '--survey' in sys.argv:survey(sys.argv[sys.argv.index('--survey')+1])
    orders=compile_rim('--build' in sys.argv)
    if '--plan' in sys.argv:print(orders)
    elif '--build' not in sys.argv:assert orders in Path('kilnway.plan').read_text()
