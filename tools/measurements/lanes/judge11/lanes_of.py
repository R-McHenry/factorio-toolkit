"""Print the judge's together-flow through lane and inserter nodes of a routed corpus entry."""
import sys

sys.path.insert(0, r"C:\fk")
from fk import api  # noqa: E402
from fk.corpus import entry as E  # noqa: E402
from fk.corpus.run import route_rounds  # noqa: E402
from fk.judge import carriers as C, flat as F, lanes as L, flow as FL  # noqa: E402
from fk.facts.catalog import Catalog  # noqa: E402

name = sys.argv[1]
e = {x.name: x for x in E.entries(r"C:\fk\corpus")}[name]
api.force(research=e.research or "none")
design = api.elaborate(e.source)
table = api.asks(design)
rnd, routed, judged = route_rounds(design, table, api.standing_layout(design, None))
cat = Catalog.load()
flat = F.flatten(design, routed.layout, table)
g = C.graph(flat.layout, cat)
lg = L.build(g, cat, flat)
for fn in flat.nets:
    ends = FL._ends(lg, fn)
    ok = L.usable(lg, fn.net)
    fl = FL._together(lg, ok, ends, {})
    print("net", fn.net, "total", fl.value)
    for nid, v in sorted(fl.through.items(), key=lambda kv: str(kv[0])):
        n = lg.nodes[nid]
        if n.kind in ("lane", "inserter") and v > 1e-6:
            gn = g.nodes.get(n.key)
            print(f"  {n.kind:<8} {n.key:<16} {n.lane:<2} {str(gn.cell if gn else ''):<10} "
                  f"cap {min(n.cap, 99):6.3f} flow {v:6.3f}")
