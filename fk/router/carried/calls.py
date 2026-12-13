"""The router's door: ``steps.route``, ``route_unit``, ``route_net``, ``hands`` and ``tier`` of
the prototype, carried with the plumbing they need (see this package's ``__init__`` for the
forms of everything below).

The router holds game centres (``centres.Layout``); a build holds cells (``fkp.Layout``).
``_in`` / ``centres.leave`` are the one way across, and these functions are where a layout goes in
and comes out. ``route``'s keywords are ``route.route_layout``'s, with its meaning, and three
more that this module adds: ``buildable`` (what the force can build now, a plain set of names:
the stand-in ``avail`` reads it), ``stop`` (a callable polled between nets; true raises
:class:`Stopped`) and ``progress`` (a callable told a line of text every ``progress_every``
seconds, in place of ``route.PROGRESS``).
"""
from __future__ import annotations

import dataclasses

from . import avail as availmod
from . import centres
from . import fkp
from . import route as routemod
from .elaborate import Check
from .steps import (AskTable, Laid, StepError, _in, _invariant_checks, _model, _table_required,
                    asks, check_hands, check_tier, hands_allow_missing, lane_graph, need_of,
                    table_required, tier_allow_missing)  # noqa: F401

__all__ = ["route", "route_unit", "route_net", "unit_order", "hands", "tier", "asks", "need_of",
           "table_required", "Stopped", "StepError", "Laid", "AskTable", "enter", "leave"]


class Stopped(Exception):
    """The ``stop`` callable of ``route`` answered true. Raised from the router's own
    per-net hook, so what the nets laid before it were told to ``on_net`` stands (the caller
    holds them); ``Routed`` of the stopped call is not returned."""


def enter(layout, cat, flat=None):
    """A cell layout (``fkp.Layout``) -> the router's (``centres.Layout``). ``flat`` gives the
    corner of a turned instance's frame."""
    return _in(layout, cat, flat)


def leave(layout, cat, node):
    """The router's layout -> a cell layout in ``node`` (``centres.leave``)."""
    return centres.leave(layout, cat, node)


def unit_order(flat, layout):
    """``route.unit_order``: the compile units of a factory in the order a whole build routes them
    (sealed module paths innermost first, then "" for the nets outside every one)."""
    return routemod.unit_order(flat, layout)


def _rows_in(cat, ents):
    """Entities of any record in the factory's frame (the committed layout's, a net file's, a
    seed's) -> the router's rows, each read in its own node."""
    return [centres.entity_in(cat, e, e.node) for e in ents]


def _rows_out(cat, rows, node):
    """The router's rows -> entities in ``node``."""
    return [centres.entity_out(cat, e, node) for e in rows]


def _nets_in(cat, table):
    """{net: entities} -> {net: the router's rows}."""
    return {net: _rows_in(cat, ents) for net, ents in (table or {}).items()}


def _box_in(box):
    """A box (its first and last cells) -> the router's, its last column and row left out."""
    return centres.box_in(box)


def route(flat, layout, cat, *, bounds=None, margin=4, retries=None, limit=60000, blocked=(),
          hand=None, patch=None, ug=None, group_budget=None,
          first=(), skip=(), memo=None, again=(), on_net=None, on_reach=None, seeds=None,
          retry="changed", pipe=None, store=None, keep=(), stale=None, regions=(),
          pinned_hand=None, hand_size=None, costs=None, standing=None, manual=(),
          net_settings=None, asks=None, only=None, kept_seeds=None, hands_allow=None,
          units=None, buildable=None, stop=None, progress=None, progress_every=None):
    """One factory's nets routed: ``route.route_layout`` as it is, behind the step's name.
    -> ``route.Routed`` (``layout`` with the carriers added, ``routed``, ``failed`` {net: why},
    ``kept``, ``patched``, ``again``, ``memo``, ``compiled``, ``passthrough``,
    ``levels``, ``sizing``, ``lines``). Every keyword is ``route_layout``'s, with its meaning.

    **The router's door.** The router holds game centres; this call is where a build's layout
    goes in and comes out:

    - in: ``layout`` (``centres.enter``); ``patch``, ``seeds`` and ``kept_seeds`` ({net:
      entities}, each entity read in its own node); ``bounds`` (a box, its first and last
      cells); what ``on_reach`` answers (entities).
    - out: ``Routed.layout``, a layout in ``layout``'s node (``centres.leave``); the carriers
      ``on_net`` is told, entities in that node.
      ``regions`` ([(mode, Frame, label, patterns)], each frame the cell side's;
      ``centres.regions_in``).
    - the same on both sides: ``blocked`` and ``standing`` (tiles), ``Routed.pressure`` (tiles in a unit's own frame), and everything that
      holds no place (``routed``, ``failed``, ``kept``, ``patched``, ``again``,
      ``memo``, ``compiled``, ``passthrough``, ``levels``, ``sizing``, ``rides``, ``left``,
      ``lines``). ``lines`` is the router's own text.
    - the router's alone, in its form: the entries of ``store`` on disk (``compiled.Store``).

    A net that cannot be routed is a row of ``Routed.failed``, never an error (SPEC J2).

    **Known side effects (against SPEC U2 and B17), all the router's own and left as they are
    until the router lands behind this step:**

    - ``store`` (a ``compiled.Store``): sealed units are read from and written to its folder
      (``out/compiled``) during the call.
    - ``on_net`` / ``on_reach``: the caller's callbacks, which the build's route step uses to
      write each net's file under ``out/design`` the moment it lands. The step itself writes
      nothing.
    - ``route.PROGRESS`` (the progress line's callable) and its clock are module state: two
      calls that interleave mix their progress lines, nothing else (the settings of a call are
      one ``RouteCtx`` since router 5.0, no module global is set).
    - The process's availability snapshot (``fkcore.avail``) and the environment (``FK_NATIVE``)
      are read.
    - (No clock decides a route since router 5.0, SPEC U4: a failed fluid net's passes in other
      orders are counted in net searches, ``group_budget`` x ``fluid_route.SEARCHES_A_SECOND``
      a failed net; the belt nets have no group retry.)

    ``asks`` (SPEC A3): this factory's ask table (``asks``' result), which the router sizes
    every connection to; None: the router makes it with the same function. ``only`` (SPEC B9):
    ``("unit", path)`` or ``("net", names)``, as ``route_unit`` and ``route_net`` pass it.

    ``net_settings`` {scope: ``routesettings.NetSettings``}: the settings each net is routed
    under (``settingwords.resolve``); None: the ones the source writes (SPEC P2: nothing
    escalates on its own). ``m2m`` and ``group_max`` went with router 5.0.

    ``hands_allow`` (5.2.1): the build's allowed short hand kinds (the ``hands`` step's
    ``--allow``), the kinds a carry hand may be; None: the route's own rungs.

    Added by the carry (the prototype's router reads these from a game and a process global):
    ``buildable``: an iterable of prototype names the force can build now (the rungs of a hand
    family it may take, the long hand), or None: nothing known, every rung the catalog has is
    taken (``avail``); ``stop``: a callable polled before each net is searched and each time
    one lands; when it answers true :class:`Stopped` is raised; ``progress``: a callable told
    a line of text, at most every ``progress_every`` seconds (default ``route.PROGRESS_EVERY``),
    in place of ``route.PROGRESS`` for the length of the call."""
    node = layout.node

    def told(net, status, carriers, why, took):
        if stop is not None and stop():
            raise Stopped(f"stopped after {net}")
        if on_net is None:
            return None
        return on_net(net, status, _rows_out(cat, carriers, node), why, took)

    def asked(net, which, k, n):
        if stop is not None and stop():
            raise Stopped(f"stopped before {net}")
        if on_reach is None:
            return None
        mine = on_reach(net, which, k, n)
        return None if mine is None else _rows_in(cat, mine)
    was = (routemod.PROGRESS, routemod.PROGRESS_EVERY)
    if progress is not None:
        routemod.PROGRESS = progress
        if progress_every is not None:
            routemod.PROGRESS_EVERY = float(progress_every)
    try:
        with availmod.using(buildable):
            res = routemod.route_layout(
                flat, _in(layout, cat, flat), cat, bounds=_box_in(bounds), margin=margin,
                retries=retries, limit=limit, blocked=blocked, hand=hand,
                patch=None if patch is None else _nets_in(cat, patch), ug=ug,
                group_budget=group_budget, first=first, skip=skip, memo=memo, again=again,
                on_net=told if (on_net is not None or stop is not None) else None,
                on_reach=asked if (on_reach is not None or stop is not None) else None,
                seeds=None if seeds is None else _nets_in(cat, seeds), retry=retry,
                pipe=pipe, store=store, keep=keep,
                stale=stale, regions=centres.regions_in(regions), pinned_hand=pinned_hand,
                hand_size=hand_size, costs=costs,
                standing=standing, manual=manual, net_settings=net_settings, asks=asks,
                only=only,
                kept_seeds=None if kept_seeds is None else _nets_in(cat, kept_seeds),
                hands_allow=hands_allow, units=units)
    finally:
        routemod.PROGRESS, routemod.PROGRESS_EVERY = was
    res.layout = centres.leave(res.layout, cat, node)
    return res


def route_unit(flat, layout, cat, unit, **settings):
    """SPEC B9, the router for one unit: the nets of ``unit`` (a sealed module's path; "" the
    nets outside every sealed module) that have no carriers in ``layout`` are routed as a whole
    build routes them; every route that stands in ``layout`` is ground; every other net with
    nothing laid is left (``Routed.left``). ``settings``: ``route``'s keywords. A whole
    build's routes are this call for each unit of ``route.unit_order(flat, layout)`` in turn,
    each on the layout the one before returned, with ``units`` the ``Routed.compiled`` rows of
    the calls before (the children's keys and hulls; ``route.route_layout``). -> ``route.Routed``."""
    return route(flat, layout, cat, only=("unit", unit), **settings)


def route_net(flat, layout, cat, net, **settings):
    """SPEC B9, the router for one net (a name, or names and patterns) on the ground as it
    stands in ``layout``. The nets of a unit routed together negotiate for their ground; a net
    routed by this call takes the ground the others left, so a unit routed net by net is not
    the unit routed whole. -> ``route.Routed``."""
    return route(flat, layout, cat, only=("net", net), **settings)


def hands(layouts, flats, cat, *, mode="minimize", allow=None, hand=1, bulk_hand=1,
          downgrade=False, previous=None, models=None, route_hand=None, buildable=None,
          note=None, tables=None, research=None, net_settings=None) -> Laid:
    """Every short hand by what its connector carries (``hands.assign``): the lowest rung of
    ``allow`` that passes the flow, raised only where the ask table's figures need it (SPEC A5).

    ``mode``: ``minimize`` or ``maximize``. ``allow``: inserter prototypes, short hands only,
    required (StepError without it; ``hands.HANDS`` lists the rungs). ``hand`` / ``bulk_hand``: the force's hand sizes. ``downgrade``:
    a hand may go below the one in ``previous`` (the committed layouts). ``models``: factory ->
    its ``rates.solve`` (solved here when not given). ``route_hand``: the hand the route step
    was given, as written; a concrete one pins every tap. ``buildable(name, n)``: whether the
    force can build ``n`` of a prototype now, or None when nothing was read (no rung skipped).
    ``note``: a last report line (where the hand sizes came from).
    ``tables``: factory -> its ask table (``asks``; worked here when not given). The need of each
    hand is what the table asks through it (``table_required``): ``minimize`` is the least hand
    that carries the figure the judge grades.

    ``research`` (5.0.23): None when the caller knows the force's research (what robots can
    build: an availability read), else one sentence saying what it lacks. Then a hand the
    committed layout has keeps its rung (``hands.assign``'s ``hold``), and a factory whose
    hands take the flow's rung unjudged gets a ``research-unknown`` finding (exp10 12-09: a copy
    of a game folder without ``out/avail.json`` built 5 fast hands its original built plain).

    ``net_settings``: factory -> {scope: ``routesettings.NetSettings``}, the settings the route
    step laid each net under (``settingwords.resolve`` of the flat when not given). A net's own
    hand setting (``settings NET: inserter only``) caps the rungs of ``allow`` its hands take,
    as it caps the router.

    The report lines name each net whose inserters top out below their link's need (``too
    thin``): a prediction, no finding (SPEC A1). Findings: ``research-unknown``;
    ``malformed``."""
    from . import hands as handsmod
    from . import routesettings as rsmod
    from . import settingwords as wordsmod
    if allow is None:
        raise hands_allow_missing(mode)
    allow = list(allow)
    check_hands(cat, mode, allow)
    previous = previous or {}
    fixed = _fixed_hands(flats, layouts, route_hand)
    out, lines, checks, changed = dict(layouts), [], [], {}
    for factory, lay in list(layouts.items()):
        flat = flats[factory]
        table = (tables or {}).get(factory) or asks(flat, cat)
        lay, named, nlines, nchecks = _named_machine_hands(factory, flat, lay, cat)
        fixed |= set(named)
        checks += nchecks
        prev = previous.get(factory)
        # the router's door: ``hands.assign`` takes the layout and the committed one as the
        # router holds them, and its layout comes back in this one's node
        clay = _in(lay, cat)
        sctx = rsmod.RouteCtx(net_settings=dict(
            (net_settings or {}).get(factory) or wordsmod.resolve(flat)))
        net_allows = (lambda net, name, s=sctx: s.settings_of(net).hands.allowed(name)) \
            if len(sctx.net_settings) > 1 or sctx.net_settings.get("") != rsmod.NetSettings() \
            else None
        cnew, hlines, ch = handsmod.assign(clay, flat, cat, _in(prev, cat), mode,
                                           allow, hand, bulk_hand, downgrade, fixed, buildable,
                                           model=_model(models, factory, flat),
                                           required=_table_required(flat, clay, cat, table,
                                                                    hand=hand,
                                                                    bulk_hand=bulk_hand),
                                           hold=research is not None, net_allows=net_allows)
        new = centres.leave(cnew, cat, lay.node)
        out[factory] = new
        changed[factory] = {**named, **ch}
        if research is not None:
            free = _flow_rungs(new, prev, ch, allow)
            if free:
                checks.append(Check("research-unknown", factory, (
                    f"{research}: {sum(free.values())} hands the committed layout lacks take the "
                    "flow's rung (" + ", ".join(f"{n} {k}" for k, n in sorted(free.items()))
                    + "); whether robots can build them was not judged")))
        lines += [f"{factory}: {hlines[0]}"] + hlines[1:] + nlines
        checks += _invariant_checks(factory, fkp.invariants(new, cat))
    return Laid(out, lines + ([note] if note is not None else []), checks, changed)


def _fixed_hands(flats, layouts, hand_requested):
    """The keys of the inserters the design names itself: a row whose ``inserter=`` is a prototype
    (not a family word), every tap when the route step was given a concrete hand, and every
    ``Literal``'s entities (a Literal is pinned as it is: ``fkcore.tiers`` pins them too). The
    ``hands`` step leaves them alone."""
    fixed = set()
    for factory, flat in flats.items():
        lay = layouts.get(factory)
        if lay is None:
            continue
        for path, inst in flat.insts.items():
            if inst.kind == "Literal":
                fixed |= {k for k, e in lay.entities.items() if e.owner == path}
                continue
            want = (getattr(inst, "kparams", None) or inst.params).get("inserter")
            if want is None or availmod.is_any(want):
                continue
            fixed |= {k for k, e in lay.entities.items() if e.owner == path}
    if hand_requested and not availmod.is_any(hand_requested):
        for lay in layouts.values():
            fixed |= {k for k, e in lay.entities.items() if e.owner.startswith("~")}
    return fixed


def _named_machine_hands(factory, flat, lay, cat):
    """SPEC R4 for a single machine: ``inserter=`` on a machine that is not a row names the
    hand at each of its connections. Its hands are taps the router lays; each short one becomes the
    named inserter and is the design's from then on (the ``hands`` step leaves it). A long-handed
    one is the router's geometry (it reaches two tiles; renamed, it would reach nothing) and stays,
    with a ``named-hand`` finding. -> (layout, {key: (old, new)}, report lines, checks)."""
    want = {}
    for path, inst in flat.insts.items():
        name = (getattr(inst, "kparams", None) or inst.params).get("inserter")
        if name is None or availmod.is_any(name) or inst.kind == "Literal" \
                or path not in lay.insts and not any(e.owner == path for e in lay.entities.values()):
            continue
        own = {k for k, e in lay.entities.items() if e.owner == path}
        if any(cat.kind(lay.entities[k].name) == "inserter" for k in own if cat.has_entity(
                lay.entities[k].name)):
            continue                    # a row lays its own hands (``_fixed_hands`` keeps them)
        want[path] = (name, own)
    if not want:
        return lay, {}, [], []
    g = lane_graph(lay, cat).graph              # read for its keys and edges alone
    near = {}
    for k, node in g.nodes.items():
        if node.kind != "inserter" or not k.startswith("~"):
            continue
        ends = {d for d, _v in g.succ.get(k, ())} | {a for a, outs in g.succ.items()
                                              for b, _v in outs if b == k}
        for path, (name, own) in want.items():
            if ends & own:
                near[k] = (path, name)
    new, named, lines, checks = lay.copy(), {}, [], []
    for k, (path, name) in sorted(near.items()):
        e = lay.entities[k]
        if e.name == name:
            named[k] = (e.name, e.name)
            continue
        if _reach_of(e.name) != _reach_of(name):
            checks.append(Check("named-hand", f"{factory} {path}",
                                f"{path} names {name}; its hand {k} is a {e.name}, the router's "
                                f"geometry (it reaches {_reach_of(e.name)} tiles), and "
                                "stays"))
            continue
        new.entities[k] = dataclasses.replace(e, name=name)
        named[k] = (e.name, name)
    if named:
        lines.append(f"  {len(named)} hands at machines that name theirs (inserter=): "
                     + ", ".join(f"{k} {v[1]}" for k, v in sorted(named.items())))
    return new, named, lines, checks


def _flow_rungs(new, prev, changed, allow):
    """{prototype: count} of the short hands of ``new`` (the ones of ``allow``) that ``prev`` (the
    committed layout, whose hands are held) lacks, the router's or this step's: the ones a
    research read would have judged."""
    out = {}
    for key, e in new.entities.items():
        if e.name not in allow:
            continue
        if prev is not None and key in prev.entities:
            continue
        if not e.owner.startswith("~") and key not in changed:
            continue
        out[e.name] = out.get(e.name, 0) + 1
    return out


def _reach_of(name):
    """The tiles an inserter reaches: 2 for a long-handed one, else 1."""
    return 2 if "long-handed" in name else 1


def tier(layouts, flats, cat, *, mode="minimize", allow=None, budgets=None, hand=1,
         bulk_hand=1, downgrade=False, every=False, models=None, note=None,
         tables=None) -> Laid:
    """Belt tiers per connector (``tiers.assign``).

    ``mode``: ``minimize``, ``maximize`` or ``yellow``. ``allow``: the tiers it may use
    (``tiers.TIERS``), required (StepError without it) unless mode ``yellow``. ``budgets``:
    {tier: at most this many entities gain it}. ``downgrade``: a belt may go below the tier it
    has. ``every``: ``tier --all``. ``hand``, ``bulk_hand``, ``models``, ``note``, ``tables``: as
    for ``hands``; a lane's need is what the ask table puts through it. Findings: ``malformed``."""
    from . import tiers
    check_tier(mode, allow)
    allow = list(allow) if allow is not None else ["yellow"]
    out, lines, checks, changed = dict(layouts), [], [], {}
    for factory, lay in list(layouts.items()):
        flat = flats[factory]
        table = (tables or {}).get(factory) or asks(flat, cat)
        # the router's door: ``tiers.assign`` takes the layout as the router holds it, and its
        # layout comes back in this one's node
        clay = _in(lay, cat)
        cnew, tlines, ch = tiers.assign(flat, clay, cat, mode, allow, budgets or {},
                                        hand=hand, bulk_hand=bulk_hand, downgrade=downgrade,
                                        model=_model(models, factory, flat),
                                        every=every,
                                        required=_table_required(flat, clay, cat, table,
                                                                 hand=hand, bulk_hand=bulk_hand))
        new = centres.leave(cnew, cat, lay.node)
        out[factory] = new
        changed[factory] = ch
        lines += [f"{factory}: {tlines[0]}"] + tlines[1:]
        checks += _invariant_checks(factory, fkp.invariants(new, cat))
    return Laid(out, lines + ([note] if note is not None else []), checks, changed)
