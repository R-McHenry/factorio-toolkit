"""python lab/plot.py X0,Y0,X1,Y1,STEP: the ground as the files lay it, a letter a cell: where a new rib has room"""
import sys,re
sys.path.insert(0,"C:/fk/spine")
from base import *
plan=open(os.path.join(HERE,"spine.plan"),encoding="utf8").read(); occ={}
x0,y0,x1,y1,s=map(int,sys.argv[1].split(","))
for m in re.finditer(r"^[^#\n]*paste out/([\w.]+\.fkp) @0,0(?: ghosts)?(.*)$",plan,re.M):
    if " on " in m[2].split("#")[0] or m[1].startswith("mods_"): continue
    l=read_layout(os.path.join(OUT,m[1]))
    for k,e in l.entities.items():
        for c in l.cells(CAT,e): occ[tuple(c)]=m[1][0]
print("      "+"".join(str((x//10)%10) if ((x-x0)//s)%5==0 else " " for x in range(x0,x1,s)))
for y in range(y0,y1,s):
    print(f"{y:5d} "+"".join(next((occ[(x+i,y+j)] for i in range(s) for j in range(s) if (x+i,y+j) in occ),".") for x in range(x0,x1,s)))
