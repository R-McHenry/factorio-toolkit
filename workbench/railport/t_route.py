import time, random, math
from fk.rail.route import *
from fk.rail.track import *
def show(n,f):
    t=time.time()
    try: r=f(); print(f'{n}: {len(r.pieces[0])} pieces, {sum(p.length for p in r.pieces[0]):.0f} tiles, looked at {r.looked}, {time.time()-t:.2f} s')
    except NoRoute as e: print(n,'no route:',e,f'{time.time()-t:.2f} s'); return
    return r
a=(1,0,0)
show('straight on 40',lambda: route(a,(1,-40,0),frozenset()))
show('shift 2 right',lambda: route(a,(3,-40,0),frozenset()))
show('quarter turn',lambda: route(a,(60,-59,4),frozenset()))
show('turn back',lambda: route(a,(31,0,8),frozenset()))
show('single far',lambda: route(a,(201,-160,0),frozenset()))
P=((1,0,0),(-3,0,0))
show('pair straight',lambda: route(P,((1,-40,0),(-3,-40,0)),frozenset()))
show('pair quarter',lambda: route(P,((60,-59,4),(60,-63,4)),frozenset()))
show('pair far',lambda: route(P,((201,-160,0),(197,-160,0)),frozenset()))
show('pair turn back',lambda: route(P,((41,0,8),(45,0,8)),frozenset()))
r=random.Random(3); B=set()
for _ in range(70):
    x,y,w,h=r.randint(-20,190),r.randint(-150,-12),r.randint(3,16),r.randint(3,16); B|={(i,j) for i in range(x,x+w) for j in range(y,y+h)}
B=frozenset(B)
show('single, obstacles',lambda: route(a,(201,-160,0),B)); show('pair, obstacles',lambda: route(P,((201,-160,0),(197,-160,0)),B))
show('walled in',lambda: route(a,(201,-160,0),frozenset((x,y) for x in range(-9,12) for y in range(-12,12) if max(abs(x-1),abs(y))>8)))
