"""Families read straight from `.fk` modules: the box and the ports are formulas there, so the file already says
where a port lands at any size. `family` reads that off by elaborating the module; nothing is routed."""
import os, tempfile
from param import *
from fk.design import elaborate
from fk.facts.catalog import Catalog
_cat = []
def ports(file, module, sizes):
    """{port: pose} of a module at these sizes, about its own origin."""
    if not _cat: _cat.append(Catalog.load())
    src = f'import {module} from "{os.path.basename(file)}"\nm = {module}<{", ".join(f"{k}={v}" for k, v in sizes.items())}> @(0, 0)\n'
    with tempfile.NamedTemporaryFile('w', suffix='.fk', dir=os.path.dirname(os.path.abspath(file)), delete=False) as f: f.write(src)
    try: d = elaborate(f.name, None, catalog=_cat[0])
    finally: os.unlink(f.name)
    bad = [x for x in d.findings if 'reach' in str(x) or 'boundary' in str(x)]
    if bad: raise ParamError(f'{module} at {sizes}: {str(bad[0])[:200]}')
    out = {}
    for p in d.ports.values():
        if p.instance == 'm' and p.edge is not None:
            (x, y), side = edge(p.edge, d.root); o = V[side]; out[p.name] = ((2 * x + 1 + o[0], 2 * y + 1 + o[1]), side)
    return out
def edge(e, node): (x, y), side = e.in_(node).at(node); return (x, y), 'nesw'.index(side)
def family(file, module, near, far, **spans): return Family(module, spans, lambda **z: ports(file, module, z), near, far, lambda m, n: m[n])
