"""corpus: the designs the router must route (SPEC part 12, C1-C5), and the tool that keeps them.

    python tools/corpus.py list
    python tools/corpus.py route NAME|all [--write]         # C1: build with this toolkit, judge offline
    python tools/corpus.py judge NAME|all                   # the stored layout judged offline; with
                                                            # admitted.json, against the oracle (C5)
    python tools/corpus.py admit NAME|all [--ticks N] [--warm N]   # C2, needs the oracle
    python tools/corpus.py check [NAME|all]                 # the entry format (what the tests check)

Common options: ``--corpus DIR`` (default ``<repo>/corpus``), ``--toolkit DIR`` (put another
checkout's ``fkcore`` first on the path, e.g. a router branch's worktree: the tool itself holds
nothing branch-specific).

An entry is ``corpus/<name>/``:

- ``design.fk``: the source; a rate at every open connection where the language can carry one.
- ``asks.json``: ``{"design", "connections": {CONNECTION: {"role": "driver"|"consumer", "net", "item",
  "rate"}}, "nets": {NET: {"item", "reach", "total"}}}``. ``rate`` is items/s; ``null`` with
  ``"rate": null, "intermittent": true`` is a connection the designer marks intermittent: connected, owed
  no rate, tested as not drawing (Rory 12-07); every other connection has a rate, written or derived (P1). CONNECTION is a chest's instance name (``p3``) or
  a sealed module port's key as ``flat.ports`` holds it (``bay/out_a``). The figures are chosen
  once from the design's intent and never lowered (C4).
- ``layout.fkp``: the admitting layout; ``layout.meta.json`` says which toolkit laid it and how.
- ``build.json`` (optional): the route call's settings (``route``: keyword arguments of the
  route step, ``steps.route``, kept only where this toolkit's takes them; ``bounds`` is a box,
  its first and last cells; ``ladder``:
  ``{"width": "auto", "effort": 8}``, used where ``route_layout`` takes ``ladders``).
- ``README.md``: where it came from, what rates and why.
- ``admitted.json``: the oracle's record, written by ``admit`` on a pass only.

``route`` and ``judge`` grade a build with the build's one judge (``steps.judge`` against the
design's own ask table, ``steps.asks``): a design passes a round when the verdict is complete,
interior nets included (every net connected, nothing leaking, every ask met). Each round prints
the verdict line, each net that is not complete with its class, reason and short rows, and
beside it the outer consumers' reading (asks.json's consumer connections as the judge carries them, the
connections the oracle measures). ``judge`` adds the oracle's record of the stored layout per consumer
connection (C5) and every connection where the ask table and asks.json differ.
``admit`` places ``layout.fkp`` in the oracle, feeds it (free supply at drivers, a counted sink at
consumers, capped at the ask; a no-ask connection's sink only proves connection), measures, and passes
when every consumer connection
gets at least 95% of its ask (C2).
"""
from __future__ import annotations

import argparse
import builtins
import datetime
import hashlib
import inspect
import json
import math
import os
import re
import subprocess
import sys
import time

_print = builtins.print
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
CORPUS = os.path.join(REPO, "corpus")


def _tolerances():
    """fkcore/tolerances.py read as a file: the package itself is imported later, from whichever
    checkout ``--toolkit`` names."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "_fk_tolerances", os.path.join(REPO, "fkcore", "tolerances.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


tolerances = _tolerances()
#: A7: an ask is met at 99% of it, everywhere the offline judge compares
MET = tolerances.ASK
#: C2: the oracle's tolerance; C5: the judge's, against the oracle
ORACLE_TOL = tolerances.ORACLE
JUDGE_TOL = tolerances.JUDGE
INF = float("inf")


# -- entries ---------------------------------------------------------------------------------------
class Entry:
    def __init__(self, folder):
        self.folder = folder
        self.name = os.path.basename(folder.rstrip("/\\"))

    def path(self, f):
        return os.path.join(self.folder, f)

    def has(self, f):
        return os.path.exists(self.path(f))

    def json(self, f, default=None):
        if not self.has(f):
            return default
        with open(self.path(f), encoding="utf-8") as fh:
            return old_form(self.path(f), json.load(fh))

    @property
    def asks(self):
        return self.json("asks.json", {}) or {}

    @property
    def connections(self):
        return self.asks.get("connections", {})

    @property
    def build(self):
        return self.json("build.json", {}) or {}

    @property
    def admitted(self):
        return self.json("admitted.json")

    def consumers(self):
        return {k: v for k, v in self.connections.items() if v.get("role") == "consumer"}

    def lua_figures(self):
        """{connection: items/s} the design's own figure at each consumer (SPEC O7), from the
        entry's lua.json, or None when the entry has none or it was measured for another
        design or other asks."""
        rec = self.json("lua.json")
        if not rec or rec.get("design_sha256") != design_sha(self):
            return None
        return {r["connection"]: r["got"] for r in rec.get("rows", ())
                if r.get("asked") is not None}

    def drivers(self):
        return {k: v for k, v in self.connections.items() if v.get("role") == "driver"}


def old_form(path, data):
    """``data`` read from ``path``, refused when it is in the form before connections: an
    asks.json keyed ``ends``, an oracle record whose rows carry ``end`` or ``oracle_end``.
    ``tools/corpus_connections.py`` converts such files."""
    rows = data.get("rows") if isinstance(data, dict) else None
    if isinstance(data, dict) and "ends" in data or any(
            isinstance(r, dict) and ("end" in r or "oracle_end" in r) for r in rows or ()):
        raise SystemExit(f"{path}: the old form (\"end\" for a connection); convert it with "
                         "python tools/corpus_connections.py")
    return data


def entries(root=CORPUS, which="all"):
    if not os.path.isdir(root):
        return []
    names = sorted(n for n in os.listdir(root)
                   if os.path.isfile(os.path.join(root, n, "asks.json")))
    if which not in ("all", "", None):
        want = which.split(",")
        missing = [w for w in want if w not in names]
        if missing:
            raise SystemExit(f"no corpus entry {', '.join(missing)} in {root}")
        names = [n for n in names if n in want]
    return [Entry(os.path.join(root, n)) for n in names]


def use_toolkit(path):
    """Put another checkout's fkcore first on the import path (before anything imports it)."""
    if path:
        sys.path.insert(0, os.path.abspath(path))
    elif REPO not in sys.path:
        sys.path.insert(0, REPO)


def toolkit_root():
    import fkcore
    return os.path.dirname(os.path.dirname(os.path.abspath(fkcore.__file__)))


def toolkit_id():
    """{root, sha, version, router} of the fkcore in use."""
    import fkcore
    root = toolkit_root()
    sha = ""
    try:
        sha = subprocess.run(["git", "-C", root, "rev-parse", "--short", "HEAD"],
                             capture_output=True, text=True, timeout=20,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
                             ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    router = ""
    try:
        from fkcore import compiled
        router = getattr(compiled, "ROUTER", "")
    except Exception:            # noqa: BLE001 - an id, never a failure
        pass
    return {"root": root, "sha": sha, "version": getattr(fkcore, "__version__", ""),
            "router": router}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        h.update(fh.read())
    return h.hexdigest()


# -- elaboration ----------------------------------------------------------------------------------
def design_sha(entry):
    """One hash over the entry's source files and asks.json: what a Lua-mode figure is of."""
    h = hashlib.sha256()
    for f in sorted(os.listdir(entry.folder)):
        if f.endswith(".fk") or f in ("asks.json", "build.json"):
            h.update(f.encode())
            with open(entry.path(f), "rb") as fh:
                h.update(fh.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def elaborate(entry, cat, layout=None):
    """The design's Flat (sized where it has ``n=auto``)."""
    from fkcore import elaborate as el
    path = entry.path("design.fk")
    try:
        from fkcore import size as sizemod
        flat, _sizing, _with = sizemod.size_file(path, cat, layout=layout)
        return flat
    except Exception:            # noqa: BLE001 - fall back to the plain elaboration
        return el.elaborate_file(path, cat, name=entry.name, layout=layout)


def connection_names(flat):
    """{machine key: connection name}: a machine alone in its instance (a chest, a lab) is named by the
    instance (``p3``), a sealed port by its ``flat.ports`` key, anything else by its key."""
    per = {}
    for k, m in flat.machines.items():
        per.setdefault(getattr(m, "inst", k), []).append(k)
    out = {}
    for inst, keys in per.items():
        for k in keys:
            out[k] = inst if len(keys) == 1 and inst else k
    for key in (getattr(flat, "ports", {}) or {}):
        out[key] = key
    return out


def connection_key(flat, connection):
    """The machine key of a connection name (the inverse of ``connection_names``), or None."""
    if connection in flat.machines:
        return connection
    keys = [k for k, m in flat.machines.items() if getattr(m, "inst", None) == connection]
    return keys[0] if len(keys) == 1 else None


def design_connections(flat):
    """{connection name: (role, item)} the design declares: every net's drivers and consumers named by
    ``connection_names``, and every sealed port (an ``in`` port is a driver of the module's nets: the
    oracle supplies it; an ``out`` port a consumer: the oracle sinks it)."""
    names = connection_names(flat)
    ports = getattr(flat, "ports", {}) or {}
    sealed = set(getattr(flat, "sealed", ()) or ())
    sealed |= {s + "/" for s in list(sealed)}
    bound = {k for n in flat.nets.values() if getattr(n, "scope", "") not in sealed
             for k, _i in list(n.drivers) + list(n.consumers) if k in ports}
    out = {}
    for key, p in ports.items():
        if "/" in getattr(p, "scope", "") or key in bound:
            continue                      # a nested module's port, or one the design wires
        role = {"in": "driver", "out": "consumer"}.get(str(getattr(p, "dir", "")), "port")
        items = list(getattr(p, "items", ()) or ())
        out[key] = (role, items[0] if items else None)
    for name, net in flat.nets.items():
        if getattr(net, "scope", "") and getattr(net, "scope", "") in sealed:
            continue                      # inside a sealed module: its ports are the connections
        for k, item in getattr(net, "drivers", ()):
            if k not in ports:
                out.setdefault(names.get(k, k), ("driver", item))
        for k, item in getattr(net, "consumers", ()):
            if k not in ports:
                out.setdefault(names.get(k, k), ("consumer", item))
    return out


def layout_connections(lay):
    """Names a layout holds a connection under: entity keys, instance paths, port records."""
    names = set(lay.entities) | set(lay.insts)
    for k in lay.ports:
        names.add(k)
        names.add(k.replace(".", "/"))
    return names


def keep_out_tiles(flat, cat):
    """The design's top-level ``keep-out`` boxes as blocked tiles (``box:`` and other offline
    atoms; a live atom is refused by the footprint module)."""
    exprs = list(getattr(flat, "keep_outs", ()) or ())
    if not exprs:
        return []
    from fkcore import footprint as fp
    src = fp.Sources(None, cat)
    tiles = set()
    for expr, _line in exprs:
        tiles |= set(fp.evaluate(expr, src).tiles())
    return sorted(tiles)


def route_kwargs(route_layout, build):
    """build.json's settings, kept only where this toolkit's route step (``steps.route``) takes
    them. ``bounds`` is a box, its first and last cells."""
    params = inspect.signature(route_layout).parameters
    kw, dropped = {}, []
    for k, v in (build.get("route") or {}).items():
        if k in params:
            kw[k] = tuple(v) if k == "bounds" else v
        else:
            dropped.append(k)
    lad = build.get("ladder")
    if lad:
        # 12-08: the router no longer climbs, and takes settings (``net_settings``) as words;
        # a round's settings are the words of ``route --settings``
        if "net_settings" in params and isinstance(lad, str):
            from fkcore import settingwords
            kw["net_settings"] = settingwords.resolve(build=settingwords.parse(lad))
        else:
            dropped.append("ladder")
    return kw, dropped


# -- the offline judge ----------------------------------------------------------------------------
def force_hands(entry):
    """(hand, bulk hand) of the force the entry is judged and measured with: build.json's
    ``force`` (a lab build's ``out/force.json``), else (1, 1), no research."""
    f = entry.build.get("force") or {}
    return int(f.get("hand", 1)), int(f.get("bulk_hand", 1))


class Graded:
    """One build judged: ``table`` the design's ask table (``steps.asks``, SPEC A3), ``judged``
    the one judge's result (``steps.judge``: rows, nets, verdict), ``names`` {connection key: asks.json
    connection name} (``connection_names``), ``flat`` the design."""

    def __init__(self, flat, table, judged, names):
        self.flat, self.table, self.judged, self.names = flat, table, judged, names

    @property
    def complete(self):
        return self.judged.verdict.complete

    @property
    def verdict(self):
        return self.judged.verdict.line

    def short_nets(self):
        """[(net, status, class, why, asked, got)] of every net that is not complete, as the
        judge grades it (SPEC J3, J5)."""
        return [(n, x.status, x.cls, x.why, x.asked, x.got)
                for n, x in self.judged.nets.items() if x.status != "complete"]

    def short_rows(self, net):
        """The judge's rows of ``net`` that are not met, in the asks.json names where a connection has
        one: [(connection, role, item, asked, got, why)]."""
        return [(self.names.get(r.connection, r.connection), r.role, r.item, r.asked, r.got, r.why)
                for r in self.judged.of(net) if r.met is False]


def round_caps(build):
    """The judge's ``capped`` words of a round (SPEC J3, J4): its ``hands`` and ``tier`` allow
    lists where they leave a rung out, as the build's judge step words them for the default build."""
    words = []
    h = build.get("hands") or {}
    if h and h.get("mode") != "maximize" and h.get("allow"):
        from fkcore import hands as handsmod
        if not set(handsmod.HANDS) <= set(h["allow"]):
            words.append(f"hands --allow {','.join(h['allow'])}")
    t = build.get("tier") or {}
    if t:
        from fkcore import tiers
        allow = t.get("allow") or []
        if t.get("mode") == "yellow":
            words.append("tier --allow yellow")
        elif not set(tiers.TIERS) <= set(allow):
            words.append(f"tier --allow {','.join(allow)}")
    return tuple(words)


def judge_build(entry, flat, lay, cat, capped=(), failed=None):
    """The build's one judge (``steps.judge``, SPEC part 6) on ``lay`` against the design's own
    ask table (``steps.asks``, A3), with the entry's force. -> Graded."""
    from fkcore import steps
    table = steps.asks(flat, cat)
    hand, bulk = force_hands(entry)
    j = steps.judge(flat, lay, cat, table, force=steps.Force(hand, bulk), failed=failed,
                    capped=tuple(capped))
    return Graded(flat, table, j, connection_names(flat))


def judge_rows(entry, flat, lay, cat, graded=None):
    """[(connection, role, item, asked, judged)] for every connection of asks.json, from the one judge's rows
    (``judge_build``): ``asked`` the ask table's figure, ``judged`` what the judge says the connection
    carries with its net at its figures (None where the judge has no figure for it). A connection the
    table holds on more than one row of the same item and role (a holder on two nets) sums
    them."""
    g = graded or judge_build(entry, flat, lay, cat)
    by = {}
    for r in g.judged.rows:
        k = (g.names.get(r.connection, r.connection), r.role, r.item)
        if k in by:
            a, got = by[k]
            by[k] = (None if a is None and r.asked is None else (a or 0.0) + (r.asked or 0.0),
                     None if got is None and r.got is None else (got or 0.0) + (r.got or 0.0))
        else:
            by[k] = (r.asked, r.got)
    rows = []
    for connection, a in entry.connections.items():
        asked, got = by.get((connection, a.get("role"), a.get("item")), (a.get("rate"), None))
        rows.append((connection, a.get("role"), a.get("item"), asked, got))
    return rows


def met(asked, got, tol=MET):
    if asked is None:
        return None
    if got is None:
        return False
    return got >= asked * tol - 1e-9


def _fmt(x):
    return "-" if x is None else ("inf" if x == INF else f"{x:.2f}")


def print_graded(entry, g, rows=None, oracle=None, detail=True):
    """The verdict line; each net that is not complete with its class, reason, asked and got
    (the judge's own grade) and its rows that are not met; then, as detail, asks.json's
    consumer connections as the judge carries them (with the oracle's figure where ``oracle`` {connection:
    got} has one, and the C5 gap). -> complete."""
    print(f"-- {entry.name}: {g.verdict}")
    for net, status, cls, why, asked, got in g.short_nets():
        print(f"  net {net}: {cls or status} (asked {_fmt(asked)}, got {_fmt(got)}): {why}"[:300])
        for connection, role, item, a, got_, w in g.short_rows(net):
            print(f"      {role:<8} {connection:<30} {item:<20} asked {_fmt(a):>7} got {_fmt(got_):>7}"
                  + (f"  {w}" if w else ""))
    if not detail:
        return g.complete
    rows = rows if rows is not None else judge_rows(entry, g.flat, None, None, g)
    head = f"  {'connection':<22} {'item':<18} {'asked':>8} {'judged':>8} {'ratio':>6}  met"
    if oracle is not None:
        head += f"  {'oracle':>8}  C5"
    print(head)
    for connection, role, item, asked, got in sorted(rows, key=lambda r: _nat(r[0])):
        if role != "consumer":
            continue
        m = met(asked, got)
        ratio = "" if not asked or got is None else f"{got / asked:.3f}"
        word = "intermittent" if asked is None else ("yes" if m else "NO")
        line = (f"  {connection:<22} {str(item):<18} {_fmt(asked):>8} {_fmt(got):>8} {ratio:>6}  "
                f"{word:<4}")
        if oracle is not None:
            o = oracle.get(connection)
            gap = judge_gap(asked, got, o)
            line += f"  {_fmt(o):>8}  " + ("" if gap is None else
                                           "GAP" if gap > JUDGE_TOL else "ok")
        print(line)
    return g.complete


def _nat(s):
    import re
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", s)]


# -- commands --------------------------------------------------------------------------------------
def cmd_list(es):
    print(f"{'entry':<22} {'drivers':>7} {'consumers':>9} {'interm.':>7} {'asked/s':>9} "
          f"{'layout':<7} {'laid by':<26} admitted")
    for e in es:
        cons = e.consumers()
        noask = sum(1 for v in e.connections.values() if v.get("rate") is None)
        total = sum(v.get("rate") or 0 for v in cons.values())
        meta = e.json("layout.meta.json", {}) or {}
        by = meta.get("toolkit", {})
        laid = f"{by.get('version', '')} {by.get('sha', '')}".strip() if by else ""
        adm = e.admitted
        print(f"{e.name:<22} {len(e.drivers()):>7} {len(cons):>9} {noask:>7} {total:>9.2f} "
              f"{'yes' if e.has('layout.fkp') else 'no':<7} {laid:<26} "
              f"{(adm or {}).get('date', 'no')}")
        for connection, v in sorted(e.connections.items(), key=lambda kv: _nat(kv[0])):
            pass
    print(f"{len(es)} entries, {sum(1 for e in es if e.has('layout.fkp'))} with a layout, "
          f"{sum(1 for e in es if e.admitted)} admitted")
    return 0


#: the rounds of increasing effort (SPEC C6, Rory 12-07), defined in corpus/ROUNDS.json
ROUNDS_FILE = os.path.join(CORPUS, "ROUNDS.json")


def load_rounds(root=None):
    path = os.path.join(root, "ROUNDS.json") if root else ROUNDS_FILE
    if not os.path.exists(path):
        path = ROUNDS_FILE
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)["rounds"]


def round_build(e, rnd=None, ladder=None):
    """The build settings of one round for entry ``e``: the entry keeps its bounds, keep-outs,
    force and warm; the round brings the route keywords (``m2m``) and the ladder. ``ladder``: a
    dict over the round's ladder (``--ladder``), or "off"."""
    build = {k: v for k, v in e.build.items() if k not in ("ladder",)}
    route_kw = {k: v for k, v in (build.get("route") or {}).items() if k != "m2m"}
    if rnd:
        route_kw.update(rnd.get("route") or {})
    build["route"] = route_kw
    for k in ("hands", "tier"):
        if rnd and k in rnd:
            build[k] = rnd[k]
    lad = dict(rnd.get("ladder") or {}) if rnd else {}
    if ladder == "off":
        lad = {}
        build["route"] = {k: v for k, v in route_kw.items() if k != "m2m"}
    elif ladder:
        lad.update(ladder)
    if lad:
        build["ladder"] = lad
    return build


def effective(route_layout, build):
    """What a toolkit takes of ``build``: (kwargs, dropped, a key that tells two rounds apart)."""
    kw, dropped = route_kwargs(route_layout, build)
    taken = {k: v for k, v in (build.get("route") or {}).items() if k not in dropped}
    lad = build.get("ladder") if "net_settings" in kw else None
    after = [build.get("hands"), build.get("tier")] if _has_steps() else None
    return kw, dropped, json.dumps([taken, lad, after], sort_keys=True)


def _has_steps():
    try:
        from fkcore import steps
    except ImportError:
        return False
    return hasattr(steps, "hands") and hasattr(steps, "tier")


def after_route(e, flat, lay, cat, build):
    """The default build's steps after the route (``fkcore/default_build.py``: hands, tier;
    power is added when the layout is written), with the round's settings. -> (layout, lines)."""
    if not _has_steps():
        return lay, ["hands/tier: not in this toolkit (route step alone)"]
    from fkcore import steps
    hand, bulk = force_hands(e)
    lines = []
    h = build.get("hands") or {}
    if h is not False:
        # no round: default_build.py's own hands step, which names its allow list
        kw = {"allow": ["inserter", "fast-inserter", "bulk-inserter"]}
        kw.update({k: v for k, v in h.items() if k in ("mode", "allow")})
        got = steps.hands({"t": lay}, {"t": flat}, cat, hand=hand, bulk_hand=bulk, **kw)
        lay = got.layouts["t"]
        lines += got.lines[:1]
    # no round: default_build.py's own tier step, which names its allow list (5.0.29: no default)
    t = build.get("tier") or {"mode": "minimize", "allow": ["yellow"]}
    if t is not False:
        kw = {k: v for k, v in t.items() if k in ("mode", "allow", "every")}
        got = steps.tier({"t": lay}, {"t": flat}, cat, hand=hand, bulk_hand=bulk, **kw)
        lay = got.layouts["t"]
        lines += got.lines[:1]
    return lay, lines


def route_one(e, cat, write=False, ladder=None, out=None, quiet=False, rnd=None):
    """Build the design with this toolkit at round ``rnd`` (a ROUNDS.json row; None: the
    toolkit's defaults), judge it. ``out``: write the layout there (no meta) instead of the
    entry's own layout.fkp. The build is graded by the one judge (``judge_build``) with the
    round's settings as its capped words (``round_caps``) and the route's failed nets. -> (the
    verdict is complete, seconds, routed layout, rows, Graded)."""
    from fkcore import expand, steps
    flat = elaborate(e, cat)
    lay, _notes = expand.expand_factory(flat, cat)
    build = round_build(e, rnd, ladder)
    kw, dropped, _key = effective(steps.route, build)
    if build.get("force") and "hand_size" in inspect.signature(steps.route).parameters:
        kw["hand_size"] = force_hands(e)
    blocked = keep_out_tiles(flat, cat)
    if blocked:
        kw["blocked"] = sorted(set(kw.get("blocked", ())) | set(map(tuple, blocked)))
    t0 = time.time()
    r = steps.route(flat, lay, cat, **kw)
    built, steps_lines = after_route(e, flat, r.layout, cat, build)
    r.layout = built
    secs = time.time() - t0
    g = judge_build(e, flat, r.layout, cat, capped=round_caps(build), failed=r.failed)
    rows = judge_rows(e, flat, r.layout, cat, g)
    ok = g.complete
    if not quiet:
        print_graded(e, g, rows)
    for ln in steps_lines:
        print("  " + ln[:160])
    print(f"  built in {secs:.1f} s{'; settings not taken here: ' + ', '.join(dropped) if dropped else ''}"
          f"{'; failed: ' + ', '.join(sorted(r.failed)) if r.failed else ''}")
    if write or out:
        from fkcore import fkp
        power = add_power(r.layout, cat) if build.get("power", True) else None
        if power:
            print(f"  power: {power['poles']} poles, {power['covered']} of {power['total']} "
                  f"electric entities covered, {power['components']} network(s)")
        circ = add_circuits(flat, r.layout, cat)
        if circ is not None:
            r.layout = circ[0]
            print(f"  circuits: {circ[1]}")
        grown = grow_frame(r.layout, cat)
        try:
            fkp.save(r.layout, out or e.path("layout.fkp"), cat)
        except fkp.InvariantError as exc:
            print(f"  NOT written: {str(exc).splitlines()[0]} {len(exc.problems)} problems, "
                  f"first {exc.problems[:2]}")
            return ok, secs, r, rows, g
        if out:
            return ok, secs, r, rows, g
        meta = {"toolkit": toolkit_id(), "settings": build,
                "settings_dropped": dropped, "seconds": round(secs, 1),
                "laid": datetime.date.today().isoformat(),
                "met_offline": ok, "frame_grown": grown, "power": power,
                "hands": list(force_hands(e)), "belt_stack": 1,
                "research": "none" if not e.build.get("force") else "as build.json's force",
                "made_by": "tools/corpus.py route --write"}
        with open(e.path("layout.meta.json"), "w", encoding="utf-8", newline="\n") as fh:
            json.dump(meta, fh, indent=1)
            fh.write("\n")
        print(f"  wrote {e.path('layout.fkp')}")
    return ok, secs, r, rows, g


def add_circuits(flat, lay, cat):
    """The circuit step as the default build runs it after power (``steps.floorplan``'s
    ``circuits.lay``): the source's ``set`` lines, gates and wires laid on ``lay``, and the
    netlist's filters again. -> (new layout, summary), or None where this toolkit has no such
    step."""
    try:
        from fkcore import circuits
    except ImportError:
        return None
    if not hasattr(circuits, "lay"):
        return None
    new, lines, checks = circuits.lay(flat, lay, cat)
    sets = sum(1 for e in new.entities.values()
               for a in e.attrs if a in getattr(circuits.codec, "CIRCUIT_ATTRS", ()))
    return new, (f"{sets} settings on entities, {len(new.wires)} wires, "
                 f"{len(checks)} checks" + (f" (first: {checks[0].code})" if checks else ""))


def add_power(lay, cat):
    """Medium poles over every electric entity (``fkcore.cover.cover_power``, the build's own
    power step), added to ``lay``: the oracle powers a layout through its poles. -> summary."""
    from fkcore import cover
    poles, rep = cover.cover_power(lay, cat)
    from fkcore import fkp
    if poles:
        lay.covers["power"] = fkp.Cover("power", "power", {"pole": "medium-electric-pole"})
    for p in poles:
        lay.add(p)
    return {"poles": len(poles), "total": rep.total, "covered": rep.covered,
            "components": rep.components, "uncovered": [list(u) for u in rep.uncovered][:10]}


def grow_frame(lay, cat):
    """Grow a factory layout's frame to hold every tile laid (a route may leave the frame inside
    the call's ``bounds``). -> [old, new] size, or None when it held them already."""
    xs, ys = [], []
    for e in lay.entities.values():
        for x, y in lay.cells(cat, e):
            xs.append(x)
            ys.append(y)
    if not xs or lay.size is None:
        return None
    w, h = max(lay.size[0], max(xs) + 1), max(lay.size[1], max(ys) + 1)
    if (w, h) == tuple(lay.size):
        return None
    old = list(lay.size)
    lay.size = (w, h)
    return [old, [w, h]]


def run_rounds(e, cat, rounds, only=None, all_rounds=False, ladder=None, out_dir=None,
               quiet=True):
    """Route ``e`` round by round (C6): stop at the first round whose build the one judge calls
    complete (every net connected, nothing leaking, every ask met, interior nets included),
    unless ``all_rounds``. A round this toolkit cannot tell from an earlier one (same effective
    settings) is not run again: it is reported as the same. -> [row]: {round, same_as, met (the
    verdict is complete), verdict (its line), nets (the nets not complete: [net, status, class,
    why, asked, got, [short rows]]), outer (every asks.json consumer connection met, the reading the
    oracle measures), short (those consumer connections not met: [connection, got, asked]), secs, failed,
    dropped, layout}."""
    from fkcore import steps
    out, seen = [], {}
    for rnd in rounds:
        n = rnd["n"]
        if only is not None and n != only:
            continue
        build = round_build(e, rnd, ladder)
        _kw, dropped, key = effective(steps.route, build)
        if key in seen:
            first = seen[key]
            out.append(dict(first, round=n, same_as=first["round"], secs=0.0))
            if first["met"] and not all_rounds:
                break
            continue
        lay = os.path.join(out_dir, f"{e.name}-r{n}.fkp") if out_dir else None
        ok, secs, r, rows, g = route_one(e, cat, ladder=ladder, out=lay, quiet=quiet, rnd=rnd)
        short = [[connection, round(got or 0.0, 3), a] for connection, role, _i, a, got in rows
                 if role == "consumer" and met(a, got) is False]
        nets = [[net, status, cls, why, asked, got, [list(x) for x in g.short_rows(net)]]
                for net, status, cls, why, asked, got in g.short_nets()]
        row = {"round": n, "same_as": None, "met": ok, "verdict": g.verdict, "nets": nets,
               "outer": not short, "secs": round(secs, 1),
               "short": sorted(short, key=lambda x: _nat(x[0])), "failed": sorted(r.failed),
               "dropped": dropped, "layout": lay}
        seen[key] = row
        out.append(row)
        if ok and not all_rounds:
            break
    return out


def oracle_verdict(e, layout_path, oracle=None):
    """The oracle's C2 verdict on ``layout_path`` as a layout of entry ``e`` (a temporary copy of
    the entry; nothing recorded). -> (short text or "met", windows/settled text)."""
    import contextlib
    import io
    import shutil
    import tempfile
    oracle = oracle or load_oracle()
    if oracle is None:
        return "no oracle", "-"
    d = tempfile.mkdtemp(prefix="corpus-oracle-")
    try:
        te_dir = os.path.join(d, e.name)
        shutil.copytree(e.folder, te_dir)
        shutil.copy(layout_path, os.path.join(te_dir, "layout.fkp"))
        for f in ("admitted.json", "oracle-last.json", "oracle-try.json"):
            if os.path.exists(os.path.join(te_dir, f)):
                os.remove(os.path.join(te_dir, f))
        te = Entry(te_dir)
        admit_one(te, oracle, record=False, quiet=True)
        tr = te.json("oracle-try.json")
        table, _ok = compare(tr["rows"], te.connections, lua=te.lua_figures())
        text = ", ".join(f"{connection} {got:.2f}/{ask:g}" for connection, _it, ask, got, _r, v in table
                         if v != "pass" and not v.startswith("intermittent, connected")) or "met"
        shares = [r for _c, _it, _a, _g, r, _v in table if r is not None]
        if shares:
            text += (f"; least share {min(shares):.3f} of the "
                     + ("design's figure" if te.lua_figures() is not None else "ask"))
        if tr.get("settled") is False:
            text = "did not settle; " + text
        return text, f"{tr.get('windows')} w, {'settled' if tr.get('settled') else 'NOT settled'}"
    except Exception as exc:                  # noqa: BLE001
        return f"error: {type(exc).__name__}: {str(exc)[:100]}", "-"
    finally:
        shutil.rmtree(d, ignore_errors=True)


def _round_words(r):
    """A round's result in words: the verdict, and beside it the outer consumers' reading."""
    words = r.get("verdict") or ("met" if r["met"] else "short")
    words += "; outer consumers " + ("met" if r.get("outer", not r["short"]) else
                                     "short: " + _short_text(r["short"]))
    if r["failed"]:
        words += "; failed " + ", ".join(r["failed"])
    return words


def cmd_route(es, write=False, ladder=None, only=None, all_rounds=False, with_oracle=False,
              root=None, keep=None):
    """Each entry round by round (``run_rounds``): per round the verdict line, the outer
    consumers' reading beside it, and each net that is not complete with its class, reason and
    rows; the round the full verdict passes at and the round the outer consumers alone are met
    at. ``keep``: a folder that keeps every round's layout and a ``rounds.jsonl`` of the rows."""
    import shutil
    import tempfile
    from fkcore.catalog import Catalog
    cat = Catalog.load()
    tid = toolkit_id()
    rounds = load_rounds(root)
    print(f"toolkit {tid['version']} {tid['sha']} router {tid['router']} at {tid['root']}; "
          f"rounds from ROUNDS.json: {len(rounds)}")
    tmp = keep or tempfile.mkdtemp(prefix="corpus-route-")
    os.makedirs(tmp, exist_ok=True)
    n_ok, n_outer, summary = 0, 0, []
    try:
        for e in es:
            if not e.has("design.fk"):
                print(f"-- {e.name}: no design.fk")
                continue
            try:
                rows = run_rounds(e, cat, rounds, only, all_rounds, ladder, tmp)
            except Exception as exc:         # noqa: BLE001 - a row, the run goes on
                print(f"-- {e.name}: {type(exc).__name__}: {exc}")
                summary.append((e.name, None, None, 0.0))
                continue
            print(f"-- {e.name}")
            passed = next((r["round"] for r in rows if r["met"]), None)
            outer = next((r["round"] for r in rows if r.get("outer")), None)
            for r in rows:
                same = f" (as round {r['same_as']}: this toolkit takes nothing more)" \
                    if r["same_as"] else ""
                orc = ""
                if with_oracle and r["layout"] and os.path.exists(r["layout"]):
                    v, w = oracle_verdict(e, r["layout"])
                    orc = f" | oracle: {v} ({w})"
                print(f"  round {r['round']}: {_round_words(r)}{same}, {r['secs']:.1f} s{orc}")
                if r["same_as"]:
                    continue
                for net, status, cls, why, asked, got, short in r.get("nets", ()):
                    print(f"    net {net}: {cls or status} (asked {_fmt(asked)}, got "
                          f"{_fmt(got)}): {why}"[:300])
                    for connection, role, item, a, g, w in short:
                        print(f"        {role:<8} {connection:<30} {item:<20} asked {_fmt(a):>7} got "
                              f"{_fmt(g):>7}" + (f"  {w}" if w else ""))
            print((f"  passes at round {passed}" if passed else "  passes at no round")
                  + "; outer consumers met at " + (f"round {outer}" if outer else "no round"))
            if keep:
                with open(os.path.join(keep, "rounds.jsonl"), "a", encoding="utf-8") as fh:
                    fh.write(json.dumps({"entry": e.name, "rounds": rows}, default=str) + "\n")
            if write and rows:
                pick = next((r for r in rows if r["met"]), rows[-1])
                if pick["layout"] and os.path.exists(pick["layout"]):
                    shutil.copy(pick["layout"], e.path("layout.fkp"))
                    meta = {"toolkit": tid, "round": pick["round"],
                            "rounds_file": "corpus/ROUNDS.json", "met_offline": pick["met"],
                            "seconds": pick["secs"], "laid": datetime.date.today().isoformat(),
                            "hands": list(force_hands(e)), "belt_stack": int(
                                (e.build.get("force") or {}).get("belt_stack", 1)),
                            "research": (e.build.get("force") or {}).get("research", "none"),
                            "made_by": "tools/corpus.py route --write"}
                    with open(e.path("layout.meta.json"), "w", encoding="utf-8",
                              newline="\n") as fh:
                        json.dump(meta, fh, indent=1)
                        fh.write("\n")
                    print(f"  wrote round {pick['round']}'s layout")
            n_ok += passed is not None
            n_outer += outer is not None
            summary.append((e.name, passed, outer, sum(r["secs"] for r in rows)))
    finally:
        if not keep:
            shutil.rmtree(tmp, ignore_errors=True)
    print(f"{len(summary)} entries, {n_ok} complete at some round, {n_outer} with the outer "
          "consumers met at some round ("
          + ", ".join(f"{n} r{p or '-'}/{o or '-'} {s:.1f}s" for n, p, o, s in summary) + ")")
    return 0


def grade_stored(e, cat):
    """The entry's stored layout through the one judge (``judge_build``). -> (Graded, rows)."""
    from fkcore import fkp
    lay = fkp.load(e.path("layout.fkp"))
    flat = elaborate(e, cat, layout=lay)
    g = judge_build(e, flat, lay, cat)
    return g, judge_rows(e, flat, lay, cat, g)


def judge_stored(e, cat):
    """``judge_rows`` of the entry's stored layout."""
    return grade_stored(e, cat)[1]


def judge_gap(asked, judged, oracle):
    """C5: the judge's figure against the oracle's, as a share of the oracle's (None where either
    has none). The judge's figure is what the route can carry and the oracle's what the connection took,
    which is at most its ask, so the judge's is capped at the ask first: like with like."""
    if oracle is None or judged is None:
        return None
    j = min(judged, asked) if asked else judged
    return abs(j - oracle) / max(oracle, 1e-9)


def oracle_got(e):
    """{connection: got} of the oracle's record of the stored layout (admitted.json, else
    oracle-last.json), or None when there is none of this layout. -> (got, admitted)."""
    adm = e.admitted or e.json("oracle-last.json")
    if adm and adm.get("layout_sha256") != sha256(e.path("layout.fkp")):
        adm = None                    # measured on another layout
    if not adm:
        return None, False
    return {d["connection"]: d["got"] for d in map(oracle_row, adm.get("rows", []))}, bool(e.admitted)


def judge_summary(e, cat, g=None, rows=None):
    """One entry's stored layout judged, as data: {entry, verdict, complete, outer (every
    asks.json consumer connection met), nets {net: [status, class, why, asked, got]} of the nets not
    complete, findings (the ask table's), table_vs_asks_json [connections that differ, connections rated],
    oracle {admitted, connections, gaps} (C5, the judge's consumer rows against the oracle's) or None,
    rows [net, connection, role, item, asked, got, met, why]}."""
    if g is None:
        g, rows = grade_stored(e, cat)
    diffs = table_against_asks(e, cat, flat=g.flat)
    rated = sum(1 for a in e.connections.values() if a.get("role") == "consumer")
    got, admitted = oracle_got(e)
    orc = None
    if got is not None:
        seen = gaps = 0
        for connection, role, _i, asked, j in rows:
            gap = judge_gap(asked, j, got.get(connection)) if role == "consumer" else None
            if gap is not None:
                seen += 1
                gaps += gap > JUDGE_TOL
        orc = {"admitted": admitted, "connections": seen, "gaps": gaps}
    return {"entry": e.name, "verdict": g.verdict, "complete": g.complete,
            "outer": all(met(a, j) is not False for _e, role, _i, a, j in rows
                         if role == "consumer"),
            "nets": {n: [s, c, w, a, x] for n, s, c, w, a, x in g.short_nets()},
            "findings": sorted({c.code for c in g.table.checks}),
            "table_vs_asks_json": [len(diffs), rated],
            "oracle": orc,
            "rows": [[r.net, g.names.get(r.connection, r.connection), r.role, r.item, r.asked, r.got, r.met,
                      r.why] for r in g.judged.rows]}


def cmd_judge(es, brief=False, as_json=False):
    """Every stored layout through the one judge: the verdict, each net not complete with its
    class and rows, asks.json's consumer connections as the judge carries them beside the oracle's
    record of the layout (C5), and every connection where the ask table and asks.json differ.
    ``brief``: a line an entry. ``as_json``: ``judge_summary`` of each entry."""
    from fkcore.catalog import Catalog
    cat = Catalog.load()
    n_ok = n_outer = n_gap = 0
    out = []
    for e in es:
        if not e.has("layout.fkp"):
            print(f"-- {e.name}: no layout.fkp")
            continue
        try:
            g, rows = grade_stored(e, cat)
            o = judge_summary(e, cat, g, rows)
        except Exception as exc:             # noqa: BLE001
            print(f"-- {e.name}: {type(exc).__name__}: {exc}")
            continue
        out.append(o)
        n_ok += o["complete"]
        n_outer += o["outer"]
        n_gap += (o["oracle"] or {}).get("gaps", 0)
        if as_json:
            continue
        orc = o["oracle"]
        if brief:
            d, n = o["table_vs_asks_json"]
            print(f"{e.name:<22} {o['verdict']}; outer consumers "
                  f"{'met' if o['outer'] else 'short'}; table against asks.json: {d} of {n} "
                  "consumers differ; "
                  + ("no oracle record" if orc is None else
                     f"oracle ({'admitted' if orc['admitted'] else 'not admitted'}): "
                     f"{orc['gaps']} of {orc['connections']} connections over {JUDGE_TOL:.0%}")
                  + (f"; {', '.join(o['findings'])}" if o["findings"] else ""))
            continue
        got, admitted = oracle_got(e)
        print_graded(e, g, rows, oracle=got)
        print(f"  outer consumers {'met' if o['outer'] else 'short'}; oracle: "
              + ("no record of this layout" if got is None else
                 f"{'admitted' if admitted else 'last measurement, not admitted'}, "
                 f"{orc['gaps']} of {orc['connections']} connections over {JUDGE_TOL:.0%} (C5)"))
        for connection, role, item, want, have in table_against_asks(e, cat, flat=g.flat):
            print(f"  ask table against asks.json: {role} {connection} {item}: asks.json "
                  f"{_fmt(want)}, table {_fmt(have)}")
    if as_json:
        print(json.dumps(out, indent=1, default=str))
        return 0
    print(f"{len(es)} entries; complete {n_ok}; outer consumers met {n_outer}; judge gaps over "
          f"{JUDGE_TOL:.0%}: {n_gap}")
    return 0


# -- admission -------------------------------------------------------------------------------------
def oracle_row(r):
    """One oracle row as {connection, item, asked, got, connected}: a tuple (connection, item, asked, got
    [, connected]) or a mapping with those keys."""
    if isinstance(r, dict):
        d = dict(old_form("an oracle row", {"rows": [r]})["rows"][0])
    else:
        r = list(r)
        d = {"connection": r[0], "item": r[1], "asked": r[2], "got": r[3]}
        if len(r) > 4:
            d["connected"] = r[4]
    d.setdefault("connected", None)
    return d


def compare(rows, connections, tol=ORACLE_TOL, lua=None):
    """C2 on the oracle's rows against asks.json's connections. -> (table, passed): table rows (connection, item,
    asked, got, ratio, verdict). ``lua``: ``Entry.lua_figures()``, the design's own figure at
    each consumer. A consumer with an ask passes at got >= (1 - tol) x its Lua figure, and
    the ratio is its share of that figure (SPEC C1, C2); a design whose Lua figure is itself
    more than tol under the ask is DESIGN SHORT and not admitted (C4). With no Lua figure the
    ask stands in for it (the
    oracle's sink there is capped at the ask); an intermittent consumer (rate null; Rory 12-07: an
    exemption and a connectivity check) passes when the oracle says it is connected; a consumer
    the oracle did not measure fails. Drivers are free supply and are not judged."""
    by = {d["connection"]: d for d in map(oracle_row, rows)}
    table, passed = [], True
    for connection, a in sorted(connections.items(), key=lambda kv: _nat(kv[0])):
        if a.get("role") != "consumer":
            continue
        ask = a.get("rate")
        d = by.get(connection)
        item = (d or {}).get("item") or a.get("item")
        if d is None:
            table.append((connection, item, ask, None, None, "NOT MEASURED"))
            passed = False
            continue
        got = d.get("got")
        if ask is None:
            con = d.get("connected")
            if con is None and got is not None:
                con = got > 0
            table.append((connection, item, None, got, None, "intermittent, connected" if con else "intermittent, NOT CONNECTED"))
            passed &= bool(con)
            continue
        if got is None:
            table.append((connection, item, ask, None, None, "NOT MEASURED"))
            passed = False
            continue
        ref = (lua or {}).get(connection)
        if ref is not None and ref < ask * (1 - tol) - 1e-9:
            passed = False
            table.append((connection, item, ask, got, got / ref if ref else None,
                          f"DESIGN SHORT (makes {ref:.4g} of {ask:g} with no routes)"))
            continue
        ref = ask if ref is None else min(ref, ask)
        ok = got >= ref * (1 - tol) - 1e-9
        passed &= ok
        table.append((connection, item, ask, got, got / ref if ref else None, "pass" if ok else "SHORT"))
    if not table:
        passed = False                     # nothing to admit on
    return table, passed


def print_compare(name, table, passed, lua=None):
    print(f"-- {name}: {'ADMITTED' if passed else 'not admitted'}"
          + ("" if lua is not None else "  (no Lua-mode figure: corpus.py lua NAME --write; "
             "measured against the asks)"))
    for connection, item, ask, got, ratio, v in table:
        own = (lua or {}).get(connection)
        print(f"  {connection:<16} {str(item):<18} ask {_fmt(ask):>7} "
              + (f"design {_fmt(own):>7} " if own is not None else "")
              + f"got {_fmt(got):>7} {'' if ratio is None else f'{ratio:.3f}':>6}  {v}")


def load_oracle():
    try:
        from fkcore import oracle
    except ImportError:
        return None
    return oracle


#: the longest an entry may take to settle before it is "did not settle" (2 game hours)
SETTLE_MAX = 2 * 3600 * 60


def window(e, ticks=None, warm=None):
    """(ticks, warm) of an entry's measurement. Counting whole items, a window of T s resolves
    1/T items/s, so a window is long enough that 1% of the smallest consumer ask is one item (at
    least 60 s). Warm: ``"settle"`` (the oracle runs windows back to back until two agree within
    1%), unless the caller gives ticks."""
    asks = [a["rate"] for a in e.consumers().values() if a.get("rate")]
    secs = max(60, math.ceil(100 / min(asks))) if asks else 60
    if warm is None and e.build.get("warm_s"):
        warm = int(e.build["warm_s"] * 60)    # a fixed warm found for the entry (until settle
                                              # settles machine designs)
    return (ticks or secs * 60), (warm if warm is not None else "settle")


def oracle_asks(e):
    """asks.json's connections as the oracle takes them: {connection: items/s}. A consumer's ask caps its sink
    (None: intermittent); a driver whose rate the source states is metered at it, a derived one
    (``"stated": false``) gets None: supplied freely."""
    out = {}
    for connection, a in e.connections.items():
        if a.get("role") == "driver" and not a.get("stated"):
            out[connection] = None
        else:
            out[connection] = None if a.get("intermittent") else a.get("rate")
    return out


def _named(rows, m):
    """The oracle's rows with each connection under the name asks.json uses: a chest connection by its
    instance when the oracle names it by its entity key."""
    connections = getattr(m, "connections", {}) or {}
    out = []
    for r in rows:
        d = oracle_row(r)
        e = connections.get(d["connection"])
        inst = getattr(e, "inst", "") if e is not None else ""
        d["oracle_connection"] = d["connection"]
        if inst and "/" in d["connection"] and d["connection"].split("/", 1)[0] == inst:
            d["connection"] = inst
        out.append(d)
    return out


def admit_one(e, oracle, ticks=None, warm=None, now=None, cat=None, supply="asks",
              record=True, quiet=False):
    """Place, feed, measure, compare; write admitted.json on a pass. -> passed."""
    print = _print if not quiet else (lambda *a, **k: None)      # noqa: A001
    if not e.has("layout.fkp"):
        print(f"-- {e.name}: no layout.fkp")
        return False
    ticks, warm = window(e, ticks, warm)
    lay_path = e.path("layout.fkp")
    asks = oracle_asks(e)
    flat = None
    if True:            # always the Flat: it names port connections, and it gives a sink its item where
        try:            # the oracle cannot tell it from the drivers (furnaces before they run)
            from fkcore import fkp
            from fkcore.catalog import Catalog
            flat = elaborate(e, cat or Catalog.load(), layout=fkp.load(lay_path))
        except Exception:            # noqa: BLE001 - chest connections need no Flat
            flat = None
    force = e.build.get("force") or {}
    research = force.get("research", "none")
    hands = force_hands(e)
    stack = int(force.get("belt_stack", 1))
    try:
        if research == "all":
            o_ctx = oracle.Oracle(name=f"corpus-{e.name}", research="all")
        else:
            o_ctx = oracle.Oracle(name=f"corpus-{e.name}", research=research, hands=hands,
                                  belt_stack=stack)
    except TypeError:
        o_ctx = oracle.Oracle(name=f"corpus-{e.name}")
    with o_ctx as o:
        p = o.place(lay_path, at=(0, 0), flat=flat)
        o.feed(p, asks=asks, supply=supply)
        metered = [] if supply != "asks" else \
            sorted(k for k, a in e.drivers().items() if a.get("stated"))
        if warm == "settle":
            m = o.measure(p, ticks, asks=asks, warm="settle", settle_max=SETTLE_MAX)
        else:
            m = o.measure(p, ticks, asks=asks, warm=warm)
        version = getattr(m, "version", None) or getattr(o, "version", "")
        hands = getattr(m, "hands", None) or getattr(o, "hands", None)
    rows = _named(list(m), m)
    lua = e.lua_figures()
    table, passed = compare(rows, e.connections, lua=lua)
    settled = getattr(m, "settled", None)
    windows = getattr(m, "windows", 1)
    if warm == "settle" and settled is False:
        passed = False
        print(f"-- {e.name}: did not settle in {SETTLE_MAX // 60} s ({windows} windows)")
    if not quiet:
        print_compare(e.name, table, passed, lua)
    for d in rows:
        a = e.connections.get(d["connection"], {})
        if a.get("role") == "driver":
            print(f"  {d['connection']:<16} driver  {str(d.get('item')):<18} rate {_fmt(a.get('rate')):>7} "
                  f"put on {_fmt(d.get('got')):>7}  {'stated' if a.get('stated') else 'derived'}")
    print(f"  window {ticks} ticks, warm {warm} ({windows} windows, settled {settled}, "
          f"start tick {getattr(m, 'start', None)}), Factorio {version}, research {research}, "
          f"{len(metered)} stated drivers metered")
    last = {"rows": rows, "ticks": ticks, "warm": warm, "windows": windows, "settled": settled,
            "start": getattr(m, "start", None), "factorio": version,
            "research": research, "metered_drivers": metered, "passed": passed,
            "against": "lua" if lua is not None else "asks",
            "shares": {c: r for c, _i, _a, _g, r, _v in table if r is not None},
            "layout_sha256": sha256(lay_path),
            "date": now or datetime.datetime.now().isoformat(timespec="seconds")}
    with open(e.path("oracle-last.json" if record else "oracle-try.json"), "w",
              encoding="utf-8") as fh:
        json.dump(last, fh, indent=1, default=str)
    if passed and record:
        rec = {"rows": rows, "ticks": ticks, "warm": warm, "window_s": ticks / 60,
               "windows": windows, "settled": settled, "start": getattr(m, "start", None),
               "factorio": version, "research": research, "metered_drivers": metered,
               "capped_sinks": True, "against": "lua" if lua is not None else "asks",
               "shares": {c: r for c, _i, _a, _g, r, _v in table if r is not None},
               "hands": list(hands) if isinstance(hands, (list, tuple)) else hands,
               "layout_sha256": sha256(lay_path), "asks_sha256": sha256(e.path("asks.json")),
               "date": now or datetime.datetime.now().isoformat(timespec="seconds"),
               "toolkit": toolkit_id()}
        with open(e.path("admitted.json"), "w", encoding="utf-8", newline="\n") as fh:
            json.dump(rec, fh, indent=1, default=str)
            fh.write("\n")
    return passed


class _ThreadOut:
    """sys.stdout while oracles run in threads: each thread writes to its own buffer when it has
    one (``begin``), else to the real stdout."""

    def __init__(self, real):
        import threading
        self.real, self.local = real, threading.local()

    def begin(self):
        import io
        self.local.buf = io.StringIO()

    def end(self):
        buf = getattr(self.local, "buf", None)
        self.local.buf = None
        return buf.getvalue() if buf else ""

    def write(self, text):
        buf = getattr(self.local, "buf", None)
        return (buf or self.real).write(text)

    def flush(self):
        self.real.flush()


def pooled(fn, items, jobs):
    """``fn(item)`` for every item, ``jobs`` oracles at once (``oracle.pool``) when the oracle
    has it, else one after another; each call's printing is collected and returned with its
    result. -> [(result or exception, text)] in ``items``' order."""
    oracle = load_oracle()
    real = sys.stdout
    out = _ThreadOut(real)

    def one(item):
        out.begin()
        try:
            res = fn(item)
        except Exception as exc:          # noqa: BLE001 - a row, the run goes on
            res = exc
        return res, out.end()
    sys.stdout = out
    try:
        if jobs > 1 and oracle is not None and hasattr(oracle, "pool"):
            got = oracle.pool(one, items, n=jobs)
        else:
            got = [one(x) for x in items]
    finally:
        sys.stdout = real
    return [g if isinstance(g, tuple) else (g, "") for g in got]


def cmd_admit(es, ticks, warm, jobs=1):
    oracle = load_oracle()
    if oracle is None:
        print("oracle not on this branch: fkcore.oracle does not import (merge claude/oracle "
              "first); nothing measured")
        return 2
    n = 0
    for e, (res, text) in zip(es, pooled(lambda e: admit_one(e, oracle, ticks, warm), es, jobs)):
        sys.stdout.write(text)
        if isinstance(res, Exception):
            print(f"-- {e.name}: not measured: {type(res).__name__}: {str(res)[:300]}")
        else:
            n += bool(res)
    print(f"{len(es)} entries, {n} admitted")
    return 0


# -- making the hourglass entries -------------------------------------------------------------------
HOURGLASS_README = """# hourglass {name}

From `tools/hourglass.py` (the many-to-many router's bench, DESIGN-M2M.md "The main test
case"), case `{name}` of `{table}`: {np} producers down x=0, {nc} consumers down x={gap}, {spacing}
tiles apart, one net `plates` (iron-plate) from every producer to every consumer. Every position
is the bench's moved by its margin ({margin}, {margin}), so the bench's routing box starts at
(0, 0): a `.fkp` frame has no negative tiles.

## Asks

Straight from `hourglass.spec("{name}")` and `hourglass.source()`: each producer is a requester
chest at its listed rate, each consumer a provider chest at `round(total / consumers, 4)`.

- producers: {prates}
- total: {total:g}/s
- each consumer: {total:g} / {nc} = {each:g}/s

The rates are written in `design.fk` (`rate=` on every chest), so the language carries every
figure (A5 holds for chests). The net's reach mode is the default (`reach`: every producer's
items reach every consumer).
{wall}
## Route settings (`build.json`)

The bench's routing box: `bounds` {bounds}, its first and last cells (the two columns and a
{margin}-tile margin). The
effort is not the entry's: `corpus.py route` runs the rounds of `corpus/ROUNDS.json` (SPEC C6)
and the entry passes at the first round that meets its asks. The bench's own setting (`m2m` on
main, the width rung on the branch) is round 2 on main and round 3 on the branch.

## Layout

`layout.meta.json` says which toolkit laid `layout.fkp`, and with what. The written layout has
medium poles from the toolkit's power cover (`cover.cover_power`): the oracle powers the
inserters through them. It was laid for a force with no research (hands 1 and 1, no belt
stacking), the route step's default and the oracle's default force. See the corpus notes
(`docs/notes-corpus.md`) for the judged figures on main and on the router branch.

The producers' rates are written in the source (`"stated": true` in `asks.json`): the oracle
meters each at its rate.
"""


def _shift(line, o):
    """A source line with its ``@(x, y)`` moved by (o, o)."""
    import re
    return re.sub(r"@\((-?\d+), (-?\d+)\)",
                  lambda m: f"@({int(m.group(1)) + o}, {int(m.group(2)) + o})", line)


#: Rory 12-08 ("lower the asks"; steady-state reading later): a case whose consumer connections the
#: oracle measured short on its best round asks what the oracle measured there, connection by connection.
#: name -> {"round": the round, "toolkit": main's sha, "connections": {consumer: items/s}}
HOURGLASS_LOWERED = {"24to24": {"round": 3, "toolkit": "bae73eb", "connections": {"c0": 1.63}}}


def make_hourglass(root=CORPUS, names=None):
    """Write the nine hourglass entries (design.fk, asks.json, build.json, README.md) from
    ``tools/hourglass.py``; the layout is laid separately (``route --write``)."""
    sys.path.insert(0, HERE)
    import hourglass as hg
    allc = list(hg.CASES) + list(hg.BIG)
    for name in names or allc:
        rates, nc, wall = hg.spec(name)
        gap = hg.GAP
        total = sum(rates)
        each = round(total / nc, 4)
        # the bench's source moved by its margin, so its routing box starts at (0, 0) and every
        # route tile is on the layout's frame (a .fkp frame has no negative tiles)
        o = hg.MARGIN
        src = "".join(_shift(ln, o) + "\n" for ln in hg.source(rates, nc, gap).splitlines())
        height = max(len(rates), nc) * hg.SPACING
        bounds = [0, 0, gap + 2 * o, height + 2 * o - 1]       # first and last cells
        wall_txt = ""
        if wall:
            mid = gap // 2 + o
            hole = height // 2 - 1 + o
            x0, x1 = mid - 1, mid + 1
            ko = f"box:{x0},{bounds[1]},{x1},{hole - 1} + box:{x0},{hole + 1},{x1},{bounds[3]}"
            src = f'keep-out "{ko}"\n' + src
            wall_txt = (f"\n## The wall\n\nThe bench's `blocked` tiles, written as a keep-out: three "
                        f"tiles thick (x {x0}..{x1}) across the whole routing box, one free "
                        f"tile at y {hole}. `{ko}`. It is ground the router may not use; nothing "
                        f"stands there in a game, so the oracle measures the layout without it.\n")
        d = os.path.join(root, f"hourglass-{name}")
        os.makedirs(d, exist_ok=True)
        connections = {}
        for i, r in enumerate(rates):
            connections[f"p{i}"] = {"role": "driver", "net": hg.NET, "item": "iron-plate", "rate": r,
                             "stated": True}
        low = HOURGLASS_LOWERED.get(name) or {}
        lowered = low.get("connections") or {}
        for j in range(nc):
            connections[f"c{j}"] = {"role": "consumer", "net": hg.NET, "item": "iron-plate",
                             "rate": lowered.get(f"c{j}", each)}
        for c, r in lowered.items():
            src = re.sub(rf"^({c} = Chest<provider, rate=)[^/]+(/s>)", rf"\g<1>{r:g}\g<2>", src,
                         flags=re.M)
        asks = {"design": f"hourglass-{name}", "source": f"tools/hourglass.py spec({name!r})",
                "nets": {hg.NET: {"item": "iron-plate", "reach": "reach",
                                  "total": round(sum(connections[f"c{j}"]["rate"]
                                                     for j in range(nc)), 4)}},
                "connections": connections}
        if lowered:
            asks["lowered"] = {"from": each, "round": low["round"], "toolkit": low["toolkit"],
                               "why": "Rory 12-08: lower the asks to what the oracle measures"}
            wall_txt += ("\n## Lowered asks (Rory 12-08)\n\nThe lab tests were too strict: "
                         f"{', '.join(f'{c} {r:g}/s' for c, r in lowered.items())} ask what the "
                         f"oracle measured on round {low['round']} (main `{low['toolkit']}`), "
                         f"not the bench's {each:g}/s; the other consumers keep it. The "
                         "layout is that round's (`layout.meta.json`).\n")
        build = {"route": {"bounds": bounds}}
        files = {"design.fk": src, "asks.json": json.dumps(asks, indent=1) + "\n",
                 "build.json": json.dumps(build, indent=1) + "\n",
                 "README.md": HOURGLASS_README.format(
                     name=name, table="BIG" if name in hg.BIG else "CASES", np=len(rates), nc=nc,
                     gap=gap, spacing=hg.SPACING, prates=", ".join(f"{r:g}" for r in rates),
                     total=total, each=each, wall=wall_txt, bounds=bounds, margin=hg.MARGIN)}
        for f, text in files.items():
            with open(os.path.join(d, f), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        print(f"wrote {d}")


# -- the router baseline ---------------------------------------------------------------------------
BASELINE_FAMILIES = ("hourglass-", "balancer-", "smelter-", "bay-", "chain-", "mod-")


def cmd_route_json(e, out_dir, root=None):
    """Route one entry round by round with this toolkit (layouts into ``out_dir``), print one
    JSON line: {entry, toolkit, rounds: [row]}."""
    from fkcore.catalog import Catalog
    cat = Catalog.load()
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        rows = run_rounds(e, cat, load_rounds(root), out_dir=out_dir)
    print("JSON:" + json.dumps({"entry": e.name, "toolkit": toolkit_id(), "rounds": rows}))
    return 0


def _short_text(short):
    return ", ".join(f"{connection} {got:.2f}/{ask:g}" for connection, got, ask in short) or "met"


def cmd_baseline(es, root, branch, out_md=None, jobs=1):
    """Every non-bay entry routed round by round (ROUNDS.json, SPEC C6) by main (this checkout)
    and by the router branch (``branch``), to the first round the offline judge meets; the
    oracle's verdict on that round's layout (or the last round's); seconds per round."""
    import shutil
    import tempfile
    oracle = load_oracle()
    es = [e for e in es if e.name.startswith(BASELINE_FAMILIES)]
    routers = [("main", None)] + ([("branch", branch)] if branch else [])
    tmp = tempfile.mkdtemp(prefix="corpus-baseline-")
    ids, lines, todo = {}, [], []
    try:
        for e in es:
            for label, tk in routers:
                d = os.path.join(tmp, f"{e.name}-{label}")
                os.makedirs(d, exist_ok=True)
                cmd = [sys.executable, os.path.abspath(__file__), "--corpus", root]
                if tk:
                    cmd += ["--toolkit", tk]
                cmd += ["route-json", e.name, "--out", d]
                res = subprocess.run(cmd, capture_output=True, text=True, timeout=7200,
                                     cwd=os.path.abspath(tk) if tk else REPO,
                                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                js = next((ln[5:] for ln in res.stdout.splitlines() if ln.startswith("JSON:")),
                          None)
                if js is None:
                    err = (res.stderr.strip().splitlines() or ["?"])[-1][:120]
                    lines.append((e.name, label, "error", err, "-", "-", "-"))
                    continue
                r = json.loads(js)
                ids[label] = r["toolkit"]
                rows = r["rounds"]
                passed = next((x["round"] for x in rows if x["met"]), None)
                last = next((x for x in rows if x["met"]), rows[-1])
                judged = _round_words(last)
                secs = ", ".join(f"r{x['round']} " + ("=" + f"r{x['same_as']}" if x["same_as"]
                                                       else f"{x['secs']:.1f}") for x in rows)
                lay = last["layout"] if not last["same_as"] else next(
                    (x["layout"] for x in rows if x["round"] == last["same_as"]), None)
                lines.append([e.name, label, f"r{passed}" if passed else "none",
                              f"r{last['round']}: {judged}", "no layout", "-", secs])
                if lay and os.path.exists(lay):
                    todo.append((len(lines) - 1, e, lay))
                print(" | ".join(lines[-1][:4]), flush=True)
        # the oracle's verdicts, ``jobs`` at once (oracle.pool)
        got = pooled(lambda t: oracle_verdict(t[1], t[2], oracle), todo, jobs)
        for (i, _e, _lay), (res, _text) in zip(todo, got):
            if isinstance(res, Exception):
                res = (f"error: {type(res).__name__}: {str(res)[:100]}", "-")
            lines[i][4], lines[i][5] = res
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    head = ["# Router baseline (`tools/corpus.py baseline`)", "",
            "**Changed 12-08:** each round is now a whole build as `fkcore/default_build.py` runs "
            "it (route, then the hands and tier steps with the round's settings, then power), and "
            "the judge and the oracle grade that build, not the route step's raw output (yellow "
            "belts, the route's own hands). Round 1 is the default build's own policy (hands and "
            "tier minimize, yellow); rounds 2 and 3 widen the tiers (red, then blue) and allow bulk "
            "hands; round 4 is the lab's policy (hands and tier maximize, every belt). The bays, "
            "chains and mods are in the table now too. Earlier tables judged the route step alone.",
            "",
            "Every non-bay corpus entry routed by each toolkit in the rounds of "
            "`corpus/ROUNDS.json` (SPEC C6: a design passes at the first round whose build the "
            "one judge calls complete, interior nets included). The offline column is the passing "
            "round, or the last round when none passes; the oracle column is that round's layout "
            "measured in the oracle (stated drivers metered, consumer sinks capped at their asks, "
            "warm settle; short under 95%, C2). Short connections as got/ask in items/s. Seconds per "
            "round; `=rN` is a round this toolkit cannot tell from round N (it takes none of the "
            "extra settings).", ""]
    for label, t in ids.items():
        head.append(f"- **{label}**: toolkit {t.get('version')} `{t.get('sha')}` router "
                    f"{t.get('router')}")
    head += ["", "| Entry | Router | Passes at | Offline judge | Oracle | Oracle windows | "
             "Route s per round |", "|---|---|---|---|---|---|---|"]
    text = "\n".join(head + [f"| {' | '.join(x)} |" for x in lines]) + "\n"
    if out_md:
        with open(out_md, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    print(text)
    return 0


def table_against_asks(e, cat, flat=None):
    """SPEC A3/A5: the design's own ask table (``steps.asks``) against asks.json, per connection: ->
    [(connection, role, item, asks.json's rate, the table's rate)] for every connection where they differ by
    more than 0.1% (or one has a figure and the other none), and every asks.json connection the table
    has no row for (the table's rate None). asks.json is then a record of the source."""
    from fkcore import steps
    if flat is None:
        from fkcore import fkp
        lay = fkp.load(e.path("layout.fkp")) if e.has("layout.fkp") else None
        flat = elaborate(e, cat, layout=lay)
    table = steps.asks(flat, cat)
    names = connection_names(flat)
    got = {}
    for r in table.rows:
        got.setdefault((names.get(r.connection, r.connection), r.role, r.item), r.rate)
    out = []
    for connection, a in sorted(e.connections.items(), key=lambda kv: _nat(kv[0])):
        want = None if a.get("intermittent") else a.get("rate")
        have = got.get((connection, a.get("role"), a.get("item")), "missing")
        if have == "missing":
            out.append((connection, a.get("role"), a.get("item"), want, None))
            continue
        if (want is None) != (have is None) or (want is not None and
                                                 abs(have - want) > 1e-3 * max(1.0, want)):
            out.append((connection, a.get("role"), a.get("item"), want, have))
    return out


# -- the entry format ------------------------------------------------------------------------------
def check_entry(e, cat=None, flat=None, lay=None):
    """Problems with an entry's format: files present, every asks.json connection in the design and the
    layout with the role the design gives it, every connection with a rate (or ``null`` and ``intermittent``), every design connection
    in asks.json, each net's total P1's: the lesser of what its drivers supply and what its
    consumers need (each side the sum of its connections' rates; a side with no rated connection in asks.json
    is not known and leaves the other)."""
    out = []
    for f in ("design.fk", "asks.json", "README.md"):
        if not e.has(f):
            out.append(f"{f} missing")
    connections = e.connections
    if not connections:
        out.append("asks.json has no connections")
    for connection, a in connections.items():
        if a.get("role") not in ("driver", "consumer"):
            out.append(f"{connection}: role {a.get('role')!r}")
        r = a.get("rate")
        if a.get("rate") is None and not a.get("intermittent"):
            out.append(f"{connection}: no rate (every connection has one, written or derived; null only with "
                       f"\"intermittent\": true)")
        if r is not None and (not isinstance(r, (int, float)) or r <= 0):
            out.append(f"{connection}: rate {r!r}")
        if not a.get("item"):
            out.append(f"{connection}: no item")
    for net, n in (e.asks.get("nets") or {}).items():
        cons = [a for a in connections.values() if a.get("net") == net and a.get("role") == "consumer"]
        if not cons and not any(a.get("net") == net for a in connections.values()):
            out.append(f"net {net}: no connection in asks.json")
        put = [a["rate"] for a in connections.values() if a.get("net") == net
               and a.get("role") == "driver" and a.get("rate") is not None]
        take = [a["rate"] for a in cons if a.get("rate") is not None]
        known = [sum(x) for x in (put, take) if x]
        if n.get("total") is not None and known \
                and abs(min(known) - n["total"]) > 1e-3 * max(1.0, n["total"]):
            out.append(f"net {net}: total {n['total']} but P1 gives {min(known):.4f}, the lesser "
                       f"of supply {sum(put) if put else '-'} and need "
                       f"{sum(take) if take else '-'}")
    if cat is not None and flat is None and e.has("design.fk"):
        try:
            flat = elaborate(e, cat, layout=lay)
        except Exception as exc:                 # noqa: BLE001
            out.append(f"design.fk does not elaborate: {type(exc).__name__}: {exc}")
    if flat is not None:
        dend = design_connections(flat)
        for connection, a in connections.items():
            if connection not in dend:
                out.append(f"{connection}: not a connection of the design")
            elif dend[connection][0] in ("driver", "consumer") and dend[connection][0] != a.get("role"):
                out.append(f"{connection}: the design has it a {dend[connection][0]}, asks.json a {a.get('role')}")
        for connection, (role, _item) in dend.items():
            if role in ("driver", "consumer") and connection not in connections and connection not in \
                    (e.asks.get("internal") or ()):
                out.append(f"{connection}: a {role} of the design with no row in asks.json")
    if lay is None and e.has("layout.fkp"):
        from fkcore import fkp
        lay = fkp.load(e.path("layout.fkp"))
    if lay is not None:
        names = layout_connections(lay)
        for connection in connections:
            if connection not in names and connection.replace("/", ".") not in names:
                out.append(f"{connection}: not in layout.fkp")
    return out


def lua_rows(e, r):
    """A Lua-mode Result's sink rows under the names asks.json uses (a chest connection the
    mode names by its entity is its instance): [{connection, item, asked, got}]."""
    out = []
    for row in r.rows:
        if row.connected is None:
            continue
        name = row.connection
        if name not in e.connections and name.rsplit("/", 1)[0] in e.connections:
            name = name.rsplit("/", 1)[0]
        out.append({"connection": name, "item": row.item, "asked": row.asked, "got": row.got})
    return out


def cmd_lua(es, cap=True, write=False):
    """Each entry's design in the oracle's Lua mode (fkcore.oraclelua): its machines with every
    net carried by script. Prints each sink's figure beside its ask, and each recipe's."""
    from fkcore import oracle, oraclelua
    from fkcore.catalog import Catalog
    cat = Catalog.load()
    for e in es:
        try:
            flat = elaborate(e, cat)
            asks = {k: v for k, v in oracle_asks(e).items() if v is not None}
            force = e.build.get("force") or {}
            with oracle.Oracle(name="lua-" + e.name, research=force.get("research", "none")) as o:
                r = oraclelua.run(o, flat, asks=asks, cap=cap)
        except Exception as exc:                      # an entry the mode cannot stand is a line
            print(f"{e.name}: {type(exc).__name__}: {str(exc)[:300]}")
            continue
        print(f"{e.name}: {r.groups} groups, {r.windows} windows, "
              f"{'settled' if r.settled else 'not settled'}")
        for row in r.rows:
            if row.connected is None:
                continue
            ask = "" if row.asked is None else f" of {row.asked:g}"
            print(f"  {row.connection} {row.item}: {row.got:.4g}/s{ask}")
        for rec, d in sorted(r.made.items()):
            made = ", ".join(f"{it} {v:.4g}/s" for it, v in d["products"].items())
            print(f"  {rec}: {d['ran']} of {d['machines']} machines ran, {made}")
        for name, why in r.left_out:
            print(f"  left out: {name}: {why}")
        if write:
            if not cap or not r.settled or r.left_out:
                print("  not written: " + ("--nocap" if not cap else "it did not settle"
                                           if not r.settled else "connections were left out"))
                continue
            rec = {"rows": lua_rows(e, r), "made": r.made, "windows": r.windows,
                   "settled": r.settled, "ticks": r.ticks, "factorio": r.version,
                   "research": force.get("research", "none"), "design_sha256": design_sha(e),
                   "date": datetime.datetime.now().isoformat(timespec="seconds"),
                   "toolkit": toolkit_id()}
            with open(e.path("lua.json"), "w", encoding="utf-8", newline="\n") as fh:
                json.dump(rec, fh, indent=1, default=str)
                fh.write("\n")
            print("  written: lua.json")
    return 0


def cmd_check(es):
    from fkcore.catalog import Catalog
    cat = Catalog.load()
    bad = 0
    for e in es:
        p = check_entry(e, cat)
        bad += bool(p)
        print(f"{e.name:<22} {'ok' if not p else '; '.join(p)}")
    print(f"{len(es)} entries, {len(es) - bad} well formed")
    return 1 if bad else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--corpus", default=CORPUS)
    ap.add_argument("--toolkit", default="", help="another checkout's root to import fkcore from")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    p = sub.add_parser("route")
    p.add_argument("name", nargs="?", default="all")
    p.add_argument("--keep", default="", help="keep every round's layout and rounds.jsonl here")
    p.add_argument("--write", action="store_true", help="save the routed layout as layout.fkp")
    p.add_argument("--round", type=int, default=None, help="force one round of ROUNDS.json")
    p.add_argument("--all-rounds", action="store_true", help="run every round")
    p.add_argument("--oracle", action="store_true", help="also the oracle's verdict per round")
    p.add_argument("--ladder", default="", help="JSON over the round's ladder, e.g. "
                   "'{\"lanes\": \"auto\"}' (where route_layout takes ladders)")
    p = sub.add_parser("judge")
    p.add_argument("name", nargs="?", default="all")
    p.add_argument("--brief", action="store_true", help="a line an entry")
    p.add_argument("--json", action="store_true", help="judge_summary of each entry")
    p = sub.add_parser("admit")
    p.add_argument("name", nargs="?", default="all")
    p.add_argument("--ticks", type=int, default=None, help="default: by the smallest ask")
    p.add_argument("--warm", type=int, default=None)
    p.add_argument("--jobs", type=int, default=1, help="oracles at once (oracle.pool)")
    p = sub.add_parser("lua", help="the design with its nets carried by script (no routes)")
    p.add_argument("name", nargs="?", default="all")
    p.add_argument("--nocap", action="store_true", help="sinks take everything, not their ask")
    p.add_argument("--write", action="store_true",
                   help="store the figures as the entry's lua.json (SPEC C1, C2)")
    p = sub.add_parser("check")
    p.add_argument("name", nargs="?", default="all")
    p = sub.add_parser("route-json", help="route one entry round by round, print JSON")
    p.add_argument("name")
    p.add_argument("--out", required=True, help="a folder for the rounds' layouts")
    p = sub.add_parser("baseline", help="every non-bay entry by main and the router branch")
    p.add_argument("--branch", default="", help="the router branch's worktree")
    p.add_argument("--out", default="", help="write the table here (corpus/BASELINE.md)")
    p.add_argument("--jobs", type=int, default=1, help="oracles at once (oracle.pool)")
    p.add_argument("name", nargs="?", default="all")
    p = sub.add_parser("make", help="write generated entries (hourglass)")
    p.add_argument("family", choices=["hourglass"])
    p.add_argument("--only", default="")
    a = ap.parse_args(argv)
    use_toolkit(a.toolkit)
    if a.cmd == "make":
        make_hourglass(a.corpus, [n for n in a.only.split(",") if n] or None)
        return 0
    es = entries(a.corpus, getattr(a, "name", "all"))
    if a.cmd == "route-json":
        return cmd_route_json(es[0], a.out, a.corpus)
    if a.cmd == "baseline":
        return cmd_baseline(es, a.corpus, a.branch, a.out or None, a.jobs)
    if a.cmd == "list":
        return cmd_list(es)
    if a.cmd == "route":
        return cmd_route(es, a.write, json.loads(a.ladder) if a.ladder else None, a.round,
                         a.all_rounds, a.oracle, a.corpus, a.keep or None)
    if a.cmd == "judge":
        return cmd_judge(es, a.brief, a.json)
    if a.cmd == "admit":
        return cmd_admit(es, a.ticks, a.warm, a.jobs)
    if a.cmd == "lua":
        return cmd_lua(es, not a.nocap, a.write)
    return cmd_check(es)


if __name__ == "__main__":
    sys.exit(main())
