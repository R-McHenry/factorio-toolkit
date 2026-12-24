"""python snapd.py FOLDER MINUTES: plays on from the state the planner holds and lists the crafts per minute by recipe and place"""
import subprocess,sys,collections
F=sys.argv[1]; m=float(sys.argv[2]) if len(sys.argv)>2 else 2
def look(): 
    r=subprocess.run([sys.executable,'-m','fk','game','--sim','--folder',F,'--file','snap.lua'],capture_output=True,text=True).stdout.split()
    return int(r[0]),{x.split(':')[0]:x.split(':')[1:] for x in r[1:]}
t0,a=look()
subprocess.run([sys.executable,'-m','fk','sim','run',f'{int(m*60)}s','--folder',F],capture_output=True,text=True)
t1,b=look(); d=(t1-t0)/3600; print('minutes',round(d,2))
g=collections.defaultdict(list)
for u,(n,x,y,c) in b.items():
    if u in a and a[u][0]==n: 
        k=(int(c)-int(a[u][3]))/d if d else 0
        g[n].append((k,x,y))
for n,l in sorted(g.items(),key=lambda t:-sum(k for k,_,_ in t[1])): print(f"{n:28s} {sum(k for k,_,_ in l):7.0f}/min  "+' '.join(f'{x},{y}={k:.0f}' for k,x,y in sorted(l,reverse=True)[:9]))
