"""The router's door: ``steps.route``, ``route_unit``, ``route_net``, ``hands`` and ``tier`` of
the prototype, carried with the plumbing they need (see this package's ``__init__`` for the
forms of everything below).

The router holds its own rows, by origin cell, with half-open boxes (``rows.Layout``); a build
holds ``fkp.Layout``. ``_in`` / ``rows.leave`` are the one way across, and these functions are where a layout goes in
and comes out. ``route``'s keywords are ``route.route_layout``'s, with its meaning, and three
more that this module adds: ``buildable`` (what the force can build now, a plain set of names:
the stand-in ``avail`` reads it), ``stop`` (a callable polled between nets; true raises
:class:`Stopped`) and ``progress`` (a callable told a line of text every ``progress_every``
seconds, in place of ``route.PROGRESS``).
"""
from __future__ import annotations

import dataclasses

from . import avail as availmod
from . import rows as rowsmod
from . import fkp
from . import route as routemod
from .elaborate import Check
from .steps import (AskTable, Laid, StepError, _in, _invariant_checks, _model, _table_required,
                    asks, check_hands, check_tier, hands_allow_missing, lane_graph, need_of,
                    table_required, tier_allow_missing)  # noqa: F401

__all__ = ["route", "asks", "need_of", "table_required", "Stopped", "StepError", "Laid",
           "AskTable"]


class Stopped(Exception):
    """The ``stop`` callable of ``route`` answered true. Raised from the router's own
    per-net hook, so what the nets laid before it were told to ``on_net`` stands (the caller
    holds them); ``Routed`` of the stopped call is not returned."""


def _rows_in(cat, ents):
    """Entities of any record in the factory's frame (the committed layout's, a net file's, a
    seed's) -> the router's rows, each read in its own node."""
    return [rowsmod.entity_in(cat, e, e.node) for e in ents]


def _rows_out(cat, rows, node):
    """The router's rows -> entities in ``node``."""
    return [rowsmod.entity_out(cat, e, node) for e in rows]


def _nets_in(cat, table):
    """{net: the router's rows} -> {net: copies of them}."""
    return {net: [rowsmod.row_copy(e) for e in ents] for net, ents in (table or {}).items()}


def _box_in(box):
    """A box (its first and last cells) -> the router's, its last column and row left out."""
    return rowsmod.box_in(box)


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

    **The router's door.** The router holds its own rows; this call is where a build's layout
    goes in and comes out:

    - in: ``layout``, a router layout (``rows.Layout``, posed by ``fk.router.problem.pose``),
      and ``patch``, ``seeds`` and ``kept_seeds`` ({net: rows}), each copied for the search;
      ``bounds`` (a box, its first and last cells); what ``on_reach`` answers (entities).
    - out: ``Routed.layout``, a layout in ``layout``'s node (``rows.leave``); the carriers
      ``on_net`` is told, entities in that node.
      ``regions`` ([(mode, Frame, label, patterns)], each frame the cell side's;
      ``rows.regions_in``).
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
                flat, rowsmod.copied(layout), cat, bounds=_box_in(bounds), margin=margin,
                retries=retries, limit=limit, blocked=blocked, hand=hand,
                patch=None if patch is None else _nets_in(cat, patch), ug=ug,
                group_budget=group_budget, first=first, skip=skip, memo=memo, again=again,
                on_net=told if (on_net is not None or stop is not None) else None,
                on_reach=asked if (on_reach is not None or stop is not None) else None,
                seeds=None if seeds is None else _nets_in(cat, seeds), retry=retry,
                pipe=pipe, store=store, keep=keep,
                stale=stale, regions=rowsmod.regions_in(regions), pinned_hand=pinned_hand,
                hand_size=hand_size, costs=costs,
                standing=standing, manual=manual, net_settings=net_settings, asks=asks,
                only=only,
                kept_seeds=None if kept_seeds is None else _nets_in(cat, kept_seeds),
                hands_allow=hands_allow, units=units)
    finally:
        routemod.PROGRESS, routemod.PROGRESS_EVERY = was
    res.layout = rowsmod.leave(res.layout, cat, node)
    return res


