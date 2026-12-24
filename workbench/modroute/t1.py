import random, sys, time
from modroute import *
BUS = Pieces([('bus.fk', 'Straight', {'length': 1}, 'length'), ('bus.fk', 'Right', {}, None), ('bus.fk', 'Left', {}, None)])
for m in BUS.moves: print(m.piece.module, m.fin, '->', m.fout, (m.dx, m.dy, m.dk), 'cost', m.cost)
r = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 1); rocks = []
while len(rocks) < 26:
    x, y, w, h = r.randint(8, 92), r.randint(-34, 34), r.randint(4, 14), r.randint(4, 14)
    if not (x + w > 84 and abs(y) < 30 and False): rocks.append((x, y, w, h))
gx, gy = 104, r.randint(-24, 24); rocks = [q for q in rocks if not (q[0] + q[2] > gx - 9 and q[1] < gy + 9 and q[1] + q[3] > gy - 6)]
B = {(i, j) for x, y, w, h in rocks for i in range(x, x + w) for j in range(y, y + h)}
base = 'import Straight, Right, Left from "bus.fk"\nmodule Rock<w=2, h=2> box (0, 0) ($w - 1, $h - 1) {\n  l = Literal<file="wall.ent"> @(0, 0)\n}\nbox (-10, -60) (130, 60)\n'
base += f'from_ = Straight<length=4> @(0, 0)\ngoal = Straight<length=4> @({gx}, {gy})\n' + ''.join(f'k{i} = Rock<w={w}, h={h}> @({x}, {y})\n' for i, (x, y, w, h) in enumerate(rocks))
open('wall.ent', 'w').write('stone-wall 0,0\n'); open('ends.fk', 'w').write(base); d = elaborate('ends.fk')
s, g = open_face(d, 'from_', 'o'), open_face(d, 'goal', 'i'); t = time.time()
chain, _, looked = search(BUS, s[0], s[2], {g[1]: ('goal', g[2])}, B); print(f'{len(chain)} pieces, looked at {looked}, {time.time() - t:.2f} s')
src = source(chain, 'from_.o', 'goal.i'); print(src); open('bus_routed.fk', 'w').write(base + src)
