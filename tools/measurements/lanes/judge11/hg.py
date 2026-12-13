"""Route and judge a corpus entry; print the judge rows; optionally save the layout and measure.

python hg.py NAME [measure]
"""
import sys

sys.path.insert(0, r"C:\fk")
from fk import api  # noqa: E402
from fk.corpus import entry as E  # noqa: E402
from fk.corpus.run import route_rounds  # noqa: E402
from fk.layout import text as ltext  # noqa: E402

name = sys.argv[1]
e = {x.name: x for x in E.entries(r"C:\fk\corpus")}[name]
api.force(research=e.research if hasattr(e, "research") and e.research else "none")
design = api.elaborate(e.source)
table = api.asks(design)
rnd, routed, judged = route_rounds(design, table, api.standing_layout(design, None))
print("round", rnd)
for r in judged.rows:
    print(f"{r.port:<20} {r.role:<9} asked {r.asked if hasattr(r, 'asked') else ''} got {r.got}")
for line in judged.lines[:40]:
    print(line)
out = rf"C:\Users\Admin\AppData\Local\Temp\claude\s\304656805346\scratchpad\judge11\{name}.fkp"
try:
    from fk.facts.catalog import Catalog; ltext.save(routed.layout, out, Catalog.load())
except Exception as exc:  # noqa: BLE001
    print("save:", exc)
if len(sys.argv) > 2:
    m = api.measure(design, routed.layout, table)
    for line in m.lines:
        print(line)
