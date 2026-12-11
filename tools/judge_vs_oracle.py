"""judge_vs_oracle: the offline judge against the game, belt tile by belt tile (SPEC C5).

    python tools/judge_vs_oracle.py ENTRY [--layout PATH] [--ticks 3600] [--tol 0.05] [--tiles]

ENTRY is a corpus entry folder (``design.fk``, ``layout.fkp``, ``asks.json``, ``build.json``);
``--layout`` measures another layout of the same design (a candidate). Both sides get the same
feed: drivers with a stated rate metered at it (free otherwise), consumers capped at their rate
(intermittent with none), the force's hands from build.json.

- **The judge**: ``tools/corpus.py``'s (the corpus's own offline judge, ``judge_rows``): for a
  design whose ends are chests or machines ``fkcore.routed.solve``; for one whose ends are
  sealed ports ``port_rows`` (the throughput model with free supply inside every in port and an
  open sink inside every out port, so a consumer port's judged figure is its capacity, compared
  here up to its ask). The walk below rebuilds the same lane graph to read its flows.
- **The game**: ``fkcore.oracle``: the entry placed and fed, settled (windows until two agree),
  then ``o.flow`` counts the items that enter every transport-belt tile over ``--ticks``,
  exactly (a pulse-reading belt into a counting combinator).

The game counts per tile, not per lane (its pulse has no lane), so judge and game are compared
**per tile**: the judge's two lanes summed. Where the judge's two lanes differ, or a tile
diverges, the game's lane snapshot (``inspect``: what each lane holds at the window's end) is
shown beside the judge's lane split, as evidence only: a snapshot is not a flow.

Printed: the consumer and driver ends (asked, judge, game), then every tile where judge and game
part by more than ``--tol`` (relative, with a floor of one item over the window), upstream first
(the judge's topological order), with both figures. ``--all`` prints every tile.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from fkcore import cells, fkp, oracle, steps, tolerances  # noqa: E402
sys.path.insert(0, HERE)
import corpus as ct  # noqa: E402  (tools/corpus.py: the corpus's judge)
from fkcore import throughput as tp  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402

BELTS = ("transport-belt", "fast-transport-belt", "express-transport-belt", "turbo-transport-belt")


def load(entry, layout=None):
    """(flat, layout, asks for the oracle, hands, belt stack) of a corpus entry."""
    cat = Catalog.load()
    lay_path = layout or os.path.join(entry, "layout.fkp")
    lay = fkp.load(lay_path)
    design = os.path.join(entry, "design.fk")
    try:
        from fkcore import size as sizemod
        flat, _s, _w = sizemod.size_file(design, cat, layout=lay)
    except Exception:                                    # noqa: BLE001 - as tools/corpus.py
        from fkcore import elaborate as el
        flat = el.elaborate_file(design, cat, name=os.path.basename(entry), layout=lay)
    with open(os.path.join(entry, "asks.json"), encoding="utf-8") as fh:
        ends = json.load(fh).get("connections", {})
    asks = {}
    for end, a in ends.items():
        if a.get("role") == "driver" and not a.get("stated"):
            asks[end] = None
        else:
            asks[end] = None if a.get("intermittent") else a.get("rate")
    build = {}
    if os.path.isfile(os.path.join(entry, "build.json")):
        with open(os.path.join(entry, "build.json"), encoding="utf-8") as fh:
            build = json.load(fh)
    force = build.get("force") or {}
    hands = (int(force.get("hand", 1)), int(force.get("bulk_hand", 1)))
    return flat, lay, lay_path, asks, hands, int(force.get("belt_stack", 1)), cat


def judge(flat, lay, cat, hands):
    """{belt key: (L, R)} items/s the judge admits, the tiles in the judge's topological order,
    and the routed result."""
    rr = steps.routed_rates(flat, lay, cat, hand=hands[0], bulk_hand=hands[1])
    order = []
    seen = set()
    for nid in tp._topo(rr.lg):
        key = nid[0]
        e = lay.entities.get(key)
        if e is None or e.name not in BELTS or key in seen:
            continue
        seen.add(key)
        order.append(key)
    lanes = {}
    for key in order:
        lanes[key] = tuple(sum(rr.res.flow.get((key, ln), {}).values()) for ln in ("L", "R"))
    return lanes, order, rr


def port_solve(entry, flat, lay, cat):
    """``tools/corpus.py`` ``port_rows``' solve, kept to read its lane flows: (lane graph,
    result, {port: {lane node: items}}). The same calls in the same order; port_rows returns
    only the end rows."""
    from fkcore import expand, rates
    edges = expand.port_edges(flat, lay, cat)
    hand, bulk = ct.force_hands(entry)
    lg = steps.lane_graph(lay, cat, hand=hand, bulk_hand=bulk)
    view, _ins, _outs = rates.open_ports(flat)
    model = rates.solve(view)
    flat._port_edges = edges
    machines, supply, demand, _base = steps.routed_connections(view, lay, cat, model, lg)
    at = {}
    for e in lay.entities.values():
        # the cell under the entity's middle, from its doubled centre
        cx2, cy2 = cells.centre2(lay.xy(e), cat.size(e.name), lay.dir(e))
        at.setdefault((cx2 // 2, cy2 // 2), e.key)
    lanes_of = {}
    for key, pe in edges.items():
        if key not in entry.connections:
            continue
        port = flat.ports[key]
        ent = at.get(tuple(pe.inside))
        if ent is None or pe.fluid:
            continue
        lanes_of[key] = ct._port_lanes(port, lg, ent)
        for nid, items in lanes_of[key].items():
            table = supply if port.dir == "in" else demand
            table[nid] = {i: ct.INF for i in items}
    res = tp.solve(lg, supply=supply, demand=demand, machines=machines)
    return lg, res, lanes_of


def walk_port(o, p, lg, res, end, role, lane_nodes, records):
    """A port end's determined elements: the lane(s) just inside it, as far as each runs without
    a branch, and the arms on them."""
    out = []
    if not lane_nodes:
        return ["    the judge has no lane at this port (a fluid port, or no belt inside it)"]
    for ln in lane_nodes:
        chain = _lane_chain(lg, ln, down=(role == "driver"))
        jin = sum(res.flow.get(ln, {}).values())
        held = []
        for n in chain:
            lanes_held = o.inspect(p, n[0]).get("lanes") or []
            idx = 0 if n[1] == "L" else 1
            held.append(sum(lanes_held[idx].values()) if len(lanes_held) > idx else 0)
        peers = _arms(lg, chain, "pickup" if role == "driver" else "drop")
        out.append(f"    the {_span(chain)} inside the port: judge {jin:.3f}/s; game holds "
                   f"{sum(held)} items ({max(held) if held else 0} on its fullest tile)")
        records.append({"element": _span(chain), "kind": "lane", "tiles": [n[0] for n in chain],
                        "lane": ln[1], "judge": jin,
                        "game": {"held": sum(held), "fullest": max(held) if held else 0},
                        "why": "the port's own lane, as far as it runs without a branch"})
        for k, ns in sorted(peers.items()):
            f = sum(sum(res.edge_flow.get((n, (k, "")) if role == "driver" else ((k, ""), n),
                                          {}).values()) for n in ns)
            st = o.inspect(p, k)
            verb = "takes from it" if role == "driver" else "puts on it"
            out.append(f"      arm {k} ({verb}): judge {f:.3f}/s; game {st.get('status')} "
                       f"(picks from {st.get('pickup')}, drops on {st.get('drop')})")
            records.append({"element": k, "kind": "arm", "judge": f,
                            "game": {"status": st.get("status"), "pickup": st.get("pickup"),
                                     "drop": st.get("drop")},
                            "why": f"an arm that {verb.split()[0]} that lane"})
    return out


def _close(a, b, tol, floor):
    return abs(a - b) <= max(tol * max(abs(a), abs(b)), floor + 1e-9)


def _lane_chain(lg, start, down):
    """The lane nodes from ``start`` along its lane: downstream (``down``) while the node has one
    lane successor, upstream while it has one lane predecessor. -> [lane node ids]."""
    chain, seen, nid = [start], {start}, start
    while True:
        edges = lg.out.get(nid, ()) if down else lg.inn.get(nid, ())
        nxt = [e.dst if down else e.src for e in edges
               if (lg.nodes[e.dst if down else e.src].lane in ("L", "R"))]
        if len(nxt) != 1 or nxt[0] in seen:
            return chain
        nid = nxt[0]
        if not down:
            back = [e for e in lg.out.get(nid, ()) if lg.nodes[e.dst].lane in ("L", "R")]
            if len(back) != 1:
                return chain
        chain.append(nid)
        seen.add(nid)


def _arms(lg, chain, kind):
    """{arm: [lane nodes]} of the inserters that pick from (``kind="pickup"``) or drop on the
    chain."""
    out = {}
    for nid in chain:
        edges = lg.out.get(nid, ()) if kind == "pickup" else lg.inn.get(nid, ())
        for e in edges:
            arm = e.dst if kind == "pickup" else e.src
            if lg.nodes[arm].kind == "inserter":
                out.setdefault(arm[0], []).append(nid)
    return out


def _span(chain):
    keys = [n[0] for n in chain]
    lanes = sorted({n[1] for n in chain})
    first, last = keys[0], keys[-1]
    name = first if first == last else f"{first}..{last.split('/')[-1]}"
    return f"{'/'.join(lanes)} lane of {name} ({len(chain)} tiles)"


def walk(o, p, rr, end, role, ticks, records=None):
    """The determined elements on the path of a differing end, nearest first: its arm(s), the lane
    each one serves (as far as the lane runs without a branch), and that lane's other arms. ->
    text lines; each element also appended to ``records`` as a dict (``compare``)."""
    lg, res = rr.lg, rr.res
    out = []
    records = records if records is not None else []
    node = (end, "")
    if node not in lg.nodes:
        return [f"    the judge has no node for {end}"]
    arms = [e.dst for e in lg.out.get(node, ())] if role == "driver" else \
        [e.src for e in lg.inn.get(node, ())]
    for arm in arms:
        a = arm[0]
        jf = sum(res.edge_flow.get((node, arm) if role == "driver" else (arm, node), {}).values())
        got = o.inspect(p, a)
        out.append(f"    arm {a}: judge moves {jf:.3f}/s; game {got.get('status')}, holds "
                   f"{(got.get('held') or {}).get('count', 0)}")
        records.append({"element": a, "kind": "arm", "judge": jf,
                        "game": {"status": got.get("status"),
                                 "held": (got.get("held") or {}).get("count", 0)},
                        "why": "the end's own arm: its moved rate is the end's figure"})
        lanes_ = [e.dst for e in lg.out.get(arm, ())] if role == "driver" else \
            [e.src for e in lg.inn.get(arm, ())]
        lanes_ = [n for n in lanes_ if n[1] in ("L", "R")]
        for ln in lanes_:
            chain = _lane_chain(lg, ln, down=(role == "driver"))
            jin = sum(res.flow.get(ln, {}).values())
            last = chain[-1]
            onward = [e for e in lg.out.get(last, ()) if lg.nodes[e.dst].lane in ("L", "R")]
            held = []
            for n in chain:
                lanes_held = o.inspect(p, n[0]).get("lanes") or []
                idx = 0 if n[1] == "L" else 1
                held.append(sum(lanes_held[idx].values()) if len(lanes_held) > idx else 0)
            peers = _arms(lg, chain, "pickup" if role == "driver" else "drop")
            jpeer = {k: sum(sum(res.edge_flow.get((n, (k, "")) if role == "driver"
                                                  else ((k, ""), n), {}).values()) for n in ns)
                     for k, ns in peers.items()}
            kind = ("a dead end: it leaves only by arms" if role == "driver" and not onward
                    else "")
            out.append(f"    its {'drop' if role == 'driver' else 'pickup'} lane: the "
                       f"{_span(chain)}{'; ' + kind if kind else ''}")
            out.append(f"      judge: {jin:.3f}/s into it; game: holds {sum(held)} items "
                       f"({max(held) if held else 0} on its fullest tile; 4 is a full lane)")
            records.append({"element": _span(chain), "kind": "lane",
                            "tiles": [n[0] for n in chain], "lane": ln[1],
                            "judge": jin, "game": {"held": sum(held),
                                                   "fullest": max(held) if held else 0},
                            "dead_end": bool(kind),
                            "why": ("the lane the end's arm "
                                    + ("drops on" if role == "driver" else "picks from")
                                    + ", as far as it runs without a branch"
                                    + ("; a dead end: it leaves only by arms" if kind else ""))})
            if peers:
                verb = "take from it" if role == "driver" else "put on it"
                for k, f in sorted(jpeer.items(), key=lambda kv: -kv[1]):
                    st = o.inspect(p, k)
                    out.append(f"      arm {k} ({verb}): judge {f:.3f}/s; game {st.get('status')}"
                               f" (picks from {st.get('pickup')}, drops on {st.get('drop')})")
                    records.append({"element": k, "kind": "arm", "judge": f,
                                    "game": {"status": st.get("status"),
                                             "pickup": st.get("pickup"), "drop": st.get("drop")},
                                    "why": f"another arm that {verb.split()[0]}s "
                                           f"{'from' if role == 'driver' else 'onto'} that lane"})
    return out


def compare(entry, layout=None, ticks=3600, tol=tolerances.JUDGE, tiles=False):
    """-> (text, number of ends that differ, data): data is {"entry", "layout", "factorio",
    "settled", "windows", "connections": [{connection, role, item, asked, judge, game, differs}], "elements":
    [{connection, role, judge_connection, game_connection, element, kind, judge, game, why, ...}]}."""
    flat, lay, lay_path, asks, hands, stack, cat = load(entry, layout)
    E = ct.Entry(os.path.normpath(entry))
    ports = any(end in (getattr(flat, "ports", {}) or {}) for end in E.connections)
    judged = {r[0]: r for r in ct.judge_rows(E, flat, lay, cat)}
    if ports:
        plg, pres, lanes_of = port_solve(E, flat, lay, cat)
        jl, order, rr = {}, [], None
    else:
        jl, order, rr = judge(flat, lay, cat, hands)
    lines = [f"{os.path.basename(entry)}: {os.path.relpath(lay_path, entry)}, hands {hands}"]
    floor = 60.0 / ticks
    with oracle.Oracle(name="jvo", hands=hands, belt_stack=stack) as o:
        p = o.place(lay_path, flat=flat)
        o.feed(p, asks=asks)
        m = o.measure(p, ticks, asks=asks, warm="settle")
        lines.append(f"game: Factorio {m.version}, settled {m.settled} after {m.windows} windows "
                     f"of {ticks} ticks")
        rows, oracle_end = [], {}
        for d in ct._named(list(m), m):
            if d["connection"] not in E.connections:
                continue                      # not an end of asks.json (a machine's own rows)
            a = E.connections[d["connection"]]
            if d.get("item") not in (None, a.get("item")):
                continue
            role = a.get("role")
            jv = judged.get(d["connection"], (None,) * 5)[4]
            if a.get("item") and cat.is_fluid(a["item"]):
                jv = None                     # port_rows skips fluid ports: no figure, not 0
            if jv is not None and role == "consumer" and a.get("rate") is not None:
                jv = min(jv, float(a["rate"]))      # an open sink's capacity, up to the ask
            oracle_end[d["connection"]] = d["oracle_connection"]
            rows.append((d["connection"], role, a.get("item"), a.get("rate"), jv, d["got"]))
        off = [x for x in rows if x[4] is not None and not _close(x[4], x[5], tol, floor)]
        none = [x for x in rows if x[4] is None]
        elements = []
        data = {"entry": os.path.basename(os.path.normpath(entry)),
                "layout": os.path.relpath(lay_path, entry), "factorio": m.game,
                "hands": m.hands, "settled": m.settled, "windows": m.windows,
                "connections": [{"connection": x[0], "role": x[1], "item": x[2], "asked": x[3],
                          "judge": x[4], "game": x[5], "differs": x in off} for x in rows],
                "elements": elements}
        if not off:
            lines.append(f"all ends agree ({len(rows) - len(none)} ends within {tol:.0%} or one "
                         "item)" + (f"; the judge has no figure for {len(none)}" if none else ""))
        else:
            lines.append(f"{len(off)} of {len(rows)} ends differ (judge against game, items/s):")
            for end, role, item, asked, jv, got in rows:
                mark = "  <-" if (end, role, item, asked, jv, got) in off else ""
                lines.append(f"  {end:12} {role:8} {str(item):12} asked {_f(asked):>7}  judge "
                             f"{_f(jv):>7}  game {_f(got):>7}{mark}")
            lines.append("where they part (determined elements only: an end's own arms, the "
                         "lane each serves as far as it runs without a branch, that lane's other "
                         "arms; a lane's flow is not counted per lane in the game, its items held "
                         "are a snapshot at the window's end):")
            for end, role, item, asked, jv, got in off:
                lines.append(f"  {end} ({role}, judge {jv:.3f}, game {got:.3f}):")
                recs = []
                if ports and end in lanes_of:
                    lines += walk_port(o, p, plg, pres, end, role, list(lanes_of[end]), recs)
                elif rr is not None:
                    lines += walk(o, p, rr, oracle_end.get(end, end), role, ticks, recs)
                else:
                    lines.append("    not walked: a port design's own machine end")
                for rec in recs:
                    elements.append(dict({"connection": end, "role": role, "judge_connection": jv,
                                          "game_connection": got}, **rec))
        if tiles and order:
            flows = o.flow(p, order, ticks, strict=False)
            lines.append("per tile (not determined for a net with many paths: judge and game may "
                         "route the same ends differently):")
            for key in order:
                g = flows.get(key)
                if g is not None:
                    g = sum(g.values())
                    lines.append(f"  {key:22} judge {sum(jl[key]):7.3f} ({jl[key][0]:.2f}/"
                                 f"{jl[key][1]:.2f})  game {g:7.3f}")
    return "\n".join(lines), len(off), data


def _f(v):
    return "-" if v is None else f"{v:.3f}"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("entry")
    ap.add_argument("--layout")
    ap.add_argument("--ticks", type=int, default=3600)
    ap.add_argument("--tol", type=float, default=tolerances.JUDGE)
    ap.add_argument("--tiles", action="store_true",
                    help="also every belt tile's flow, judge and game (not determined)")
    ap.add_argument("--json", help="also write the findings as data to this file")
    a = ap.parse_args(argv)
    text, _n, data = compare(a.entry, a.layout, a.ticks, a.tol, a.tiles)
    print(text)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=1, default=str)
    return 0


if __name__ == "__main__":
    sys.exit(main())
