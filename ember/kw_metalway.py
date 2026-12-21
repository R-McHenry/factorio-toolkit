"""Feed purple packs and the alloy branches from the four eastern steel stacks.

Leave the 411,-46 west-facing belt on the source. Replace the original
kw_packsteel order with kw_metalway_pack at the same place in the plan.
"""
from collections import Counter
from pathlib import Path
import json
import re
import sys
from fk.api import Catalog,read_layout
from spine_build import Parts

LINE='kw_metalway'
PACK='kw_metalway_pack'
B,U,S='transport-belt','underground-belt','splitter'
STEP={0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}


def build():
    old=Path('kw_packsteel.ent').read_text()
    assert old.count('transport-belt 257,104 S')==1
    p=Parts()
    p.lines=old.replace('transport-belt 257,104 S','splitter 257,104 S output_priority=right').splitlines()
    p.save(PACK)

    p=Parts()
    def west(lo,hi,y):
        p.row(lo-316,hi-316,y+46,'W')
    def south(x,a,b):
        p.col(x-316,a+46,b+46)
    def under(x,y,d):
        i,j=STEP[12 if d=='W' else 8]
        p.put(U,x-316,y+46,d+' ug=in')
        p.put(U,x+5*i-316,y+5*j+46,d+' ug=out')

    # Pass both surveyed cliff spurs on a straight east-west belt.
    west(410,410,-46)
    under(409,-46,'W')
    west(341,403,-46)
    under(340,-46,'W')
    west(317,334,-46)
    south(316,-46,-3)

    # The east outlet continues to purple. The other side helps the
    # original alloy steel input as soon as that main outlet backs up.
    p.put(S,-1,44,'S output_priority=left')
    west(285,315,-1)
    south(316,-1,-1)
    west(306,316,0)

    # At x305 the existing x251 relay spans the gap between the two
    # port rows. The only crossing inside the silos is the pole at y85.
    south(305,0,81)
    under(305,82,'S')
    south(305,88,102)
    west(268,305,103)
    under(267,103,'W')
    west(259,261,103)
    south(258,103,103)
    p.save(LINE,'''module SteelDelivery box (-58,0) (94,149) {
  feed = Literal<file="kw_metalway.ent"> @(0,0)
  port metal: in steel-plate @(94,0,e)
  port alloy: out steel-plate @(-31,45,w)
  port science: out steel-plate @(-58,149,s)
}
east = SteelDelivery @(316,-46)
''')


def orders():
    return """[
  # The first bus branch serves science while the long line is built.
  when done frontMill and done launchSpine
  metalway: paste kw_metalway.fkp @0,0 ghosts strict
]"""


def read_survey():
    surveys=[json.loads(Path('kw_prospect.json').read_text())]
    latest=Path('../.game/ember/plays/kw_spring136.jsonl')
    if latest.exists():
        with latest.open(encoding='utf8') as stream:
            for line in stream:
                if 'eastSurvey' not in line or 'cliffs' not in line:continue
                r=json.loads(line)
                if 'changed' in r and 'lines' in r['changed']:
                    surveys.append(json.loads(r['changed']['lines'][0]))
    with Path('../.game/ember/plays/kw_switch124.jsonl').open() as stream:
        rows=[json.loads(line) for line in stream if 'kw_range.lua' in line and 'hostiles' in line]
    south=json.loads(rows[-1]['changed']['lines'][0])
    return surveys,south


def check():
    cat=Catalog.load()
    text=Path('kilnway.plan').read_text()
    line='kw_flightpath_metal' if 'kw_flightpath_metal.fkp' in text else LINE
    if line+'.fkp' in text:
        assert PACK+'.fkp' in text and 'paste kw_packsteel.fkp' not in text
    here,ports={},set()
    for name,u,v,suffix in re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)([^\n]*)',text):
        if name in (line,PACK,'kw_packsteel') or 'on platform-' in suffix:continue
        l=read_layout(name+'.fkp')
        for e in l.entities.values():
            if e.name=='roboport' and name not in ('kw_berth','kw_alloy_row'):
                x,y=l.xy(e)
                ports.add((x+int(u),y+int(v)))
            for i,j in l.cells(cat,e):
                here[i+int(u),j+int(v)]=(e.name,l.dir(e) or 0,name)

    def placed(k):
        l=read_layout(k+'.fkp')
        return {q:(e.name,l.dir(e) or 0,dict(e.attrs)) for e in l.entities.values() for q in l.cells(cat,e)}
    grid=placed(line)
    pack=placed(PACK)
    old=placed('kw_packsteel')
    assert not grid.keys()&pack.keys()
    assert old.pop((257,104))[:2]==(B,8)
    assert {q:v for q,v in pack.items() if q[1]!=104}==old
    grid.update(pack)
    assert all(grid[x,-2]==(S,8,{'output_priority':'left'}) for x in (315,316))
    assert all(grid[x,104]==(S,8,{'output_priority':'right'}) for x in (257,258))
    assert here[257,105][:2]==(B,8) and here[284,-1][:2]==(B,0)
    assert here[263,67][:2]==(B,8) and (258,105) not in here
    if (411,-46) in here:assert here[411,-46][:2]==(B,12),here[411,-46]
    surveys,south=read_survey()
    wet={tuple(q) for q in south['wet']}
    cliffs=[]
    for s in surveys:
        wet.update(map(tuple,s['water']))
        cliffs.extend(s['cliffs'])
    radius=cat.entity('roboport')['construction_radius']
    for q in grid:
        x,y=q
        assert q not in here,(q,here.get(q))
        assert any(-radius<=x-i<radius and -radius<=y-j<radius for i,j in ports),('uncovered',q)
        assert q not in wet and not any(a<x+1 and b<y+1 and c>x and d>y for a,b,c,d in cliffs),('terrain',q)
        if y>=35:assert not any(abs(x+.5-i)<2 and abs(y+.5-j)<2 for i,j in south['cliffs']),q

    seen=set()
    def walk(q,end,branch=False):
        used=set()
        while q!=end:
            assert q in grid and q not in used,(q,end)
            used.add(q)
            x,y=q
            n,d,a=grid[q]
            dx,dy=STEP[d]
            if n==S:
                if x==296 and y==103:
                    assert d==12
                    q=(295,104 if end==(298,105) else 103)
                elif y==-2:
                    assert x==316
                    q=(315 if branch else 316,-1)
                else:
                    assert y==104
                    q=(257,105)
            elif a.get('ug')=='in':
                for k in range(1,6):
                    t=x+k*dx,y+k*dy
                    if grid.get(t)==(U,d,{'ug':'out'}):break
                else:raise ValueError(('unpaired',q))
                q=t
            else:q=x+dx,y+dy
        seen.update(used)
    walk((410,-46),(257,105))
    walk((410,-46),(284,-1),True)
    walk((263,68),(257,105))
    if line!=LINE:
        assert here[298,105][:2]==(B,4)
        walk((410,-46),(298,105))
        assert set(grid)-seen=={(315,-2),(296,104)}
    else:
        assert set(grid)-seen=={(315,-2)}
    print('Eastern steel crosses both cliffs and joins the bus at violet. Alloy gets the surplus.')
    print(Counter(e.name for e in read_layout(line+'.fkp').entities.values()),len(surveys),'east surveys')


if __name__=='__main__':
    if '--build' in sys.argv:build()
    if '--plan' in sys.argv:print(orders())
    else:check()
