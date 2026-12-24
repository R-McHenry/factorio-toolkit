"""What fk knows about one design and its layout, as the bundle's four parts (V11).

``analyse`` runs the steps a make script runs (asks, judge, the rate plan) and reads what they
work on: the lane graph, what each net puts through each lane, the areas of the covers. An
entity is named by its place in ``entities``, the layout's own order, and every position is the
layout's own; ``stand`` turns both into a map's: its rows, and the cells the layout was pasted on.
"""
from __future__ import annotations

import os

from ..layout import made
from .tables import HERE, Place, Words, num

__all__ = ["analyse", "plain", "stand", "entities_of"]


def _short_names(paths) -> dict:
    """{path: the name the page shows}: the file's own name, with folders where two share one."""
    paths = sorted({os.path.normpath(p) for p in paths if p})
    out, by = {}, {}
    for p in paths:
        by.setdefault(os.path.basename(p), []).append(p)
    for name, mine in by.items():
        if len(mine) == 1:
            out[mine[0]] = name
            continue
        parts = [p.replace("\\", "/").split("/") for p in mine]
        n = 2
        while len({"/".join(q[-n:]) for q in parts}) < len(mine) and n < 20:
            n += 1
        out.update({p: "/".join(q[-n:]) for p, q in zip(mine, parts)})
    return out


def texts_of(paths) -> dict:
    """{path: text} of the files that can be read."""
    out = {}
    for p in paths:
        try:
            with open(p, encoding="utf-8") as f:
                out[os.path.normpath(p)] = f.read()
        except (OSError, UnicodeDecodeError):
            pass
    return out


def entities_of(layout, catalog) -> list:
    """``[key, name, x, y, d, box, net, attrs]`` for every entity, in the layout's order."""
    out = []
    for k, e in layout.entities.items():
        x, y = layout.xy(e)
        d = layout.dir(e)
        box = catalog.box(e.name, (x, y), d) if catalog.has_entity(e.name) else (x, y, x, y)
        attrs = dict(e.attrs)
        net = attrs.pop("net", None)
        out.append([k, e.name, x, y, -1 if d is None else d, list(box), net, attrs or None])
    return out


def _entity_of(where: str, at: dict) -> int:
    """The entity a finding's ``where`` names, by its key; -1 for a net, an instance or a cell."""
    return at.get(where, at.get(where.rpartition(".")[0], -1))


def _found(f, at: dict) -> dict:
    return {"code": f.code, "where": f.where, "msg": f.msg, "line": f.line,
            "file": os.path.basename(str(f.file)) if f.file else "", "step": f.step, "cls": f.cls,
            "advice": f.advice, "warning": f.warning, "row": _entity_of(str(f.where), at)}


def _box_of(r):
    """The box an instance's area takes in the layout; None where it states none."""
    if r is None or not r.area:
        return None
    spot = Place(r.x, r.y, r.rot)
    if isinstance(r.area[0], int):
        return spot.box(r.area)
    cells = [spot.cell(x, y) for x, y in r.area]
    return [min(c[0] for c in cells), min(c[1] for c in cells),
            max(c[0] for c in cells), max(c[1] for c in cells)]


def _wires(layout, at: dict) -> list:
    ends = ((_end(w.a, at), _end(w.b, at), w) for w in layout.wires)
    return [[at[a], at[b], w.colour, w.net] for a, b, w in ends if a and b]


def _top(d):
    """The file the top level is written in: the one the design is named after."""
    paths = [os.path.normpath(p) for p, _sha in d.files]
    came = made.of(d.root)
    if came is not None and os.path.normpath(came.source) in paths:
        return os.path.normpath(came.source)
    return next((p for p in paths if os.path.splitext(os.path.basename(p))[0] == d.name),
                paths[0] if paths else None)


def _left_out(d, layout, catalog) -> list:
    """What the design places and the layout does not have: pieces a script took out of a layout
    after its design was read (a drill with too little ore under it), left to a later layout, or
    left to another design's that has them there."""
    return [{"key": k, "name": name, "at": [x, y], "box": box, "d": way}
            for k, name, x, y, way, box, _net, _attrs in entities_of(d.layout, catalog)
            if k not in layout.entities]


def _design(d, layout, at: dict, left_out: list) -> dict:
    top = _top(d)
    paths = {i.path: os.path.normpath(str(i.file)) if i.file else top
             for i in d.instances.values()}
    literals = _literals(d, paths, top)
    names = _short_names([*(p for p, _sha in d.files), *(p for p in paths.values() if p),
                          *literals.values()])
    texts = texts_of(names)
    body = {p: names.get(f) for p, f in paths.items()}
    home = names.get(top)
    inst = {p: n for n, p in enumerate(d.instances)}
    port = {p: n for n, p in enumerate(d.ports)}
    out_of = {e["key"]: n for n, e in enumerate(left_out)}

    def port_row(path, p):
        spot = d.resolved(path)
        cells = edge = None
        if spot is not None and p.kind == "edge":
            (x, y), side = spot.at(d.root)
            edge = [x, y, side]
        elif spot is not None:
            cells = sorted([x, y] for x, y in spot.cells(d.root))
        row = {"path": path, "inst": inst.get(p.instance, -1), "kind": p.kind, "way": p.way,
               "items": p.items, "rate": num(p.rate), "machine": at.get(p.machine, -1),
               "side": p.side, "lane": p.lane, "cells": cells, "edge": edge,
               "written": [body.get(p.instance, home), p.line]}
        if p.machine in out_of:
            row["left_out"] = out_of[p.machine]
        return row

    instances = []
    for p, i in d.instances.items():
        row = {"path": p, "kind": i.kind, "of": i.of, "parent": inst.get(i.parent, -1),
               "params": {k: str(v) for k, v in i.params}, "box": _box_of(layout.insts.get(p)),
               # an instance is written in the file of the module it stands in
               "written": [body.get(i.parent, home), i.line], "body": body[p]}
        if p in literals:
            row["entities"] = names[literals[p]]
        instances.append(row)
    return {
        "files": {names[p]: t for p, t in texts.items()}, "top": home,
        "lists": sorted(set(literals.values())),
        "instances": instances, "left_out": left_out,
        "ports": [port_row(path, p) for path, p in d.ports.items()],
        "nets": [{"path": p, "joined": n.joined, "fluid": n.fluid, "limit": n.limit, "reach": n.reach,
                  "written": [body.get(n.scope, home), n.line],
                  "connections": [{"port": port.get(c.port, -1), "role": c.role, "items": c.items,
                                   "rate": num(c.rate), "intermittent": c.intermittent}
                                  for c in n.connections]} for p, n in d.nets.items()],
        "wires": _wires(layout, at),
        "circuits": [{"path": p, "colour": w.colour,
                      "drivers": [[at.get(e.entity, -1), e.connector] for e in w.drivers],
                      "readers": [[at.get(e.entity, -1), e.connector] for e in w.readers],
                      "line": w.line} for p, w in d.wires.items()],
        "signals": {k: s.game for k, s in d.signals.items()},
        "settings": [[at.get(s.entity, -1), s.field, str(s.value), s.line] for s in d.settings],
        "values": [[v.where, v.text, str(v.value), v.line] for v in d.values],
        "power": [{"id": p.id, "name": p.name, "ports": p.ports} for p in d.power_nets]}


def _end(end: str, at: dict):
    """The entity key a wire's end names: the key, maybe with a connector after a dot."""
    if end in at:
        return end
    k = end.rpartition(".")[0]
    return k if k in at else None


def _literals(d, paths, top) -> dict:
    """{instance path: the entity list it brings in}, for the Literals whose file can be found."""
    out = {}
    for i in d.instances.values():
        if i.kind != "literal" or not i.of:
            continue
        near = paths.get(i.parent) or top
        for folder in filter(None, (os.path.dirname(paths[i.path] or ""),
                                    os.path.dirname(near or ""), os.path.dirname(top or ""))):
            got = os.path.normpath(os.path.join(folder, i.of))
            if os.path.isfile(got):
                out[i.path] = got
                break
    return out


def _rates(d, layout, table, judged, plan, flows, at, findings, budget, routed) -> dict:
    planned = {(r.net, r.port, r.role): r.planned for r in plan.rows} if plan else {}
    port = {p: n for n, p in enumerate(d.ports)}
    routes = {r.net: r for r in routed.routes} if routed is not None else {}
    nets = []
    for n in judged.nets:
        fl = flows.get(n.net)
        row = {"net": n.net, "routed": n.routed, "connected": n.connected, "leaks": n.leaks,
               "asked": num(n.asked), "met": n.met, "cls": n.cls, "bound": n.bound,
               "reason": n.reason, "where": n.where, "limit": n.limit, "sushi": n.sushi,
               "carry": num(n.got),
               "cut": [{"row": at.get(c.key, -1), "lane": c.lane, "kind": c.kind, "cell": c.cell,
                        "rate": num(c.rate)} for c in fl.cut] if fl else []}
        r = routes.get(n.net)
        if r is not None:
            row["route"] = {"state": r.state, "cost": num(r.cost), "tier": r.tier, "host": r.host,
                            "riders": r.riders, "work": r.work, "reason": r.reason}
        nets.append(row)
    out = {
        "verdict": judged.verdict.line(), "complete": judged.verdict.complete,
        "connections": [{"net": r.net, "port": port.get(r.port, -1), "name": r.port,
                         "role": r.role, "asked": num(r.asked),
                         "planned": num(planned.get((r.net, r.port, r.role))),
                         "carry": num(r.together), "carry_alone": num(r.alone), "measured": None,
                         "met": r.met, "joined": r.joined} for r in judged.rows],
        "nets": nets,
        "machines": [{"row": at.get(m.key, -1), "recipe": m.recipe, "duty": num(m.u),
                      "limit": m.limit} for m in (plan.machines if plan else ())],
        "findings": [_found(f, at) for f in findings],
        "power": [{"nets": b.nets, "draw_w": num(b.draw_w), "make_w": num(b.make_w),
                   "consumers": b.consumers, "sources": b.sources, "solar": b.solar}
                  for b in budget]}
    if plan:
        out["plan"] = {
            "recipes": [[r, n, [[p, num(v)] for p, v in made]] for r, n, made in plan.recipes],
            "short": [[p, num(a), num(m)] for p, a, m in plan.short],
            "bottleneck": plan.bottleneck, "not_planned": plan.not_planned,
            "supplies": [[p, i, num(v), num(c)] for p, i, v, c in plan.supplies],
            "demands": [[p, i, num(v), num(c)] for p, i, v, c in plan.demands],
            "settled": plan.settled}
    return out


def _lanes(lg, flat, flows, at) -> dict:
    from ..judge import lanes
    from ..design.model import DRIVER
    seeds = [(n, item) for fn in flat.nets for c in fn.connections if c.role == DRIVER
             for n in lanes.nodes_of(lg, c) for item in c.items]
    held = lanes.contents(lg, seeds)
    items, vias, node = Words(), Words(), {}
    out = {"row": [], "lane": [], "kind": [], "cap": [], "load": [], "items": [], "edges": [],
           "through": {}}
    for k, n in lg.nodes.items():
        node[k] = len(out["row"])
        out["row"].append(at.get(k[0], -1))
        out["lane"].append(str(k[1] or ""))
        out["kind"].append(n.kind)
        out["cap"].append(num(n.cap))
        out["items"].append([items(i) for i in sorted(held.get(k, ()))])
    load = [0.0] * len(node)
    for e in lg.edges():
        if e.src in node and e.dst in node:
            out["edges"] += [node[e.src], node[e.dst], vias(e.via)]
    for net, fl in flows.items():
        pairs = []
        for k, v in fl.through.items():
            if v > 1e-6 and k in node:
                pairs += [node[k], num(v)]
                load[node[k]] += v
        if pairs:
            out["through"][net] = pairs
    out["load"] = [num(v) for v in load]
    out["dict"] = {"items": items.rows, "via": vias.rows}
    return out


def _cover(layout, catalog) -> dict:
    from ..covers import areas as A
    out = {"supply": [], "logistic": [], "construction": [], "beacon": []}
    for n, e in enumerate(layout.entities.values()):
        if A.is_pole(catalog, e.name):
            x0, y0, x1, y1 = A.supply_box(layout, e, catalog)
            out["supply"].append([n, x0, y0, x1 + 1, y1 + 1])
        elif A.is_roboport(catalog, e.name):
            for part, box2 in (("logistic", A.logistic_box2(layout, e, catalog)),
                               ("construction", A.construction_box2(layout, e, catalog))):
                out[part].append([n, *(v // 2 if v % 2 == 0 else v / 2 for v in box2)])
        elif A.is_beacon(catalog, e.name):
            x0, y0, x1, y1 = A.effect_box(layout, e, catalog)
            out["beacon"].append([n, x0, y0, x1 + 1, y1 + 1])
    return out


def analyse(design, layout, table=None, *, judged=None, routed=None, catalog=None) -> dict:
    """The parts of one block: ``design``, ``rates``, ``lanes``, ``cover``, and ``entities``;
    ``lists`` are the entity lists its Literals bring in, by path.

    The steps a caller has already run are handed over (``table``, ``judged``, ``routed``) and
    not run again. ``rates`` and ``lanes`` need the force's research (F2); with none stated they
    are None and ``why`` says so. A part whose step fails is None and ``why`` holds its error.
    """
    from .. import force as forcemod
    from ..asks import step as asks_step
    from ..compile.checks import CHECKS, checks
    from ..covers import areas as A
    from ..covers.budget import power_budget
    from ..design.power import ids_of_layout, switches_of
    from ..facts.catalog import Catalog
    from ..judge import calls, carriers, flat as flatmod, flow, lanes
    from ..layout.ops import stand_in
    from ..rate_plan import rate_plan
    cat = catalog or Catalog.load()
    if layout.node is not design.root:
        layout = stand_in(design, layout)
    at = {k: n for n, k in enumerate(layout.entities)}
    out = {"entities": entities_of(layout, cat), "cover": _cover(layout, cat),
           "design": _design(design, layout, at, _left_out(design, layout, cat)), "rates": None, "lanes": None, "why": None,
           "absent": sum(1 for p, i in design.instances.items() if p not in layout.insts)}
    out["lists"] = out["design"].pop("lists")
    if forcemod.stated() is None:
        out["why"] = ("the hand size of its inserters depends on the force's research, and "
                      "nothing states it")
        out["how"] = "fk atlas ... --research none|all|NAME,NAME"
        return out
    table = table if table is not None else asks_step.asks(design)
    judged = judged if judged is not None else calls.judge(design, layout, table, routed=routed)
    try:
        plan, lost = rate_plan(design, table), ()
    except Exception as exc:                    # the plan is one column of a page: say it, go on
        from ..report import Finding
        plan, lost = None, (Finding("rate-plan", design.name, str(exc), warning=True),)
    # power is another layout's to bring where this one has no pole (Q1: a cover is optional)
    wired = any(A.is_pole(cat, e.name) for e in layout.entities.values())
    checked = checks(design, layout, run=[c for c in CHECKS if wired or c != "power"])
    seen, findings = set(), []
    for step in (design, table, judged, plan, checked):
        for f in getattr(step, "findings", ()) or ():
            if f.text() not in seen:
                seen.add(f.text())
                findings.append(f)
    flat = flatmod.flatten(design, layout, table)
    lg = lanes.build(carriers.graph(flat.layout, cat), cat, flat)
    flows = flow.loads(lg, flat)
    budget = power_budget(layout, ids=ids_of_layout(design, layout), switches=switches_of(design))
    out["rates"] = _rates(design, layout, table, judged, plan, flows, at, [*findings, *lost],
                          budget, routed)
    out["lanes"] = _lanes(lg, flat, flows, at)
    return out


def plain(layout, catalog) -> dict:
    """What a layout tells with no source: its instances and their boxes, its wires, its areas."""
    at = {k: n for n, k in enumerate(layout.entities)}
    inst = {p: n for n, p in enumerate(layout.insts)}
    design = {
        "files": {}, "top": None,
        "instances": [{"path": p, "kind": r.kind, "of": None,
                       "parent": inst.get(p.rpartition("/")[0], -1), "params": {},
                       "box": _box_of(r), "written": None, "body": None}
                      for p, r in layout.insts.items()],
        "left_out": [], "ports": [], "nets": [], "wires": _wires(layout, at), "circuits": [],
        "signals": {}, "settings": [], "values": [], "power": []}
    return {"design": design, "rates": None, "lanes": None, "cover": _cover(layout, catalog)}


def stand(doc: dict, rows: list, place=HERE) -> dict:
    """The parts of an analysis on a map: ``rows[n]`` is the map row of its entity ``n`` (-1 for
    one the map does not hold) and ``place`` the cells it was pasted on. ``doc`` stays as it was."""
    def row(n):
        return rows[n] if n >= 0 else -1

    d = dict(doc["design"])
    d["ports"] = [{**p, "machine": row(p["machine"]),
                   "cells": p["cells"] and [list(place.cell(*c)) for c in p["cells"]],
                   "edge": p["edge"] and place.edge(p["edge"])} for p in d["ports"]]
    d["left_out"] = [{**e, "at": list(place.cell(*e["at"])), "box": place.box(e["box"]),
                      "d": place.d(e["d"])} for e in d["left_out"]]
    d["instances"] = [{**i, "box": i["box"] and place.box(i["box"])} for i in d["instances"]]
    d["wires"] = [[row(a), row(b), c, net] for a, b, c, net in d["wires"]
                  if row(a) >= 0 and row(b) >= 0]
    d["circuits"] = [{**w, **{side: [[row(n), c] for n, c in w[side]]
                              for side in ("drivers", "readers")}} for w in d["circuits"]]
    d["settings"] = [[row(s[0]), *s[1:]] for s in d["settings"]]
    out = {"design": d, "rates": None, "lanes": None,
           "cover": {k: [[row(a[0]), *place.area(a[1:])] for a in v if row(a[0]) >= 0]
                     for k, v in doc["cover"].items()}}
    if doc["rates"] is not None:
        r = dict(doc["rates"])
        r["machines"] = [{**m, "row": row(m["row"])} for m in r["machines"]]
        r["findings"] = [{**f, "row": row(f["row"])} for f in r["findings"]]
        r["nets"] = [{**n, "cut": [{**c, "row": row(c["row"]),
                                    "cell": c["cell"] and list(place.cell(*c["cell"]))}
                                   for c in n["cut"]]} for n in r["nets"]]
        out["rates"] = r
    if doc["lanes"] is not None:
        out["lanes"] = {**doc["lanes"], "row": [row(n) for n in doc["lanes"]["row"]]}
    return out

# TEST: V11 tests/test_atlas_block.py an analysis holds the judge's own rows and the lanes' loads;
#       ``stand`` names the map's rows and turns every position with the paste
# TEST: V11 tests/test_atlas_base.py a drill a script took out of the layout is listed and its port
#       points at it; one that another paste or another layout of the design has says so
