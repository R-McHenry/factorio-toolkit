"""fkcore.routestep: the route step of a build (SPEC part 7, part 9, U2, U4).

The step has three parts, and only the first and the last touch files:

- ``read_design`` reads what the builds before left for one factory: the net records
  (``out/design/<factory>/nets``, ``fkcore.design``) and the layout the last route step left
  where it is newer than the committed ``.fkp``. It returns data (``Design``). ``read_inputs``
  reads what the core takes besides: the compile store's entries for the build's sealed
  modules and what robots can build (``Inputs``).
- ``route_factory`` is the core, a function from data to data: the netlist, the layout, the
  net records, the settings, the ask table, the force, the compile store as read and the
  availability go in; the routed layout, the report, the net records and the store entries to
  write come out (``Routed``). It reads no file and writes none.
- ``write_design`` writes what the core returned: each net's record, the records to remove,
  the pressure record, the units record and the compile store's new entries.

``route_step`` is the caller a ``Build`` runs: it parses the step's options (``Settings``),
works each factory's ground (``Ground``: blocked tiles, keep-outs, footprints), reads the
design, calls the core and writes. While the core runs it tells the caller each net as it
lands (``on_net``), and the caller writes that net's record at once, so a build that stops
keeps the nets it laid.

What the core decides, for each net:

- **pinned**: a committed route goes to the router, which keeps it, patches it or lays the net
  again (``route --only stale``, ``_pinned_routes``; ``route --module X``, ``_module_pinned``);
- **held** and **manual**: the designer's whole route stands as the record has it
  (``_held_nets``); a held route that does not connect is completed around its pieces;
- **seeded**: the designer's pieces stand and the router lays the rest through them;
- **standing**: with ``--keep standing`` every route that stands goes to the router as it is;
  with ``--failed keep`` a net that fails keeps the route that stood;
- **laid again** (SPEC S2): a kept route whose ask rose and that no longer carries it, or
  whose lanes carry another net's items.

The designer's words (``seed``, ``unroute``, ``hold``: SPEC S4, S5) are here too: they write
net records before the route step reads them (``designer_step``, ``source_words``).

The ground functions (``frame_blocked``, ``source_keep_out``, ``frame_standing``) give the
tiles of a factory's frame nothing may be laid on; the cover steps read them as well.

The compile store (``fkcore.compiled``, a cache: SPEC U1) goes to the core read, with its
writes held; what robots can build is the build's availability snapshot (``fkcore.avail``, read
from ``out/avail.json`` when the build opens), the process's snapshot while the core runs.
"""
from __future__ import annotations

import copy
import dataclasses
import json
import os
import time
from dataclasses import dataclass, field

from . import avail as availmod
from . import cells
from . import compiled as compiledmod
from . import connect, design, expand, fkb, fkp, rekey, route
from . import settingwords as wordsmod
from . import steps as stepsmod
from . import terrain as terrainmod
from .elaborate import LEVEL_NETS, Check
from .steps import StepError, _classify, _invariant_checks

__all__ = ["Settings", "Ground", "Design", "Inputs", "Routed", "read_design", "read_inputs",
           "route_factory", "write_design", "route_step", "designer_step", "source_words", "route_name",
           "net_ask", "ask_rose", "frame_blocked", "terrain_blocked", "frame_standing",
           "source_keep_out", "PATCH_ATTR"]

#: the ``.fkp`` row attribute of a piece a script's patch set (``fkcore.script``): a row of
#: the committed layout that carries it is a seed of its net (SPEC S7)
PATCH_ATTR = "patch"


@dataclass
class Settings:
    """The route step's options as values (``settings`` reads them from the step's words).

    ``only``: ``all`` or ``stale`` (keep the committed routes that still fit). ``module``: a
    sealed instance whose nets alone are laid again. ``again``: the nets asked for again
    (``NET[,NET]``, an instance's path, ``all``). ``keep``: ``standing`` or "". ``area``: a box
    (first and last cells) whose nets alone are routed, and ``area_text`` as written.
    ``first``, ``skip``: net patterns. ``retry_failed``: ``changed``, ``always``, ``never``.
    ``failed``: ``keep`` or ``drop``. ``group_budget``: what a failed fluid net's other orders
    get. ``limit``, ``retries``: the search's. ``hand``: the inserter the route lays, and
    ``hand_word`` as the script wrote it (``any``: the hands step may raise it).
    ``hands_allow``: the kinds a carry hand may be, or None. ``ug``: the fastest tier a
    ribbon's tunnels may have, ``ug_note`` the line saying how it was chosen. ``pipe``: (pipe,
    pipe-to-ground). ``costs``: the search's prices. ``rungs``: the build's settings words
    (``route --settings``). ``fresh``: nothing of the builds before is read."""
    only: str = "all"
    module: str = ""
    again: str = ""
    keep: str = ""
    area: tuple | None = None
    area_text: str = ""
    first: tuple = ()
    skip: tuple = ()
    retry_failed: str = "changed"
    failed: str = "keep"
    group_budget: float = route.FLUID_BUDGET
    limit: int = 60000
    retries: object = None
    hand: str = "inserter"
    hand_word: str = "any"
    hands_allow: list | None = None
    ug: str = "yellow"
    ug_note: str | None = None
    pipe: tuple = ()
    costs: dict | None = None
    rungs: object = ()
    fresh: bool = False


@dataclass
class Ground:
    """One factory's ground for the route step, in the factory's frame. ``blocked``: the tiles
    nothing may be laid on (terrain and keep-outs). ``terrain``: the terrain's alone. ``kept``:
    the source's keep-outs and claims. ``standing``: the standing fluid carriers' join tiles
    (``terrain.frame_fluid``), or None. ``regions``: the route footprints [(mode, Frame,
    expression, patterns)]. ``lines``, ``region_lines``: what the report says of each.
    ``has_terrain``: whether a terrain was read."""
    blocked: frozenset = frozenset()
    terrain: frozenset = frozenset()
    kept: frozenset = frozenset()
    standing: object = None
    regions: tuple = ()
    lines: list = field(default_factory=list)
    region_lines: list = field(default_factory=list)
    has_terrain: bool = False


@dataclass
class Design:
    """What the builds before left for one factory (``read_design``). ``records``: {net:
    record} of its net files as written (``design.read_all``). ``last``: the layout the last
    route step left (``design.layout``), where that step ran after the committed ``.fkp`` was
    written or a net file was edited by hand since; else None."""
    records: dict = field(default_factory=dict)
    last: object = None


@dataclass
class Routed:
    """The route step's result for one factory (``route_factory``).

    ``layout``: the layout as routed. ``routed``: the router's own result (``route.Routed``).
    ``lines``, ``checks``: the report and the findings. ``net_settings``: {scope: NetSettings}
    the nets were routed under. ``clear_clog``: the ``where`` of the CLOG findings a one-hand
    route answers. What the caller writes (``write_design``): ``nets`` [(net, record
    keywords)] in order, each ``design.write_net``'s arguments; ``remove`` [net]: the records
    of nets the design no longer has; ``pressure``: (units, whether routes were laid);
    ``units``: the sealed units as keyed; ``compiled``: what the compile store was given
    ({entry path: entry}, {module: key}), for ``compiled.write``."""
    layout: object
    routed: object
    lines: list = field(default_factory=list)
    checks: list = field(default_factory=list)
    net_settings: dict = field(default_factory=dict)
    clear_clog: set = field(default_factory=set)
    nets: list = field(default_factory=list)
    remove: list = field(default_factory=list)
    pressure: tuple = ((), False)
    units: dict = field(default_factory=dict)
    compiled: tuple = ({}, {})


@dataclass
class Inputs:
    """What the route core reads besides one factory's design files (``read_inputs``).
    ``store``: the compile store (``compiled.Store``) with the entries of the build's sealed
    modules read and its writes held, or None (nothing stored or laid from the store).
    ``avail``: what robots can build (``avail.Snapshot``)."""
    store: object = None
    avail: object = None


# -- the read step and the write -------------------------------------------------------------------
def read_design(out, root, factory, last=True):
    """The design files of ``factory`` as data (SPEC U2): its net records, and the layout the
    last route step left where it is the newer design. ``out``: the game folder's ``out``;
    ``root``: the game folder (the committed ``.fkp`` stands there). ``last``: False leaves
    the last layout unread. -> ``Design``.

    The last route step's layout is the newer one when that step ran after the committed
    ``.fkp`` was written (``design.routed_since``: a hash and a sequence number in the design
    files, no file time), or when a net file was edited by hand since (``edited``: its
    carriers are not the ones the route step wrote)."""
    records = design.read_all(out, factory)
    want, last = last, None
    base = os.path.join(design.folder(out, factory), "base.fkp")
    committed = os.path.join(root, f"{factory}.fkp")
    if want and os.path.exists(base):
        if design.routed_since(out, factory, committed) or any(
                r["edited"] for r in records.values()
                if r["status"] in ("routed", "kept", "patched")):
            last = design.layout(out, factory)
    return Design(records, last)


def read_inputs(out, flats, *, store=None, more=(), avail=None):
    """The compile store and the availability read as data for ``route_factory`` (SPEC U2).
    ``store``: the store folder (``out/compiled`` as a build names it), or None for none;
    ``more``: other builds' store folders, read only. Every entry of a sealed module of
    ``flats`` ({factory: Flat}) is read now; the store's writes are held for
    ``write_design``. ``avail``: the build's snapshot (``avail.Snapshot``), else
    ``out/avail.json`` is read. -> ``Inputs``."""
    if avail is None:
        avail = availmod.load(os.path.dirname(os.path.abspath(out)))
    if not store:
        return Inputs(None, avail)
    st = compiledmod.Store(store, more=more, locked=avail.locked, held=True)
    modules = set()
    for flat in flats.values():
        for path in getattr(flat, "sealed", ()) or ():
            inst = flat.insts.get(path)
            if inst is not None and (inst.module or inst.kind):
                modules.add(compiledmod.module_name(inst.module or inst.kind))
    return Inputs(st.read(sorted(modules)), avail)


def write_design(out, factory, got, store=None):
    """Write what ``route_factory`` returned for ``factory``: the net records, the records
    removed, the pressure record, the units record and what the compile store was given
    (into ``store``, the store folder)."""
    writes, points = got.compiled
    if writes or points:
        compiledmod.write(store, writes, points)
    for net in got.remove:
        try:
            os.remove(design.net_path(out, factory, net))
        except OSError:
            pass
    for net, kw in got.nets:
        design.write_net(out, factory, net, **kw)
    units, laid = got.pressure
    design.write_pressure(out, factory, units, routed=laid)
    try:
        folder = design.folder(out, factory)
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "units.json"), "w", encoding="utf-8", newline="\n") as fh:
            json.dump(got.units, fh, indent=1)
    except OSError:
        pass


def _net_factories(flats, net, factory=None):
    """The factories whose netlist has ``net``, a net or a lane pair ``A|B`` (all of them, or
    ``factory``)."""
    return [f for f, flat in flats.items()
            if _known(flat, net) and factory in (None, "", f)]


def _known(flat, net):
    """Whether ``net`` names a net of ``flat`` or one of its lane pairs (``A|B``)."""
    return net in flat.nets or net in (getattr(flat, "pairs", None) or {})


def designer_keys(out, factory, lay):
    """The layout keys of the designer's route pieces that stand in ``lay`` (SPEC S1,
    ``design.owners``): what the judge takes as ``seeds``."""
    return {k for rec in design.read_all(out, factory).values()
            for k, o in design.owners(rec).items() if o == "designer"} & set(lay.entities)


def route_name(flat, net):
    """The name the route step lays ``net`` under: a net of a lane pair is laid with the pair as
    one job (``pairs.merge``), its carriers keyed and filed under ``A|B``; any other net is its
    own. A seed, unroute or hold on ``fe_o2`` of ``lanes fe_o2 | fe_c2`` goes to the pair's
    file, the one the pair's job reads."""
    for key, members in (getattr(flat, "pairs", None) or {}).items():
        if net in members:
            return key
    return net


def _seed(out, factory, net, texts, said, flat=None, fresh=False):
    """The designer's ``seed`` (SPEC S4): these pieces stand and the toolkit completes the route
    around them. The net's file becomes a seed of them (``design.seed``) unless it has exactly
    that seed already, so the same word on every build routes the net once. A net of a lane
    pair seeds the pair's file, its pieces written as that net's own belt (``net=A``); pieces
    of the pair (``seed "A|B"``) are the trunk both ride. -> report line."""
    key = route_name(flat, net) if flat is not None else net
    try:
        ents = design.pieces(texts, key)
    except ValueError as exc:
        raise StepError(f"{said} {net}: a piece is 'NAME X,Y DIR [ug=in|out]', as a net file "
                        f"writes its carriers: {exc}") from None
    rec = design.read_net(design.net_path(out, factory, key))
    pair = f" (laid with its lane pair {key})" if key != net else ""
    # a fresh build routes only the seeds written as ``seeded`` this build (``route``): one
    # already in the file from the build before is written again, so every fresh build routes
    # the net through its seed whether or not the build before laid it
    if design.seeded_with(rec, ents, label=net) and not fresh:
        if rec.get("status") == "unrouted":
            # a seed the last build could not lay: the net stands on its old route, not the seed
            return (f"{factory} net {net}: its seed ({len(ents)} pieces){pair} did not route on "
                    "the last build, and the route step tries it again: "
                    f"{rec.get('why') or 'no reason recorded'}")
        return f"{factory} net {net}: its seed stands ({len(ents)} pieces){pair}"
    design.seed(out, factory, key, ents, label=net)
    return (f"{factory} net {net}: seeded with {len(ents)} pieces{pair}; the route step lays "
            "the rest of it through them")


def _unroute(out, factory, net, said):
    """The designer's ``unroute`` (SPEC S4): discard the route. The route step lays the net
    again. -> report line."""
    path = design.net_path(out, factory, net)
    why = f"{design.UNROUTED_BY_YOU} ({said})"
    if design.set_status(out, factory, net, "unrouted", why) is None:
        design.write_net(out, factory, net, "unrouted", [], why)
        assert os.path.exists(path)
    return f"{factory} net {net}: unrouted; the route step lays it again"


def _hold(out, factory, net):
    """``hold``: the net's whole current route is the designer's and stands (``status: held``,
    as ``fk hold`` writes it). SPEC S5 wants this to be a seed of every piece; a net file seeded
    with its whole route does not route on this router (``no way out of the seed``), so the
    hold stays its own status and ``design.owners`` reads every piece of it as the designer's.
    -> (report line, a finding or None)."""
    rec = design.read_net(design.net_path(out, factory, net))
    if rec is None or not rec["ents"]:
        return (f"{factory} net {net}: no route to hold yet",
                Check("hold", f"{factory} net {net}",
                      "hold: the net has no route yet, so there is nothing to keep; it is "
                      "routed as any other and held from the next build"))
    if rec["status"] not in design.YOURS:
        design.set_status(out, factory, net, "held")
    return f"{factory} net {net}: held: its {len(rec['ents'])} pieces stand as they are", None


def designer_step(b, args, word):
    o = fkb.opts(args, factory="")
    words = o.get("_", [])
    if not words:
        raise StepError(f"{word}: name the net" + (" and its pieces" if word == "seed" else ""))
    net, rest = words[0], words[1:]
    if word == "seed" and not rest:
        raise StepError(f"seed {net}: name its pieces, like seed {net} 'splitter 11,30 S' "
                        "(hold seeds the whole route)")
    if word != "seed" and rest:
        raise StepError(f"{word} {net}: takes one net")
    where = _net_factories(b.flats, net, o["factory"])
    if not where:
        return [], [Check(word, f"net {net}", f"{word}: no factory's netlist has a net {net}")]
    lines, checks = [], []
    for f in where:
        flat = b.flats[f]
        if word == "seed":
            lines.append(_seed(b.out, f, net, rest, "seed, the build script", flat=flat,
                               fresh=b.fresh))
        elif word == "unroute":
            lines.append(_unroute(b.out, f, route_name(flat, net), "unroute, the build script"))
        else:
            line, c = _hold(b.out, f, route_name(flat, net))
            lines.append(line)
            checks += [c] if c else []
    return lines, checks


def source_words(b):
    """The designer's ``seed`` and ``unroute`` lines of the ``.fk`` sources (SPEC S4), written
    to the net files as the script calls of the same names write them. Run before each route
    step. -> (report lines, findings)."""
    lines, checks = [], []
    for factory, flat in b.flats.items():
        for net, line in getattr(flat, "unroutes", ()):
            if not _known(flat, net):
                checks.append(Check("unroute", f"{factory} net {net}",
                                    f"unroute {net}: the design has no net {net}", line))
            else:
                lines.append("  source    " + _unroute(b.out, factory, route_name(flat, net),
                                                       "unroute, the source"))
        for net, texts, line in getattr(flat, "seeds", ()):
            if not _known(flat, net):
                checks.append(Check("seed", f"{factory} net {net}",
                                    f"seed {net}: the design has no net {net}", line))
                continue
            try:
                lines.append("  source    " + _seed(b.out, factory, net, texts, "seed",
                                                    flat=flat, fresh=b.fresh))
            except StepError as exc:
                checks.append(Check("seed", f"{factory} net {net}", str(exc), line))
    return lines, checks


# -- the step, as a Build runs it ------------------------------------------------------------------
def settings(b, args):
    """The route step's words as ``Settings``. -> (Settings, the options as read, report
    lines). ``b``: the build (its layouts and committed layouts say how many inserters the
    hand choice must cover)."""
    # the routing policy is the build script's: --group-budget S (what a failed fluid net's
    # other orders get), --first NET,... (patterns too: mall/*), --skip NET,... (left to the
    # player, reported manual); --retry-failed changed|always|never (a net that failed last
    # build), --failed keep|drop (a net that fails now keeps the route that stands, or loses
    # it), --area X0,Y0,X1,Y1 (only the nets there are routed; the rest stand)
    o = fkb.opts(args, only="all", effort="normal", hand="any", module="", again="", ug="any",
                 group_budget=route.FLUID_BUDGET, group_max=8, first="",
                 skip="", retry_failed="changed", failed="keep", area="", compiled="yes",
                 reuse_lab=False, compile="", pipe="", store="", keep="", avoid="", within="",
                 cost="", ladder="", settings="", hands="", **{"try": "", "for": ""})
    # --hands inserter,fast-inserter: the kinds a carry hand may be
    hands_allow = _route_hands(b.plan_steps, o)
    # --cost belt=2,ug=8,split=5 (route.PRICE_KEYS): the prices the search weighs by
    if o["cost"] is True:
        raise StepError("route --cost KEY=PRICE,... (belt, turn, ug, split, tap, long_tap, carry, "
                        "chest, belts, or an item's name)")
    try:
        costs = route.parse_costs(str(o["cost"] or ""))
    except ValueError as e:
        raise StepError(str(e)) from None
    # --settings "far off, ground weight 2, share off" (fkcore.settingwords; without spaces
    # far=off,ground=*2,share=off): the build's settings, under the source's. --ladder is
    # another name of the same option
    words = o["settings"] or o["ladder"]
    if words is True:
        raise StepError("route --settings SETTING,... (fkcore.settingwords: far off, count 2, "
                        "ground weight 2, share off, accept far)")
    try:
        rungs = wordsmod.parse(str(words or ""))
    except ValueError as e:
        raise StepError(f"route --settings: {e}") from None
    s = Settings(costs=costs, rungs=rungs, hands_allow=hands_allow, fresh=bool(b.fresh),
                 hand_word=str(o["hand"]))
    if o["try"] or o["compile"]:
        return s, o, []
    if o["retry_failed"] not in ("changed", "always", "never"):
        raise StepError(f"route --retry-failed changed|always|never, got {o['retry_failed']!r}")
    if o["failed"] not in ("keep", "drop"):
        raise StepError(f"route --failed keep|drop, got {o['failed']!r}")
    # --keep standing: every net with carriers standing is held, unless --again names it
    keep = str(o["keep"] or "")
    if keep not in ("", "standing"):
        raise StepError(f"route --keep standing, got {keep!r}")
    s.only, s.module, s.again, s.keep = str(o["only"]), str(o["module"] or ""), \
        str(o["again"] or ""), keep
    s.area, s.area_text = (_area(o["area"]) if o["area"] else None), str(o["area"] or "")
    s.first = tuple(p for p in str(o["first"]).split(",") if p)
    s.skip = tuple(p for p in str(o["skip"]).split(",") if p)
    s.retry_failed, s.failed = str(o["retry_failed"]), str(o["failed"])
    s.group_budget = float(o["group_budget"])
    s.limit, s.retries = (400000, None) if o["effort"] == "high" else (60000, None)
    s.hand, _note = availmod.choose("hand", o["hand"], need=stepsmod._need(
        b.layouts, b.previous, b.cat, "inserter"))
    lines = route.price_lines(costs)
    s.ug, s.ug_note = _ribbon_ug(str(o["ug"]), _tier_list(b) if availmod.is_any(str(o["ug"]))
                                 else None)
    s.pipe = _pipe(b.cat, o["pipe"], lines)
    return s, o, lines


def _store(b, o):
    """The compile store folder the route step uses (``fkcore.compiled``): the game folder's
    ``out/compiled``; ``--store DIR`` elsewhere, ``--store none`` (or ``--compiled no``, or a
    fresh build) to lay every module afresh; ``--reuse-lab`` reads the lab builds' own stores
    too. -> (folder or None, [folders read only])."""
    store = str(o["store"]) or b.compiled or os.path.join(b.out, "compiled")
    if store.lower() in ("none", "no", "off") or str(o["compiled"]) == "no" or b.fresh:
        return None, []
    if not os.path.isabs(store):
        store = os.path.join(b.root, store)
    return store, _compiled_dirs(b.root, o["reuse_lab"])


def ground_of(b, factory, flat, lay, footprints, lines):
    """``factory``'s ``Ground`` for the route step: the blocked tiles, the keep-outs and the
    footprints in its frame. ``footprints``: the step's (``--avoid``, ``--within``) and the
    design's own, in surface tiles."""
    g = Ground(has_terrain=b.ground is not None)
    g.blocked = frame_blocked(b, factory, lay.size)
    g.lines = list(dict.fromkeys(getattr(b, "keep_out_lines", {}).get(factory, ())))
    g.kept = source_keep_out(b, factory, lay.size)
    g.terrain = terrain_blocked(b, factory, lay.size)
    g.standing = frame_standing(b, factory, lay.size)
    g.regions = _factory_regions(b.surface, factory, flat, footprints, g.region_lines)
    return g


def route_step(b, args):
    """The route step of the build ``b`` (``Build.route``): every laid-out factory's nets
    routed. Reads each factory's design files (``read_design``), calls the core
    (``route_factory``) and writes what it returns (``write_design``); the layouts, the
    settings the nets were routed under and the hand asked for are put on the build.
    -> (report lines, findings)."""
    s, o, lines = settings(b, args)
    if o["try"]:
        return _route_try(b, str(o["try"]))
    if o["compile"]:
        return _route_compile(b, str(o["compile"]), str(o["hand"]), s.costs, s.rungs)
    folder, more = _store(b, o)
    inputs = read_inputs(b.out, {f: b.flats[f] for f in b.layouts}, store=folder, more=more,
                         avail=availmod.snapshot())
    b.hand_requested = s.hand_word
    force = b.force_now()
    checks = []
    fps = _route_footprints(b.root, b.cat, o, lines)
    for factory, lay in list(b.layouts.items()):
        flat = b.flats[factory]
        net_fps = _net_footprints(b.root, b.cat, factory, flat, lines)
        ground = ground_of(b, factory, flat, lay, fps + net_fps, lines)
        d = read_design(b.out, b.root, factory,
                        last=s.only == "stale" and not s.module and not s.fresh)
        design.write_base(b.out, factory, lay, committed=os.path.join(b.root, f"{factory}.fkp"))

        def on_net(net, kw, f=factory):
            design.write_net(b.out, f, net, **kw)

        def on_reach(net, which, k, n, f=factory):
            design.write_now(b.out, f, f"route, {which}: {k + 1} of {n}, {net}")
        try:
            got = route_factory(flat, lay, d.records, s, b.tables.get(factory), force,
                                cat=b.cat, factory=factory, previous=b.previous.get(factory),
                                last=d.last, renames=b.renames.get(factory), ground=ground,
                                store=inputs.store, avail=inputs.avail, on_net=on_net,
                                on_reach=on_reach, echo=b.echo)
        finally:
            design.clear_now(b.out, factory)
        write_design(b.out, factory, got, store=folder)
        b.net_settings[factory] = got.net_settings
        b.layouts[factory] = got.layout
        if got.clear_clog:
            b.found = [(st, c) for st, c in b.found
                       if not (c.code == "CLOG" and c.where in got.clear_clog)]
        lines += got.lines
        checks += got.checks
    if s.ug_note and any(ln.lstrip().startswith("ribbon ") for ln in lines):
        lines.append(f"  {s.ug_note}")
    return lines, checks


# -- the core --------------------------------------------------------------------------------------
def route_factory(flat, lay, records, settings, asks, force, *, cat, factory, previous=None,
                  last=None, renames=None, ground=None, store=None, avail=None, on_net=None,
                  on_reach=None, echo=None):
    """One factory's nets routed: a function from data to data (SPEC U2).

    In: ``flat`` (the netlist), ``lay`` (the layout as placed), ``records`` ({net: record}: the
    net records as the builds before and the designer's words left them), ``settings``
    (``Settings``), ``asks`` (the factory's ask table, or None for one worked here) and
    ``force`` (``steps.Force``: the hands). ``cat``: the catalog. ``factory``: its name.
    ``previous``: the committed layout. ``last``: the layout the last route step left
    (``Design.last``). ``renames``: {old path: new path} of this build's placement.
    ``ground``: its ``Ground``. ``store``: the compile store as ``read_inputs`` reads it (its
    entries read, its writes held), or None. ``avail``: what robots can build
    (``avail.Snapshot``), the process's snapshot for the call; None: the process's as it is.

    Out: ``Routed``: the layout, the report, the findings, the net records and the compile
    store's entries to write. With a store from ``read_inputs`` it reads no file and writes
    none: the caller writes (``write_design``).

    ``on_net(net, keywords)``: told each net as it lands, with its record's keywords
    (``design.write_net``'s), for a caller that saves it at once. ``on_reach(net, which, k,
    n)``: told the net the router reaches. ``echo``: where the router's progress lines go."""
    with availmod.using(avail):
        got = _route_factory(flat, lay, records, settings, asks, force, cat=cat,
                             factory=factory, previous=previous, last=last, renames=renames,
                             ground=ground, store=store, on_net=on_net, on_reach=on_reach,
                             echo=echo)
    if store is not None and getattr(store, "held", False):
        got.compiled = store.take()
    return got


def _route_factory(flat, lay, records, settings, asks, force, *, cat, factory, previous,
                   last, renames, ground, store, on_net, on_reach, echo):
    s = settings
    ground = ground or Ground()
    lines, checks = [], []
    now = dict(records)                  # the records as the step leaves them, net by net
    pinned, again = {}, {}
    from_last = set()                    # the nets whose route the last route step laid
    if s.module:
        if s.module not in flat.insts or s.module not in flat.sealed:
            lines.append(f"{factory}: --module {s.module} is not a sealed instance here")
        else:
            pinned, again = _module_pinned(flat, previous, cat, s.module)
    elif s.only == "stale":
        pinned, again = _pinned_routes(flat, lay, previous, cat)
        if not s.fresh:
            pinned, again = _with_last_routes(cat, flat, lay, rekey.layout(last, renames),
                                              pinned, again, from_last)
    # the net records the last route step left; none for a fresh build
    every = rekey.records(records, renames)
    recs = {} if s.fresh else every
    if s.fresh:
        lines.append(f"{factory}: fresh (fk build --fresh): no committed .fkp, last route, "
                     "failure memo or compiled module read; every net laid anew")
    for net, rec in sorted(recs.items()):
        if rec["status"] == "unrouted" and rec["why"].startswith(design.UNROUTED_BY_YOU):
            pinned.pop(net, None)
            again[net] = "unrouted by you (fk unroute)"
    recs, said = _source_holds(flat, recs)
    # the settings of this factory, and the nets whose route was laid under others (a fresh
    # build reads no earlier route, and still the designer's own lines)
    lads = _net_settings(flat, recs if not s.fresh else every, s.rungs, factory, lines)
    ladctx = route.RouteCtx(net_settings=dict(lads))

    def used(net):
        return wordsmod.used(flat, net, ladctx.settings_of(net))
    for net in sorted(pinned):
        rec = recs.get(net)
        if wordsmod.relaid(flat, net, ladctx.settings_of(net), rec["used"] if rec else ""):
            pinned.pop(net)
            again[net] = ("its settings changed (laid under: "
                          f"{(rec['used'] if rec else '') or 'the default'}; now: "
                          f"{used(net) or 'the default'})")
    lay, held, held_lines = _held_nets(cat, flat, lay, recs)
    # a manual record with no carriers leaves its net to the player as well: nothing of it is
    # laid, searched or kept from the committed .fkp
    yours = sorted(n for n, rec in recs.items() if rec["status"] == "manual"
                   and all(m in flat.nets for m in fkp.net_names(n) or [n]))
    for net in [*held, *yours]:
        pinned.pop(net, None)
        again.pop(net, None)
    lines += [f"{factory}: {line}" for line in held_lines]
    old = _old_routes(previous, recs)
    changed = {q for q, c in _classify(lay, previous).items() if c in ("stale", "new")}
    stale_kept = {}
    if s.keep:
        lines += _keep_standing(cat, factory, lay, old, pinned, again, held, changed,
                                stale_kept)
    stood, inside = {}, set()
    if s.area is not None:
        # route --area: every net with a carrier or a connection there is routed again, and every
        # other route stands exactly as it is (held for this build), whatever the router thinks
        inside = _nets_in_area(cat, flat, lay, old, s.area)
        out_ = {n: {"status": "held", "ents": ents} for n, ents in old.items()
                if n not in inside and n not in held and n in flat.nets}
        lay, stood, stood_lines = _held_nets(cat, flat, lay, out_)
        lines += [f"{factory}: {ln.replace('held ', 'stands ', 1)}" for ln in stood_lines
                  if "left out" in ln]
        for net in stood:
            pinned.pop(net, None)
            again.pop(net, None)
        for net in sorted(inside):
            if net in flat.nets and net not in held:
                pinned.pop(net, None)
                again[net] = "in the area (route --area)"
        lines.append(f"{factory}: route --area {s.area_text}: {len(inside)} nets there routed "
                     f"again, {len(stood)} outside stand as they are")
    # fk seed: carriers the player pinned; the router lays the rest of the net through them
    seeds = {n: design.seed_of(r) for n, r in recs.items()
             if r["seed"] and _known(flat, n) and n not in held}
    if s.fresh:
        # a fresh build reads no earlier route, but the designer's seeds of this build (the
        # source's and the script's ``seed`` words, written as ``seeded``) stand all the same
        # (SPEC S4)
        for n, r in every.items():
            if r["seed"] and r["status"] == "seeded" and _known(flat, n):
                seeds[n] = design.seed_of(r)
                again[n] = "seeded by you (fk seed)"
    for net, rec in sorted(recs.items()):
        if net in seeds and rec["status"] == "seeded":
            pinned.pop(net, None)
            again[net] = "seeded by you (fk seed)"
        elif net in seeds and rec["status"] == "unrouted" and net in pinned:
            # a seed the last route step could not lay through. What the committed .fkp has
            # of the net is the route that stood before it (route --failed keep), never one
            # through the seed: it is tried again, and fails again saying why
            pinned.pop(net, None)
            again[net] = "seeded by you (fk seed); the last build could not lay it through " \
                "the seed"
    asked_again = set()
    if s.again:
        asked_again, unknown = _asked(flat, s.again)
        for net in sorted(asked_again):
            if pinned.pop(net, None) is not None:
                again[net] = "asked (--again / fk build --reroute)"
        if unknown:
            lines.append(f"{factory}: --again names no net here: {', '.join(unknown)}")
    blocked = ground.blocked
    lines += [f"{factory}: {ln}" for ln in ground.lines]
    if ground.kept:
        # a net's own ends are never kept off (a row's out belt ends on one): the source's
        # keep-out leaves them to the router, as a route footprint does; the terrain stays
        ends_all = {tuple(t) for j in stepsmod.route_jobs(flat, lay, cat).values()
                    for t in j.ends()}
        blocked = blocked - ((ground.kept - ground.terrain) & ends_all)
        under = sorted({e.key.split("/")[0] for e in lay.entities.values()
                        if not e.key.startswith("~") and cat.has_entity(e.name)
                        and lay.cells(cat, e) & ground.kept}, key=fkp.natural_key)
        if under:
            lines.append(f"{factory}: keep-out: instances you placed stand on it ("
                         f"{', '.join(under[:8])}{' ...' if len(under) > 8 else ''}); they "
                         "stay (fk layout --avoid moves them), the routes, poles and "
                         "roboports keep off")
    regions = ground.regions
    lines += ground.region_lines
    for net, why in _off_footprint(cat, flat, lay, pinned, regions, ground.kept).items():
        pinned.pop(net, None)
        again[net] = why
    # a net that rides another net's carriers (its record's ``rides``) is laid again when its
    # host is: what it rode may not stand as it did
    moved = True
    while moved:
        moved = False
        for net, rec in sorted(recs.items()):
            gone = [h for h in rec.get("rides") or () if h in flat.nets
                    and h not in pinned and h not in held and h not in yours]
            if net in pinned and gone:
                pinned.pop(net)
                again[net] = f"its host {gone[0]} is laid again (it rides {gone[0]}'s carriers)"
                moved = True
    # a long route says how far it is, every route.PROGRESS_EVERY seconds
    saved = route.PROGRESS
    if echo is not None:
        route._progress_at[:] = [time.monotonic()] * 2
        route._progress_net[:] = [None, 0.0]
        route.PROGRESS = lambda msg, f=factory: echo(f"      {f}: {msg}")
    # SPEC S7: a row of the committed layout a patch marked (``patch=``) is a seed of its net,
    # as ``fk seed``'s carriers are: a net laid again goes through it and the piece comes out
    # of the route as the designer's patch left it
    route_seeds = {n: list(sd) for n, sd in seeds.items()}
    for e in (previous.entities.values() if previous is not None else ()):
        net = e.owner[1:] if e.owner.startswith("~") else None
        if net is None or not e.attrs.get(PATCH_ATTR) or not _known(flat, net) \
                or net in pinned or net in held or net in yours:
            continue
        have = route_seeds.setdefault(net, [])
        if all(sd.key != e.key for sd in have):
            have.append(_own_copy(e))
    memo = {n: {"key": r["key"], "why": r["why"]} for n, r in recs.items()
            if r["status"] == "unrouted" and r["key"]}

    def told(net, status, ents, why, took):
        sd = seeds.get(net) or ()
        if sd and status == "unrouted":
            ents = sd                          # a seed stays, routed or not
        kw = dict(status=status, ents=list(ents), why=why, took=took,
                  seed=[e.key for e in sd], stamp=True, used=used(net))
        now[net] = design.record(factory, net, ladder=(now.get(net) or {}).get("ladder"), **kw)
        if on_net is not None:
            on_net(net, kw)

    def reached(net, which, k, n):
        if on_reach is not None:
            on_reach(net, which, k, n)
        return None
    how = dict(limit=s.limit, blocked=blocked, hand=s.hand, ug=s.ug, pipe=s.pipe,
               standing=ground.standing, pinned_hand=not availmod.is_any(s.hand_word),
               hand_size=force.sizes, hands_allow=s.hands_allow, regions=regions,
               costs=s.costs, net_settings=lads, asks=asks)
    try:
        r = stepsmod.route(flat, lay, cat, retries=s.retries, patch=pinned,
                           group_budget=s.group_budget, first=list(s.first),
                           skip=list(s.skip), memo=memo,
                           again=sorted(asked_again | inside),
                           on_net=told, on_reach=reached,
                           seeds={n: sd for n, sd in route_seeds.items() if n not in pinned},
                           # a committed route keeps its seed
                           kept_seeds={n: sd for n, sd in route_seeds.items() if n in pinned},
                           retry=s.retry_failed, store=store,
                           keep={n for n in pinned if not _inside(n, changed)}
                           if s.keep else (),
                           stale={n: w for n, w in stale_kept.items() if n in pinned},
                           manual=yours, **how)
    finally:
        route.PROGRESS = saved
    # SPEC S5: ``hold`` seeds the net's whole current route. A held route that is whole
    # stands as held (a seed of every piece lays nothing more); one that does not connect
    # is laid through its pieces by the router, which completes it around them
    apart = None
    for net in sorted(held):
        if recs.get(net, {}).get("status") != "held" or not _seedable(flat, net, cat):
            continue
        if apart is None:
            # the whole layout's judge (a held net inside a sealed unit is counted kept by
            # the unit's own pass whatever it joins)
            rep = stepsmod.connect_layout(r.layout, cat, connect.endpoints(flat))
            apart = {n for n, x in rep.nets.items() if x.status != "connected"}
        if net not in apart:
            continue
        why = r.failed.get(net) or "its route does not connect"
        if "does not connect" not in why:
            continue
        mine = list(held[net])
        keys = {e.key for e in mine}
        lay2 = r.layout.copy()
        for k in keys:
            lay2.entities.pop(k, None)
        r2 = stepsmod.route(flat, lay2, cat, seeds={net: mine}, only=("net", [net]), **how)
        line = next((k for k, ln in enumerate(r.lines)
                     if ln.startswith(("FAILED", "kept")) and ln.split()[1] == f"{net}:"),
                    None)
        if net in r2.failed:
            r.failed[net] = (f"{why}; the router could not complete it around your "
                             f"{len(mine)} pieces ({r2.failed[net]})")
            if line is not None:
                r.lines[line] = f"FAILED    {net}: {r.failed[net]}"
            continue
        more = [e for e in r2.layout.entities.values()
                if e.owner == "~" + net and e.key not in keys]
        r.layout = r2.layout
        r.failed.pop(net, None)
        text = (f"held      {net}: {why}: the router completed it around your "
                f"{len(mine)} pieces with {len(more)} of its own")
        if line is not None:
            r.lines[line] = text
        else:
            r.lines.append(text)
    # every net as this step left it, the nets that failed with the ground they failed on: the
    # next build does not search them again while it stands (route --again NET does)
    standing = {}
    if s.failed == "keep":
        r.layout, standing = _keep_failed(cat, r, old)
        lines += [f"  standing  {n}: unrouted"
                  + (" through your seed" if seeds.get(n) else "")
                  + f"; its last route ({k} carriers) stands until it routes (route --failed "
                  "keep)" + ("; your seed's pieces are not in it" if seeds.get(n) else "")
                  for n, k in sorted(standing.items())]
    rose = ask_rose(r, recs)
    # a toolkit route kept from an earlier build whose connections' lanes carry an item not of their
    # net (the lane trace, never the net= labels) is laid again; where nothing legal is left
    # it fails and is not kept. A route the designer holds is theirs: the judge grades it
    mixed = {}
    if r.kept:
        from . import lanes as lanesmod
        pe = expand.port_edges(flat, r.layout, cat) if flat.ports else None
        for (n, end, role), (node, extra, _via) in sorted(stepsmod.foreign_connections(
                r.layout, cat, flat, pe).items()):
            e = r.layout.entities.get(node[0])
            own = e.owner[1:] if e is not None and e.owner.startswith("~") else None
            for k in (own, n):
                if k in r.kept and k not in held and k not in mixed:
                    mixed[k] = lanesmod.foreign_text(n, end, role, node, extra)
    if rose or mixed:
        # SPEC S2: a kept route is judged against the net's ask as it is now; one that no
        # longer carries it is laid again. SPEC A3: the build's stored table where it has
        # one, read with the build's hands
        table = asks or stepsmod.asks(flat, cat)
        for net in sorted(set(rose) | set(mixed)):
            was, ask = rose.get(net, (0.0, 0.0))
            head = f"kept      {net}:"
            at = next((k for k, ln in enumerate(r.lines) if ln.startswith(head)), None)
            if net not in mixed and all(
                    x.met for x in stepsmod.judge(flat, r.layout, cat, table,
                                                  force=force, only=[net]).of(net)):
                if at is not None:
                    r.lines[at] = (f"{head} its ask rose from {was:.2f} to {ask:.2f}/s; "
                                   "its route carries it")
                continue
            mine = {k for k, e in r.layout.entities.items() if e.owner == "~" + net}
            lay2 = r.layout.copy()
            for k in mine:
                lay2.entities.pop(k, None)
            r2 = stepsmod.route(flat, lay2, cat, only=("net", [net]), **how)
            if net in r2.failed and net in mixed:
                # never a mix: the route goes, and the net fails with both reasons
                r.layout = lay2
                r.kept = [n for n in r.kept if n != net]
                r.failed[net] = (f"its kept route puts items on another net's lane "
                                 f"({mixed[net]}), and laid again it does not route "
                                 f"({r2.failed[net]})")
                text = f"FAILED    {net}: {r.failed[net]}"
                if at is not None:
                    r.lines[at] = text
                else:
                    r.lines.append(text)
                continue
            if net in r2.failed:
                if at is not None:
                    r.lines[at] = (f"{head} its ask rose from {was:.2f} to {ask:.2f}/s and "
                                   "its route carries less; laid again it does not route "
                                   f"({r2.failed[net]}), so it stands as laid")
                continue
            r.layout = r2.layout
            r.kept = [n for n in r.kept if n != net]
            r.routed = sorted(set(r.routed) | {net})
            laid = next((ln.split(":", 1)[1].strip() for ln in r2.lines
                         if ln.startswith("routed") and ln.split()[1] == f"{net}:"), "")
            text = (f"routed    {net}: its kept route put items on another net's lane "
                    f"({mixed[net]}): laid again: {laid}" if net in mixed else
                    f"routed    {net}: its ask rose from {was:.2f} to {ask:.2f}/s and its "
                    f"kept route carries less: laid again: {laid}")
            if at is not None:
                r.lines[at] = text
            else:
                r.lines.append(text)
    out = Routed(r.layout, r, net_settings=lads)
    out.remove, out.nets = _net_writes(factory, r, held, now, seeds, stood, said, used)
    lines += [f"{factory}: held {n}: the source holds it (net {n} hold): routed this build, "
              "it stands as laid from now on" for n in sorted(said)
              if n in r.routed and n not in r.failed and n not in r.passthrough]
    # what the negotiation fought over, for `fk layout --from`
    out.pressure = (r.pressure, bool(r.routed))
    # what the compile store did for each sealed unit (route.Routed.compiled)
    through = set(r.passthrough)
    comp = {n for c in r.compiled.values() if c["from"] == "store"
            for n in c.get("laid", c["nets"])} - through
    lines += _compiled_lines(factory, r)
    out.units = _units(r)
    r.layout, rehanded = _rehand(r.layout, cat, s.hand)
    dnp = stepsmod.tag_dnp(flat, r.layout, cat)
    again.update(r.again)
    out.layout = r.layout
    lines.append(f"{factory}: {len(set(r.routed) - through)} routed, {len(r.kept)} kept"
                 + (f", {len(r.patched)} patched" if r.patched else "")
                 # pass-through nets apart: they are no work of this build
                 + (f", {len(through)} pass-through" if through else "")
                 + f" ({len(pinned)} pinned from the committed .fkp"
                 + (f", {len(comp)} laid from the compiled store" if comp else "")
                 + f"), {len(r.failed)} failed, "
                 f"{r.passes} pass{'es' if r.passes != 1 else ''}"
                 + (f"; {len(blocked)} terrain tiles kept clear" if ground.has_terrain
                    else ""))
    lines.append(_reused_line(s.fresh, factory, r, through, comp, from_last, held, stood,
                              {n for n in seeds if n not in pinned}, standing))
    # each level that searched, its nets, seconds and frame; one past the limits is `flat`, a
    # finding the report carries
    level_lines, level_checks = _level_lines(factory, flat, lay, r, cat)
    lines += level_lines
    checks += level_checks
    lines += [f"  stale     {n}: routed again: {why}" for n, why in sorted(again.items())]
    if dnp:
        tops = sorted(p for p in flat.dnp if not any(p.startswith(q + '/') for q in flat.dnp))
        lines.append(f"  dnp       {dnp} entities laid but not built (DNP: {', '.join(tops)})")
    if rehanded:
        lines.append(f"  rehanded  {rehanded} standing inserter"
                     f"{'s' if rehanded != 1 else ''} robots cannot build, to {s.hand}")
    lines += [f"  {ln}" for ln in r.lines]
    lines += _chain_lines(flat, r)
    one_lines, out.clear_clog = _one_inserter(cat, factory, flat, r.layout)
    lines += one_lines
    checks += [Check("no-route", f"{factory} net {n}", why) for n, why in r.failed.items()]
    checks += [Check("no-route", f"{factory} net {ln.split(':')[0].split()[-1]}",
                     ln.split(": ", 1)[1]) for ln in r.lines if ln.startswith("skipped")]
    checks += _invariant_checks(factory, fkp.invariants(r.layout, cat, nets=flat.nets))
    out.lines, out.checks = lines, checks
    return out


def _moved_ports(prev, new):
    """{port key (``inst/name``): "x,y -> x,y"} of the sealed modules' ports
    whose recorded tile or direction (their module's own frame) differs between the committed
    layout ``prev`` and ``new``; a port only one of them records is not counted (added, dropped,
    or its module renamed)."""
    out = {}
    for rk, rec in getattr(new, "ports", {}).items():
        was = getattr(prev, "ports", {}).get(rk)
        if was is not None and (was.x, was.y, was.dir % 16) != (rec.x, rec.y, rec.dir % 16):
            out[fkp.port_key(rk)] = f"{was.x},{was.y} -> {rec.x},{rec.y}"
    return out


def _same_ports(prev, new, path):
    """Whether sealed instance ``path`` stands where it stood and records the same
    ports on the same tiles (its own frame) in ``prev`` and ``new``."""
    a, b = prev.insts.get(path), new.insts.get(path)
    if a is None or b is None or (a.x, a.y, a.rot % 4) != (b.x, b.y, b.rot % 4):
        return False

    def recs(lay):
        return {rk: (r.x, r.y, r.dir % 16, r.lane, r.items) for rk, r in lay.ports.items()
                if rk.rpartition(".")[0] == path}
    mine = recs(prev)
    return bool(mine) and mine == recs(new)


def _net_connections(flat, net):
    """The netlist keys of every connection of ``net`` (a lane pair: of both its nets)."""
    out = []
    for m in fkp.net_names(net) or [net]:
        fn = flat.nets.get(m)
        if fn is not None:
            out += [k for k, _i in list(fn.drivers) + list(fn.consumers)]
    return out


def _resealed(flat, new, prev):
    """The module instances whose sealing changed between the committed layout ``prev`` and
    ``new``: {path: (what it was, what it is)}. A sealed module has an instance record of its
    own (its frame and ports); an unsized one has none, only its children's."""
    out = {}
    for path, inst in flat.insts.items():
        if getattr(inst, "module", None) is None:
            continue
        if path in prev.insts and inst.size is None:
            out[path] = ("sealed", "unsized")
        elif path in new.insts and path not in prev.insts \
                and any(q.startswith(path + "/") for q in prev.insts):
            out[path] = ("unsized", "sealed")
    return out


def _pinned_routes(flat, new, prev, cat):
    """The committed routes the router may keep (route --only stale): -> ({net: its committed
    carriers}, {net: why it is routed again}). A fluid net is routed again when the new layout
    takes one of its tiles, a connection moved or its connections changed at all. Every other
    committed route goes to the router, less its carriers on tiles the new layout takes, and the
    router keeps it as it stands, patches it for the connections added, dropped and moved and
    the gaps, or routes the net again (``route._standing``).

    What stands is pinned and patched, not laid again: a consumer added to a net, a connection
    moved (``route.NetJob.moved_ends``, a chest moved a tile: the patch takes up its old branch
    and lays a new one to where it stands now) and a machine set on its belt each leave the rest
    of the net as it stands."""
    if prev is None:
        return {}, {}
    # an instance whose kind changed (Seed -> Literal, a Stack's LabCell -> LabCell3) has new
    # attach points, and its old routes lead to the old ones. The old layout's jobs are read
    # without it (the new kind's geometry does not read on the old layout), and every net with a
    # connection on it or inside it is routed again
    rekind = {p: (prev.insts[p].kind, r.kind) for p, r in new.insts.items()
              if p in prev.insts and prev.insts[p].kind != r.kind}
    # a module whose sealing changed (given a size and a port, or both taken off) is swapped as
    # well: the old layout's record of it as sealed does not read on the unsized module (no
    # frame, no ports). Unsealed or sealed anew, its old routes lead to connections it does not
    # have: they are read without it and its nets are laid again
    resealed = _resealed(flat, new, prev)
    rekind.update(resealed)

    def under(path):
        return next((q for q in rekind if path == q or path.startswith(q + "/")), None)

    # a sealed module swapped for one whose ports are recorded on the same tiles, at the same
    # spot (one more maker inside, the same frame and ports), keeps its outside nets; only the
    # nets inside it are laid again. Its ports' attach points are read on the old layout too
    same = {p for p in rekind if _same_ports(prev, new, p)}

    def outside_hit(owner):
        q = under(owner)
        return None if q is None or (q == owner and q in same) else q

    def view_of(keep):
        v = copy.copy(prev)
        v.insts = {p: r for p, r in prev.insts.items() if under(p) is None or p in keep}
        return v
    view = prev
    if rekind:
        view = view_of(same)
    try:
        old = stepsmod.route_jobs(flat, view, cat) if view.insts else {}
    except Exception:                    # noqa: BLE001 - a swapped module's ports, unreadable
        same = set()
        view = view_of(same)
        try:
            old = stepsmod.route_jobs(flat, view, cat) if view.insts else {}
        except Exception:                # noqa: BLE001 - the old layout unreadable: laid again
            old = {}
    now = stepsmod.route_jobs(flat, new, cat)
    # both job sets read a sealed module's port tiles from the new source, so a port that moved
    # reads where it is now in both; the .fkp's port records (the module's own frame) say where
    # each port stood
    moved_ports = _moved_ports(prev, new)
    taken = set()
    for e in new.entities.values():
        taken |= new.cells(cat, e)
    # a module sealed now claims its frame: the carriers of routes laid across it while it was
    # unsized that stand inside the frame go (they would leave its own belt no way inside), and
    # the router mends the hole
    for path, (_was, now_is) in resealed.items():
        if now_is == "sealed" and path in new.insts:
            try:
                taken |= set(expand.claim_shape_of(flat, new, path, cat).tiles())  # scan: a Frame's cells
            except Exception:            # noqa: BLE001 - no frame to read: nothing is cleared
                pass
    pinned, again = {}, {}
    by_net = {}
    for e in prev.entities.values():
        if e.owner.startswith("~"):
            by_net.setdefault(e.owner[1:], []).append(e)
    for net, ents in sorted(by_net.items()):
        if net not in now:
            continue
        hit = under(net) or next((outside_hit(o.rsplit(".", 1)[0]) for o in now[net].owners
                                  if outside_hit(o.rsplit(".", 1)[0])), None)
        if hit is not None:
            was, kind = rekind[hit]
            again[net] = (f"{hit} is {kind} now, {was} in the committed .fkp" if hit in resealed
                          else f"{hit} changed kind since the committed .fkp ({was} -> {kind})")
            continue
        ports = [k for k in _net_connections(flat, net) if k in moved_ports]
        if ports and now[net].fluid:
            k = ports[0]
            again[net] = (f"its connection {k} moved since the committed .fkp (port {moved_ports[k]})"
                          + (f" and {len(ports) - 1} more" if len(ports) > 1 else ""))
            continue
        moved = now[net].moved_ends(old[net]) if net in old and now[net].fluid else []
        if moved:
            again[net] = f"its connections moved since the committed .fkp ({', '.join(moved)})"
            continue
        if net not in old or (now[net].fluid and old[net].signature() != now[net].signature()):
            again[net] = "its connections changed since the committed .fkp"
            continue
        tiles = set()
        for e in ents:
            tiles |= prev.cells(cat, e)
        if tiles & taken and now[net].fluid:
            again[net] = "the new layout takes some of its tiles"
            continue
        ents = [e for e in ents if not prev.cells(cat, e) & taken]
        if not ents:
            again[net] = "the new layout takes all of its tiles"
            continue
        for e in ents:
            taken |= prev.cells(cat, e)
        pinned[net] = [_own_copy(e) for e in ents]
    return pinned, again


def _own_copy(e):
    """An entity with settings of its own (a copy the route step may change), where it stands."""
    return dataclasses.replace(e, attrs=dict(e.attrs))


def _cells(cat, e):
    """The cells of an entity of another record of the factory's frame (a net file's, the
    committed layout's), read in its own node."""
    return fkp.cells_of(cat, e, e.node)


def _as_own(lay, e):
    """An entity of another record of the factory's frame, as ``lay``'s own: the same cell and
    direction, in ``lay``'s node."""
    return e if e.node is lay.node else lay.entity(*e.row(e.node))


def _with_last_routes(cat, flat, lay, prev, pinned, again, used=None):
    """The routes the last route step laid (``prev``: its net files, ``fkcore.design``, written
    as each net landed, so a build that stopped mid-route counts too), kept in place of the
    committed ones where that step ran after the committed ``.fkp`` was written: it laid on what
    stood of them, so its routes are the newer design, and a build that stops before it writes
    lays nothing of them again. A committed route of a net the last step has none for keeps its
    carriers on tiles no last route holds. ``used`` (a set) gets the nets whose route comes from
    the last route step. -> (pinned, again), in net order."""
    if prev is None:
        return pinned, again
    more, why = _pinned_routes(flat, lay, prev, cat)
    if not more:
        return pinned, again
    taken = set()
    for ents in more.values():
        for e in ents:
            taken |= _cells(cat, e)
    out = dict(more)
    if used is not None:
        used.update(more)
    for net, ents in pinned.items():
        if net in out:
            continue
        ents = [e for e in ents if not _cells(cat, e) & taken]
        if ents:
            out[net] = ents
    again = {n: w for n, w in {**again, **why}.items() if n not in out}
    return dict(sorted(out.items())), again


def _source_holds(flat, recs):
    """The ``hold`` word on a net line: ``recs`` with the word applied. A net
    the source holds whose file has a route (routed, kept, patched) is held, ``pin: source``; a
    net held that way whose word is gone from the source is a kept route again. -> (records, the
    nets the source holds)."""
    said = {n for n in flat.nets if getattr(flat.nets[n], "hold", False)}
    if not said and not any(r.get("pin") == design.PIN_SOURCE for r in recs.values()):
        return recs, said
    out = {}
    for net, rec in recs.items():
        word = any(m in said for m in fkp.net_names(net) or [net])
        if word and rec["ents"] and rec["status"] in ("routed", "kept", "patched", "held"):
            rec = dict(rec, status="held", pin=rec.get("pin") or (
                design.PIN_SOURCE if rec["status"] != "held" else None))
        elif not word and rec["status"] == "held" and rec.get("pin") == design.PIN_SOURCE:
            rec = dict(rec, status="kept", pin=None)
        out[net] = rec
    return out, said


def _held_nets(cat, flat, lay, recs):
    """The nets the player holds (``fk hold NET``, ``status: held`` in a net file, or the
    ``hold`` word on the net's line) stand as they are: their carriers go on the layout before
    the router, which judges them and lays nothing of its own for them. So do the carriers of a
    ``manual`` net's file (a net left to the player, ``route --skip``). A carrier
    on a tile something else now holds is left out, and said. -> (layout, {net: carriers},
    lines)."""
    held = {n: r["ents"] for n, r in recs.items()
            if (r["status"] == "held" or r["status"] == "manual" and r["ents"])
            and all(m in flat.nets for m in fkp.net_names(n) or [n])}
    if not held:
        return lay, {}, []
    lay = lay.copy()
    taken = {t for e in lay.entities.values() for t in lay.cells(cat, e)}
    out, lines = {}, []
    for net, ents in sorted(held.items()):
        mine = [_as_own(lay, e) for e in ents if e.key not in lay.entities
                and not _cells(cat, e) & taken]
        for e in mine:
            lay.entities[e.key] = e
            taken |= lay.cells(cat, e)
        out[net] = mine
        if recs[net]["status"] == "manual":
            lines.append(f"manual {net}: {len(mine)} carriers of its net file stand as you "
                         "laid them"
                         + (f" ({len(ents) - len(mine)} left out: their tiles are taken now)"
                            if len(mine) < len(ents) else ""))
            continue
        lines.append(f"held {net}: {len(mine)} carriers stand as you hold them"
                     + (f" ({len(ents) - len(mine)} left out: their tiles are taken now)"
                        if len(mine) < len(ents) else ""))
    return lay, out, lines


def net_ask(need, net):
    """What the design asks of ``net`` (a pair ``a|b``: of both), items/s into its consumers:
    the sum of the route's sizing ``need`` {(net, machine, "in" | "out"): items/s} on its "in"
    connections (finite ones). None where the sizing asks nothing of it."""
    names = set(fkp.net_names(net) or [net])
    got = [v for (n, _m, side), v in (need or {}).items()
           if n in names and side == "in" and v == v and v < float("inf")]
    return round(sum(got), 4) if got else None  # scan: a rate


def ask_rose(r, recs):
    """-> {net: (the ask its route was laid for, the ask now)} of the kept nets whose ask rose
    since (``asked`` of the net file against ``net_ask`` of this build's sizing, by more than
    0.1%: float noise in the table is no rise); their ``kept`` line in ``r.lines`` reads "kept
    as laid; its ask rose from X to Y" until the route step judges them (SPEC S2)."""
    need = (getattr(r, "sizing", None) or {}).get("need") or {}
    out = {}
    for net in r.kept:
        was, now = (recs.get(net) or {}).get("asked"), net_ask(need, net)
        if was is not None and now is not None and now > was + 1e-3 * max(1.0, was):
            out[net] = (was, now)
    head = {f"kept      {n}:": n for n in out}
    for k, line in enumerate(r.lines):
        n = head.get(line.split(":", 1)[0] + ":")
        if n is not None:
            was, now = out[n]
            r.lines[k] = (f"kept      {n}: kept as laid; its ask rose from {was:.2f} to "
                          f"{now:.2f}/s (fk build --reroute {n} lays it again)")
    return out


def _net_writes(factory, r, held, now, seeds=None, stood=(), said=(), used=None):
    """Every net's file (``fkcore.design``) as the route step left it; a net held while it ran
    stays held, a seed stays (``fk seed``), and the file of a net the design does not have goes.

    A held or manual net's file keeps its status and its carriers exactly as the
    file has them (they are the player's: one the build left out for its tile is not dropped
    from the file), with the judge's reason as ``why`` when its route is at fault, and is never
    deleted. ``said``: the nets the source holds (``hold`` on the net line): one of them routed
    this build is held from now on, ``pin: source``. Every file gets the hash of its carriers
    (``stamp``).

    ``used(net)`` -> text, the settings each net was routed under where they are not the
    defaults (``settingwords.used``), written as the file's ``used`` line; a held or manual file
    keeps the one it has (its route is the one laid then). The designer's own ``ladder`` line stays
    through every write (``design.write_net``). ``asked``: what the design asks of the net
    (``net_ask``) where its route was laid this build; a kept net keeps the ask its file
    records (its route was laid for that one: ``ask_rose``), a file with none gets today's."""
    seeds = seeds or {}
    need = (getattr(r, "sizing", None) or {}).get("need") or {}
    used = used or (lambda _net: "")
    accepted = getattr(r, "accepted", None) or {}
    said = {n for n in said}
    by_owner = {}
    for e in r.layout.entities.values():
        if e.owner.startswith("~"):
            by_owner.setdefault(e.owner[1:], []).append(e)
    kept, routed = set(r.kept) | set(stood), set(r.routed)
    remove, writes = [], []
    # a manual file with no carriers yet is the player's too: the net is left to them, not routed
    manual = {n for n, rec in now.items() if rec["status"] == "manual"
              and (rec["ents"] or n not in by_owner)}

    def word_of(net):
        return any(m in said for m in fkp.net_names(net) or [net])
    # held in the file, but for one the source held and holds no longer (`hold` taken off its line)
    held = (set(held) | {n for n, rec in now.items() if rec["status"] == "held"
                         and (rec.get("pin") != design.PIN_SOURCE or word_of(n))}) - manual
    nets = set(by_owner) | set(r.failed) | held | manual
    remove = sorted(set(now) - nets)
    for net in sorted(nets):
        ents = by_owner.get(net, [])
        word = word_of(net)
        if net in held or net in manual:
            rec = now.get(net)
            mine = rec is not None and rec["status"] in design.YOURS
            pin = (rec.get("pin") if mine else None) or (
                design.PIN_SOURCE if word and not mine else None)
            writes.append((net, dict(
                status="manual" if net in manual else "held",
                ents=list(rec["ents"] if mine else ents), why=r.failed.get(net, ""),
                seed=rec["seed"] if mine else (), stamp=True, pin=pin,
                used=rec["used"] if mine else used(net), accepted=accepted.get(net),
                asked=rec.get("asked") if mine else net_ask(need, net))))
            continue
        if word and ents and net not in r.failed:
            # the source holds it (`net NAME hold:`): routed this build, held from now on
            writes.append((net, dict(status="held", ents=list(ents), stamp=True,
                                     pin=design.PIN_SOURCE, used=used(net),
                                     accepted=accepted.get(net), asked=net_ask(need, net))))
            continue
        if net in r.failed:
            status, why = "unrouted", r.failed[net]
        elif net in r.patched:
            status, why = "patched", r.patched[net]
        elif net in kept:
            status, why = "kept", ""
        else:
            status, why = ("routed" if ents or net in routed else "skipped"), ""
        sd = seeds.get(net) or ()
        if sd and status == "unrouted":
            ents = sd
        # what its route rides (a kept net's rides are its file's)
        rides = r.rides.get(net) or (
            (now.get(net) or {}).get("rides") if status == "kept" else None) or ()
        # a kept net's route is the one its file's shortfall was accepted of, so the line stays
        # and the step says it again (while the settings that accepted it are the ones the file
        # records)
        took = accepted.get(net)
        if not took and status == "kept" and (now.get(net) or {}).get("used", "") == used(net):
            took = (now.get(net) or {}).get("accepted") or None
            if took:
                r.lines.append(f"short     {net}: kept as laid, short as it was then: {took}")
        writes.append((net, dict(
            status=status, ents=list(ents), why=why,
            key=(r.memo.get(net) or {}).get("key") if status == "unrouted" else None,
            seed=[e.key for e in sd], stamp=True,
            rides=rides if status != "unrouted" else (), used=used(net), accepted=took,
            asked=None if status in ("unrouted", "skipped") else (
                (now.get(net) or {}).get("asked") if status == "kept" else None)
            or net_ask(need, net))))
    return remove, writes


def _module_pinned(flat, prev, cat, path):
    """A sealed module's patch scope (``route --module X``): X's own nets and
    the parent nets ending at X's ports are routed again; every other committed route is kept as it
    stands, so changing a rib re-lays its frame and its port segments and touches nothing else.
    -> ({net: its committed carriers}, {net: why it is routed again})."""
    if prev is None:
        return {}, {}
    scope = {name for name in flat.nets if name == path or name.startswith(path + "/")}
    for key, port in flat.ports.items():
        if not key.startswith(path + "/"):
            continue
        item = port.items[0] if port.items else None
        for hold in (flat._in_hold, flat._out_hold):
            for net in hold.get((key, item), []):
                scope.add(net)
    pinned, again = {}, {}
    by_net = {}
    for e in prev.entities.values():
        if e.owner.startswith("~"):
            by_net.setdefault(e.owner[1:], []).append(e)
    for net, ents in sorted(by_net.items()):
        if net in scope:
            continue
        pinned[net] = [_own_copy(e) for e in ents]
    for net in sorted(scope):
        again[net] = f"in {path}'s scope (route --module)"
    return pinned, again


def _one_inserter(cat, factory, flat, lay):
    """A sushi net laid as one inserter from its source straight into
    each sink can't clog (the inserter takes only what the sink accepts), so its ``CLOG`` line
    from elaborate goes; on any other route it stays. -> the report lines that say so."""
    sushi = {n: e for n, e in connect.endpoints(flat).items()
             if flat.nets[n].sushi and not flat.nets[n].limited}
    if not sushi:
        return [], set()
    clear = stepsmod.one_inserter(lay, cat, sushi)
    where = {f"{factory} net {n}" for n in clear}
    return [f"  one hand  {n}: one inserter from its source straight into each sink, which takes "
            "only what the sink accepts: no CLOG" for n in sorted(clear)], where


def frame_blocked(b, factory, size):
    """The terrain's blocked tiles in ``factory``'s frame (empty on a paper surface), and
    the source's keep-outs there: the surface file's ``keep-out`` lines,
    its ``claim`` boxes, and the factory file's top-level ``keep-out "EXPR"`` lines. Every step
    that lays something reads this one set: route, cover power, cover robots, circuits."""
    out = terrain_blocked(b, factory, size)
    kept = source_keep_out(b, factory, size)
    return out | kept if kept else out


def terrain_blocked(b, factory, size):
    """The terrain's blocked tiles alone in ``factory``'s frame (empty on a paper surface)."""
    if b.ground is None or b.surface is None or factory not in b.surface.places:
        return frozenset()
    p = b.surface.places[factory]
    return terrainmod.frame_blocked(b.ground, p, terrainmod.frame_size(p))      # the plot's


def frame_standing(b, factory, size):
    """The standing fluid carriers' join tiles and pipe-to-ground ends in ``factory``'s
    frame (``terrain.frame_fluid``; None on a paper surface or a terrain that recorded none)."""
    if b.ground is None or b.surface is None or factory not in b.surface.places:
        return None
    p = b.surface.places[factory]
    return terrainmod.frame_fluid(b.ground, p, terrainmod.frame_size(p))


def _to_factory(b, factory, size, tiles):
    """Surface tiles in ``factory``'s frame (its plot's ``to_frame``; a paper design with no plot
    reads them as its own)."""
    place = b.surface.places.get(factory) if b.surface is not None else None
    if place is None:
        return frozenset(tiles)
    if place.rot % 4 == 0:
        return frozenset((x - place.x, y - place.y) for x, y in tiles)
    fs = terrainmod.frame_size(place)
    return frozenset(terrainmod.to_frame(t, place, fs) for t in tiles)


def source_keep_out(b, factory, size):
    """The keep-outs the source writes, in ``factory``'s frame, evaluated
    once a build (``b.keep_out_lines`` says what each was). A keep-out never reads ``live``
    (the build reads no world): save one with ``fk fp ... --save NAME`` and name it."""
    cache = b.__dict__.setdefault("_keep_out", {})
    key = (factory, tuple(size) if size else None)
    if key in cache:
        return cache[key]
    from . import footprint as fpmod
    sf, flat = b.surface, b.flats.get(factory)
    wants = [("surface file", e, n) for e, n in (getattr(sf, "keep_outs", ()) or ())]
    wants += [(f"{factory}.fk", e, n) for e, n in (getattr(flat, "keep_outs", ()) or ())]
    claims = list((getattr(sf, "claims", {}) or {}).values())
    lines = b.__dict__.setdefault("keep_out_lines", {}).setdefault(factory, [])
    got = set()
    src = None
    for where, expr, n in wants:
        if fpmod.has_live(expr):
            raise StepError(f"{where}:{n}: keep-out {expr}: a keep-out reads no live atom (the "
                            "build reads no world); fk fp ... --save NAME, then keep-out NAME")
        src = src or fpmod.Sources(b.root, b.cat)
        try:
            f = fpmod.evaluate(expr, src)
        except fpmod.FootprintError as exc:
            raise StepError(f"{where}:{n}: keep-out {expr}: {exc}") from None
        mine = _to_factory(b, factory, size, f)
        lines.append(f"keep-out {expr} ({where}:{n}): {f.area} tiles, {len(mine)} in "
                     f"{factory}'s frame")
        got |= mine
    for c in claims:
        mine = _to_factory(b, factory, size, cells.box_cells((c.x0, c.y0, c.x1, c.y1)))
        got |= mine
        lines.append(f"claim {c.name} ({c.x0},{c.y0} {c.x1},{c.y1}): kept clear"
                     + (f" ({c.reason})" if c.reason else ""))
    cache[key] = frozenset(got)
    return cache[key]


_RIBBON_UG_NEED = 16      # a ribbon of eight belts under one crossing: sixteen underground ends


def ug_unknown():
    """The error for ``route --ug any`` with no belt tier list known at route time."""
    from . import tiers as tiersmod
    return StepError(f"route --ug any: ribbon tunnels follow the build's tier --allow list, and "
                     f"none is known at route time (a .fkb's tier line after the route, or a "
                     f"tier step run before it): name the fastest tier they may take, from "
                     f"{', '.join(tiersmod.TIERS)} (e.g. ug=\"yellow\" in a build script, --ug "
                     f"yellow in a .fkb or fk command)")


def tier_line_list(lines, here=0):
    """The belt tiers the first ``tier`` line of ``lines`` after line number ``here`` allows
    (``yellow`` for ``tier yellow``), or None when there is none. A tier line with no list is the
    tier step's own error, said here."""
    after = [ln for ln in lines if ln.cmd == "tier" and ln.n > here and not ln.later]
    if not after:
        return None
    o = fkb.opts(after[0].args, allow=None)
    mode = (o.get("_") or ["minimize"])[0]
    if o["allow"] is None or o["allow"] is True:
        stepsmod.check_tier(mode, None)     # an error unless mode yellow
        return ["yellow"]
    return [t.strip() for t in str(o["allow"]).split(",") if t.strip()]


def _tier_list(b):
    """The belt tiers this build allows, as route sees them: the next ``tier`` line of the
    script after the running one when the script is known ahead (a .fkb), else the last tier
    step run; None when neither says."""
    if b.plan is not None:
        got = tier_line_list(b.plan, b.lines[-1].n if b.lines else 0)
        if got is not None:
            return got
    return list(b.tier_allow) if b.tier_allow is not None else None


def _ribbon_ug(word, allowed=None):
    """``route --ug``: the fastest tier a ribbon's tunnels may have. A tier (yellow, red, blue,
    turbo) as given; a list of them (``yellow,red``), or ``any``: the build's ``tier --allow``
    list (``allowed``; never a tier the list leaves out, and an error when no list is known),
    the fastest of it whose underground robots can build now, sixteen of them
    (out/avail.json), else the slowest it allows. -> (tier, a report line or None)."""
    from . import tiers as tiersmod
    word = word.strip().lower()
    words = [w.strip() for w in word.split(",") if w.strip()]
    if not availmod.is_any(word):
        bad = [w for w in words if w not in tiersmod.TIERS]
        if bad or not words:
            raise StepError(f"route --ug is yellow, red, blue, turbo, a list of them or any, "
                            f"got {word!r}")
        if len(words) == 1:
            return words[0], None
        allowed = words
    if allowed is None:
        raise ug_unknown()
    allowed = [t for t in tiersmod.TIERS if t in allowed]
    if not allowed:
        raise ug_unknown()
    for tier in reversed(allowed[1:]):
        if availmod.buildable(tiersmod.FAMILY["underground-belt"][tiersmod.TIERS.index(tier)],
                              _RIBBON_UG_NEED):
            return tier, (f"ribbon tunnels: up to {tier} (--ug {word}: the tier list allows it "
                          f"and the network can build {_RIBBON_UG_NEED} of its undergrounds); a "
                          "tunnel gets the slowest tier that reaches it")
    if allowed[0] == "yellow":
        return "yellow", None
    return allowed[0], (f"ribbon tunnels: up to {allowed[0]} (--ug {word}: the slowest the tier "
                        f"list allows)")


def _pipe(cat, word, lines):
    """(pipe, pipe-to-ground) for ``route --pipe`` (a material or a pipe entity; empty: the
    pack's default, else iron); an unresearched one falls back to iron, with a line."""
    from . import fluid_route as fluidmod
    try:
        pipe = fluidmod.material(word, cat)
    except ValueError as exc:
        raise StepError(str(exc)) from None
    if pipe[0] != fluidmod.PIPE and (availmod.locked(pipe[0]) or availmod.locked(pipe[1])):
        lines.append(f"pipe: {pipe[0]} is not researched here: iron pipes instead")
        return fluidmod.PIPE, fluidmod.PTG
    if pipe[0] != fluidmod.PIPE:
        lines.append(f"pipe: {pipe[0]} and {pipe[1]}")
    return pipe


def _route_footprints(root, cat, o, lines):
    """``route --avoid EXPR``, ``--within EXPR`` and ``--for NET,...`` ->
    [(mode, Frame in surface tiles, expression, patterns)] (``fkcore.footprint``), with a line
    each."""
    from . import footprint as fpmod
    out = []
    pats = tuple(p for p in str(o.get("for") or "").split(",") if p)
    if pats and not (o["avoid"] or o["within"]):
        raise StepError("route --for names the nets an --avoid or --within footprint is for")
    for mode in ("avoid", "within"):
        expr = o[mode]
        if not expr:
            continue
        if expr is True:
            raise StepError(f"route --{mode} needs a footprint: a saved name or an expression "
                            "(fk fp)")
        src = fpmod.Sources(root, cat)
        try:
            f = fpmod.evaluate(str(expr), src)
        except fpmod.FootprintError as exc:
            raise StepError(f"route --{mode} {expr}: {exc}") from None
        if not f and mode == "within":
            raise StepError(f"route --within {expr}: the footprint is empty")
        out.append((mode, f, str(expr), pats))
        lines += [f"route --{mode}: note: {n}" for n in dict.fromkeys(src.notes)]
        lines.append(f"route --{mode} {expr}: {f.area} tiles"
                     + (f" for {', '.join(pats)}" if pats else " for every net laid")
                     + "")
    return out


def _off_footprint(cat, flat, lay, pinned, regions, kept):
    """The committed routes (``pinned``) that stand on a tile a footprint keeps their net off
    (a source keep-out, a claim, a route region): {net: why}, routed again. A footprint added to
    the design changes no connection, so the route would otherwise stay pinned across it."""
    if not pinned or not (kept or regions):
        return {}
    js = stepsmod.route_jobs(flat, lay, cat)
    region_of = stepsmod.region_ground(flat, js, regions) if regions else (
        lambda net: frozenset())
    out = {}
    for net, ents in pinned.items():
        tiles = set()
        for e in ents:
            if cat.has_entity(e.name):
                tiles |= _cells(cat, e)
        if net in js:
            tiles -= {tuple(t) for t in js[net].ends()}     # its own ends are never kept off
        if tiles & kept:
            out[net] = f"its route stands on {len(tiles & kept)} kept-out tiles (keep-out, claim)"
        elif tiles & region_of(net):
            out[net] = (f"its route stands on {len(tiles & region_of(net))} tiles its footprint "
                        "keeps it off (--avoid / --within / the net's own)")
    return out


def _net_footprints(root, cat, factory, flat, lines):
    """The design's own ``net NAME: ... within "EXPR"`` / ``avoid
    "EXPR"`` -> route footprints (``_route_footprints``' form) for the nets that net became (its
    split nets, a net each's cells, a chain's segments), a line each."""
    from . import footprint as fpmod
    regs = getattr(flat, "regions", {}) or {}
    if not regs:
        return []
    out, src = [], fpmod.Sources(root, cat)
    for full, modes in sorted(regs.items()):
        names = [full] + list(flat.split.get(full, ())) + list(flat.each.get(full, ()))
        names += [n for n, fn in flat.nets.items() if getattr(fn, "chain", None) == full]
        names = tuple(dict.fromkeys(n for n in names if n in flat.nets))
        for mode, expr in modes:
            if fpmod.has_live(expr):
                raise StepError(f"net {full} {mode} {expr}: the design reads no live atom; "
                                "fk fp ... --save NAME, then name it")
            try:
                f = fpmod.evaluate(expr, src)
            except fpmod.FootprintError as exc:
                raise StepError(f"net {full} {mode} {expr}: {exc}") from None
            if not f and mode == "within":
                raise StepError(f"net {full} within {expr}: the footprint is empty")
            out.append((mode, f, expr, names))
            lines.append(f"{factory}: net {full} {mode} {expr}: {f.area} tiles (the design's)")
    return out


def _factory_regions(surface, factory, flat, fps, lines):
    """The route footprints in ``factory``'s frame (``terrain.to_frame`` by its plot), for
    ``route.route_layout(regions=...)``; a line when ``--for`` names no net here."""
    if not fps:
        return ()
    import fnmatch
    from .frame import Frame
    place = surface.places.get(factory) if surface is not None else None
    out = []
    for mode, f, expr, pats in fps:
        if place is None:
            g = f
        elif place.rot % 4 == 0:
            g = f.moved(-place.x, -place.y)
        else:
            size = terrainmod.frame_size(place)
            g = Frame.from_tiles(terrainmod.to_frame(t, place, size) for t in f)
        if pats and not any(fnmatch.fnmatchcase(n, p) for n in flat.nets for p in pats):
            lines.append(f"{factory}: route --for {','.join(pats)} names no net here")
        out.append((mode, g, expr, pats))
    return tuple(out)


def _net_settings(flat, recs, build, factory, lines):
    """The settings one factory is routed under (``settingwords.resolve``): the build
    script's (``route --settings``, ``build``), the source's (``flat``: the `settings` lines and
    a net's accept words) and each net file's ``# ladder:`` line (``recs``; words that are no
    setting are passed over), the later laid over the earlier. -> {scope:
    NetSettings} for ``route.route_layout``; ``lines`` gets what was read from where, and a net
    file's line that does not read (it is left out, and said)."""
    files = {}
    for net, rec in sorted(recs.items()):
        if not rec.get("ladder"):
            continue
        if not all(m in flat.nets for m in fkp.net_names(net) or [net]):
            continue
        try:
            files[net] = wordsmod.parse(rec["ladder"], lenient=True)
        except ValueError as e:
            lines.append(f"{factory}: settings {net}: its net file's ladder line is not read: {e}")
    lads = wordsmod.resolve(flat, build, files)
    modules, nets = wordsmod.of_flat(flat)
    if build:
        lines.append(f"{factory}: settings: {wordsmod.text(build)} (route --settings)")
    for scope in sorted(modules):
        lines.append(f"{factory}: settings{' ' + scope if scope else ''}: "
                     f"{wordsmod.text(modules[scope])} (the source"
                     + ("" if scope else ", the file's own body") + ")")
    said = getattr(flat, "net_ladders", None) or {}
    for net in sorted(set(said) | set(files)):
        parts = [f"{wordsmod.text(v)} ({where})" for v, where in
                 ((said.get(net), "the source"), (files.get(net), "its net file")) if v]
        lines.append(f"{factory}: settings {net}: {'; '.join(parts)}")
    return lads


def _route_hands(steps, o):
    """The kinds a carry hand may be: ``route --hands A,B``, else the ``--allow`` (or
    ``allow=``) of the build's ``hands`` line, else None (the route's own rungs). A build
    script's ``hands`` call comes after its route: it passes ``hands=`` to ``b.route``."""
    given = o.get("hands")
    if given and given is not True:
        return [t.strip() for t in str(given).split(",") if t.strip()]
    for cmd in steps or ():
        words = str(cmd).split()
        if not words or words[0] != "hands":
            continue
        for k, w in enumerate(words):
            if w == "--allow" and k + 1 < len(words):
                return [t.strip() for t in words[k + 1].split(",") if t.strip()]
            if w.startswith("allow="):
                return [t.strip() for t in w[6:].strip("\"'").split(",") if t.strip()]
    return None


def _route_compile(b, module, hand_word, costs=None, ladder=()):
    """``route --compile MODULE``: every placed sealed instance of MODULE
    routed alone (its own nets and its children's, the router's compile units) and stored in
    the one compile store (fkcore.compiled); a twin routes once. Nothing else is laid, written
    or pasted."""
    hand, _note = availmod.choose("hand", hand_word, need=stepsmod._need(b.layouts, b.previous, b.cat, "inserter"))
    store = compiledmod.Store(b.compiled or os.path.join(b.out, "compiled"),
                              locked=availmod.locked)
    lines = route.price_lines(costs)
    for factory, lay in b.layouts.items():
        flat = b.flats[factory]
        mine = sorted(p for p in lay.insts if p in flat.sealed and p in flat.insts
                      and (flat.insts[p].module or flat.insts[p].kind) == module)
        if not mine:
            lines.append(f"{factory}: compile: no sealed instance of {module} is placed here")
            continue
        inside = {n for n in flat.nets if any(n.startswith(p + "/") for p in mine)}
        began = time.time()
        r = stepsmod.route(flat, lay, b.cat, hand=hand, pipe=_pipe(b.cat, "", []),
                               pinned_hand=not availmod.is_any(hand_word),
                               hand_size=b.force_now().sizes,
                               blocked=frame_blocked(b, factory, lay.size),
                               standing=frame_standing(b, factory, lay.size),
                               skip=[n for n in flat.nets if n not in inside], store=store,
                               costs=costs, net_settings=wordsmod.resolve(flat, ladder),
                               asks=b.tables.get(factory))
        took = time.time() - began
        for path in mine:
            c = r.compiled.get(path)
            if c is None:
                lines.append(f"{factory}: compile {path}: no net of its own to route")
            elif c["from"] == "store":
                lines.append(f"{factory}: compile {path}: already compiled ({module} {c['key']})")
            elif c["from"] == "standing":
                # its routes stand (pinned); the unit is stored as it stands
                lines.append(f"{factory}: compile {path}: its {len(c['nets'])} nets stand as laid, "
                             + ("stored" if c["stored"] else "already compiled")
                             + f" ({module} {c['key']})")
            elif c["from"] and c["from"].startswith("twin "):
                lines.append(f"{factory}: compile {path}: the same inside as {c['from'][5:]}")
            elif c["stored"]:
                lines.append(f"{factory}: compile {path}: {len(c['nets'])} nets routed and stored "
                             f"({module} {c['key']}, {took:.1f} s); the next build lays them "
                             "from there")
            else:
                failed = sorted(n for n in r.failed if n in c["nets"])
                lines.append(f"{factory}: compile {path}: {len(failed)} of {len(c['nets'])} nets "
                             f"did not route ({', '.join(failed)}), not stored ({took:.1f} s)")
        lines += [f"{factory}: {ln}" for ln in r.lines if ln.startswith("compiled  old")]
    return lines, []


def _units(r):
    """``out/design/<factory>/units.json`` as data: each sealed unit as the route step keyed it
    (module, key, the key's parts as shas, what it was laid from): the record a build-to-build
    diff of the keys reads (``tools/unit_keys.py``)."""
    return {u: {"module": c["module"], "key": c["key"], "from": c["from"],
                "nets": c["nets"], "laid": c.get("laid", []),
                "parts": c.get("parts") or {}, "differs": c.get("differs")}
            for u, c in sorted(r.compiled.items())}


#: the `level` lines a route step prints at most (the slowest; the rest are counted)
_LEVELS_SHOWN = 12


def _level_lines(factory, flat, lay, r, cat):
    """The route step's `level` lines: one per level that searched this build (the top level,
    or one sealed unit; a twin or a stored unit searched nothing), the most nets first, with the
    nets it searched (pass-through nets apart), how many failed, the seconds and the frame. A
    level past ``route.LEVEL_SECONDS`` or ``elaborate.LEVEL_NETS`` is a `flat` check: the
    hierarchy is missing there, and the check says which level. -> (lines, [Check])"""
    through = set(r.passthrough)
    rows = []
    for u, lv in r.levels.items():
        searched = [n for n in lv["nets"] if n not in through]
        if not searched:
            continue
        bad = sum(1 for n in searched if n in r.failed)
        if u:
            inst = flat.insts.get(u)
            name = (inst.module or inst.kind) if inst is not None else u
            try:
                w, h = cells.box_size(expand.frame_shape_of(flat, lay, u, cat).box)
                frame = f"{w}x{h}"
            except Exception:            # noqa: BLE001 - a frame the layout lost says so
                frame = "?"
            where = f"{u} ({name})"
        else:
            w, h = lay.size or (0, 0)
            name, frame, where = factory, f"{w}x{h}", "the top level"
        rows.append((float(lv["took"]), len(searched), bad, where, frame, u, name))
    # by what the level searched, then its name: the seconds differ run to run, and the report
    # is the same each build (SPEC U4)
    rows.sort(key=lambda t: (-t[1], t[3]))
    lines, checks = [], []
    for took, n, bad, where, frame, u, name in rows[:_LEVELS_SHOWN]:
        # ``>=`` so a level at the limit is flat too: a two-net level can take exactly 0.0 s
        over = n > LEVEL_NETS or took >= route.LEVEL_SECONDS
        lines.append(f"  level     {where}: {n} nets searched, {bad} failed, {took:.1f} s, frame "
                     f"{frame}" + (f"; flat: over {LEVEL_NETS} nets or {route.LEVEL_SECONDS:.0f} s"
                                   if over else ""))
        if over:
            checks.append(Check(
                "flat", f"{factory} {u or 'top level'}",
                f"{name} routes {n} nets at one level in {took:.0f} s ({frame} frame; the limit is "
                f"{LEVEL_NETS} nets or {route.LEVEL_SECONDS:.0f} s a level): seal a sub-unit "
                "(`module NAME size WxH { port ... }`) so each level routes a handful, build it "
                "alone, then compose (BUILDING.md \"Hierarchy\")"))
    if len(rows) > _LEVELS_SHOWN:
        rest = rows[_LEVELS_SHOWN:]
        lines.append(f"  level     ... {len(rest)} more levels, {sum(r_[1] for r_ in rest)} nets, "
                     f"none over {max(r_[0] for r_ in rest):.1f} s")
    return lines, checks


def _compiled_lines(factory, r):
    """The route step's lines on the compile store: what each sealed unit was laid from, the
    entries written, the entries refused (an entity the force can't build)."""
    lines = []
    for path, c in sorted(r.compiled.items()):
        if c["from"] == "store":
            laid = c.get("laid", c["nets"])
            lines.append(f"{factory}: compiled  {path}: {len(laid)} nets laid from the store "
                         f"({c['module']} {c['key']})"
                         + (f", {len(c['nets']) - len(laid)} stand" if len(laid) < len(c["nets"])
                            else ""))
        elif c["refused"]:
            lines.append(f"{factory}: compiled  {path}: its stored entry ({c['module']}) holds "
                         f"{', '.join(c['refused'])}, not researched here: routed again")
        elif c.get("differs"):
            # a unit routed again says which part of its key changed since the module's
            # last entry, so the player can tell a real change from one that should not count
            cur, names = c["differs"]
            lines.append(f"{factory}: compiled  {path}: not in the store; {c['module']}'s last "
                         f"entry ({cur[:8]}) differs in {', '.join(names) or 'nothing named'}")
    stored = sorted(p for p, c in r.compiled.items() if c["stored"])
    if stored:
        lines.append(f"{factory}: compiled  stored {', '.join(stored)} (out/compiled): laid from "
                     "there wherever each stands next")
    return lines


def _compiled_dirs(root, lab):
    """The stores the route step reads besides its own: with ``route --reuse-lab`` every lab
    build's (``<run>/lab/<name>/out/compiled``, fkcore.lab; a lab build of the game folder
    writes the game's own store, so this is for a lab built elsewhere)."""
    dirs = []
    if lab:
        labs = os.path.join(os.path.dirname(os.path.abspath(root)), "lab")
        if os.path.isdir(labs):
            dirs += [os.path.join(labs, d, "out", "compiled") for d in sorted(os.listdir(labs))
                     if os.path.isdir(os.path.join(labs, d, "out", "compiled"))]
    return dirs


def _area(spec):
    """``route --area X0,Y0,X1,Y1`` -> the box, its first and last cells."""
    try:
        return cells.area(spec)
    except ValueError as exc:
        raise StepError(f"route --area: {exc}") from None


def _inside(net, paths):
    """``net`` (a lane pair: either of its nets) is a net inside one of the instances ``paths``."""
    return any(m.startswith(q + "/") for m in fkp.net_names(net) or [net] for q in paths)


def _reused_line(fresh, factory, r, through, comp, from_last, held, stood, seeded, standing):
    """The route depends on the builds before it, so the step says what it took from them: routes kept as they stood (and how many of those the last
    route step's net files gave, not the committed .fkp), routes patched, nets laid from the
    compiled store, failures not searched again, nets you hold or seeded, and failed nets whose
    last route stands. A clean build (``fk build --fresh``) reads none of it."""
    if fresh:
        return f"{factory}: reused   nothing: fk build --fresh reads no earlier build"
    kept = set(r.kept) - set(through) - set(held) - set(stood)
    last = from_last & (kept | set(r.patched))
    memo = sorted(n for n, w in r.failed.items() if "; not searched again:" in str(w))
    parts = []
    if kept:
        parts.append(f"{len(kept)} route{'s' if len(kept) != 1 else ''} as earlier builds laid "
                     f"{'them' if len(kept) != 1 else 'it'}"
                     + (f" ({len(last)} from the last route step's net files, newer than the "
                        "committed .fkp)" if last else ""))
    if r.patched:
        parts.append(f"{len(r.patched)} patched onto what stood")
    if comp:
        parts.append(f"{len(comp)} laid from the compiled store")
    if memo:
        parts.append(f"{len(memo)} failure{'s' if len(memo) != 1 else ''} of the last build not "
                     f"searched again ({', '.join(memo[:4])}{' ...' if len(memo) > 4 else ''})")
    if held:
        parts.append(f"{len(held)} held by you")
    if stood:
        parts.append(f"{len(stood)} outside route --area")
    # a seed the route could not lay is no route through it: it is counted as not laid
    laid = {n for n in seeded if n not in r.failed}
    if laid:
        parts.append(f"{len(laid)} through your seed")
    if seeded - laid:
        missed = sorted(seeded - laid)
        parts.append(f"{len(missed)} seed{'s' if len(missed) != 1 else ''} not laid ("
                     f"{', '.join(missed[:4])}{' ...' if len(missed) > 4 else ''}: "
                     + ("the last route stands without it" if set(missed) & set(standing)
                        else "unrouted") + "; FAILED below says why)")
    if standing:
        parts.append(f"{len(standing)} failed with the last route standing (--failed keep)")
    if not parts:
        return f"{factory}: reused   nothing: every net was laid this build"
    return (f"{factory}: reused   {'; '.join(parts)}. A clean build (fk build --fresh) lays every "
            "net anew and may route them otherwise")


def _keep_standing(cat, factory, lay, old, pinned, again, held, changed=(), stale=None):
    """``route --keep standing``: each net the committed layout has a route
    for that this build would lay again whole (its connections moved, its module changed kind, the
    layout took some of its tiles) stands as it is instead, on the tiles still free: it goes to
    the router as pinned, which keeps it, patches it, or holds it with the net failing
    (``route._standing``, keep_all). A net the player unrouted, seeded or held is theirs; one
    ``--again`` names is laid anew (the caller pops it after); a net inside an instance that is
    new or ``changed`` (stale, a new kind) is laid with that instance's insides. ``stale`` (a
    dict) gets {net: why} of each: the router judges its route faulty for that reason. -> report
    lines."""
    taken = {t for e in lay.entities.values() for t in lay.cells(cat, e)}
    for ents in pinned.values():
        for e in ents:
            taken |= _cells(cat, e)
    kept = {}
    for net in sorted(again):
        why = again[net]
        if net in held or why.startswith("unrouted by you") or net not in old \
                or _inside(net, changed):
            continue
        ents = [e for e in old[net] if not _cells(cat, e) & taken]
        if not ents:
            continue
        for e in ents:
            taken |= _cells(cat, e)
        pinned[net] = ents
        kept[net] = why
    for net in kept:
        again.pop(net)
    if stale is not None:
        stale.update(kept)
    if not kept:
        return [f"{factory}: route --keep standing: every standing route goes to the router as "
                "it stands (kept, patched, or held with its net failing)"]
    return [f"{factory}: route --keep standing: {len(kept)} standing "
            f"net{'s' if len(kept) != 1 else ''} the build would lay again stand instead "
            "(kept, patched, or held with the net failing; fk build --reroute NET lays one anew)"
            ] + [f"  standing  {n}: was {w}" for n, w in sorted(kept.items())]


def _seedable(flat, net, cat):
    """SPEC S5: a held net whose route the router completes through its pieces: a net of one
    belt, or a lane pair (``A|B``: its two nets' belts and the trunk they share, laid through
    as a seed of the pair is); a ribbon of several belts and a fluid net stand as held."""
    if net in (getattr(flat, "pairs", None) or {}):
        return all(_seedable(flat, m, cat) for m in flat.pairs[net])
    fn = flat.nets.get(net)
    if fn is None or getattr(fn, "width", 1) > 2:
        return False
    return not fn.items or not all(cat.is_fluid(i) for i in fn.items)


def _old_routes(prev, recs):
    """{net: carriers} of the routes that stand before this route step: the committed .fkp's,
    and over them the net files' (routed, kept, patched, held: newer when the last build stopped
    before it wrote its layout)."""
    out = {}
    if prev is not None:
        for e in prev.entities.values():
            if e.owner.startswith("~"):
                out.setdefault(e.owner[1:], []).append(e)
    for net, rec in recs.items():
        if rec["status"] in ("routed", "kept", "patched", "held") and rec["ents"]:
            out[net] = list(rec["ents"])
    return {n: [_own_copy(e) for e in ents] for n, ents in out.items()}


def _nets_in_area(cat, flat, lay, old, area):
    """The nets with a carrier of their standing route, or a machine at one of their
    connections, on a tile of ``area``."""
    def hit(e):
        return any(cells.in_box(area, t) for t in _cells(cat, e))
    out = {n for n, ents in old.items() if any(hit(e) for e in ents)}
    for name, net in flat.nets.items():
        for key, _item in list(net.drivers) + list(net.consumers):
            e = lay.entities.get(key)
            if e is not None and hit(e):
                out.add(name)
                break
    return out


def _chain_lines(flat, r):
    """Chained nets: one line per chain, its segments and how they stand, so the chain reads
    as the one net it is written as."""
    chains = {}
    for name, net in flat.nets.items():
        if net.chain:
            chains.setdefault(net.chain, []).append(name)
    out = []
    for chain, segs in sorted(chains.items()):
        failed = [s for s in segs if s in r.failed]
        out.append(f"  chain     {chain}: {len(segs)} segments ({', '.join(segs)}), "
                   + (f"{len(failed)} unrouted: {', '.join(failed)}" if failed else "all laid"))
    return out


def _keep_failed(cat, r, old):
    """``route --failed keep`` (the default): a net that fails keeps the route that stood
    before, where every tile of it is still free, so a paste does not take up a belt that
    works. -> (layout, {net: carriers
    put back})."""
    lay = r.layout
    have = {e.owner[1:] for e in lay.entities.values() if e.owner.startswith("~")}
    back = {}
    for net in sorted(r.failed):
        ents = old.get(net)
        if not ents or net in have:
            continue
        taken = {t for e in lay.entities.values() for t in lay.cells(cat, e)}
        if any(_cells(cat, e) & taken or e.key in lay.entities for e in ents):
            continue
        if not back:
            lay = lay.copy()
        for e in ents:
            lay.entities[e.key] = _as_own(lay, e)
        back[net] = len(ents)
    return lay, back


def _route_try(build, spec):
    """``route --try X,Y:X,Y`` (a question): how a belt would go from A to B on the
    design as it stands (the net files on its base); nothing is laid or written."""
    try:
        a, b = (tuple(int(v) for v in end.split(",")) for end in spec.split(":"))
        if len(a) != 2 or len(b) != 2:
            raise ValueError
    except ValueError:
        raise StepError(f"route --try X,Y:X,Y (a belt from tile A to tile B), got {spec!r}")
    import time
    lines = []
    for factory, lay in list(build.layouts.items()):
        now = design.layout(build.out, factory) or lay
        build.layouts[factory] = now
        t0 = time.monotonic()
        got, how = stepsmod.try_route(build.flats[factory], now, build.cat, a, b,
                                      blocked=frame_blocked(build, factory, now.size))
        took = f"{time.monotonic() - t0:.1f} s"
        where = f"{a[0]},{a[1]} -> {b[0]},{b[1]}"
        if got is None:
            lines.append(f"{factory}: try {where}: no belt: {how} ({took})")
            continue
        lines.append(f"{factory}: try {where}: {len(got)} carriers, {how} ({took}); nothing laid")
        lines += ["  {} {},{} {}".format(e.name, *now.xy(e), fkp.DIRS[now.dir(e)]) for e in got]
    return lines, []


def _asked(flat, spec):
    """The nets ``route --again`` names: NET[,NET...], each a net's name, or an instance's path
    for every net inside it (``mall1`` is mall1/fe, mall1/g, ...), or ``all``. -> (nets, the
    names that matched none)."""
    nets, unknown = set(), []
    for name in (s.strip() for s in spec.split(",")):
        if not name:
            continue
        # a net of a lane pair is laid under the pair's name (``A|B``, route_name): either half,
        # or the pair's own name, asks for the pair
        parts = fkp.net_names(name) if "|" in name else [name]
        hit = {route_name(flat, n) for n in flat.nets
               if any(p == "all" or n == p or n.startswith(p + "/") for p in parts)}
        nets |= hit
        if not hit:
            unknown.append(name)
    return nets, unknown


def _rehand(lay, cat, hand):
    """The standing route's inserters that robots cannot build now take ``hand`` instead: -> (new
    layout, how many changed). A route that stands keeps its carriers, so ``--hand any`` alone
    would leave an inserter the force has not researched where it stands, on a net that never
    changes. Only a short hand becomes another short hand (the footprint is one tile either way), only one the network cannot build
    now is touched, and only when it can build ``hand``: an inserter that stands built is left
    alone, since it works and its speed is not worth losing."""
    out = dict(lay.entities)
    n = 0
    for key, e in lay.entities.items():
        if not e.owner.startswith("~") or not cat.has_entity(e.name) \
                or cat.kind(e.name) != "inserter" or e.name == hand:
            continue
        if connect.REACH.get(e.name, 1) != 1 or connect.REACH.get(hand, 1) != 1:
            continue
        if availmod.buildable(e.name) or not availmod.buildable(hand):
            continue
        out[key] = dataclasses.replace(e, name=hand, attrs=dict(e.attrs))
        n += 1
    if not n:
        return lay, 0
    return lay.copy(entities=out), n
