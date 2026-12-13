"""Wire networks as written, resolved, and checked (Y3-Y7, M18).

``wire NAME red|green: drivers -> readers`` is one wire network of one colour. Each end is a
connector of a named entity of the module's Literal, or a wire port; a wire reaches into another
module only through its wire port (Y4, M14). Wires that meet at a wire port are one network.
Which signals share a wire is the player's choice: signals from several drivers add, and the
build says which wires have more than one driver (Y6).
"""
from __future__ import annotations

from ..design.model import WireEnd, WireNet, WIRE
from ..report import Finding

__all__ = ["resolve", "checks"]


def _end(scope, end, ports, names, found, line):
    """One written end -> WireEnd or None."""
    ref = end.ref
    parts = [n for n, _ in ref.parts]
    label = ".".join(parts + ([ref.port] if ref.port else []))
    key = names.get(scope, {}).get(label)
    if key is not None:                                 # an entity of this module's Literal
        return WireEnd(key, end.connector or "")
    # a wire port: this module's own (from inside) or a child's (from outside)
    cands = []
    if len(parts) == 1 and ref.port is None:
        cands.append(f"{scope}.{parts[0]}")
    if ref.port is not None or len(parts) > 1:
        inst, port = (parts, ref.port) if ref.port is not None else (parts[:-1], parts[-1])
        base = "/".join(([scope] if scope else []) + inst)
        cands.append(f"{base}.{port}")
    for pp in cands:
        p = ports.get(pp)
        if p is not None and p.kind == WIRE:
            return WireEnd(p.entity, end.connector or p.connector or "", via=pp)
    # ``p.src`` reads as entity ``p``, connector ``src``: from outside it is the child ``p``'s
    # wire port ``src``, and the connector is the one that port names (Y4, M18)
    if end.connector and ref.port is None:
        pp = "/".join(([scope] if scope else []) + parts) + "." + end.connector
        p = ports.get(pp)
        if p is not None and p.kind == WIRE:
            return WireEnd(p.entity, p.connector or "", via=pp)
    where = f"{scope}:{label}" if scope else label
    found.append(Finding("wire-end", where, "a wire end is a connector of a named entity of "
                         "this module's Literal, or a wire port (Y4)", line=line or None,
                         step="elaborate",
                         advice="give the other module a wire port and name that"))
    return None


def resolve(wire_lines, instances, ports, names):
    """The written wires of a design, ``[(scope path, syntax.Wire)]`` -> (``WireNet`` values by
    path, findings). Wires of one colour that meet at a wire port are joined into one network,
    named by the outermost wire."""
    # TEST: Y4 a wire end that names an entity inside another module is refused
    found, nets = [], {}
    for scope, w in wire_lines:
        path = f"{scope}/{w.name}" if scope else w.name
        d = tuple(e for e in (_end(scope, x, ports, names, found, w.line) for x in w.drivers) if e)
        r = tuple(e for e in (_end(scope, x, ports, names, found, w.line) for x in w.readers) if e)
        nets[path] = WireNet(path, w.colour, d, r, w.line)
    parent = {p: p for p in nets}

    def top(p):
        while parent[p] != p:
            p = parent[p]
        return p
    by_port = {}
    for p, n in nets.items():
        for e in n.drivers + n.readers:
            if e.via:
                by_port.setdefault((e.via, n.colour), []).append(p)
    for group in by_port.values():
        for other in group[1:]:
            a, b = top(group[0]), top(other)
            if a != b:
                keep, drop = sorted((a, b), key=lambda p: (p.count("/"), p))
                parent[drop] = keep
    out = {}
    for p in sorted(nets, key=lambda p: (p.count("/"), p)):
        t, n = top(p), nets[p]
        if t not in out:
            out[t] = WireNet(t, nets[t].colour, (), (), nets[t].line)
        cur = out[t]
        out[t] = WireNet(t, cur.colour, cur.drivers + tuple(e for e in n.drivers if e not in cur.drivers),
                         cur.readers + tuple(e for e in n.readers if e not in cur.readers), cur.line)
    found.extend(checks(out))
    return out, found


def checks(wires) -> tuple:
    """Findings: a wire with no driver, a wire with no reader, two wires of one colour on one
    connector (Y7); and, as a note, each wire with more than one driver (Y6)."""
    # TEST: Y6 Y7 each of the four
    out, on = [], {}
    for path, w in sorted(wires.items()):
        if not w.drivers:
            out.append(Finding("wire-no-driver", path, "the wire has no driver", line=w.line or None,
                               step="elaborate"))
        if not w.readers:
            out.append(Finding("wire-no-reader", path, "the wire has no reader", line=w.line or None,
                               step="elaborate"))
        if len(w.drivers) > 1:
            out.append(Finding("wire-drivers", path, f"{len(w.drivers)} drivers share the wire: "
                               "their signals add", line=w.line or None, step="elaborate",
                               warning=True))
        for e in set(w.drivers + w.readers):
            other = on.setdefault((e.entity, e.connector, w.colour), path)
            if other != path:
                out.append(Finding("wire-twice", path, f"{path} and {other} are both {w.colour} "
                                   f"on {e.entity} {e.connector}".rstrip(), line=w.line or None,
                                   step="elaborate", advice="write them as one wire"))
    return tuple(out)
