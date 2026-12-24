"""Hierarchical routing from a make script (B9, S2, J7; the recipe pass 44 left in a test).

Route each distinct module kind once, alone in its own frame (``route_module``); paste its
routes at every copy of it, at the copy's place and turn (``place_routes``); then route the top
level, which keeps the pasted pieces as standing and ends its outer legs at the modules' ports.
Uses only ``fk.api`` (B18).

    from scripts.hierarchy import route_hierarchy
    h = route_hierarchy("factory.fk", options=opts)
    judge(h.design, h.routed.layout, h.table, routed=h.routed, options=opts)

Which copies are routed alone: by default every module instance that owns nets and stands in
no other such instance (the outermost modules with routing of their own); ``kinds`` names the
module kinds instead. Copies with the same kind and the same parameters share one route.
"""
from __future__ import annotations

import dataclasses
import os
import sys

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fk.api import Obstacles, Options, asks, elaborate, place_routes, plan_routes, route, route_module, standing_layout

from scripts._common import is_piece, params_dict


@dataclasses.dataclass(frozen=True)
class Hierarchy:
    design: object
    table: object
    routed: object
    #: {(kind, params repr): the module's Routed, alone}
    alone: dict
    #: {copy path: (kind, params repr)}
    copies: dict
    pasted: int = 0


def copies_to_route(design, kinds=None) -> dict:
    """{copy path: (kind, params)} of the module instances routed alone: those of ``kinds``, or
    the outermost module instances that own nets."""
    owns = {n.scope for n in design.nets.values() if n.scope}
    out = {}
    for p, i in sorted(design.instances.items()):
        if i.kind != "module":
            continue
        if kinds is not None:
            if i.of in kinds:
                out[p] = (i.of, i.params)
            continue
        if p not in owns:
            continue
        up = p.split("/")
        if any("/".join(up[:k]) in out for k in range(1, len(up))):
            continue                                # inside a copy already routed alone
        out[p] = (i.of, i.params)
    return out


def route_hierarchy(source, *, options: Options = Options(), kinds=None, committed=None,
                    params=None, module=None, stop=None) -> Hierarchy:
    """The ten-line recipe: route each distinct module kind alone, place at each copy, route the
    top (B9), which keeps what was placed (a plan, S2). ``committed``: a layout routed before (S2)
    the top level starts from. ``module``: the module kind of ``source`` that is the top level.
    The cells ``options`` keep off are the top level's, so a module routed alone has none."""
    # TEST: B9 tests/test_router_p44_hierarchy.py the verdict agrees with the flat route and every
    #       inside piece of every copy is the pasted one
    d = elaborate(source, params, module=module) if module else elaborate(source, params)
    t = asks(d)
    copies = copies_to_route(d, kinds)
    alone, base = {}, standing_layout(d, committed)
    inner = dataclasses.replace(options, keep_off=frozenset(), obstacles=Obstacles())
    before = sum(1 for k in base.entities if is_piece(k))
    for path, (kind, ps) in copies.items():
        key = (kind, repr(ps))
        if key not in alone:
            alone[key] = route_module(source, kind, params_dict(ps), options=inner, stop=stop)
        base = place_routes(base, alone[key].layout, d, path)
    pasted = sum(1 for k in base.entities if is_piece(k)) - before
    r = route(d, base, t, options=options, plan=plan_routes(d, base, t, options=options), stop=stop)
    return Hierarchy(d, t, r, alone, {p: (k, repr(ps)) for p, (k, ps) in copies.items()}, pasted)


def _example():
    import time
    from fk.api import force, judge
    from scripts._common import EXPRESS, corpus
    force("none")
    src = corpus("bay-redbay")                      # one module RedChain, two copies
    t0 = time.time()
    h = route_hierarchy(src, options=EXPRESS)
    j = judge(h.design, h.routed.layout, h.table, routed=h.routed, options=EXPRESS)
    print(f"by hierarchy: {len(h.alone)} kind(s) routed alone for {len(h.copies)} copies "
          f"({', '.join(sorted(h.copies))}), {h.pasted} pieces pasted; "
          f"{'complete' if j.verdict.complete else 'not complete'} {j.verdict}, "
          f"{len(h.routed.layout.entities)} entities, {time.time() - t0:.1f}s")
    t0 = time.time()
    r = route(h.design, standing_layout(h.design, None), h.table, options=EXPRESS)
    jf = judge(h.design, r.layout, h.table, routed=r, options=EXPRESS)
    print(f"flat:         {'complete' if jf.verdict.complete else 'not complete'} {jf.verdict}, "
          f"{len(r.layout.entities)} entities, {time.time() - t0:.1f}s")


if __name__ == "__main__":
    _example()
