"""fkcore.buildstock: a build says what it costs and what the network holds, before it routes and
again once it is covered (4.0.16).

Rory, 2026-11-16: "both builds pre routing and pastes should talk about stock". Routing can take
minutes and an agent decides early, so ``fk build`` prints, before its route step:

- what ``place`` laid, by item, new against the committed .fkp (same name at the same spot is
  kept; do-not-populate counted apart), each item beside the network's stock: live with a game
  link (``material.read_network``, kept in ``out/stock.json``), else the last saved read with its
  age, else "stock unread";
- what is not known before routing (belts, undergrounds, splitters, inserters, poles, the insides
  of sealed modules), with an **estimate** from the netlist: each net's ends joined by a spanning
  tree of tile distances (routes run longer; a fluid net's in pipe tiles), one inserter per
  machine end; and what the committed layout carries, since routes that stand are kept;
- the material sentence (``fkcore.material``) of what is known and of the estimate.

After the last layout step (route, hands, tier, cover) it prints the exact lines: the whole
bill new against the committed layout, the stock, what was routed beside the estimate, and the
material of what this build adds and of the whole layout. 5.0.23: a stock read at tick 0 (the
kit) is set against the whole layout too, and what a cover step laid past the stock
(``over-stock``, ``flow._over_stock``) is said again as short. Everything here is a report line, never a
check: nothing stops a build. The lines also go to ``out/stock.txt``.
"""
from __future__ import annotations

import os

from . import material as mat

__all__ = ["stock", "before_route", "after_cover", "estimate", "CARRIERS"]

#: the groups the router and the cover steps lay (unknown before routing)
CARRIERS = ("belts", "inserters", "poles", "pipes")
#: the items the estimate is priced in
_BELT, _PIPE, _HAND = "transport-belt", "pipe", "inserter"


def stock(ctx):
    """The stock this build talks about, read once: live when the game link is on (and kept in
    out/stock.json), else the last saved read, else None."""
    got = getattr(ctx, "_fk_stock", False)
    if got is not False:
        return got
    got = None
    if ctx.surface is not None:
        if ctx.link is None and ctx.link_error is None:
            from . import link as linkmod
            ctx.link, ctx.link_error = linkmod.open_from_env()
        if ctx.link is not None:
            try:
                got = mat.read_network(ctx.link, ctx.surface.force_name, ctx.surface.name)
                mat.save_stock(ctx.root, got, "fk build")
            except Exception:                        # noqa: BLE001 - a report, never a stop
                got = None
    if got is None:
        got = mat.last_stock(ctx.root)
    ctx._fk_stock = got
    return got


# -- the estimate ---------------------------------------------------------------------------------
def _pos2(lay, key, cat):
    """Twice where a net's end stands, in integers: an entity's centre (``cells.centre2`` of its
    origin cell, size and direction), else its instance's port record (the instance's point plus
    the port's cell) or the instance's point."""
    from . import cells
    e = lay.entities.get(key)
    if e is not None:
        cell, d = lay.xy(e), lay.dir(e)
        try:
            if cat.is_rail(e.name):
                return 2 * cell[0], 2 * cell[1]
            return cells.centre2(cell, cat.size(e.name), d)
        except (KeyError, ValueError):
            return 2 * cell[0] + 1, 2 * cell[1] + 1
    inst, _s, name = key.rpartition("/")
    rec = getattr(lay, "ports", {}).get(f"{inst}.{name}")
    while inst:
        i = lay.insts.get(inst)
        if i is not None:
            if rec is not None:
                x, y = i.transform().cell(rec.x, rec.y)
                return 2 * x, 2 * y
            return 2 * i.x, 2 * i.y
        inst = inst.rpartition("/")[0]
    return None


def _tree(points):
    """The length of a spanning tree of ``points`` in tile (Manhattan) distance (Prim)."""
    pts = list(dict.fromkeys(points))
    if len(pts) < 2:
        return 0.0
    best = {k: abs(pts[k][0] - pts[0][0]) + abs(pts[k][1] - pts[0][1]) for k in range(1, len(pts))}
    total = 0.0
    while best:
        k = min(best, key=best.get)
        total += best.pop(k)
        for j in best:
            d = abs(pts[j][0] - pts[k][0]) + abs(pts[j][1] - pts[k][1])
            if d < best[j]:
                best[j] = d
    return total


def estimate(flat, lay, cat):
    """{belt_tiles, pipe_tiles, hands, nets, placed}: the netlist's carriers, roughly. A net's
    tiles are a spanning tree of its ends' tile distances; a hand per end on a machine or chest
    that ``place`` laid (a sealed module's ends are its ports: its insides come with it)."""
    belt = pipe = 0.0
    hands = nets = 0
    for name, net in flat.nets.items():
        ends = list(net.drivers) + list(net.consumers)
        pts = [p for p in (_pos2(lay, k, cat) for k, _i in ends) if p is not None]
        if len(pts) < 2:
            continue
        nets += 1
        try:
            fluid = bool(net.items) and all(cat.is_fluid(i) for i in net.items)
        except (KeyError, AttributeError):
            fluid = False
        length = _tree(pts) / 2                      # scan: a length; the points are doubled
        if fluid:
            pipe += length
        else:
            belt += length
            hands += sum(1 for k, _i in ends if k in lay.entities
                         and getattr(flat.machines.get(k), "kind", "") != "Port")
    return {"belt_tiles": round(belt), "pipe_tiles": round(pipe),  # scan: counts
            "hands": hands, "nets": nets}


def _carried(cat, lay):
    """{group: {item: count}} of the carriers a layout holds (belts, inserters, poles, pipes)."""
    out = {}
    for e in lay.entities.values():
        if (e.attrs or {}).get("dnp"):
            continue
        it = mat.item_of(cat, e.name)
        g = mat.group_of(cat, it)
        if g in CARRIERS:
            row = out.setdefault(g, {})
            row[it] = row.get(it, 0) + 1
    return out


def _carried_text(c):
    """``3,096 belts (2,863 transport-belt, 192 underground-belt, 41 splitter), 516 inserters
    (...)``."""
    out = []
    for g in CARRIERS:
        row = c.get(g) or {}
        if not row:
            continue
        parts = sorted(row.items(), key=lambda kv: (-kv[1], kv[0]))
        out.append(f"{mat.num(sum(row.values()))} {g}" + (
            " (" + ", ".join(f"{mat.num(n)} {it}" for it, n in parts) + ")" if len(parts) > 1
            else f" ({parts[0][0]})"))
    return ", ".join(out) or "none"


# -- the lines ------------------------------------------------------------------------------------
def _write(ctx, lines, first):
    try:
        os.makedirs(ctx.out, exist_ok=True)
        with open(os.path.join(ctx.out, "stock.txt"), "w" if first else "a", encoding="utf-8",
                  newline="\n") as fh:
            fh.write(("" if first else "\n") + "\n".join(lines) + "\n")
    except OSError:
        pass


def _against(bill, st):
    """`` against WHERE; short[...]``, or the one ``stock unread`` sentence."""
    if st is None:
        return f"; {mat.short_text(bill, st)}"
    return f" against {st.where()}; {mat.short_text(bill, st)}"


def before_route(ctx):
    """The lines a build prints before it routes (and keeps in out/stock.txt)."""
    lines, st = [], stock(ctx)
    est_all = {}
    for factory, lay in ctx.layouts.items():
        flat = ctx.flats.get(factory)
        prev = ctx.previous.get(factory)
        ents = list(lay.entities.values())
        added, dnp, kept = mat.added_bill(ctx.cat, lay, prev)
        n = sum(added.values())
        sealed = len({k.rpartition(".")[0] for k in getattr(lay, "ports", {})})
        lines.append(f"stock before routing ({factory}): place laid {mat.num(len(ents))} "
                     f"entities, {mat.num(n)} of them new against the committed layout "
                     f"({mat.num(kept)} stand as committed"
                     + (f"; {sum(dnp.values())} dnp, never built, apart" if dnp else "") + ")")
        if added:
            lines.append(f"  {mat.bill_text(added, st, label='new')}{_against(added, st)}")
        est = estimate(flat, lay, ctx.cat) if flat is not None else None
        est_all[factory] = est
        if est is not None:
            lines.append(
                f"  not known before routing: belts, undergrounds, splitters, inserters and "
                f"poles{f', and what {sealed} sealed modules hold inside' if sealed else ''}. "
                f"Estimate from the netlist: {est['nets']} nets whose ends lie about "
                f"{mat.num(est['belt_tiles'])} belt tiles"
                + (f" and {mat.num(est['pipe_tiles'])} pipe tiles" if est['pipe_tiles'] else "")
                + f" apart (a spanning tree of the tile distances between ends: a rough size), about "
                f"{mat.num(est['hands'])} inserters (one per machine end)")
        if prev is not None:
            lines.append(f"  the committed layout carries {_carried_text(_carried(ctx.cat, prev))}"
                         "; routes that still fit are kept, so a build adds less than the "
                         "estimate when few nets change")
        if est is not None:
            guess = dict(added)
            for item, k in ((_BELT, est["belt_tiles"]), (_PIPE, est["pipe_tiles"]),
                            (_HAND, est["hands"])):
                if k:
                    guess[item] = guess.get(item, 0) + k
            bd = mat.breakdown(ctx.cat, guess)
            lines.append("  material (estimate): " + mat.share_text(
                bd, "what place laid new and every net routed anew", be="would be about"))
    ctx._fk_estimate = est_all
    if lines:
        _write(ctx, lines, True)
    return lines


def after_cover(ctx):
    """The exact lines once the layout is routed and covered (and in out/stock.txt)."""
    lines, st = [], stock(ctx)
    est_all = getattr(ctx, "_fk_estimate", {}) or {}
    for factory, lay in ctx.layouts.items():
        prev = ctx.previous.get(factory)
        ents = list(lay.entities.values())
        added, dnp, kept = mat.added_bill(ctx.cat, lay, prev)
        whole = mat.bill_of(ctx.cat, ents)
        lines.append(f"stock after routing and covering ({factory}): {mat.num(len(ents))} "
                     f"entities, {mat.num(sum(added.values()))} new against the committed layout "
                     f"({mat.num(kept)} stand as committed"
                     + (f"; {sum(dnp.values())} dnp, never built, apart" if dnp else "") + ")")
        if added:
            lines.append(f"  {mat.bill_text(added, st, label='new')}{_against(added, st)}")
        if st is not None and st.tick == 0:
            # 5.0.23: a stock read at tick 0 is the kit, and nothing of the design stands yet:
            # the whole layout is what it has to give (exp10: a sixth roboport on a kit of five
            # was 1 new against the committed layout, never short)
            lines.append(f"  the whole layout against the kit (the stock read at tick 0): "
                         f"{mat.short_text(whole, st)}")
        for step, said in sorted((getattr(ctx, "_fk_over", None) or {}).get(factory, {}).items()):
            for o, text in said:
                lines.append(f"  short[{o.item}={o.over}] {text}")
        c = _carried(ctx.cat, lay)
        est = est_all.get(factory)
        lines.append(f"  routed and covered: {_carried_text(c)}"
                     + (f" (the estimate before routing: about {mat.num(est['belt_tiles'])} belt "
                        f"tiles, {mat.num(est['hands'])} inserters)" if est else ""))
        if added:
            lines.append(f"  material: {mat.share_text(mat.breakdown(ctx.cat, added), 'what this build adds')}")
        if whole != added:
            lines.append(f"  material: {mat.share_text(mat.breakdown(ctx.cat, whole), 'the whole layout')}")
    if lines:
        _write(ctx, lines, not os.path.exists(os.path.join(ctx.out, "stock.txt"))
               or not getattr(ctx, "_fk_estimate", None))
    return lines
