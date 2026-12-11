"""The design database on disk (3.0, PLAN-3.0 §1 and §1b): the route step's work, one net at a
time, under ``out/design/<factory>/``.

Rory, 2026-11-01: "keep routes ... done inherently by having the router work on placement data
on the disk in the script. Possibly even supporting the default mode of the build going in the
background, and the player is allowed to look at or even modify placement data to pin tough nets,
and see brief stats reports on nets that are in progress too."

- ``base.fkp``: the layout the last route step began on (instances, machines; no routes).
- ``base.json``: which route step that was (``seq``, one more than the one before) and the hash
  of the committed ``.fkp`` it began over (``over``). A build that writes the committed ``.fkp``
  records the ``seq`` it was laid after (``out/layout.json``'s ``routes``), so the next route
  step knows whether the last route step's layout is newer than the committed one without
  reading a file time (``routed_since``).
- ``nets/<net>.net``: one file per net, written the moment the router lands it: a few ``# key:
  value`` lines (``status``: routed, kept, patched, unrouted, held, manual, skipped; ``why``;
  ``took``; ``key``, the ground an unrouted net failed on), then its carriers as a small .fkp
  (``fkp 2``: each at its origin cell; an ``fkp 1`` file, at the game's positions, is refused). A net inside an instance (``mall/fe``) is
  ``nets/mall/fe.net``.
- ``route.now``: what the route step is doing (the net, how far, since when).
- ``pressure.json`` (PLAN-ORGANIC R2): the negotiation's history of the units the route step negotiated
  (``fkcore.unitroute``): per compile unit the store's module and key, the frame, and the contested
  tiles with how often each was fought over. ``fk layout --from`` seeds its price field from it,
  so an instance on a fought-over corridor is pushed first. Nothing else reads it.

The next build starts from these files: a routed net's carriers are kept (judged, patched or
routed again as a committed route is), an unrouted one is not searched again on the same ground,
and a ``held`` one stands as it is, whatever the router would do (``fk hold NET``, or ``status:
held`` written by hand, read even while a build runs). ``fk status`` reads them.

A ``seed`` line names carriers of the file the player pinned (``fk seed NET``: a splitter, a
belt, a short run): the router lays the rest of the net through them, now and whenever it routes
the net again. ``status: seeded`` asks for that on the next build.

The contract (5.0, PLAN-ROUTER step 6): the carriers in a net file are the player's to pin and the
build's to judge. ``held`` and ``manual`` mean all of them and nothing added (the build lays them
as they are and never rewrites them or deletes the file); ``seeded`` means the ``seed`` ones and
the router completes the route; ``routed``, ``kept`` and ``patched`` mean keep what still serves.
Whatever the status, the route step judges the route as it judges one it searched, and one that
does not join the net's connections is reported and counted failed.

- ``sum``: a hash of the carriers, written by the route step (``stamp``). A file whose carriers
  no longer hash to it was edited by hand (``edited``), and the next build reads it whatever the
  file times say; a file touched without a change is not an edit.
- ``pin: source``: the hold comes from the net's ``hold`` word in the ``.fk`` source, so it goes
  when the word does.

Settings (5.0; ``fkcore.settingwords`` has the words; the file's line keeps the older name
``ladder``):

- ``ladder``: the designer's own settings for this net, written by hand (``# ladder: accept
  far`` or ``# ladder: far off, share off``). They are laid over the net's words in the source,
  which are laid over its module's and the build's. Every write of the file keeps the line; only
  the designer changes it.
- ``used``: the settings the route in the file was laid under, as far as they are not the
  defaults, written by the route step. A net whose settings now lay differently
  (``settingwords.routing``) is
  routed again.
- ``accepted``: (written by builds before 12-08, when the router climbed) what the router left
  short on a setting set to accept, in the route step's
  words.
- ``asked``: what the design asked of the net (items/s into its consumers) when its route was
  laid, written by the route step. A kept net whose ask has risen since is not re-sized in
  place: its line reads "kept as laid; its ask rose from X to Y" (Rory 12-07).
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
import os
import re
import time

from . import fkp

STATUSES = ("routed", "kept", "patched", "unrouted", "held", "manual", "skipped", "seeded")
_FIELDS = ("status", "why", "took", "key", "seed", "sum", "pin", "rides", "ladder", "used",
           "accepted", "asked")
#: the statuses whose carriers stand exactly as the file has them: the build lays them, judges
#: them, and leaves the file's carriers alone
YOURS = ("held", "manual")
#: ``pin: source``: held by the net's ``hold`` word in the .fk source
PIN_SOURCE = "source"
#: the reason ``fk unroute`` writes: the next build routes the net again, committed route or not
UNROUTED_BY_YOU = "unrouted by you"
_UNSAFE = '<>:"|?*'


def folder(out, factory):
    return os.path.join(out, "design", factory)


def net_path(out, factory, net):
    """A lane pair's name (``a|b``) has a character Windows won't take in a file name."""
    safe = "".join(f"%{ord(c):02X}" if c in _UNSAFE else c for c in net)
    return os.path.join(folder(out, factory), "nets", *safe.split("/")) + ".net"


def _write(path, text):
    """Whole or not at all: a reader (``fk status``, a build) never sees half a file."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    os.replace(tmp, path)


def carriers_sum(ents):
    """The hash of a net file's carriers: their lines, sorted, so the order they are written in,
    comments and blank lines are no part of it."""
    text = "\n".join(sorted(fkp.entity_line(e) for e in ents))
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]


def net_text(factory, net, status, ents=(), why="", took=None, key=None, seed=(), sum=None,
             pin=None, rides=(), ladder=None, used=None, accepted=None, asked=None):
    """``asked``: items/s the design asked of the net when its route was laid, or None.
    ``sum``: the ``sum`` line as it is written (``carriers_sum`` of the carriers when the route
    step writes the file; a rewrite of a file's status passes the one it read). ``rides``
    (router 5.0, the finish's W11): the nets whose carriers this net's route rides (a free
    lane of their belt, a hand of theirs): a build that lays one of them again lays this net
    again too. ``ladder``: the designer's settings line; ``used``, ``accepted``: the route
    step's (the module's text)."""
    if status not in STATUSES:
        raise ValueError(f"status is one of {', '.join(STATUSES)}, got {status!r}")
    ents = list(ents)
    lines = [f"# net: {net}", f"# status: {status}"]
    if pin:
        lines.append(f"# pin: {pin}")
    if sum:
        lines.append(f"# sum: {sum}")
    if why:
        lines.append(f"# why: {' '.join(str(why).split())}")
    if took is not None:
        lines.append(f"# took: {took:.1f} s")
    if key:
        lines.append(f"# key: {key}")
    if seed:
        lines.append(f"# seed: {','.join(sorted(seed, key=fkp.natural_key))}")
    if rides:
        lines.append(f"# rides: {','.join(sorted(rides, key=fkp.natural_key))}")
    for name, value in (("ladder", ladder), ("used", used), ("accepted", accepted)):
        if value and str(value).strip():
            lines.append(f"# {name}: {' '.join(str(value).split())}")
    if asked is not None:
        lines.append(f"# asked: {asked:.4g}")
    lines.append(f"fkp 2 factory {factory}")
    lines += [fkp.entity_line(e) for e in sorted(ents, key=lambda e: fkp.natural_key(e.key))]
    return "\n".join(lines) + "\n"


def write_net(out, factory, net, status, ents=(), why="", took=None, key=None, seed=(),
              stamp=False, sum=None, pin=None, rides=(), ladder=None, used=None, accepted=None,
              asked=None):
    """``stamp`` (the route step's writes): the file records the hash of its carriers, so a later
    edit of them by hand shows (``read_net``'s ``edited``). ``ladder`` None: the ``ladder`` line
    of the file this write replaces stays (it is the designer's; ``""`` takes it out)."""
    ents = list(ents)
    if stamp:
        sum = carriers_sum(ents)
    path = net_path(out, factory, net)
    if ladder is None:
        ladder = ladder_line(path)
    _write(path, net_text(factory, net, status, ents, why, took, key, seed, sum, pin, rides,
                          ladder, used, accepted, asked))


def ladder_line(path):
    """The ``# ladder:`` line of the net file at ``path`` as written, "" when it has none (or
    there is no file)."""
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                if not line.startswith("#"):
                    break
                name, _, value = line[1:].strip().partition(":")
                if name.strip() == "ladder":
                    return value.strip()
    except OSError:
        pass
    return ""


def read_net(path):
    """-> {net, status, why, took, key, seed, sum, pin, rides, ladder, used, accepted, asked
    (items/s or None), ents: [Entity], lay, edited, mtime}, or None when it can't be read.
    ``ents`` stand in ``lay``, the file's own layout (the factory's frame): ``lay.xy(e)`` reads
    them. ``edited``: the carriers are not the ones the route step wrote (their hash is not the
    file's ``sum``, or the file has none). ``ladder``, ``used`` and ``accepted`` are text (""
    when not written)."""
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        mtime = os.path.getmtime(path)
    except OSError:
        return None
    return parse_net(text, path, mtime)


def record(factory, net, status, ents=(), why="", took=None, key=None, seed=(), stamp=False,
           sum=None, pin=None, rides=(), ladder=None, used=None, accepted=None, asked=None):
    """The record ``read_net`` gives of the file ``write_net`` writes with these arguments,
    worked without a file (``mtime`` None)."""
    ents = list(ents)
    if stamp:
        sum = carriers_sum(ents)
    return parse_net(net_text(factory, net, status, ents, why, took, key, seed, sum, pin, rides,
                              ladder or "", used, accepted, asked))


def parse_net(text, path="<net>", mtime=None):
    """A net file's text as its record (``read_net``), or None when it does not read."""
    rec = {"net": None, "status": None, "why": "", "took": None, "key": None, "seed": None,
           "sum": None, "pin": None, "rides": None, "ladder": "", "used": "", "accepted": "",
           "asked": None, "mtime": mtime}
    for line in text.splitlines():
        if not line.startswith("#"):
            continue
        name, _, value = line[1:].strip().partition(":")
        name, value = name.strip(), value.strip()
        if name == "net":
            rec["net"] = value
        elif name in _FIELDS:
            rec[name] = value
    for name in ("took", "asked"):
        if rec[name]:
            try:
                rec[name] = float(rec[name].split()[0])
            except ValueError:
                rec[name] = None
    try:
        lay = fkp.loads(text, path)
    except ValueError:
        if any(ln.split()[:2] == ["fkp", "1"] for ln in text.splitlines()):
            raise              # game positions, not cells: refused aloud, never read as no file
        return None
    rec["lay"] = lay
    rec["ents"] = list(lay.entities.values()) if lay else []
    rec["seed"] = [k for k in (rec["seed"] or "").split(",") if k.strip()]
    rec["rides"] = [k.strip() for k in (rec["rides"] or "").split(",") if k.strip()]
    rec["edited"] = rec["sum"] != carriers_sum(rec["ents"])
    if rec["status"] not in STATUSES or not rec["net"]:
        return None
    return rec


def seed_of(rec):
    """The carriers of a net file its ``seed`` line names."""
    names = set(rec.get("seed") or ())
    return [e for e in rec["ents"] if e.key in names]


def seed(out, factory, net, ents=None, label=None):
    """``fk seed NET``: the net's file becomes a seed, ``status: seeded``: ``ents`` (each keyed
    ``~NET/pK``), or with none, the carriers the file holds now (the player cut it down to the
    piece to keep, or wrote the piece in). -> the file's text, or None when there is neither.

    ``label``: the net the pieces carry where it is not ``net`` (one net of the lane pair
    ``net``, ``A|B``: its own belt). A pair's file holds one seed for the pair: the pieces of
    another label stand with the new ones, a piece already in it keeps its key (a route step
    writes each piece with the net the route found on it: a net's own belt the trunk runs on
    is the pair's), and a piece of this label no longer asked for goes."""
    path = net_path(out, factory, net)
    rec = read_net(path)
    label = label or net
    if ents is None:
        if rec is None or not rec["ents"]:
            return None
        ents = rec["ents"]
    else:
        asked = {_piece(e) for e in ents}
        old = seed_of(rec) if rec is not None and "|" in net else []
        had = {_piece(e): e for e in old}
        keep = [e for e in old if _piece(e) in asked or e.attrs.get("net", net) != label]
        used = {e.key for e in keep}
        new, k = [], 0
        for e in ents:
            if _piece(e) in had:
                continue
            while f"~{net}/p{k}" in used:
                k += 1
            used.add(f"~{net}/p{k}")
            new.append(dataclasses.replace(e, key=f"~{net}/p{k}", attrs=dict(e.attrs, net=label)))
        ents = keep + new
    text = net_text(factory, net, "seeded", ents, seed=[e.key for e in ents],
                    ladder=rec["ladder"] if rec else None)
    _write(path, text)
    return text


def pieces(texts, net="seed"):
    """Pieces as a net file writes its carriers, each at its origin cell (``'splitter 11,30 S'``,
    ``'underground-belt 4,5 E ug=in'``) -> [Entity], in one layout's node. ValueError on one
    that does not read."""
    lay = fkp.loads("fkp 2 factory x\n" + "\n".join(
        f"e ~{net}/p{k} {p}" for k, p in enumerate(texts)) + "\n")
    return [lay.entities[f"~{net}/p{k}"] for k in range(len(texts))]


_WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def piece_text(e, node=None):
    """A carrier as a ``seed`` line names it, the way a net file writes it without its key:
    ``'splitter 11,30 S'``, ``'underground-belt 4,5 E ug=in'``. ``node``: the layout node its
    numbers are read in (default its own). The ``net=`` attribute is left out: a seed's pieces
    carry the net the line names. ValueError for one whose text holds a double quote."""
    if "net" in e.attrs:
        e = dataclasses.replace(e, attrs={k: v for k, v in e.attrs.items() if k != "net"})
    _e, _key, text = fkp.entity_line(e, node).split(" ", 2)
    if '"' in text:
        raise ValueError(f"{e.key}: {text} has a double quote, which a seed line cannot hold")
    return text


def seed_lines(net, ents, node=None):
    """A route as source (SPEC S4): ``['seed NET "PIECE", "PIECE", ...']``, the line the
    ``.fk`` grammar reads (``lang``: ``seed NET "PIECE", ...``), its pieces in key order. A
    net name that is not one plain word (``mall/fe``, a lane pair ``A|B``) is quoted. ``ents``:
    the net's carriers (``fkp.Entity``), their numbers read in ``node`` (a net file's
    ``rec["lay"].node``, a layout's ``lay.node``; default each piece's own). [] when there are
    none."""
    ents = sorted(ents, key=lambda e: fkp.natural_key(e.key))
    if not ents:
        return []
    name = net if _WORD.fullmatch(net) else f'"{net}"'
    return [f"seed {name} " + ", ".join(f'"{piece_text(e, node)}"' for e in ents)]


def route_source(rec):
    """``seed_lines`` of a net file's record (``read_net``): a held or routed net's carriers as
    the ``seed`` line that stands them in source."""
    return seed_lines(rec["net"], rec["ents"], rec["lay"].node if rec.get("lay") else None)


def route_source_of(lay, net):
    """``seed_lines`` of the rows of ``net`` in layout ``lay``: its route pieces (keyed
    ``~NET/...``), read in the layout's node."""
    own = f"~{net}"
    return seed_lines(net, [e for e in lay.entities.values() if e.owner == own], lay.node)


def _piece(e):
    """A carrier by kind, origin cell and direction, as plain numbers: pieces of two net files
    (each its own layout, both in the factory's frame) compare by them."""
    return (e.name, e.xy(e.node), e.d(e.node), e.attrs.get("ug"))


def seeded_with(rec, ents, label=None):
    """Whether the net file ``rec`` already has exactly ``ents`` as its seed (by kind, place and
    direction), so writing the same seed again changes nothing. ``label``: one net of a lane
    pair, whose file is the pair's (``seed``): every piece asked is in its seed, and no piece
    of that net's own is there that is not asked."""
    if rec is None or not rec.get("seed"):
        return False
    have = seed_of(rec)
    if label is not None and "|" in (rec.get("net") or ""):
        asked = {_piece(e) for e in ents}
        return asked <= {_piece(e) for e in have} and not any(
            _piece(e) not in asked for e in have if e.attrs.get("net", rec["net"]) == label)
    return sorted(map(_piece, have), key=repr) == sorted(map(_piece, ents), key=repr)


#: who owns a route piece (SPEC S1)
OWNERS = ("toolkit", "designer")
#: what a net file's status says, as an owner of the route and a state of it (SPEC part 7): the
#: toolkit's route is judged every build and laid again when it no longer serves; the designer's
#: stands. ``waiting``: the next route step lays it. ``failed``: the last one could not.
_OWNER_STATE = {"routed": ("toolkit", "routed"), "kept": ("toolkit", "routed"),
                "patched": ("toolkit", "routed"), "seeded": ("toolkit", "waiting"),
                "unrouted": ("toolkit", "failed"), "skipped": ("toolkit", "skipped"),
                "held": ("designer", "routed"), "manual": ("designer", "routed")}
STATES = ("routed", "waiting", "failed", "skipped")


def owner_state(rec):
    """A net file's status as (owner of the route, state). A net unrouted by the designer's word
    is ``waiting``, not ``failed``; a ``manual`` file with no carriers is ``skipped``."""
    owner, state = _OWNER_STATE[rec["status"]]
    if rec["status"] == "unrouted" and (rec.get("why") or "").startswith(UNROUTED_BY_YOU):
        state = "waiting"
    if rec["status"] == "manual" and not rec["ents"]:
        state = "skipped"
    return owner, state


def owners(rec):
    """{carrier key: owner} for a net file (SPEC S1): each piece has exactly one. The
    designer's are every carrier of a ``held`` or ``manual`` file, a file's ``seed`` carriers,
    and a piece a patch set (``patch=``); the rest are the toolkit's."""
    if rec["status"] in YOURS:
        return {e.key: "designer" for e in rec["ents"]}
    mine = set(rec.get("seed") or ())
    return {e.key: "designer" if e.key in mine or e.attrs.get("patch") else "toolkit"
            for e in rec["ents"]}


def read_all(out, factory):
    """{net: record} of every readable net file of ``factory``."""
    root = os.path.join(folder(out, factory), "nets")
    got = {}
    for here, _dirs, files in os.walk(root):
        for name in files:
            if name.endswith(".net"):
                rec = read_net(os.path.join(here, name))
                if rec is not None:
                    got[rec["net"]] = rec
    return got


def factories(out):
    root = os.path.join(out, "design")
    try:
        return sorted(d for d in os.listdir(root) if os.path.isdir(os.path.join(root, d)))
    except OSError:
        return []


def write_base(out, factory, lay, committed=None):
    """The layout the route step begins on, without routes: with the net files, the layout it
    left (``layout``). Beside it ``base.json``: ``seq``, one more than the last route step's,
    and ``over``, the hash of the committed ``.fkp`` at ``committed`` (None: there is none)."""
    base = lay.copy(entities={k: e for k, e in lay.entities.items()
                              if not e.owner.startswith("~")})
    _write(os.path.join(folder(out, factory), "base.fkp"), fkp.dumps(base))
    seq = int(base_info(out, factory).get("seq") or 0) + 1
    _write(os.path.join(folder(out, factory), "base.json"),
           json.dumps({"seq": seq, "over": file_sum(committed)}, sort_keys=True) + "\n")


def base_info(out, factory):
    """``base.json`` of ``factory``: {``seq``, ``over``}, or {} when there is none."""
    try:
        with open(os.path.join(folder(out, factory), "base.json"), encoding="utf-8") as fh:
            got = json.load(fh)
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def file_sum(path):
    """The hash of a file's bytes, or None when there is no file."""
    if not path:
        return None
    try:
        with open(path, "rb") as fh:
            return hashlib.sha1(fh.read()).hexdigest()[:16]
    except OSError:
        return None


#: the file a build that writes the committed layouts leaves under ``out`` (``togame.LAYOUT_FILE``)
LAYOUT_FILE = "layout.json"


def committed_after(out):
    """{factory: the route step's ``seq`` the committed ``.fkp`` was written after}, as the
    build that wrote it recorded (``out/layout.json``'s ``routes``)."""
    try:
        with open(os.path.join(out, LAYOUT_FILE), encoding="utf-8") as fh:
            got = json.load(fh).get("routes") or {}
    except (OSError, ValueError, AttributeError):
        return {}
    return got if isinstance(got, dict) else {}


def routed_since(out, factory, committed):
    """Whether the last route step of ``factory`` ran after its committed ``.fkp`` (the path
    ``committed``) was written: that step began over the committed file as it stands (``over``)
    and is not the one the committed file was written after (``committed_after``). Hashes and
    sequence numbers only: no file time is read. A ``base.fkp`` with no ``base.json``: False."""
    info = base_info(out, factory)
    if not info.get("seq") or info.get("over") != file_sum(committed):
        return False
    return committed_after(out).get(factory) != info["seq"]


def layout(out, factory, statuses=("routed", "kept", "patched", "held")):
    """``base.fkp`` with the carriers of the nets whose status is in ``statuses``, or None. A
    carrier on a tile an earlier net's carrier already holds (a file edited by hand) is left out."""
    path = os.path.join(folder(out, factory), "base.fkp")
    try:
        lay = fkp.load(path)
    except (OSError, ValueError):
        return None
    keys = set(lay.entities)
    for net, rec in sorted(read_all(out, factory).items()):
        if rec["status"] not in statuses:
            continue
        for e in rec["ents"]:
            if e.key not in keys:
                x, y = rec["lay"].xy(e)
                lay.put(e.key, e.name, x, y, rec["lay"].dir(e), dict(e.attrs))
                keys.add(e.key)
    return lay


def write_pressure(out, factory, units, routed=True):
    """``pressure.json``: ``route.Routed.pressure`` as the step left it. A step that negotiated
    nothing leaves the file alone when it laid nothing either (every route kept: the fight that
    laid them is still the one that stands) and removes it when it laid routes without
    negotiating (``routed``; every unit's ground is "off", or only ribbons and seeded nets were
    laid: the record no longer describes what stands)."""
    import json
    path = os.path.join(folder(out, factory), "pressure.json")
    if not units:
        if routed:
            try:
                os.remove(path)
            except OSError:
                pass
        return
    _write(path, json.dumps({"factory": factory, "units": units}, indent=1))


def read_pressure(out, factory):
    """{unit path: record} of ``pressure.json``, or {} when there is none."""
    import json
    try:
        with open(os.path.join(folder(out, factory), "pressure.json"), encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {}
    units = data.get("units") if isinstance(data, dict) else None
    return units if isinstance(units, dict) else {}


def write_now(out, factory, text):
    _write(os.path.join(folder(out, factory), "route.now"),
           f"{time.strftime('%H:%M:%S')} {text}\n")


def clear_now(out, factory):
    try:
        os.remove(os.path.join(folder(out, factory), "route.now"))
    except OSError:
        pass


def read_now(out, factory):
    try:
        with open(os.path.join(folder(out, factory), "route.now"), encoding="utf-8") as fh:
            return fh.read().strip()
    except OSError:
        return None


def status_lines(out, factory, net=None):
    """``fk status``: the counts per status, the unrouted nets with their reasons and times, and
    what the route step is doing now; with ``net``, that net's record."""
    recs = read_all(out, factory)
    if net is not None:
        rec = recs.get(net)
        if rec is None:
            return [f"{factory}: no net file for {net}"]
        out_ = [f"{factory} net {net}: {rec['status']}"
                + (f", {rec['took']:.1f} s" if rec["took"] is not None else "")
                + f", {len(rec['ents'])} carriers"]
        if rec["why"]:
            out_.append(f"  why: {rec['why']}")
        for name, what in (("ladder", "ladder, yours (its file's line)"),
                           ("used", "settings its route was laid under"),
                           ("accepted", "accepted")):
            if rec.get(name):
                out_.append(f"  {what}: {rec[name]}")
        segs = chain_of(recs, net)
        if len(segs) > 1:
            out_.append("  chain: " + ", ".join(f"{s} ({recs[s]['status']})" for s in segs))
        if rec.get("rides"):
            out_.append("  rides: " + ", ".join(rec["rides"]) + " (their carriers carry it "
                        "too; when one of them is laid again, so is this net)")
        ridden = sorted((n for n, r in recs.items() if net in (r.get("rides") or ())),
                        key=fkp.natural_key)
        if ridden:
            out_.append("  ridden by: " + ", ".join(ridden) + " (laid again when this net is)")
        out_.append(f"  file: {net_path(out, factory, net)}")
        return out_
    count = {}
    for rec in recs.values():
        count[rec["status"]] = count.get(rec["status"], 0) + 1
    lines = [f"{factory}: {len(recs)} nets: "
             + ", ".join(f"{count[s]} {s}" for s in STATUSES if count.get(s))]
    now = read_now(out, factory)
    if now:
        lines.append(f"  now: {now}")
    bad = sorted((r for r in recs.values() if r["status"] == "unrouted"),
                 key=lambda r: -(r["took"] or 0))
    for rec in bad:
        took = f" {rec['took']:.1f} s" if rec["took"] is not None else ""
        lines.append(f"  unrouted {rec['net']}{took}: {rec['why'][:160]}")
    for rec in sorted((r for r in recs.values() if r["status"] in YOURS and r["why"]),
                      key=lambda r: r["net"]):
        lines.append(f"  {rec['status']} {rec['net']}, judged: {rec['why'][:160]}")
    held = sorted(r["net"] for r in recs.values() if r["status"] == "held")
    if held:
        lines.append(f"  held: {', '.join(held)}")
    manual = sorted(r["net"] for r in recs.values() if r["status"] == "manual" and r["ents"])
    if manual:
        lines.append(f"  manual, with carriers of yours: {', '.join(manual)}")
    roots = sorted({n.split("@")[0] for n in recs if "@" in n})
    if roots:
        lines.append("  chains: " + ", ".join(f"{c} ({len(chain_of(recs, c))} segments)"
                                             for c in roots))
    return lines


def chain_of(recs, net):
    """3.0 chained nets: the segments of the chain ``net`` is in, its first segment first (a
    segment is ``CHAIN@PIECE`` or ``CHAIN@PIECE.WAY``; ``@`` is in no net name you write)."""
    root = net.split("@")[0]
    return [n for n in sorted(recs, key=lambda n: (n != root, n))
            if n == root or n.startswith(root + "@")]


def set_status(out, factory, net, status, why=""):
    """``fk hold`` / ``fk unhold`` / ``fk unroute``: rewrite one net file's status (``unrouted``
    drops its carriers too). -> the new record's text, or None when there is no file."""
    path = net_path(out, factory, net)
    rec = read_net(path)
    if rec is None:
        return None
    if status == "unrouted":
        ents, keep = [], ()            # fk unroute drops a seed too
    else:
        ents, keep = rec["ents"], rec["seed"]
    # the sum line stays as it was read: the carriers are the same ones, edited or not
    text = net_text(factory, net, status, ents, why, rec["took"], seed=keep,
                    sum=rec["sum"] if ents else None, rides=rec.get("rides") if ents else (),
                    ladder=rec["ladder"], used=rec["used"] if ents else None)
    _write(path, text)
    return text


# -- the commands (SPEC B7): fk status, hold, unhold, unroute, seed, seeds -------------------------
class DesignError(Exception):
    """A design command cannot do what it was asked: no net files, no such net, no pieces."""


@dataclasses.dataclass
class Status:
    """What ``fk status GAME [NET]`` reads. ``build``: the lines of the build that runs or
    ran there. ``factories``: {factory: {net: record}} (with ``net``, the factories that have
    it). ``now``: {factory: what its route step is doing}. ``net``: the net asked for.
    ``compiled``: the compile store's lines (no ``net``)."""
    game: str
    net: str | None = None
    build: list = dataclasses.field(default_factory=list)
    factories: dict = dataclasses.field(default_factory=dict)
    now: dict = dataclasses.field(default_factory=dict)
    compiled: list = dataclasses.field(default_factory=list)

    def lines(self):
        out = os.path.join(self.game, "out")
        got = list(self.build)
        for f in self.factories:
            got += status_lines(out, f, self.net)
        return got + list(self.compiled)


@dataclasses.dataclass
class Marked:
    """What a design command changed: ``rows`` [(factory, net, the status its file has now,
    its carriers)], and ``word``, the command."""
    word: str
    rows: list = dataclasses.field(default_factory=list)

    _SAID = {"hold": "; its route stands as it is in every build until fk unhold",
             "unhold": "; the next build judges its route as any other",
             "unroute": "; the next build routes it again"}

    def lines(self):
        if self.word == "seed":
            return [f"{f} net {net}: seeded with {n} carriers; the next build lays the rest "
                    "of it through them" for f, net, _status, n in self.rows]
        return [f"{f} net {net}: {status}{self._SAID[self.word]}"
                for f, net, status, _n in self.rows]


def _out(game):
    out = os.path.join(game, "out")
    got = factories(out)
    if not got:
        raise DesignError(f"no net files under {os.path.join(out, 'design')}: no route step "
                          "has run here yet")
    return out, got


def _where(game, net):
    out, every = _out(game)
    where = [f for f in every if net in read_all(out, f)]
    if not where:
        raise DesignError(f"no net file for {net} (fk status {game} lists them)")
    return out, where


def status(game, net=None) -> Status:
    """``fk status GAME [NET]``: the nets as the route step left them, read even while a build
    runs. ``DesignError`` when no route step has run there and no build was started."""
    from . import background
    from . import compiled as compiledmod
    got = Status(game, net)
    if net is None:
        got.build = background.status_lines(game)
    out = os.path.join(game, "out")
    every = factories(out)
    if not every and not got.build:
        _out(game)
    for f in every:
        recs = read_all(out, f)
        if net is None or net in recs:
            got.factories[f] = recs
            got.now[f] = read_now(out, f)
    if net is None and every:
        got.compiled = compiledmod.status_lines(out)
    return got


def _mark(game, net, word, new, why=""):
    out, where = _where(game, net)
    got = Marked(word)
    for f in where:
        set_status(out, f, net, new, why)
        got.rows.append((f, net, new, len(read_all(out, f)[net]["ents"])))
    return got


def hold(game, net) -> Marked:
    """``fk hold GAME NET``: the net's route stands as it is in every build (SPEC S5); a hold
    written while a build runs is taken when the router reaches the net."""
    return _mark(game, net, "hold", "held")


def unhold(game, net) -> Marked:
    """``fk unhold GAME NET``: the router judges the held net's route again."""
    return _mark(game, net, "unhold", "routed")


def unroute(game, net) -> Marked:
    """``fk unroute GAME NET``: the net's route is discarded; the next build lays it again
    (SPEC S4)."""
    return _mark(game, net, "unroute", "unrouted", UNROUTED_BY_YOU + " (fk unroute)")


def seed_net(game, net, texts=()) -> Marked:
    """``fk seed GAME NET [PIECE ...]``: ``texts`` (``'splitter 11,30 S'``, as a net file
    writes its carriers) stand and the next build lays the rest of the net through them; with
    no pieces, the carriers its file has (SPEC S4). ``DesignError`` for a piece that does not
    read, or a net with no carriers and no pieces."""
    out, every = _out(game)
    where = [f for f in every if net in read_all(out, f)]
    if texts and not where and len(every) == 1:
        where = every
    if not where:
        raise DesignError(f"no net file for {net} (fk status {game} lists them)")
    ents = None
    if texts:
        try:
            ents = pieces(list(texts))
        except ValueError as exc:
            raise DesignError("a piece is 'NAME X,Y DIR [ug=in|out]', as a net file writes "
                              f"its carriers: {exc}") from None
    got = Marked("seed")
    for f in where:
        if seed(out, f, net, ents) is None:
            raise DesignError(f"{f} net {net} has no carriers to keep: give the pieces "
                              "(fk seed NET 'splitter 11,30 S')")
        rec = read_all(out, f)[net]
        got.rows.append((f, net, rec["status"],
                         len(ents) if ents is not None else len(rec["ents"])))
    return got


def seeds(game, net) -> list:
    """``fk seeds GAME NET``: the net's route as source, the ``seed`` line that stands its
    carriers in the ``.fk`` file (``route_source``), one for each factory that has the net.
    -> [(factory, [seed line])]; ``DesignError`` when no factory has a file for it."""
    out, every = _out(game)
    got = []
    for f in every:
        recs = read_all(out, f)
        # a net of a lane pair is filed under the pair's name, A|B
        for name in sorted(n for n in recs if n == net or net in n.split("|")):
            got.append((f, route_source(recs[name])))
    if not got:
        raise DesignError(f"no net file for {net} (fk status {game} lists them)")
    return got
