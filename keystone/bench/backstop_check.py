"""The two pieces alone, compiled and judged: python3.12 keystone/bench/backstop_check.py"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
force(research="logistics-2")
os.makedirs(os.path.join(ROOT, ".game", "bstop", "mod"), exist_ok=True)
src = os.path.join(ROOT, ".game", "bstop", "mod", "check.fk")
far = int(sys.argv[1]) if len(sys.argv) > 1 else 10         # how far the gate stands from the sensor
open(src, "w").write(('''import BackstopSensor, BackstopGate from "../../../keystone/blocks/backstop.fk"
end = BackstopSensor<item=iron-plate> @(0, 0, rot 2)
feed = BackstopGate<item=iron-plate> @(-10, -6)
wire bs red: end.read -> feed.gate
port a: in iron-plate @(4, 0, e) rate=30/s
port b: out iron-plate @(-6, 0, w) rate=30/s
port c: in iron-ore @(-14, -6, w) rate=30/s
port d: out iron-ore @(-6, -6, e) rate=30/s
net n0: a -> end.i
net n1: end.o -> b
net f0: c -> feed.i
net f1: feed.o -> d
''').replace("(-10,", f"({-far},").replace("(-14,", f"({-far - 4},").replace("(-6, -6, e)", f"({4 - far}, -6, e)"))
d = elaborate(src); t = asks(d)
r = route(d, standing_layout(d), t, options=Options(effort=Scoped(default=Effort(lanes=True, ground=True, tier="fast-transport-belt")))); j = judge(d, r.layout, t, routed=r)
w = place_wires(d, r.layout)
for x in (*d.findings, *j.findings, *w.findings):
    print("  ", "warn" if x.warning else "ERR", x.code, x.where, x.msg[:300])
print(sum(1 for e in w.layout.entities.values() if "electric-pole" in e.name), "poles carry the wire over", far)
print("complete" if j.verdict.complete else j.verdict, len(w.layout.entities), "pieces")
write_layout(w.layout, os.path.join(ROOT, ".game", "bstop", "mod", "check.fkp"))
