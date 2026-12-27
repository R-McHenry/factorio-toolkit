"""The outcome of one bench fight: python3.12 keystone/bench/vulc_worm_sum.py RECORD.jsonl"""
import sys, re, json
def lines(o):
    if isinstance(o, dict):
        if 'lines' in o: yield from (o['lines'] if isinstance(o['lines'], list) else [o['lines']])
        else:
            for v in o.values(): yield from lines(v)
    elif isinstance(o, list):
        for v in o: yield from lines(v)
L = [x for l in open(sys.argv[1]) for x in lines(json.loads(l)) if x]
put=L[0] if L[0].startswith('put') else [l for l in L if l.startswith('put')][0]
rows=[]
MINES=[]
for l in L:
    m=re.match(r't=(\d+) head (-?\d+),(-?\d+) hp (\d+) turrets (\d+) mags (\d+) others (\d+) ghosts (\d+)',l)
    if m: rows.append(tuple(map(int,m.groups())))
    mm=re.search(r" mines (\d+)$",l)
    if mm: MINES.append(int(mm.group(1)))
    m=re.match(r't=(\d+) DEAD turrets (\d+) mags (\d+) others (\d+) ghosts (\d+)',l)
    if m: t,n,r,o,g=map(int,m.groups()); rows.append((t,None,None,0,n,r,o,g))
N=int(put.split()[1])
first=next((x for x in rows if x[4]==N and False),None)
placed=[x for x in rows if x[4]>0 or x[3]==0]
start=None
for a in rows:
    if a[3]<30000 or (a[4]<N and a[4]>0) : start=a; break
if not start: print('no contact',put, rows[-1]); sys.exit()
mags0=max(x[5] for x in rows)
dead=next((x for x in rows if x[3]==0 and x[1] is None),None)
low=min(rows,key=lambda x:x[3])
end=dead or low
after=[x for x in rows if x[0]>=end[0]]
print(f"{put.split(';')[0][:22]:22s} contact t={start[0]/3600:.2f}m head {start[1]},{start[2]} | {'KILLED' if dead else 'not killed, low hp %d'%low[3]} after {(end[0]-start[0])/60:.0f}s | turrets left {end[4]} lost {N-end[4]} | mags used+lost {mags0-end[5]} (left {end[5]} of {mags0}) | other pieces lost {(start[6]-start[7])-(rows[-1][6]-rows[-1][7])}; turrets at end {rows[-1][4]}" + (f"; mines used {max(MINES)-MINES[-1]} of {max(MINES)}" if MINES and max(MINES) else ""))
