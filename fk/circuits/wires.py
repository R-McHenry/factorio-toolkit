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

__all__ = ["resolve", "checks", "connector_id", "connector_words"]

#: a wire end's connector word -> the game's connector id by colour (``defines.wire_connector_id``:
#: 1/2 an entity's circuit connector or a combinator's input, 3/4 a combinator's output); no word
#: is the entity's circuit connector (a combinator's input)
_WORD_IDS = {"": {"red": 1, "green": 2}, "circuit": {"red": 1, "green": 2},
             "in": {"red": 1, "green": 2}, "out": {"red": 3, "green": 4}}


def connector_id(word, colour):
    """The game's connector id a wire end's word names for a wire of ``colour``; None for a word
    that names no circuit connector."""
    return (_WORD_IDS.get(word or "") or {}).get(colour)


def connector_words(ids) -> tuple:
    """The connector words an entity whose game connector ids are ``ids`` has (its kind's, read
    from the game's data): ``in`` and ``out`` for a combinator, ``circuit`` for an entity with
    one circuit connector, none for an entity with no circuit connector."""
    ids = set(ids)
    if {3, 4} <= ids:
        return ("in", "out")
    if {1, 2} <= ids:
        return ("circuit",)
    return ()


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


def _ends(scope, end, instances, ports, names, found, line):
    """One written end -> its WireEnds: one, or one for each cell an index names (M22, Y4:
    ``s[k].p``, ``s[-1].p``, ``s[*].p`` on a Stack's cells, as a net's connection is written)."""
    from ..design import stack as stackmod
    from ..lang import syntax
    ref = end.ref
    if all(idx is None for _, idx in ref.parts):
        e = _end(scope, end, ports, names, found, line)
        return [e] if e else []
    paths = [[]]
    for name, idx in ref.parts:
        nxt = []
        for done in paths:
            if idx is None:
                nxt.append(done + [name])
                continue
            base = "/".join(([scope] if scope else []) + done + [name])
            n = 0
            while f"{base}/{n}" in instances:
                n += 1
            try:
                cells = stackmod.index(idx, n) if n else None
            except IndexError as err:
                found.append(Finding("index", base, str(err), line=line or None, step="elaborate"))
                continue
            if cells is None:
                found.append(Finding("index", base, "an index names a cell of a Stack (M22)",
                                     line=line or None, step="elaborate"))
                continue
            nxt.extend(done + [name, str(k)] for k in cells)
        paths = nxt
    out = []
    for parts in paths:
        one = syntax.WireEnd(syntax.Ref(tuple((n, None) for n in parts), None, ref.line),
                             end.connector)
        e = _end(scope, one, ports, names, found, line)
        if e:
            out.append(e)
    return out


def resolve(wire_lines, instances, ports, names, entities=None, catalog=None):
    """The written wires of a design, ``[(scope path, syntax.Wire)]`` -> (``WireNet`` values by
    path, findings). Wires of one colour that meet at a wire port are joined into one network,
    named by the outermost wire.

    A module's own wire port named inside it stands for the network beyond the port: where the
    port is also wired from outside, that inner end adds no driver and no reader to the joined
    network (the port's entity takes the role the outside gives it). Ends on one connector are
    one end; one that drives in any of the joined wires is a driver (Y6).

    With ``entities`` ({key: entity record}) and ``catalog``, each end's connector word is checked
    against the connectors the entity's kind has in the game's data (Y4): a word it lacks is a
    finding naming the entity, the word and the words it has."""
    # TEST: Y4 a wire end that names an entity inside another module is refused
    found, nets, scopes = [], {}, {}
    for scope, w in wire_lines:
        path = f"{scope}/{w.name}" if scope else w.name
        d = tuple(e for x in w.drivers
                  for e in _ends(scope, x, instances, ports, names, found, w.line))
        r = tuple(e for x in w.readers
                  for e in _ends(scope, x, instances, ports, names, found, w.line))
        nets[path] = WireNet(path, w.colour, d, r, w.line)
        scopes[path] = scope
    if entities is not None and catalog is not None:
        found.extend(_connector_checks(nets, ports, entities, catalog))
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

    def inner(p, e):
        """Is ``e`` of wire ``p`` the wire's own module's port, named from inside?"""
        port = ports.get(e.via) if e.via else None
        return port is not None and (port.instance or "") == scopes[p]
    outside = {(e.via, nets[p].colour) for p in nets for e in nets[p].drivers + nets[p].readers
               if e.via and not inner(p, e)}
    groups = {}
    for p in sorted(nets, key=lambda p: (p.count("/"), p)):
        groups.setdefault(top(p), []).append(p)
    out = {}
    for t, members in groups.items():
        drivers, readers = {}, {}
        for p in members:
            n = nets[p]
            for role, ends in ((drivers, n.drivers), (readers, n.readers)):
                for e in ends:
                    if inner(p, e) and (e.via, n.colour) in outside:
                        continue                                # the port stands for the outside
                    role.setdefault((e.entity, e.connector), e)
        out[t] = WireNet(t, nets[t].colour, tuple(drivers.values()),
                         tuple(readers.values()), nets[t].line)
    found.extend(checks(out))
    return out, found


def _connector_checks(nets, ports, entities, catalog):
    """Y4: each wire end's connector word, and each wire port's, against the connectors the
    entity's kind has in the game's data; one finding per entity and word."""
    # TEST: Y4 `out` on a constant combinator is a finding naming the entity, `out` and `circuit`
    seen, out = set(), []

    def check(key, word, colours, line):
        e = entities.get(key)
        if e is None or (key, word) in seen:
            return
        ids = catalog.circuit_connectors(e.name) if catalog.has_entity(e.name) else ()
        if all(connector_id(word, c) in ids for c in colours):
            return
        seen.add((key, word))
        words = connector_words(ids)
        has = (f"its kind has {', '.join(words)}" if words else "its kind has no circuit connector")
        out.append(Finding("wire-connector", key, f"{e.name} {key} has no connector "
                           f"{word or '(none)'!r} ({has}); the game would drop the wire (Y4)",
                           line=line or None, step="elaborate",
                           advice=(f"write {key.rsplit('/', 1)[-1]}.{words[-1]}" if words else
                                   "wire another entity")))
    for _p, n in sorted(nets.items()):
        for e in n.drivers + n.readers:
            check(e.entity, e.connector, (n.colour,), n.line)
    for _pp, port in sorted(ports.items()):
        if port.kind == WIRE and port.entity:
            check(port.entity, port.connector or "", ("red", "green"), port.line)
    return out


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
