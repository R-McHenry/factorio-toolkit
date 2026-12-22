"""Four direct-insertion steel blocks. One 900/min ore belt per 24 furnace pairs."""
from pathlib import Path
from collections import Counter,defaultdict
import re,sys,json,math
from fk.api import Catalog,read_layout
from spine_build import Parts
from make_kilnway import build as compile_fk
X=(431,451,471,490)
TOP=-71
BANKS=('kw_cast_west','kw_cast_east')
STEMS=('kw_cast_header',*BANKS,'kw_cast_join')


def bank():
    p=Parts()
    lines=['import Furnace from "machines.fk"',
        'module Steel24 box (-9,-7) (9,23) {',
        '  lines = Literal<file="kw_cast_cell.ent"> @(0,0)',
        '  port ore: in iron-ore @(0,-6,n)',
        '  port fuel: in coal @(5,-7,n)']
    # Split ore left and right. Two branches of coal enter from inside
    # at y=-2. The third runs down the centre to all the steel furnaces.
    p.put('splitter',0,-6,'S')
    p.row(-7,0,-5,'W')
    p.row(1,7,-5)
    p.under(5,-7,-4)
    p.put('splitter',4,-3,'S')
    p.row(2,4,-2,'W')
    p.row(5,7,-2)
    p.put('splitter',1,-2,'W')
    p.row(-7,0,-2,'W')
    p.col(0,-1,0)
    for y in range(2,24,4):
        p.under(0,y-1,y+1)
        if y<22:p.col(0,y+2,y+2)
        for x in (-8,-5,0,5,8):p.pole(x,y)
    for side,tag,out,back in [(-1,'left','W','E'),(1,'right','E','W')]:
        # Meet head-on across the last turn. Each material occupies one lane.
        p.col(8*side,-5,-4)
        p.col(8*side,-3,-3,out)
        p.col(8*side,-2,-2,'N')
        p.col(9*side,-3,23)
        p.col(side,0,23)
        for i in range(12):
            y=i*2+1
            p.put('inserter',8*side,y,out)
            p.put('inserter',5*side,y,out)
            p.put('long-handed-inserter',2*side,y,back)
            p.put('inserter',2*side,y-1,out)
            # Even width furnaces use the positive of the two centre tiles.
            iron=7*side+(side<0)
            steel=4*side+(side<0)
            lines += [f'  {tag}Fe{i} = Furnace<entity=steel-furnace,recipe=iron-plate,fuel=coal> @({iron},{y})',
                      f'  {tag}St{i} = Furnace<entity=steel-furnace,recipe=steel-plate,fuel=coal> @({steel},{y})']
        lines.append(f'  port {tag}Exit: out steel-plate @({side},23,s)')
    for tag in ('left','right'):
        for i in range(12):lines.append(f'  net {tag}Pair{i}: {tag}Fe{i}.take -> {tag}St{i}.feed')
    lines+=['}']
    Path('kw_cast_cell.ent').write_text('\n'.join(p.lines)+'\n')
    Path('kw_cast_cell.fk').write_text('\n'.join(lines)+'\n')
    for name,centres in zip(BANKS,(X[:2],X[2:])):
        Path(name+'.fk').write_text('import Steel24 from "kw_cast_cell.fk"\n'+
            ''.join(f'row{i} = Steel24 @({x},{TOP})\n' for i,x in enumerate(centres)))
        compile_fk(name)


def header():
    p=Parts()
    # Cross over the cliff north of the mining district.
    p.col(420,-91,-86,'N')
    p.row(420,431,-92)
    p.col(432,-92,-86)
    p.under(432,-85,-81)
    for x in range(432,495):
        if x in [i+4 for i in X]:
            p.put('splitter',x,-79,'E')
            p.col(x+1,-79,-79)
        else:p.row(x,x,-80)
    p.col(495,-80,-80)
    # Last splitter has one output pointing south. Leave the other exit blocked.
    p.col(454,-95,-86)
    p.under(454,-85,-83)
    p.row(432,448,-82,'W')
    p.put('underground-belt',449,-82,'W ug=out')
    p.put('underground-belt',453,-82,'W ug=in')
    p.row(454,454,-82,'W')
    p.col(431,-82,-78)
    p.col(455,-95,-85)
    p.row(452,455,-84,'W')
    p.col(451,-84,-82)
    p.row(472,499,-85,'W')
    p.col(471,-85,-82)
    p.col(500,-81,-66,'N')
    p.row(491,500,-82,'W')
    p.col(490,-82,-82)
    for x in X[1:]:p.under(x,-81,-78)
    p.pole(469,-78)
    p.pole(469,-72)
    p.pole(464,-72)
    p.save('kw_cast_header')


def join():
    p=Parts()
    # Drop each pair of blocks onto opposite sides of the export belt.
    for x in X:
        for a in (x-1,x+1):p.col(a,-47,-47)
    p.row(421,452,-46,'W')
    p.col(420,-46,-46)
    p.row(457,491,-46,'W')
    p.col(456,-46,-45)
    p.row(421,456,-44,'W')
    p.col(420,-44,-44,'N')
    p.row(418,420,-45,'W')
    p.col(417,-45,-45,'N')
    p.row(411,417,-46,'W')
    p.save('kw_cast_join')


def build():
    bank()
    header()
    join()

def assault():
    data=json.loads(Path('kw_prospect.json').read_text())
    nests={(x,y):n for x,y,n in data['nests'] if 475<=x<=505 and -50<=y<=-30}
    assert sum(v.endswith('spawner') for v in nests.values())==5
    used=set(map(tuple,data['water']))
    cat=Catalog.load()
    for stem in STEMS:
        l=read_layout(stem+'.fkp')
        for e in l.entities.values():used.update(l.cells(cat,e))
    # Concentrate the robots along the edge of the spitter colony. The closest
    # mines to the top pair fit in the unused spaces between furnace arms.
    p=Parts()
    radius=[]
    for i in range(15):
        for pos,kind in sorted(nests.items(),key=lambda z:z[0][1]):
            if i>=5 and 'worm' in kind:continue
            x,y=pos
            options=((x+a,y+b) for a in range(-9,10) for b in range(-9,10))
            q=min((t for t in options if t not in used and t[1]<-29
                   and all(max(abs(t[0]-u),abs(t[1]-v))>=3 for u,v in nests)),
                   key=lambda t:(math.dist(t,pos),t))
            radius.append(math.dist(q,pos))
            used.add(q)
            p.put('land-mine',*q)
    print('Mine wave',len(radius),'mean and max radius',round(sum(radius)/len(radius),2),round(max(radius),2))
    p.save('kw_cast_wave')


def plan():
    return """[
  # Clear the colony beside the copper crossing in one concentrated sortie.
  when built frontGap and free land-mine >= 50 and robots construction idle >= 50 and ghosts land-mine <= 8
  crossingWave: paste kw_basin_guard.fkp @0,0 ghosts
  at +130s
  when free land-mine >= 90 and ghosts land-mine <= 8 and (robots construction idle >= 60 or free land-mine >= 150)
  castWave: paste kw_cast_wave.fkp @0,0 ghosts
]
[
  when done frontGap and done cokePit
  castHead: paste kw_cast_header.fkp @0,0 ghosts strict
  wire @467,-82 small-electric-pole @469,-78 small-electric-pole copper
]
[
  when done castHead and done highIronTrunks
  castWest: paste kw_cast_west.fkp @0,0 ghosts strict
  wire @464,-72 small-electric-pole @459,-69 small-electric-pole copper
]
[
  when done castWave
  at +150s
  when done castHead and done ferrousGrid and ghosts land-mine <= 12
  castEast: paste kw_cast_east.fkp @0,0 ghosts strict
  wire @469,-72 small-electric-pole @471,-69 small-electric-pole copper
  castSteel: paste kw_cast_join.fkp @0,0 ghosts strict
]"""


def check():
    cat=Catalog.load()
    data=json.loads(Path('kw_prospect.json').read_text())
    water=set(map(tuple,data['water']))
    chunks=set(map(tuple,data['chunks']))
    script=Path('kilnway.plan').read_text()
    assert plan() in script
    used={}
    live={(467,-82)}
    links=defaultdict(set)
    loads=[]
    kinds=Counter()
    centres=Counter()
    def link(a,b):
        assert math.dist(a,b)<=7.5
        links[a].add(b)
        links[b].add(a)
    for name,i,j in re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)',script):
        l=read_layout(name+'.fkp')
        own=name in (*STEMS,'kw_cast_wave')
        for e in l.entities.values():
            x,y=l.xy(e)
            x+=int(i)
            y+=int(j)
            if not (398<=x<=515 and -110<=y<=-25):continue
            cells={(a+int(i),b+int(j)) for a,b in l.cells(cat,e)}
            if own:
                assert max(abs(x-464),abs(y+84))<55
                kinds[e.name]+=1
                if e.name=='steel-furnace':centres[dict(e.attrs)['recipe']]+=1
                if 'inserter' in e.name:loads.append((name,cells))
            for a,b in cells:
                if (a,b) in used:raise ValueError((a,b,used[a,b],name))
                used[a,b]=(name,e.name,l.dir(e) or 0)
                if own:
                    assert (a//32,b//32) in chunks and (a,b) not in water,(a,b)
                    assert not any(m<a+1 and n<b+1 and a<r and b<t for m,n,r,t in data['cliffs']),(a,b)
        if own:
            for w in l.wires:
                if w.colour=='copper':link(l.xy(l.entities[w.a]),l.xy(l.entities[w.b]))
    for a,b,c,d in re.findall(r'wire @(\d+),(-\d+) small-electric-pole @(\d+),(-\d+) small-electric-pole copper',plan()):
        link((int(a),int(b)),(int(c),int(d)))
    for _ in links:live.update(q for p in tuple(live) for q in links[p])
    assert all(used[q][1]=='small-electric-pole' for q in live)
    assert len(live)==kinds['small-electric-pole']+1
    powered={(x+i,y+j) for x,y in live for i in range(-2,3) for j in range(-2,3)}
    for name,cells in loads:assert cells&powered,(name,cells)
    for x,y,d in [(454,-96,8),(455,-96,8),(499,-85,12),(500,-65,0),(419,-86,4),(411,-46,12)]:
        assert used[x,y][1:]==('transport-belt',d),(x,y,used[x,y])
    assert centres=={'iron-plate':96,'steel-plate':96}
    assert kinds['land-mine']==90
    print('Eastern steel, separate from both copper belts and all 90 mine positions',kinds)


if __name__=='__main__':
    if '--build' in sys.argv:
        build()
        assault()
    if '--plan' in sys.argv:print(plan())
    else:check()
