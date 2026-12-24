import build
from build import *
v0=3.6
def show(C, secs):
    R = run(C, secs, 1)
    for c in C:
        r = rate(R[c['name']], c['M']); sp = v0*(1+c.get('speed',0)); d = c['D']-3.5
        print(f"{c['name']:16} M {c['M']:5} {r[0]} a second, {c['N']/r[0] if r[0] else 0:6.1f} robot-seconds a thing; there and back {2*d/sp:5.1f} s; waiting to charge at the most {r[2]}, all in {r[1]}", flush=True)
import sys
if sys.argv[1]=='speed': show([dict(name=f'v{int(100*s)}d{D}s{st}', N=20, D=D, M=300, speed=s, storage=st) for s in (0.35, 0.75, 1.2, 2.4) for D in (20, 45) for st in (0,)] + [dict(name=f'st{st}', N=20, D=45, M=300, speed=0.35, storage=st) for st in (1, 3)], 400)
if sys.argv[1]=='charge': show([dict(name=f'c{N}p{p}v{int(100*s)}', N=N, D=31, M=1900, speed=s, ports=p) for N,p,s in ((50,1,0.35),(100,1,0.35),(200,1,0.35),(100,2,0.35),(200,4,0.35),(50,1,1.2),(100,1,1.2),(200,2,1.2),(200,4,1.2))], 900)
