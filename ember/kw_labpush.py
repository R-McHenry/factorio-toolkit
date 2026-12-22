"""Give the four green science assemblers a belted iron supply for their inserters.

Run python -B kw_labpush.py --check from ember with PYTHONPATH=C:/fk.
At 111m55 in kw_hotwest112 the four machines all held belts and no inserters.
There were 42 red, 50 blue and zero green packs on belts. At 118m50 in
kw_district136 the west tunnel was still open at only one end, the upper
plate split still served the belt presses and (12,31) still lacked iron.
"""
from pathlib import Path
import re

from fk.api import Catalog, read_layout, read_reading
from fk.planner import plan as parser
from kw_masonry import terrain
from kw_westbelts import compile_site

NAME = 'kw_labpush'
OLD = """# The second local iron row now feeds the belt press. Return its old
# share of the split to the gears, boards and arms serving green science.
[
  at 103m
  when built study and built beltMill and built pressCross
  turn @9,57 transport-belt N
]"""
BOOST = "  upgrade @-63,60 inserter fast-inserter\n"
NEW = """# The first splitter outlet serves gears and red science on x9.
# Bring its second outlet to the inserter circuit maker on x10.
# The long arm feeds the plate return over ore while the tunnel is pending.
[
  at 100m10s
  labPush: paste kw_labpush.fkp @0,0 ghosts strict
  at 102m
  when built study and (built labPush or time >= 105m) and (built pressOre or built beltMill or time >= 106m)
  turn @10,57 transport-belt N
]
[
  at 108m
  when done westPort and research fast-inserter and have fast-inserter >= 1
  upgrade @-63,60 inserter fast-inserter
]"""


def integrated(text):
    if 'labPush: paste kw_labpush.fkp' in text:
        return text
    assert text.count(OLD) == text.count(BOOST) == 1
    return text.replace(BOOST, '').replace(OLD, NEW)


def check(text, cat, stamp):
    plan = integrated(text)
    assert integrated(plan) == plan and NEW in plan
    assert plan.count(BOOST) == 1 and 'turn @9,57 ' not in plan
    node = parser.parse(plan)
    parser.check(node)
    parser.check_names(node)
    cells = {}

    def put(layout, dx=0, dy=0):
        for e in layout.entities.values():
            x,y = layout.xy(e)
            if -68 <= x+dx <= 47 and -7 <= y+dy <= 65:
                attrs = dict(e.attrs)
                data = (e.name,layout.dir(e) or 0,attrs.get('recipe'),attrs.get('ug'))
                for i,j in layout.cells(cat,e):
                    cells[i+dx,j+dy] = data

    put(read_reading('history90_layout.json').layout)
    for stem,x,y,tail in re.findall(r'^  (?:\w+: )?paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',plan,re.M):
        if stem != NAME and 'on platform' not in tail:
            put(read_layout(stem+'.fkp'), int(x), int(y))
    _,blocked,_,chunks = terrain()
    for e in stamp.entities.values():
        for q in stamp.cells(cat,e):
            assert q not in cells and q not in blocked and (q[0]//32,q[1]//32) in chunks,q
    put(stamp)
    N,E,S,W = 0,4,8,12

    def row(y, a,b, d=E):
        for x in range(a,b+1):
            assert cells[x,y][:2] == ('transport-belt',d),(x,y,cells[x,y])

    def col(x, a,b, d=N):
        for y in range(a,b+1):
            row(y,x,x,d)

    def hand(x,y,d,kind='inserter'):
        assert cells[x,y][:2] == (kind,d),(x,y,cells[x,y])

    def tunnel(x,y,u,v,d):
        for i,j,k in [(x,y,'in'),(u,v,'out')]:
            assert cells[i,j] == ('underground-belt',d,None,k),(i,j,cells[i,j])

    # The new pickup is in range of the starter pole and skips the ore lane.
    assert cells[-60,59][0] == 'small-electric-pole'
    tunnel(-64,60,-60,60,E)
    hand(-63,60,W)
    col(-62,60,60,S)
    row(61,-62,-62,W)
    hand(-60,61,W,'long-handed-inserter')
    col(-58,61,61)
    row(60,-59,-29)
    col(-28,60,60,S)
    row(61,-28,-3)
    # The old belt split routes west iron to gears and boards independently.
    assert cells[8,57][:2] == ('splitter',E)
    row(57,9,9)
    col(9,39,56)
    for y in (39,38):
        hand(8,y,E)
    hand(3,33,S)
    hand(2,29,S)
    row(28,2,24)
    assert cells[4,31][2] == 'iron-gear-wheel'
    row(35,4,16)
    assert cells[10,57][:2] == ('transport-belt',S)  # turned north by NEW
    col(10,39,56)
    row(38,9,10)
    col(11,38,38)
    hand(11,36,S,'long-handed-inserter')
    col(11,34,34)
    hand(11,33,S)
    assert cells[12,31][2] == 'electronic-circuit'
    hand(12,33,N)
    row(34,12,13)
    col(14,33,34)
    row(32,14,14)
    col(15,30,32)
    row(29,15,20)
    hand(20,30,N)
    row(37,11,14)
    assert cells[15,36][:2] == cells[15,37][:2] == ('splitter',E)
    row(37,16,16)
    col(17,37,37)
    tunnel(17,36,17,31,N)
    hand(18,31,W)
    assert cells[20,32][2] == 'inserter'
    hand(19,34,N)
    col(19,35,36,S)
    row(37,19,20)
    col(21,37,38,S)
    row(39,20,21,W)
    col(17,40,60)
    row(39,17,18)
    col(19,39,50,S)
    for y in (41,44,47,50):
        hand(20,y,W)
        assert cells[22,y][2] == 'logistic-science-pack'
        hand(24,y,W)
    # Green joins red on the northbound line at (25,22).
    col(25,38,50)
    row(37,25,25)
    col(26,33,37)
    tunnel(26,32,26,27,N)
    col(26,23,26)
    row(22,26,26,W)
    row(22,5,24)
    col(25,6,22)
    row(5,19,25,W)
    col(18,5,5)
    tunnel(18,4,18,0,N)
    row(-1,18,18,W)
    tunnel(17,-1,14,-1,W)
    row(-1,12,13,W)
    for y,d,laby in [(-2,S,-4),(0,N,2)]:
        hand(12,y,d)
        for x in range(12,45,4):
            assert cells[x,laby][0] == 'lab'
            if x < 44:
                assert cells[x+2,laby][0].endswith('inserter') and cells[x+2,laby][1] == W
    print('Verified 19 belts and 1 long arm, four green machines, mixed red/green route and both lab rows.')


def check_green_supply(plan, cat):
    """Run the actual plan condition against production and stock boundaries."""
    from fk.planner.conditions import Look, holds, parse_cond
    orders=plan.split('on greenSupply repeat 180s when ')[1].split(']')[0]
    condition, body=orders.split(' do [')
    tokens=condition.replace('(', ' ( ').replace(')', ' ) ').split()
    gate,n=parse_cond(tokens)
    assert n==len(tokens)
    assert cat.recipe('logistic-science-pack')['ingredients'][1]['name']=='inserter'
    assert body.splitlines()[1:]==[f'  carry inserter 5 in @22,{y} --slot 1' for y in (41,44,47,50)]
    def need(t, made, arms, packs, stock):
        return holds(gate,Look(tick=t*3600,stock={'inserter':stock},
            made={'inserter':made,'logistic-science-pack':1600+packs},
            earlier=(((t-1)*3600,{'inserter':made-arms,'logistic-science-pack':1600}),)))[0]
    assert need(115,2163,20,7,24) and need(115,2000,0,8,64)
    assert not need(115,2163,20,7,23)
    assert not need(115,2162,20,7,24) and not need(115,2163,19,7,24)
    assert not need(115,2163,20,8,24) and not need(149,2163,20,7,64)
    print('Four batches of five inserters verified, including the production and expiry limits.')


if __name__ == '__main__':
    cat = Catalog.load()
    check_green_supply(Path('kilnway-open.plan').read_text(),cat)
    stamp = compile_site(cat,False,NAME)
    for file in ('kilnway-open.plan','kilnway.plan'):
        print(file)
        check(Path(file).read_text(),cat,stamp)
