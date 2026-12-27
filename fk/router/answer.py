"""The search's answer read back (S3, H2, J2, P2).

The pieces the search placed become ``fk.layout.Entity`` rows keyed ``~net/...`` (a lane pair's
lane nets and a cut group's parts called by the layout's names again); the player's pieces keep
their keys (S3); hosts and riders are named (H2); each net's result becomes a ``RouteRec`` with
its state, cost and reason, and a failure a finding (J2).
"""
from __future__ import annotations


from ..layout.record import Entity, key_owner, owner_kind
from ..report import Finding
from .result import (FAILED, GROWN, HELD, KEPT, ROUTED, UNFINISHED, RouteRec)
from . import standing as st
from .problem import Call, layout_attrs


#: what a route piece costs, for ``RouteRec.cost`` (turn-invariant: a count of pieces, G26)
_PRICE = {"transport-belt": 1.0, "underground-belt": 6.0, "splitter": 3.0, "pipe": 1.0,
          "pipe-to-ground": 6.0}


_HAND = 2.0


def _project_entity(e, node):
    piece = e.piece if e.piece.node is node else e.piece.in_(node)
    attrs = layout_attrs(e.name, e.attrs)
    return Entity(e.key, e.name, piece, tuple(sorted((k, str(v)) for k, v in attrs.items())))


def read(car: Call, res, landed, unit: str, plan=None, stopped=False):
    """The search's answer to call ``car`` -> (new layout, RouteRec rows, findings).

    ``res`` is the carried ``Routed`` (None when the call was stopped before it returned, then
    ``landed`` {net: carriers} holds the nets told to ``on_net``); the carriers become project
    entities in the layout's system, keyed ``~net/...``. A player's piece comes back as the
    player's own entity (S3)."""
    node = car.node
    src = car.source
    new_rows = {}
    names = _lane_alias(car)
    def put(e0):
        # a net joined lane by lane has its two lane nets both called by the group's name: two
        # pieces the carried router numbered alike on its two lanes (``~g:L/b0``, ``~g:R/b0``)
        # would take one key, and one piece would be lost. The later one is keyed again by its
        # carried lane.
        e = _renamed(_part_renamed(e0, car.parts), names)
        if e.key in new_rows and e.key != e0.key:
            tag = key_owner(e0.key)[1:].rsplit(":", 1)[-1].lower() or "x"
            n, fresh = 1, f"{e.key}{tag}"
            while fresh in new_rows:
                n += 1
                fresh = f"{e.key}{tag}{n}"
            e = type(e)(fresh, e.name, e.piece, e.attrs)
        new_rows[e.key] = e
    if res is not None:
        for k, e in res.layout.entities.items():
            if k in car.stand_ins or k in car.layout.entities:
                continue
            if owner_kind(key_owner(k)) == "net":
                put(e)
    else:
        for net, rows in landed.items():
            for e in rows:
                put(e)
    # a net that may not go underground (P2) and whose route does: no route is found for it
    failed_here = {}
    for n in sorted(car.no_ground & set(car.groups)):
        tunnels = [k for k in new_rows if n in _owner_nets(key_owner(k))
                   and ("underground" in new_rows[k].name or "pipe-to-ground" in new_rows[k].name)]
        if tunnels:
            failed_here[n] = ("the route needs to go underground, which is off for this net "
                              "(effort.ground)")
            for k in [k for k in new_rows if n in _owner_nets(key_owner(k))]:
                # a piece of a lane pair is its partner's too (F1): the partner loses it with it
                for m in _owner_nets(key_owner(k)):
                    if m != n and m in car.groups and m not in failed_here:
                        failed_here.setdefault(m, (
                            f"its lane partner {n} on the pair's belt could not be placed: the "
                            "route needs to go underground, which is off for that net "
                            "(effort.ground)"))
                del new_rows[k]
    for m in failed_here:
        for k in [k for k in new_rows if m in _owner_nets(key_owner(k))]:
            del new_rows[k]
    # the player's own pieces keep their keys and attributes
    player = {}
    for net, es in car.originals.items():
        for e in es:
            player[(e.name, src.xy(e), src.dir(e))] = e
    # S3: a key the player's own piece holds is never taken by a new piece of the route (the
    # carried router numbers its pieces afresh, and a seeded belt it did not keep would be
    # replaced, silently, by a toolkit belt of the same key on another cell)
    held = {e.key for es in car.originals.values() for e in es} | {
        e.key for e in src.entities.values() if e.owned_by == "player"}
    # N6: nor a key a kept part holds: a new leg's pieces are numbered as an old one's may be
    held |= {k for ks in car.kept_inside.values() for k in ks}
    taken = set(src.entities) | set(new_rows)
    entities, by_net = {}, {}
    for k, e in sorted(new_rows.items()):
        pe = _project_entity(e, node)
        sig = (pe.name, pe.piece.xy(node), pe.piece.dir(node))
        if sig in player:
            pe = player.pop(sig)
        elif pe.key in held:
            n, fresh = 1, f"{pe.key}r"
            while fresh in taken or fresh in held:
                n += 1
                fresh = f"{pe.key}r{n}"
            taken.add(fresh)
            pe = Entity(fresh, pe.name, pe.piece, pe.attrs)
        entities[pe.key] = pe
        for n in dict.fromkeys(_owner_nets(pe.owner)):
            by_net.setdefault(n, []).append(pe.key)
    for e in player.values():                       # a player's piece the router left out (S3)
        entities.setdefault(e.key, e)
        for n in _owner_nets(e.owner):
            by_net.setdefault(n, []).append(e.key)
    group_of = {c: g for g, m in car.lane_names.items() for c in m}
    group_of.update(car.parts)
    rides = {}
    def groups_of(n):
        return tuple(group_of.get(x, x) for x in car.pair_groups.get(n, (n,)))
    for n, hs in (getattr(res, "rides", {}) or {}).items():
        for g in groups_of(n):
            rides[g] = [x for h in hs for x in groups_of(h) if x != g]
    riders = {}
    for n, hosts in rides.items():
        for h in hosts:
            riders.setdefault(h, []).append(n)
    for k, e in list(entities.items()):
        n = _owner_nets(e.owner)[0] if _owner_nets(e.owner) else None
        if n in rides and rides[n] and not e.attr("host"):
            entities[k] = e.with_attrs(host=sorted(rides[n])[0])

    searched = set(car.groups) | {n for m in car.lane_names.values() for c, n in m.items()
                                  if c in names}
    # B9 S2 (pass 44): a standing inside part kept stays as it stands
    keep_in = {k for ks in car.kept_inside.values() for k in ks}
    drop = [e.key for e in src.entities.values()
            if owner_kind(e.owner) == "net" and (set(_owner_nets(e.owner)) & searched)
            and e.owned_by != "player" and e.key not in keep_in]
    for g, ks in car.kept_inside.items():
        for k in ks:
            if k in src.entities:
                by_net.setdefault(g, []).append(k)
    layout = src.with_entities(add=entities.values(), remove=drop)
    layout = layout._replace(nets=tuple(sorted(set(layout.nets) | searched)))

    found_off = []
    # Z5, the last guard: no piece of the toolkit's stands on a cell kept off, whatever placed it
    if car.kept_off:
        for k, e in sorted(layout.entities.items()):
            if owner_kind(e.owner) != "net" or e.owned_by == "player" \
                    or not set(_owner_nets(e.owner)) & searched:     # (another call's to judge)
                continue
            on = sorted(set(layout.cells(car.cat, e)) & car.kept_off)
            if on:
                x, y = on[0]
                found_off.append(Finding(
                    "kept-off", e.owner[1:], f"{k} ({e.name}) stands on the kept-off cell "
                    f"{x},{y} (Z5)", step="route"))

    def each(n):
        # a lane pair's carried net ``A|B`` is both its groups' (F1, H1), a pair of two parts
        # both the parts' groups (pass 55)
        return tuple(group_of.get(x, x) for x in car.pair_groups.get(n, (n,)))
    failed = {g: w for n, w in ((getattr(res, "failed", {}) or {}).items()
                                if res is not None else ()) for g in each(n)}
    failed.update(car.failed)
    failed.update(failed_here)
    regions = car.flat.__dict__.get("_regions", {}) or {}
    for n in list(failed):
        if n in car.notes and car.notes[n] not in failed[n]:
            failed[n] = f"{failed[n]}; {car.notes[n]}"      # J2: why, where the posing knows
        # J2 M14 (pass 44, the coordinator's finding): a net (or a part of it) held to its
        # module's area says so, with the module, beside what it would need
        held = sorted({getattr(car.flat.nets.get(c), "scope", "") or "" for c in regions
                       if group_of.get(c, c) == n or c == n} - {""})
        kept = "kept-off cell" in failed[n]     # Z5: no room or way of the net's would change it
        if held and not kept and "held to the area" not in failed[n]:
            failed[n] = (f"{failed[n]}; it is held to the area of {', '.join(held)} (M14), so "
                         "it has only the room inside that box")
        # M14 (card 0032): a net shut out of a module's box it would cross says so: the boxes
        # between its ends (the box of its ends' cells), each by its module
        shut = car.flat.__dict__.get("_shut", {}) or {}
        boxes = set()
        for c, rows in shut.items():
            if not (group_of.get(c, c) == n or c == n):
                continue
            fn = car.flat.nets.get(c)
            pts = [p for g in ([car.groups.get(n)] if car.groups.get(n) is not None else [])
                   for cc in g.conns for p in (list(cc.cells[:1]) or
                                               ([cc.edge[0]] if cc.edge else []))]
            if fn is None or not pts:
                continue
            bx = (min(p[0] for p in pts), min(p[1] for p in pts),
                  max(p[0] for p in pts), max(p[1] for p in pts))
            for path, area in rows:
                if any(bx[0] <= x <= bx[2] and bx[1] <= y <= bx[3] for x, y in area):
                    boxes.add(path)
        boxes = {b for b in boxes if not any(b.startswith(a + "/") for a in boxes)}
        if boxes and not kept and "shut out of" not in failed[n]:
            failed[n] = (f"{failed[n]}; it is shut out of the area of {', '.join(sorted(boxes))} "
                         "(M14): a net written outside a module reaches it only at its edge "
                         "ports, unless the script names it in Options.cross")
    routed = {g for n in (set(getattr(res, "routed", ()) or ())
                          | set(getattr(res, "passthrough", ()) or ())) for g in each(n)}
    kept = {g for n in (getattr(res, "kept", ()) or ()) for g in each(n)}
    patched = {g for n in (getattr(res, "patched", {}) or {}) for g in each(n)}
    again = {g: w for n, w in (getattr(res, "again", {}) or {}).items() for g in each(n)}
    recs, found = [], list(car.found) + found_off
    cat = car.cat
    for name in sorted(car.kept_whole - set(car.groups) - set(car.failed)):
        recs.append(RouteRec(name, KEPT, unit, tuple(sorted(by_net.get(name, ()))), reason=(
            "; ".join(car.inside_notes.get(name, ())))))
    for name in sorted(set(car.groups) | set(car.failed) | set(car.joined)):
        keys = tuple(sorted(by_net.get(name, ())))
        word = plan.word(name) if plan is not None else None
        if name in car.joined and name not in car.groups and name not in failed:
            # B8 S3 S4: the player's own pieces (seeds, a held route, a module's belts) join
            # every consumer: nothing is placed, and the net still has its row
            recs.append(RouteRec(name, KEPT, unit, keys, reason=(
                "the player's own pieces join the net; nothing placed (S3)"),
                edges=tuple(car.chosen.get(name, ()))))
            continue
        if name in failed:
            why = failed[name]
            state = UNFINISHED if "gave up" in why else FAILED
            found.append(Finding("unrouted" if state == FAILED else "unfinished", name, why,
                                 step="route"))
            recs.append(RouteRec(name, state, unit, keys, reason=why,
                                 edges=tuple(car.chosen.get(name, ())),
                                 posed=name not in car.failed))
            continue
        if name in patched or (word == st.GROW and name in kept):
            state = GROWN if name in patched else KEPT
        elif word == st.HELD:
            state = HELD
        elif name in kept:
            state = KEPT
        elif name in routed or keys:
            state = ROUTED
        elif stopped:
            recs.append(RouteRec(name, UNFINISHED, unit, reason="stopped before it was reached (B6)"))
            continue
        else:
            state = FAILED
            found.append(Finding("unrouted", name, "the router placed no piece", step="route"))
        cost = 0.0
        for k in keys:
            e = entities[k] if k in entities else src.entities[k]
            cost += _PRICE.get(e.name, _HAND if "inserter" in e.name else 1.0)
        host = sorted(rides.get(name, ()))
        why = again.get(name, "") if state != KEPT else ""
        if car.inside_notes.get(name):
            why = "; ".join([why] + list(car.inside_notes[name]) if why else
                            car.inside_notes[name])
        recs.append(RouteRec(name, state, unit, keys, host=host[0] if host else None,
                             riders=tuple(sorted(riders.get(name, ()))), cost=cost,
                             reason=why, edges=tuple(car.chosen.get(name, ()))))
    return layout, tuple(recs), tuple(found)


def _owner_nets(owner: str) -> list:
    return [x for x in owner[1:].replace("+", "|").split("|") if x] \
        if owner.startswith("~") else []


def _lane_alias(car) -> dict:
    """{a lane net the search was given: the layout's name for it} (a net joined lane by lane,
    ``lanes._driver_lanes``: its two lanes ``<g>:L`` and ``<g>:R`` both carry the group's name).
    The two nets of a lane pair (``belt_pairs``) go to the search under their own names."""
    return {c: n for m in car.lane_names.values() for c, n in m.items() if ":" in c
            and "|" not in c}


def _part_renamed(e, parts):
    """A carried entity of a cut group's part ``<group>:p<k>`` keyed and named by the group:
    ``~<group>:p1/b0`` -> ``~<group>/p1.b0`` (``_split``)."""
    if not parts:
        return e
    # the owner is everything before the key's last slash (L2): a group written inside a module
    # has slashes of its own (``~c1/e1:p1/b0``; card 0032 cuts such groups at nested boxes)
    owner, _, rest = e.key.rpartition("/")
    c = owner[1:]
    # pass 55: a lane pair of two parts (``<a>:p1|<b>:p1``, two inner parts on the two lanes of
    # one connector) is owned by both parts, each called by its group
    lanes = c.split("|")
    if not any(x in parts for x in lanes):
        return e
    tag = next(x[len(parts[x]) + 1:] for x in lanes if x in parts)

    def net(v):
        # a part placed on one lane names it `<part>|` or `|<part>` (F1): each lane's name
        if not isinstance(v, str):
            return v
        return "|".join("+".join(parts.get(x, x) for x in lane.split("+"))
                        for lane in v.split("|"))
    attrs = {k: (net(v) if k == "net" else v) for k, v in e.attrs.items()}
    return type(e)(f"~{net(c)}/{tag}.{rest}", e.name, e.piece, attrs)


def _renamed(e, names):
    """A carried entity with the lane nets in its key and attributes called by the layout's names.

    The pair-key rule (N2, F1): the search places a net joined lane by lane as two nets of its
    own, ``<group>:L`` and ``<group>:R`` (``lanes.pose``), and numbers each one's pieces on
    its own (``~<group>:L/b0``, ``~<group>:R/b0``). In the layout both are the group's, so two
    pieces can come back under one key: ``read``'s ``put`` keys the later one again by its
    lane's tag (``~<group>/b0r``). The search cannot be handed the layout's names instead: the
    keys of a clash, and so the bytes of the layout, depend on its own lane names."""
    if not names:
        return e
    import re
    pat = re.compile("|".join(re.escape(n) for n in sorted(names, key=len, reverse=True)))

    def fix(t):
        return pat.sub(lambda m: names[m.group(0)], t) if isinstance(t, str) else t
    key = fix(e.key)
    attrs = {k: fix(v) for k, v in e.attrs.items()}
    if key == e.key and attrs == e.attrs:
        return e
    return type(e)(key, e.name, e.piece, attrs)
