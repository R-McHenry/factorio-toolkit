import sys; sys.path.insert(0,"C:/fk/spine")
from base import *
pre,x0,y0,x1,y1=sys.argv[1],*map(int,sys.argv[2:6])
g={}; code={"heat-pipe":"h","pipe":"p","pipe-to-ground":"u","storage-tank":"t"}
for f in sorted(os.listdir(OUT)):
    if f.endswith(".fkp") and any(f.startswith(p) for p in pre.split(",")):
        l=read_layout(os.path.join(OUT,f))
        for e in l.entities.values():
            c=code.get(e.name) or ("b" if "belt" in e.name else "i" if "inserter" in e.name else "*" if "pole" in e.name or "substation" in e.name else "c" if "chest" in e.name else "=" if "splitter" in e.name else e.name[0].upper())
            for q in l.cells(CAT,e): g[tuple(q)]=c
for a in (100,10,1): print("      "+"".join(str(abs(x)//a%10) for x in range(x0,x1+1)))
for y in range(y0,y1+1): print(f"{y:5} "+"".join(g.get((x,y),".") for x in range(x0,x1+1)))
