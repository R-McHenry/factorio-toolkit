"""Rail families: proved at many sizes, then two stations put down anywhere and joined by one fitted module, in the
game: a train is asked for a path each way, and the game's blocks are held against the model's."""
import random, sys
from railfam import *
for d in (False, True): print(', '.join(f'{f.name} {f.prove(5)}' for f in families(d)), 'sizes built')
def pair(double, turn, dx, dy):
    N = kit.Net()
    if double: N.add('a', kit.split()).mate('a.W', 'A', kit.stub('A'), 'P').add('b', kit.split(), turn, dx, dy).mate('b.W', 'B', kit.stub('B'), 'P'); r = join(N, 'a.E', 'b.E', wait=True)
    else: N.add('A', kit.stub('A'), 2).add('B', kit.stub('B'), turn, dx, dy); r = join(N, 'A.P', 'B.P')
    return N, r
cases = [(False, 0, 60, -2), (False, 1, 90, 40), (False, 3, 70, -90), (True, 2, 120, 6), (True, 3, 80, 70), (True, 1, 100, -60)]
nets = []
for c in cases:
    try: nets.append((c, *pair(*c)))
    except (ParamError, kit.KitError) as e: print('   no fit', c, '->', str(e)[:230])
for c, N, r in nets: T = N.finish(); print(c, r, 'open', N.open); assert not N.open
def no(c):
    try: pair(*c)
    except ParamError as e: print(' refused', c, '->', str(e)[:200]); return
    sys.exit('ALLOWED')
no((False, 0, 61, -2)); no((False, 0, 60, 4))
if '--game' in sys.argv:
    import game, model; game.FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gamefolder')
    game.clear()
    for i, (c, N, r) in enumerate(nets):
        T = N.finish(); G = model.Graph(T); b = game.build(T, f'f{i}#'); a = game.agree(G, f'f{i}#'); P = game.paths(T, G, f'p{i}#')
        print(c, 'laid', b, '; blocks same as model:', a[2], '; game finds a path both ways:', len(P) == 2)
