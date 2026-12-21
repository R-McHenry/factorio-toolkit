"""Real Factorio stock test with no artificial withdrawals."""
from collections import Counter
import sys
from fk.api import Oracle,force,elaborate,asks,standing_layout,read_layout,Catalog
from midmall import build,ROWS
force(research='none')
feed='--feed' in sys.argv
if feed:sys.argv.remove('--feed')
d=elaborate('lab_kw_finish.fk' if feed else 'lab_sb_mid.fk')
t=asks(d)
assert not [f for f in (*d.findings,*t.findings) if not f.warning]
l=standing_layout(d)
def entities(layout,dx=0):
    for e in layout.entities.values():
        x,y=e.piece.xy(layout.node)
        yield (e.name,x+dx,y,e.piece.dir(layout.node) or 0,tuple(sorted(e.attrs)))
expected=Counter()
if feed:expected.update(entities(read_layout('sb_finish.fkp')))
for key in ['hall']+['_'+s.replace('-','_') for s in build()[1]]:
    expected.update(entities(read_layout('sb_mid'+key+'.fkp')))
expected.update(e for e in entities(read_layout('sb_launch.fkp')) if 252<=e[1]<=263 and e[2] in (50,55,66))
assert expected==Counter(entities(l,300))
products={}
for title,y,keys,items in ROWS:
    for i,(item,cap,*_) in enumerate(items):
        products[7+i*6,y]=(item,cap)
print(len(expected),'entities',len(products),'machines',len(set(v[0] for v in products.values())),'products',flush=True)
if '--check' in sys.argv:quit()
with Oracle(research='none') as o:
    # This lab includes real powered ports and needs the actual logistic stock signals.
    # Disable FK's empty-world steel-chest substitution for this paste only.
    from unittest.mock import patch
    with patch('fk.oracle.oracle.LOGISTIC_CHESTS',frozenset()):
        p=o.paste(l,design=d,table=t)
    for r in t.rows:
        if r.port.startswith('.'):o.supply(d,t,r.port,item=r.items[0],rate=15 if r.port=='.launchsteel' or (feed and r.port=='.feedB0') else 7.5,paste=p)
    for sec in map(int,sys.argv[1:]):
        o.advance(60*sec)
        seen=o.reading(None)
        origin=next(e.piece.xy(seen.layout.node) for e in seen.layout.entities.values() if dict(e.attrs).get('recipe')=='medium-electric-pole')

        levels={}
        plants={}
        for k,e in seen.layout.entities.items():
            x,y=e.piece.xy(seen.layout.node)
            x,y=x-origin[0]+4,y-origin[1]+30
            s=seen.seen[k]
            if (x,y) in products and e.name=='storage-chest':
                item,cap=products[x,y]
                n=sum(v[2] for v in s.holds if v[1]==item)
                levels[x,y]=n
            if e.name=='assembling-machine-2':plants[x,y]=(s.doing,s.holds)
        if feed:
            for pos in [(-16,41),(-13,41),(-8,49),(-6,41),(-3,41)]:
                print('local supplier',pos,plants.get(pos))
        assert len(levels)==len(products),Counter(e.name for e in seen.layout.entities.values())
        stock=Counter()
        for xy,n in levels.items():stock[products[xy][0]]+=n
        short={item:limit-stock[item] for item,limit in products.values() if stock[item]<limit}
        print('stock remaining to target',short,flush=True)
        print('stocked',sum(n>0 for n in levels.values()),'of',len(levels),flush=True)
        for title,y,keys,items in ROWS:
            print(title,' '.join(item+'='+str(levels.get((7+i*6,y))) for i,(item,*_) in enumerate(items)),flush=True)
        for (x,y),n in levels.items():
            if not n:print('empty',products[x,y][0],plants.get((x-3,y),plants.get((x+3,y))),flush=True)
