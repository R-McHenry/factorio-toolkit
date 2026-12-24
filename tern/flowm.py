"""flowm.py x,y ...: items a minute through belt cells of the bench: unique ids over 40 looks, ten ticks apart"""
import subprocess,sys,collections
B='C:\\fk\\.game\\tern-bench'; cells=sys.argv[1:]; N=20
seen=collections.defaultdict(set)
def run(*a): return subprocess.run([sys.executable,'-m','fk',*a],capture_output=True,text=True).stdout
for i in range(N):
    for l in run('game','--sim','--folder',B,'--file','flowm.lua',*cells).splitlines():
        p=l.split()
        if p and ',' in p[0]: seen[p[0]]|=set(p[1:])
    run('sim','run','0.25s','--folder',B)
for c in cells:
    k=collections.Counter(u[-2:] for u in seen[c]); print(c,{a:round(b*3600/(15*N)) for a,b in k.items()})
