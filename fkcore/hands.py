"""fkcore.hands: the short hand of every inserter the toolkit lays, by what the connector carries.

Rory, 2026-10-25: "The default should probably be lowest, and it would go higher if it senses a
bottleneck in thruput model at the inserter."

So a row or the router lays the **lowest** rung a short hand has (``inserter``, 0.86/s at hand 1),
and this step raises one only where the routed model says the connector cannot pass what the design
asks of it: the flow through an inserter with every machine at its nominal rate and **no
capacities** (``fkcore.routed.required``), against ``fkcore.lanes.inserter_rate`` of each rung with
the force's hand sizes and the drop-onto-a-belt derating. The required flows do not depend on the
hand that is laid (they are the design's demand), so the answer is not circular, and it is the same
question ``tiers`` asks of a belt lane.

Rungs, lowest first: ``inserter`` then ``fast-inserter`` (``--allow`` names others, and a rung the
network cannot build now is skipped: ``fkcore.avail``). ``minimize`` (the default) never puts a hand
below the one that stands in the committed .fkp unless ``downgrade``, so an upgraded base keeps the
fast inserters it has and only new ones come in plain; ``maximize`` uses the top rung everywhere.

What the model does not see, and why the pass is raise-only by default: an inserter picking off a
moving belt is slower and more erratic than one picking from a chest, and a connector that binds on
paper may be buffered in the game; a bulk inserter is a rung (3.9.6), taken only where it carries
more than a fast one, which needs a bulk hand above 1 (``--bulk-hand``, or the force's). A connector that
binds at the top rung is named in the step's report lines, a ``too thin`` line per net: a
prediction, no finding (the judge grades the asks, SPEC A1). Pure, stdlib only.
"""
from __future__ import annotations

from . import avail as availmod
from . import centres as fkpmod
from . import lanes as lanesmod
from . import routed as routedmod

__all__ = ["hands", "assign", "choose"]

#: the rungs of a short hand, lowest first: what a row or the router lays, and what this raises
#: 3.9.6: the bulk inserter too. It is taken only where it carries more than the fast one (a bulk
#: hand above 1: capacity research), and robots must be able to build it when the stock was read
HANDS = ("inserter", "fast-inserter", "bulk-inserter")
_EPS = 1e-6
_SHOW = 4


def _slots(cat, name):
    """The filter slots of inserter ``name`` (``Catalog.filter_slots``; the game's 5 where the
    catalog can't say)."""
    slots = getattr(cat, "filter_slots", None)
    return slots(name) if slots is not None else 5


def _rate(name, hand, bulk_hand, onto, cat, turn=0.5):
    return lanesmod.inserter_rate(name, hand, bulk_hand, onto_belt=onto, cat=cat, turn=turn)


def _many(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


def choose(need, onto, hands=HANDS, hand=1, bulk_hand=1, cat=None, turn=0.5):
    """The lowest rung whose rate carries ``need`` items/s on a connector that drops onto a belt
    (``onto``): -> (name, rate). The top rung when none does (its rate says by how much).
    ``turn``: its swing (3.0: a corner hand's 0.25, ``lanes.inserter_rate``)."""
    fits = []
    for name in hands:
        rate = _rate(name, hand, bulk_hand, onto, cat, turn)
        if rate is None:
            continue
        if rate >= need - _EPS:
            return name, rate
        fits.append((name, rate))
    if not fits:
        return hands[0], None
    # none carries it: the fastest, and on a tie the lower rung (3.9.6: a bulk inserter at a bulk
    # hand of 1 moves what a fast one does)
    return max(fits, key=lambda f: (f[1], -fits.index(f)))


def assign(lay, flat, cat, prev=None, mode="minimize", allow=HANDS, hand=1, bulk_hand=1,
           downgrade=False, fixed=(), buildable=None, model=None, required=None, hold=False,
           net_allows=None):
    """Every short hand of ``lay`` by what its connector carries: -> (new layout, report lines,
    {key: (old name, new name)}).

    The lines end with a ``too thin`` line per net whose inserters carry less than their links
    need at the rung they end on (``_thin_lines``): the short hands this step tops out, the ones
    the design pinned, and the long-handed ones it never renames. They are a prediction and no
    finding: the judge grades the asks (SPEC A1).

    ``prev``: the committed .fkp, whose hand an inserter never goes below unless ``downgrade``.
    ``fixed``: keys the design itself names (a row's ``inserter=fast-inserter``, or every tap when
    the route step was given a concrete hand): left alone. ``buildable(name, n)``: whether robots
    can build ``n`` of a prototype now (``fkcore.avail``); a rung they cannot is skipped, and the
    hands that would have taken it say so. ``model``: ``flat``'s rates.solve, if the caller has it.

    ``hold`` (5.0.23, exp10 12-09): the research is not known (no availability read: nothing says
    what robots can build): a hand the committed .fkp has keeps its committed rung exactly, neither raised nor
    lowered, so a copied folder without ``out/avail.json`` builds what the original built (one
    without it raised 5 plain hands the original's read had kept plain). The lines say how many
    were held and how many the flow would have changed; a hand ``prev`` lacks takes the flow's
    rung as before.

    ``net_allows(net, name)`` (5.1.3, exp10 12-10): whether the net's own settings let its hands
    be ``name`` (``handopts.Settings.allowed``: ``settings kc: inserter only``), or None: every
    rung of ``allow``. A hand takes only the rungs of ``allow`` its net allows, on every path
    (the flow's rung, maximize, the committed hand kept or held, a filter's slots), as the router
    lays it. A net that allows none of ``allow`` keeps the hand the router laid under its
    setting (counted in the lines).
    """
    if mode not in ("minimize", "maximize"):
        raise ValueError(f"hands mode is minimize or maximize, got {mode!r}")
    hands = [n for n in allow if n]
    if not hands:
        raise ValueError("hands: --allow names at least one inserter")
    # sized for the inputs arriving: a shortage upstream in the model never shrinks a hand (3.0)
    # ``required``: (lane graph, Result) the caller worked the needs from: the build's ask table
    # (``steps.table_required``), so a hand is sized by the figure the judge grades
    lg, res = required or routedmod.required(flat, lay, cat, routedmod.sizing_model(flat, model),
                                             hand=hand, bulk_hand=bulk_hand)
    g = lg.graph
    short = set(hands) | set(availmod.HANDS)
    onto, need = {}, {}
    for key, node in g.nodes.items():
        if node.kind != "inserter":
            continue
        onto[key] = lanesmod.drops_onto(g, key, cat)
        need[key] = sum(res.required.get((key, ""), {}).values())
    # a hand this step leaves as it is (a long-handed one, a pinned one) carries what it can
    held = {}
    for key in need:
        e = lay.entities.get(key)
        if e is not None and (key in fixed or e.name not in short) and cat.has_entity(e.name):
            rate = _rate(e.name, hand, bulk_hand, onto[key], cat, lanesmod._turn_of(g.nodes[key]))
            if rate is not None:
                held[key] = rate
    need = _shared(g, lay, need, held)
    mine, pinned, thin, longs = {}, 0, [], []
    # the rungs each hand's net lets it take (every rung of ``allow`` without a net setting)
    own, by_net = {}, 0
    for key, e in lay.entities.items():
        if key in need and key in fixed and e.name in short and cat.has_entity(e.name):
            # FRICTION 11-11: `route --hand inserter` fixes every tap, and this step then said "0
            # short hands" while one plain hand held a whole blue line at 12/min. It still
            # leaves them alone, and says which carry less than their connector needs
            pinned += 1
            rate = _rate(e.name, hand, bulk_hand, onto[key], cat, lanesmod._turn_of(g.nodes[key]))
            if rate is not None and rate < need[key] - _EPS:
                thin.append((key, need[key], rate, e.name))
        if key not in need or key in fixed or not cat.has_entity(e.name):
            continue
        if cat.kind(e.name) != "inserter":
            continue
        # a long-handed inserter reaches 2 tiles: it is the router's geometry, not a hand's speed,
        # and renaming it would leave a row nobody can feed. It is still judged (3.9.5)
        if key not in fixed and e.name not in short:
            rate = _rate(e.name, hand, bulk_hand, onto[key], cat, lanesmod._turn_of(g.nodes[key]))
            if rate is not None and rate < need[key] - _EPS:
                longs.append((key, need[key], rate, e.name))
            continue
        net = e.attrs.get("net")
        if net_allows is not None and net:
            rungs = [n for n in hands if net_allows(net, n)]
            if not rungs:
                by_net += 1             # the net's setting names a hand ``allow`` leaves out
                continue
            own[key] = rungs
        mine[key] = e
    want, over, rates = {}, [], {}
    for key, e in mine.items():
        turn = lanesmod._turn_of(g.nodes[key])
        rungs = own.get(key, hands)
        rates[key] = {n: _rate(n, hand, bulk_hand, onto[key], cat, turn)
                      for n in set(rungs) | {e.name}}
        if mode == "maximize":
            # the fastest rung at the force's hand sizes, the lower on a tie (3.9.6: the bulk
            # inserter is last, and at a bulk hand of 1 it is no faster than the fast one)
            want[key] = max(rungs, key=lambda n: (rates[key].get(n) or 0.0, -rungs.index(n)))
            rate = rates[key].get(want[key])
        else:
            got, rate = choose(need[key], onto[key], rungs, hand, bulk_hand, cat, turn)
            want[key] = got
        if rate is None or rate < need[key] - _EPS:
            over.append((key, need[key], rate))
    # a rung the design asks for but robots cannot build now: those hands stay one rung down (the
    # run of 2026-10-25 pasted fast inserters LOCKED while 50 plain ones sat in the kit)
    skipped = {}
    if buildable is not None:
        for name in sorted(set(want.values()), key=hands.index):
            keys = [k for k, n in want.items() if n == name]
            if not keys or name == hands[0]:
                continue
            if buildable(name, len(keys)):
                continue
            lower = [h for h in hands[:hands.index(name)]
                     if buildable(h, len(keys))] or [hands[0]]
            if any(lower[-1] not in own.get(k, hands) for k in keys):
                # a net that caps its hands: the highest buildable rung below that it allows
                for k in keys:
                    ok = [h for h in lower if h in own.get(k, hands)] \
                        or [own.get(k, hands)[0]]
                    want[k] = ok[-1]
                    skipped.setdefault((name, ok[-1]), set()).add(k)
                continue
            for k in keys:
                want[k] = lower[-1]
            skipped.setdefault((name, lower[-1]), set()).update(keys)
    # a research read that lowers a committed hand (only with downgrade): counted and said
    lowered = {}
    if prev is not None and downgrade and skipped:
        for (name, lower), keys in skipped.items():
            for k in keys:
                old = prev.entities.get(k)
                if old is not None and old.name in rates[k] and rates[k][old.name] is not None \
                        and rates[k][want[k]] is not None \
                        and rates[k][old.name] > rates[k][want[k]] + _EPS:
                    lowered.setdefault((old.name, want[k]), []).append(k)
    # research unknown: what the committed .fkp has stands, exactly
    held, would = 0, 0
    if hold and prev is not None:
        for key in list(want):
            old = prev.entities.get(key)
            if old is None or old.name not in rates[key] or old.name not in own.get(key, hands):
                continue
            held += 1
            if want[key] != old.name:
                would += 1
                want[key] = old.name
    # never below what stands (the committed .fkp), unless downgrade
    kept = 0
    if prev is not None and not downgrade and not hold:
        for key in list(want):
            was = lay.entities[key].name
            old = prev.entities.get(key)
            old = old.name if old is not None else None
            rungs = own.get(key, hands)
            cur = old if old in rates[key] and old in rungs \
                else (was if was in rates[key] and was in rungs else None)
            if cur is not None and rates[key][cur] is not None and rates[key][want[key]] is not None \
                    and rates[key][cur] > rates[key][want[key]] + _EPS:
                want[key] = cur
                kept += 1
    # a filtered hand (route._filter_loads off a chest of several items, a gated net's
    # filter=circuit) keeps its filter on any rung: every inserter filters (2.x, Rory 11-14).
    # It only never goes to a rung with fewer filter slots than its filter names (the catalog's
    # filter_count; 5 on every vanilla inserter, so this is for a pack that says otherwise)
    filtered = 0
    for key in list(want):
        flt = lay.entities[key].attrs.get("filter")
        if not flt:
            continue
        need_slots = 1 if flt == "circuit" else len([i for i in str(flt).split("|") if i])
        if _slots(cat, want[key]) >= need_slots:
            continue
        up = [h for h in own.get(key, hands)
              if _slots(cat, h) >= need_slots and rates[key].get(h) is not None]
        if up:
            want[key] = up[0]
            filtered += 1
    new = lay.copy()
    changed, count = {}, {}
    for key, name in sorted(want.items()):
        count[name] = count.get(name, 0) + 1
        was = lay.entities[key].name
        if name != was:
            changed[key] = (was, name)
            e = lay.entities[key]
            new.entities[key] = fkpmod.Entity(e.key, name, e.x, e.y, e.dir, dict(e.attrs))
    head = (f"hand {mode} (allowed: {', '.join(hands)}): {len(want)} short hands on nets; "
            + ", ".join(f"{count[n]} {n}" for n in list(hands) + sorted(set(count) - set(hands))
                        if n in count)
            + f"; {len(changed)} changed"
            + (f", {kept} kept from the committed .fkp" if kept else "")
            + (f", {filtered} raised for their filter's slots" if filtered else ""))
    lines = [head]
    capped = sorted(k for k in own if len(own[k]) < len(hands))
    if capped:
        lines.append(f"  {_many(len(capped), 'hand')} capped by their net's own settings "
                     f"(`settings NET: ...`): " + ", ".join(capped[:_SHOW])
                     + (f" and {len(capped) - _SHOW} more" if len(capped) > _SHOW else ""))
    if by_net:
        lines.append(f"  {_many(by_net, 'hand')} left as laid: their net's settings allow none "
                     f"of {', '.join(hands)}")
    if pinned:
        lines.append(f"  {_many(pinned, 'hand')} left as the design or `route(hand=...)` named them"
                     + (f"; {len(thin)} carry less than their connector needs: "
                        + ", ".join(f"{k} ({name} {r:.2f}/s, needs {n:.2f}/s)" for k, n, r, name
                                    in sorted(thin, key=lambda o: o[2] - o[1])[:_SHOW])
                        + (f" and {len(thin) - _SHOW} more" if len(thin) > _SHOW else "")
                        + " (`route(hand=\"any\")` lets this step raise them)" if thin else ""))
    if held:
        lines.append(f"  research not known: {_many(held, 'hand')} of the committed .fkp keep "
                     f"the rung they have there ({would} the flow would have changed)"
                     + (f"; {_many(len(want) - held, 'new hand')} take the flow's rung"
                        if len(want) > held else ""))
    for (was, now), keys in sorted(lowered.items()):
        lines.append(f"  {_many(len(keys), 'hand')} lowered from the committed {was} to {now}: "
                     f"the research read says {was} is not buildable now (--downgrade); first "
                     + ", ".join(sorted(keys)[:_SHOW]))
    for (name, lower), keys in sorted(skipped.items()):
        speed = rates[next(iter(keys))].get(name)
        lines.append(f"  {name} is not buildable now ({len(keys)} hands would take it): they stay "
                     f"{lower}" + (f" ({speed:.2f}/s a hand vs {rates[next(iter(keys))][lower]:.2f})"
                                   if speed and rates[next(iter(keys))].get(lower) else "")
                     + "; the too thin lines say what that costs")
    if over:
        top = max(n for _k, n, _r in over)
        lines.append(f"  {_many(len(over), 'connector')} need more than {hands[-1]} carries (up to "
                     f"{top:.2f}/s a hand): "
                     + ", ".join(k for k, _n, _r in sorted(over, key=lambda o: -o[1])[:_SHOW])
                     + (f" and {len(over) - _SHOW} more" if len(over) > _SHOW else ""))
    raised = sorted(k for k, (was, name) in changed.items()
                    if was in hands and hands.index(name) > hands.index(was))
    if raised:
        lines.append(f"  raised for the flow: "
                     + ", ".join(f"{k} ({lay.entities[k].owner or k})" for k in raised[:_SHOW])
                     + (f" and {len(raised) - _SHOW} more" if len(raised) > _SHOW else ""))
    if longs:
        top = max(n for _k, n, _r, _nm in longs)
        lines.append(f"  {_many(len(longs), 'long-handed hand')} carry less than their connector "
                     f"needs (up to {top:.2f}/s a hand): "
                     + ", ".join(k for k, _n, _r, _nm in sorted(longs, key=lambda o: -o[1])[:_SHOW])
                     + (f" and {len(longs) - _SHOW} more" if len(longs) > _SHOW else ""))
    # every hand short at the rung it ends on: the ones this step chose (after the buildable cut),
    # the pinned ones, the long-handed ones
    short_at = [(k, need[k], rates[k].get(want[k]), want[k]) for k in want
                if rates[k].get(want[k]) is not None and rates[k][want[k]] < need[k] - _EPS]
    short_at += thin + longs
    lines += _thin_lines(lay, short_at)
    return new, lines, changed


def _shared(g, lay, need, held=None):
    """Each hand's share of its link (3.9.5): the hands of one net into (or out of) one machine
    work side by side, so each carries the link's flow over their number. A hand of ``held``
    ({key: items/s}: one whose rung is not this step's to choose) carries no more than its
    rate, and the hands beside it share what that leaves. The required flows
    have no capacities, so the first hand along a belt takes it all, and judged alone it looked
    short while the second stood idle (two fast hands into a chest of 4/s: 4/s on the first)."""
    def machine(node_id):
        node = g.nodes.get(node_id)
        return node is not None and node.kind not in lanesmod._BELTS \
            and node.kind not in ("inserter", "lane", "splitter")

    group = {}
    for key in need:
        net = lay.entities[key].attrs.get("net") if key in lay.entities else None
        end = None
        for b, via in g.succ.get(key, ()):
            if via == "drop" and machine(b):
                end = ("in", b)
        if end is None:
            for a, via in g.pred.get(key, ()):
                if via == "pickup" and machine(a):
                    end = ("out", a)
        group.setdefault((end, net) if end is not None else (key,), []).append(key)
    out = dict(need)
    for keys in group.values():
        if len(keys) > 1:
            left, free = sum(need[k] for k in keys), list(keys)
            for k in sorted((k for k in keys if k in (held or {})), key=lambda k: held[k]):
                if len(free) > 1 and held[k] < left / len(free):
                    out[k] = held[k]
                    left -= held[k]
                    free.remove(k)
            for k in free:
                out[k] = left / len(free)
    return out


def _thin_lines(lay, short_at):
    """``too thin`` report lines of [(key, need, rate, name)]: one per net (an inserter's
    ``net=``), its worst hand first."""
    by_net = {}
    for key, n, r, name in short_at:
        net = lay.entities[key].attrs.get("net") or lay.entities[key].owner or key
        by_net.setdefault(net, []).append((key, n, r, name))
    out = []
    for net in sorted(by_net):
        hs = sorted(by_net[net], key=lambda o: (-(o[1] / o[2]) if o[2] else 0, o[0]))
        key, n, r, name = hs[0]
        out.append(f"  too thin: net {net}: {n:.2f}/s required where its {name} carries "
                   f"{r:.2f}/s (ratio {n / r:.2f}): {key}"
                   + (f" and {_many(len(hs) - 1, 'more hand')}" if len(hs) > 1 else "")
                   + "; a second inserter on the link, a faster rung (`hands(allow=[\"inserter\", "
                   "\"fast-inserter\", \"bulk-inserter\"])`), or hand-size research")
    return out
