"""meas.py NAME FKP RESEARCH: the standard measure of a stored layout, as it stands."""
import os, sys, time
sys.path.insert(0, r"C:\fk")
os.environ.setdefault("FK_FACTORIO", r"C:\Program Files (x86)\Steam\steamapps\common\Factorio\bin\x64\factorio.exe")
from fk import api
from fk.oracle.oracle import adopt, top_ports
name, lay, research = sys.argv[1:4]
api.force(research=research)
d = api.elaborate(os.path.join(r"C:\fk\corpus", name, "design.fk")); t = api.asks(d)
t0 = time.time()
m = api.measure(d, adopt(d, api.read_layout(lay)), t, research=research)
top = top_ports(d)
for l in m.lines[:3]: print(l)
for r in m.rows:
    if r.port in top or "take" in r.port or "--all" in sys.argv: print(r.port, r.role, r.asked, r.got)
for f in m.findings: print("F", f.text())
print("steady", m.steady, "wall", round(time.time() - t0))
