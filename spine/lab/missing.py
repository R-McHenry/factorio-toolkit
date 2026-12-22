"""python lab/missing.py SURFACE FILE...: entities of a layout that do not stand on the bench, with what lies there"""
import sys, os, subprocess, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import *
q = []
for f in sys.argv[2:]:
    l = read_layout(os.path.join(OUT, f + ".fkp"))
    q += [(e.name, *l.xy(e)) for e in l.entities.values()]
lua = "local s=game.surfaces['%s'] for _,q in ipairs{%s} do local p={q[2]+0.4,q[3]+0.4} if not s.find_entities_filtered{name=q[1],position=p,radius=0.9}[1] then local o={} for _,e in pairs(s.find_entities_filtered{position=p,radius=1.2}) do o[#o+1]=e.name end rcon.print(q[1]..' '..q[2]..','..q[3]..' on '..s.get_tile(q[2],q[3]).name..' beside '..table.concat(o,' ')) end end" % (sys.argv[1], ",".join("{'%s',%d,%d}" % t for t in q))
p = os.path.join(os.environ["TEMP"], "missing.lua")
open(p, "w").write(lua)
print(subprocess.run([sys.executable, "-m", "fk", "game", "--file", p, "--sim", "--folder", r"C:\fk\.game\spine-lab"], capture_output=True, text=True, cwd=r"C:\fk").stdout)
