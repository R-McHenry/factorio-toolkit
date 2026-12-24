"""python3.12 final.py scan FILE NAME:TRAINS,TRAINS ...   traffic seeds 1, 2: which number of trains is best?
python3.12 final.py final NAME:TRAINS ...        seeds 11, 12, 13; rows go to results.json
python3.12 final.py long NAME:TRAINS,TRAINS ...  one run of 30 game minutes each (seed 21), rows go to results/long.json"""
import sys, arms, designs, json, os, shutil
what, *a = sys.argv[1:]; file = a.pop(0) if what == 'scan' else {'final': 'final', 'long': 'long'}[what]
rows = []
for q in a:
    n, t = q.rsplit(':', 1); S, T, ex = designs.get(n)
    ex = dict(ex, design=n); seeds = {'scan': (1, 2), 'final': (11, 12, 13), 'long': (21,)}[what]
    g = arms.grid(S, {n: T}, tuple(map(int, t.split(','))), seeds, {n: ex})
    if what == 'long': rows += g
    else: arms.go(file, g, batch=6 if len(S.sites) > 40 else 12)
if rows: arms.go(file, rows, batch=10, minutes=30, every=2)
