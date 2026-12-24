"""The cheap walls under harder sieges, robots mending: ten waves of 200, with 45 seconds and with 5 between them. siege2.py STAGE"""
import sys
from bench import *
from designs import design
from siege import siege
f, g, l = (lambda p: ("flame", p)), (lambda p: ("gun", p)), (lambda p: ("laser", p))
D = [design("none", 0, (f(16), g(8)), mines=8), design("none", 0, (f(8), g(8)), mines=4), design("solid:2", 6, (f(8), g(4))), design("solid:2", 6, (f(8), l(4)))]
if __name__ == "__main__":
    for st in sys.argv[1:]:
        jobs = [(d, st, 200, 10, True, s, rest) for d in D for rest in (45, 5) for s in (1, 2)]
        with ProcessPoolExecutor(4) as ex:
            for r in ex.map(siege, jobs):
                save([r], "siege2"); w = r["waves"][-1]
                print(f"{r['stage']:7}{r['name']:30} rest {r['rest']:3} seed {r['seed']}: stood {r['stood']}/10 gone {w['gone']} used {({k: v for k, v in dict(w['used'] or {}).items() if v})} rounds {w['mags']}", flush=True)
