"""No game: the families keep their promises, and `fit` finds the size of any gap or says why not."""
import random, time
from beltfam import *
t = time.time()
for F, fs in FAMILIES.items(): print(f'{F:8}', ', '.join(f'{f.name.split(" ", 1)[1]} {f.prove(5)}' for f in fs), 'sizes built, every port where reach said')
rnd = random.Random(1); n = 0
for F, fs in FAMILIES.items():                              # build at a random size, put it in the world at random, ask for it back
    for f in fs:
        for _ in range(60):
            z = {k: rnd.randint(s.lo, s.lo + 40) for k, s in f.sizes.items()}
            if 'before' in z and 'by' in z: z['before'] = 0
            m = f(**z).moved(rnd.randrange(4), rnd.randint(-99, 99), rnd.randint(-99, 99)); p, q = pose(m, 'i'), pose(m, 'o')
            assert f.fit((p[0], (p[1] + 2) % 4), (q[0], (q[1] + 2) % 4)) == z; n += 1
print(n, 'random gaps in random places: the size asked for came back every time')
def no(what, f):
    try: f()
    except (ParamError, MateError) as e: print(' refused', what, '->', e); return
    raise SystemExit('ALLOWED ' + what)
S = FAMILIES['bus4'][0]
no('length 0', lambda: S(length=0)); no('a size it has not', lambda: S(width=3))
N_ = Net().add('a', S(length=4)).add('b', S(length=4), 0, 20, 2)
no('two tiles out of line, with four lanes to move', lambda: join(N_, 'a.o', 'b.i'))
N_ = Net().add('a', S(length=4)).add('b', S(length=4), 0, 20, 9); print('nine over:', join(N_, 'a.o', 'b.i'), N_.kisses())
print(f'{time.time() - t:.1f}s')
