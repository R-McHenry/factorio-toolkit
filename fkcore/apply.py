"""fkcore.apply: the only world write (CORE: the writer rule), and the diff that judges it.

``apply(r, s, cat, area, free=False)`` pastes the composed layout ``s`` (a ``compose.Surface``)
inside ``area`` as one named blueprint. Every entity is keyed (``tags.src``), pole wires are
derived, and it goes through ``link.paste`` (superforced: ghosts go over what stands in the way,
and the game marks that for deconstruction). Then, by the surface's ``free`` property (3.1:
surface files have properties, not a play or lab mode; ``fkcore.surface``):

- not free (the default, a base): ghosts only; robots build them. A world entity in the area that the design does not
  explain and the watch policy leaves to the apply (``unowned``) is ordered for deconstruction, an
  unbuilt ghost too (the game removes a ghost ordered out at once); ``marked`` and ``claimed``
  ones stay. The paste must land where designed: a shifted paste is reported (``not-where-designed``),
  never cleaned up. Scaffolding (1.7, :func:`scaffold`): a ``unowned`` pole or roboport on no
  tile of the design stays up while the design's own poles (or roboports) in the area are not
  all built, so a rebuild doesn't cut power or the robot network; the first apply after they
  stand takes it up.
- ``own`` (1.2, ``fkcore.own``): the record of what the applies pasted. The toolkit's own
  entities that the design dropped are ``unowned`` whatever the watch policy says, so a moved,
  shrunk or emptied plot, or a replaced row, leaves nothing behind; with no ``area`` the scope
  reaches them wherever they stand. A carrier the record shows under another net that holds
  what its new net doesn't carry (``renet`` with ``other-item``: the old net's items on a belt,
  its fluid in a pipe) is ordered out before the paste, and the paste lays a fresh ghost on it:
  robots take the old one up with what it holds and build the new one (``relaid``; the game
  keeps both, checked on a laptop test server, 2.0.77). ``ApplyReport.own`` is the record after
  the paste, for the caller to save.
- ``free`` (the lab, or any surface where things are free): the chunks under the area (and no
  others) are generated and charted first (a new surface has none), each drill row's designed
  resource is seeded under it (bare ground has no ore; ``seed=False`` when the surface has a real
  terrain, whose ore is already there), a shifted paste is measured and pasted again, and the
  ghosts are revived at once (free materials).

What the paste refuses (the game won't place an offshore pump from a blueprint: the kickoff
found it on 2026-10-18, the V1 rehearsal again; nor anything on uncharted ground: a map with no
radar and no character, the 2.0 run, 2026-10-22) is placed as single ghosts, still keyed and
still built by robots (``placed_alone``). Each carries what the paste would have given it
(2.0.4): its recipe, underground end, requests, circuit settings, filters, fuel and other item
requests, and its wires (to the other single ghosts and to what the paste placed or stands).
A setting the game would not take on a ghost is named in the report (``alone_missed``). A design
entity that stands but is ordered out (ordered up for new settings) is not a placed one: it
goes, so it gets its ghost too.

Turned (2.0.5, :func:`turned_rows`): a belt, an underground, a splitter, an inserter, a
pipe-to-ground, a pump or a drill of the design's name on its position that faces another way, or
is the other underground end, is no placed one either. Where the paste can land, it turns or
replaces such a one itself (a laptop test server, 2.0.77: a belt, an inserter or a splitter is
turned in place, a belt a quarter turn off and an underground of the other end get a ghost and
are ordered out); where it is refused (uncharted ground) the one found stood as it was, counted as
placed, and every later build kept it so. So after the paste each one still turned is ordered out
and gets its single ghost (``turned``): robots take it up and lay it as designed. The 2.0 run's
south iron array (2026-10-22) stood on the burner iron block it replaced: 25 of that block's belts
and one inserter were on the array's tiles under the same names, and every build left them
facing the old block's ways, so ore and coal stopped at them.

Settings changed in place (2.1, Rory 2026-10-31): a change to a standing entity costs no robot
trip where the game allows it. Each change is one of:

- written in place: the codec writes every setting a paste would otherwise leave (``codec``:
  measured on a laptop server), so new settings, or a hand edit set back, are just the paste;
- upgraded: an entity of another name on a design entity's position, in the same fast-replace
  group and of the same size (inserter tiers but not the long-handed one, assembler 1-2-3, belt,
  underground and splitter tiers, every chest to every chest, stone to steel furnace, small to
  medium pole), is ordered up to the design's (``_upgrade``, before the paste) and robots swap
  it: its settings (the paste writes the design's on it), wires and contents stay;
- laid fresh: what the game can't change in place (another size or group, a turned one, a
  carrier under another net, a ghost, a drill's or an offshore pump's settings) is ordered out
  and the paste lays it new.

The report names each change and why (``changes``). Then the wire pass (``fkcore.wires``) adds the
design's missing wires and cuts the ones between design entities that the design doesn't have:
one count line. It runs after every paste (and ``fk wait built`` runs it once robots are done).

MISMATCH (3.1, placements): a design tile that something stands on which
the toolkit did not paste there (not in ``own``: another placement's, a hand edit, or unknown) is
refused. Its row is left out of the paste, one line names what stands there, whose it is and the
command that would resolve it (``fk register``, ``fk capture --from``, ``fk adopt``, or taking it
out), and the rest of the paste goes (``refused``, ``sense.conflicts``). Mating is no mismatch: an
entity standing as the design has it is ``ok``. ``placements`` are the registry's records that
are not this design's own (``placements.explaining``); the pasted rows (``rows``) and the paste's
tick are on the report, for the caller to record the placements (``placements.from_apply``).

``diff(r, s, cat, area, policy)`` is a snapshot of the area judged by ``sense``: after robots finish
(or a lab revive) it is all ``ok``, which is 1:1. Nothing here registers anything; every game
call is one RCON command with the link's 5 s timeout.

The rip estimate (1.1, Rory 2026-10-20): what the next apply takes up (``rip_points`` of a diff:
unowned is ordered out, other-entity is pasted over), read with ``link.lua_rip_load``, and
``rip_report``: how many structures, the items they hold, and about how long the network's
construction robots need to carry it all to storage. A big one is a ``taken-up`` check, with the way to
make it faster (stop the input and let the factory drain first) and, when the taken-up things come
back as new ghosts of the same names, the hint that a factory moved (``fk merge`` joins
factories where they stand).

Cells and the game: an area is a box (its first and last cells); the design, the diff's verdicts,
the paste's moves and the own record hold each entity by its origin cell and direction. The
codec rows a paste lays (``scope_rows``) are the blueprint's side and hold game positions
(``cat.centre_of``); a snapshot is read through ``scene.from_capture``, and every list of things
sent to Lua goes out through ``cat.centre_of`` (``_game``). Nothing else converts.
"""
from __future__ import annotations

import json
import math
import os
import time
from dataclasses import dataclass, field

from . import cells
from . import codec, link, scene, sense
from . import own as ownmod
from . import settings as settingsmod
from . import wires as wiresmod
from .fkp import natural_key
from .surface import DEFAULT_FORCE

__all__ = ["ApplyReport", "apply", "diff", "scope_rows", "scope_area", "default_area",
           "paste_blueprint", "turned_rows",
           "scaffold", "rip_points", "rip_load", "rip_minutes", "moved",
           "rip_report"]

#: a rip worth a RIP check: this many minutes of robot time, or this many structures
RIP_WARN_MIN, RIP_WARN_N = 3.0, 100
#: what the next apply takes up: NOBODY is ordered for deconstruction, WRONG is pasted over
RIP_VERDICTS = ("unowned", "other-entity")
#: taken-up structures coming back as new ghosts of the same names: a factory moved
MOVED_N = 30
#: kinds an apply leaves standing until the design's own of that kind stand (1.7, scaffolding)
SCAFFOLD_KINDS = ("electric-pole", "roboport")


@dataclass
class ApplyReport:
    surface: str
    force: str
    free: bool                         # the surface's property: revived by Lua, not robots
    area: tuple
    design: int = 0                    # entities in the scope
    pasted: int = 0                    # what build_blueprint placed (new ghosts)
    present: int = 0                   # design entities now there, as ghost or built
    corrected: tuple | None = None     # the shift a lab paste was corrected by
    misplaced: int = 0                 # ghosts that are not where the design says (play)
    placed_alone: int = 0              # refused by the paste, placed as single ghosts
    alone_missed: dict = field(default_factory=dict)  # settings those ghosts would not take
    landfill: int = 0                  # landfill tile ghosts laid under them on water (a pack)
    unmarked: int = 0                  # free (47-cleanpaste): deconstruction marks cancelled after the revive
    filled: int = 0                    # free (47-cleanpaste): item-request proxies filled in place (modules)
    decon: int = 0                     # NOBODY entities ordered for deconstruction (play)
    gone_keys: list = field(default_factory=list)  # 5.5.3: the layout keys of those ordered out
    dropped: int = 0                   # of them, the toolkit's own that the design dropped
    held: int = 0                      # NOBODY poles and roboports left up as scaffolding (1.7)
    released: dict = field(default_factory=dict)  # roboports not held, and why (2.1.3)
    hand: list = field(default_factory=list)   # placed by hand, replaced or removed (2.0)
    turned: list = field(default_factory=list)  # keys found turned, ordered out, laid fresh (2.0.5)
    relaid: list = field(default_factory=list)   # carriers laid fresh under another net
    stale_hands: list = field(default_factory=list)  # exp10: inserters holding an old recipe's item
    resettled: list = field(default_factory=list)  # laid fresh for new settings a paste can't write
    written: list = field(default_factory=list)    # (key, why): settings the paste writes in place
    upgraded: list = field(default_factory=list)   # (key, old name, new name): robots swap it
    fresh: list = field(default_factory=list)      # (key, why): laid fresh, and why (2.1)
    wires: object = None               # the wire pass (``fkcore.wires.Pass``)
    own: dict | None = None            # the record of what the applies pasted, after this one
    refused: list = field(default_factory=list)   # 68-paste: rows held by something foreign (paste.Move refuse)
    plan: object = None                           # 68-paste: the classifier's plan (paste.Plan)
    rotated: list = field(default_factory=list)   # (key, name, direction): turned by a direction write
    replaced: list = field(default_factory=list)  # (key, old, new): free, fast-replaced (another box)
    stuck: list = field(default_factory=list)     # free: marks nothing carries out (paste.Move stuck)
    unrevived: list = field(default_factory=list)  # free: (name, x, y) ghosts left, by cell
    taken: list = field(default_factory=list)     # --over-foreign: (verdict, under thing) taken
    held_carriers: list = field(default_factory=list)  # --hold: (name, x, y, d) kept up, cells
    rows: list = field(default_factory=list)      # 3.1: the codec rows pasted (for placements)
    tick: int | None = None                       # the game tick after the paste
    dnp_kept: int = 0                  # built on DNP entities, kept standing (2.0.63)
    dnp_taken: int = 0                 # on DNP entities, ordered out: ghosts, and --confirm
    chunks: int = 0
    seeded: int = 0
    revived: int = 0
    revive_failed: int = 0
    seconds: float = 0.0
    notes: list = field(default_factory=list)
    bill: dict | None = None           # 4.0.16: {item: ghosts + upgrades waiting in the area}
    stock: object = None               # 4.0.16: the networks' stock then (material.Stock)
    stock_lines: list = field(default_factory=list)  # 4.0.16: the bill against it, and its material
    #: 5.0.16 keep-settings: (local key, what stands, what the file has) of standing rows whose
    #: settings the paste left as they stand
    kept: list = field(default_factory=list)
    keep_settings: bool = False

    def keep_line(self, most=8):
        """5.0.16: ``keep-settings: 2 standing rows' settings left as they stand (boot_a/m0
        recipe logistic-science-pack, file has automation-science-pack; ...)``; None when the
        paste kept none that differ."""
        if not self.kept:
            return None
        shown = "; ".join(f"{k} {have}, file has {want}" for k, have, want in self.kept[:most])
        more = f"; ... and {len(self.kept) - most} more" if len(self.kept) > most else ""
        n = len(self.kept)
        return (f"keep-settings: {n} standing row{'s' if n != 1 else ''}' settings left as they "
                f"stand ({shown}{more})")

    def lines(self):
        a = cells.area_text(self.area)
        head = (f"apply {self.surface} area {a} ({'free' if self.free else 'robots'}, force "
                f"{self.force}): {self.design} entities designed, {self.pasted} ghosts placed, "
                f"{self.present} where designed")
        out = [head] + list(self.stock_lines)
        if self.free:
            out.append(f"  free: {self.chunks} chunks generated, {self.seeded} ore tiles seeded, "
                       f"{self.revived} revived, {self.revive_failed} not revivable"
                       + (f", paste corrected by {self.corrected}" if self.corrected else ""))
        else:
            out.append(f"  robots: {self.decon} unowned entities ordered for deconstruction"
                       + (f" ({self.dropped} of them the toolkit's own, dropped from the design)"
                          if self.dropped else "") + "; robots build the ghosts")
            if self.dnp_taken:
                out.append(f"  dnp: {self.dnp_taken} on DNP entities ordered out (ghosts "
                           "cancelled, what stands taken up by robots)")
            if self.dnp_kept:
                out.append(f"  dnp: {self.dnp_kept} built on DNP entities kept standing; "
                           "fk build --confirm takes them up")
            if self.held:
                out.append(f"  scaffold: {self.held} old poles and roboports stay up until the "
                           "design's own stand here, so power and robots keep running; the "
                           "first apply after that takes them up")
            for why, n in sorted(self.released.items()):
                out.append(f"  scaffold: {n} old roboport{'s' if n != 1 else ''} ordered out "
                           f"now, {why}")
            if self.hand:
                out.append(f"  by-hand: {len(self.hand)} placed by hand, replaced or removed by "
                           "this build (adopt into the design, leave out, or come back to it):")
                out += [f"    {line}" for line in self.hand]
        if self.relaid:
            items = sorted({i for v in self.relaid for i in v.wrong_items})
            out.append(f"  {len(self.relaid)} carriers laid under another net held "
                       f"{', '.join(items)}: ordered up, and the paste lays them fresh")
        swapped = [h for h in self.stale_hands or () if h[7]]
        if swapped:
            shown = ", ".join(f"{_local(k)}{f' (held {held})' if held else ''} into {_local(c)}, "
                              f"now {rec}" for k, _n, _x, _y, held, c, rec, _s in swapped[:6])
            out.append(f"  {len(swapped)} input inserters re-laid, the recipe changed: its input "
                       f"hands are laid fresh ({shown}{' ...' if len(swapped) > 6 else ''})")
        stale = [h for h in self.stale_hands or () if not h[7]]
        if stale:
            shown = ", ".join(f"{_local(k)} ({held}, {_local(c)} now makes {rec})"
                              for k, _n, _x, _y, held, c, rec, _s in stale[:6])
            out.append(f"  {len(stale)} inserters held the old recipe's item, which "
                       f"the new one never takes, when the paste wrote it: ordered up with it, "
                       f"and laid fresh ({shown}{' ...' if len(stale) > 6 else ''})")
        if self.resettled:
            out.append(f"  {len(self.resettled)} with new settings a paste can't write (a ghost, "
                       "a drill, an offshore pump): ordered out, and the paste lays them fresh "
                       "with the new ones")
        if self.plan is not None:
            out.append(f"  {self.plan.line()}")
        kept = self.keep_line()
        if kept:
            out.append(f"  {kept}")
        if self.refused:
            from . import paste as pastemod
            out.append(f"  {pastemod.foreign_summary(self.refused)}")
            out += [f"    {pastemod.foreign_line(m)}" for m in self.refused[:12]]
            if len(self.refused) > 12:
                out.append(f"    ... and {len(self.refused) - 12} more")
        if self.held_carriers:
            out.append(f"  hold: {len(self.held_carriers)} old carriers stay up until the new rows "
                       "of their nets stand; fk wait built takes them up then")
        out += self.change_lines()
        if self.stuck:
            shown = "; ".join(f"{m.name} at {m.x},{m.y} ({m.why.split(';')[0]})"
                              for m in self.stuck[:6])
            out.append(f"  stuck {len(self.stuck)} (marks nothing carries out here): {shown}"
                       + (" ..." if len(self.stuck) > 6 else ""))
        if self.unrevived:
            shown = ", ".join(f"{n} {x},{y}" for n, x, y in self.unrevived[:6])
            out.append(f"  not revived {self.revive_failed}: something stands in their way "
                       f"({shown}{' ...' if self.revive_failed > 6 else ''}); the diff names it")
        if self.turned:
            shown = ", ".join(k.split(":", 1)[-1] for k in self.turned[:6])
            out.append(f"  re-laid {len(self.turned)} stood on their design tiles facing another way "
                       f"or as the other underground end ({shown}"
                       f"{' ...' if len(self.turned) > 6 else ''}): ordered out, and laid fresh "
                       "as designed")
        # the turned and the stale hands ordered out after the paste are laid alone too: the
        # paste refused none of them
        again = min(self.placed_alone, len(self.turned or ()) + len(self.stale_hands or ()))
        if self.placed_alone - again:
            out.append(f"  {self.placed_alone - again} the paste refused, placed one by one as "
                       "ghosts with their settings and wires (uncharted ground refuses a paste)"
                       + (f"; {self.landfill} landfill under them on water" if self.landfill
                          else ""))
        if again:
            out.append(f"  {again} ordered out after the paste laid fresh as single ghosts, "
                       "with their settings and wires")
        if self.alone_missed:
            out.append("  SETTINGS the single ghosts would not take (set them in the game, or "
                       "build again once a radar charts the ground): "
                       + ", ".join(f"{k} x{n}" for k, n in sorted(self.alone_missed.items())))
        if self.misplaced:
            out.append(f"  not-where-designed {self.misplaced} ghosts are not where the design says")
        line = self.wires.summary() if self.wires is not None else None
        if line:
            out.append(f"  {line}")
        out += [f"  {n}" for n in self.notes]
        out.append(f"  {self.seconds:.1f} s")
        return out

    def change_lines(self, most=8):
        """How each change to a standing entity goes (2.1): written in place, upgraded, or laid
        fresh, and why; at most ``most`` named a kind."""
        out = []
        for word, rows, say in (
                ("written in place", self.written, lambda c: f"{_local(c[0])} ({c[1]})"),
                ("rotated", self.rotated, lambda c: f"{_local(c[0])} to {c[2]}"),
                ("upgraded", self.upgraded, lambda c: f"{_local(c[0])} {c[1]} -> {c[2]}"),
                ("replaced", self.replaced, lambda c: f"{_local(c[0])} {c[1]} -> {c[2]}"),
                ("laid fresh", self.fresh, lambda c: f"{_local(c[0])} ({c[1]})")):
            if not rows:
                continue
            shown = "; ".join(say(c) for c in rows[:most])
            more = f" and {len(rows) - most} more" if len(rows) > most else ""
            tail = {"written in place": "the paste sets them on what stands",
                    "rotated": "a direction write turns them where they stand",
                    "replaced": "fast-replaced where they stand, the old one's items kept",
                    "upgraded": ("swapped in place; settings, wires and contents stay"
                                 if self.free else
                                 "robots swap them; settings, wires and contents stay"),
                    "laid fresh": "ordered out, and robots lay them new"}[word]
            out.append(f"  {word} {len(rows)} ({tail}): {shown}{more}")
        return out


def _local(key):
    return (key or "").split(":", 1)[-1]


def scope_rows(s, area=None, keys=None, dnp=False, cat=None):
    """The codec rows of ``s`` inside ``area`` (a box: any of an entity's cells in it) and under
    a key prefix in ``keys``: the blueprint's side, each at its game position (``cat.centre_of``
    of its origin cell; ``cat`` None takes the default catalog). 2.0.63: the DNP entities (do not
    populate) only with ``dnp``: they are never pasted."""
    cat = codec.default_catalog(cat)
    out = []
    for e in sorted(s.entities.values(), key=lambda e: natural_key(e.key)):
        if e.attrs.get("dnp") and not dnp:
            continue
        if area is not None and not _touches(e.tiles, area):
            continue
        if keys and not any(e.key.startswith(k) for k in keys):
            continue
        cell, d = (e.x, e.y), e.dir    # scan: compose.Placed holds its origin cell and direction
        x, y = cat.centre_of(e.name, cell, d)
        out.append({"src": e.key, "name": e.name, "x": _num(x), "y": _num(y), "direction": d,
                    "attrs": dict(e.attrs)})
    return out


def _num(v):
    return int(v) if v == int(v) else v


def _touches(tiles, area):
    """Does any of ``tiles`` lie in ``area``, a box (its first and last cells)?"""
    return any(cells.in_box(area, t) for t in tiles)


def _row_at(cat, row):
    """A codec row (its game position) -> (name, x, y): its name and origin cell, through
    ``cat.origin_of`` (the game boundary)."""
    x, y = cat.origin_of(row["name"], float(row["x"]), float(row["y"]), row.get("direction"))
    return row["name"], x, y


def _game(cat, name, x, y, d=None):
    """An entity of ``name`` at origin cell (x, y) facing ``d`` -> its game position, as Lua
    finds it (``cat.centre_of``); a name the catalog lacks is at its cell's middle."""
    try:
        return cat.centre_of(name, (x, y), d)
    except (KeyError, ValueError):
        return cells.centre_of((x, y))


def _game_things(cat, things):
    """[(name, x, y[, d])] at origin cells -> [(name, game x, game y)], what Lua takes."""
    return [(t[0],) + tuple(_game(cat, t[0], t[1], t[2], t[3] if len(t) > 3 else None))
            for t in things]


def _scene(cap, cat):
    """A snapshot (``link.snapshot``) as a scene: its things at their cells."""
    return scene.from_capture(cap if isinstance(cap, dict) else {}, cat)


def default_area(s, cat, keys=None, own=None):
    """An apply's area when none is given: the design in scope plus the toolkit's own entities
    it dropped (``own``), wherever they stand (a moved plot's old ground). None: nothing."""
    rows = scope_rows(s, None, keys, dnp=True, cat=cat)  # a DNP entity that stands is judged
    for row in ownmod.dropped(own, s):
        if ownmod.in_scope(row, cat, None, keys):
            x, y = cat.centre_of(row.name, (row.x, row.y), row.dir)
            rows.append({"src": row.key, "name": row.name, "x": x, "y": y,
                         "direction": row.dir, "attrs": {}})
    return scope_area(rows, cat)


def scope_area(rows, cat, margin=2):
    """The box (first and last cells) of the cells ``rows`` (codec rows, at their game
    positions) cover, grown by ``margin``."""
    xs, ys = [], []
    for r in rows:
        name, x, y = _row_at(cat, r)
        for cx, cy in cat.cells(name, (x, y), r.get("direction")):
            xs.append(cx)
            ys.append(cy)
    if not xs:
        return None
    return (min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin)


def paste_blueprint(rows, s, cat, description=None, label=None, poles=None):
    """The blueprint an apply pastes: ``rows`` with their poles' copper wires (derived) and the
    surface's circuit wires (2.0, its ``w`` records) whose ends are both among them. ``poles``:
    the whole design's copper wires (:func:`design_poles`); without them, the rows' own."""
    return codec.blueprint(rows, description=description, label=label,
                           wires=pole_wires(rows, s, cat, poles),
                           links=codec.links_of(rows, getattr(s, "wires", ())))


def design_poles(s, cat):
    """(the whole design's codec rows, the copper wires between their poles as row index pairs):
    one spanning forest for the surface, so an apply of one plot lays the wires an apply of the
    whole lays, and the wire pass never cuts one of them (2.1)."""
    rows = scope_rows(s, cat=cat)
    return rows, codec.pole_wires(rows, cat)


def pole_wires(rows, s, cat, poles=None):
    """[(i, j)] indices of ``rows``: the whole design's copper wires (``poles``, from
    :func:`design_poles`) with both ends among them; with no ``poles``, ``codec.pole_wires`` over
    the rows alone."""
    if poles is None:
        return codec.pole_wires(rows, cat)
    full, edges = poles
    index = {_row_at(cat, r): i for i, r in enumerate(rows)}
    out = []
    for i, j in edges:
        ka = index.get(_row_at(cat, full[i]))
        kb = index.get(_row_at(cat, full[j]))
        if ka is not None and kb is not None:
            out.append((ka, kb))
    return out


def _anchor(rows, cat):
    """Where build_blueprint is called so every entity lands on its own position: the middle of
    the box of the rows' cells, as a game position (the game centres a blueprint on the cursor;
    found exact on the lab bench): the centre of an entity as big as the box."""
    box = scope_area(rows, cat, margin=0)
    size = cells.box_size(box)
    low = cells.north_box(size)                 # the box about its origin cell (G11)
    return cells.centre_of((box[0] - low[0], box[1] - low[1]), size)


def _things(live):
    """{(name, x, y): [ghost?]} of a scene's things by their cells."""
    want = {}
    for t in live["things"]:
        want.setdefault((t["name"], t["x"], t["y"]), []).append(bool(t["ghost"]))
    return want


def _placed(live):
    """What stands for the design after a paste (a scene's things, by their cells): a ghost, or a
    built entity not ordered out. One ordered out goes, so its row still needs a ghost
    (2026-10-22: an inserter ordered up for a new condition on uncharted ground went, and nothing
    took its place)."""
    return {(t["name"], t["x"], t["y"]) for t in live["things"]
            if t["ghost"] or not t.get("decon")}


def turned_rows(rows, live, cat, built_first=False):
    """The indices of ``rows`` (one of ``sense.TURN_KINDS``) whose ghost, or with no ghost their
    entity built and not ordered out, stands on the row's position under its name facing another
    way or as the other underground end, in a scene ``live`` of a snapshot taken after the paste
    (``scene.from_capture``): the paste was refused there, so nothing will turn it. A thing
    stands on a row's place when the two have one middle (``paste._place``): one turned there
    has another origin cell. A ghost an earlier build left of an older design is one too
    (ordered out, the game removes it at once). ``built_first`` (3.2.5, where things are free):
    the built entity is judged even under a ghost or marked for deconstruction; a superforced
    paste marks a belt facing another way (no robot comes) and the revive then fails on it
    (3.2.6: the mark hid it from 3.2.5)."""
    from .paste import _place
    built, ghosts = {}, {}
    for t in live["things"]:
        k = _place(cat, t["name"], (t["x"], t["y"]), t.get("direction"))
        if t.get("ghost"):
            ghosts[k] = t
        elif built_first or not t.get("decon"):
            built[k] = t
    out = []
    for i, row in enumerate(rows):
        if not cat.has_entity(row["name"]) or cat.kind(row["name"]) not in sense.TURN_KINDS:
            continue
        name, x, y = _row_at(cat, row)
        k = _place(cat, name, (x, y), row.get("direction"))
        t = (built.get(k) or ghosts.get(k)) if built_first else (ghosts.get(k) or built.get(k))
        if t is None:
            continue
        # a direction the snapshot did not read judges nothing: only the underground end is left
        seen = t.get("direction") if t.get("direction_read", True) else None
        if sense.turn(cat, row["name"], row.get("direction"), (row.get("attrs") or {}).get("ug"),
                      seen, t.get("ug")):
            out.append(i)
    return out


def _turned_things(rows, live, cat, bad, built_first=False):
    """The things that stand turned on the rows at indices ``bad`` (:func:`turned_rows`), as
    (name, x, y, d) at their cells: what is ordered out."""
    from .paste import _place
    built, ghosts = {}, {}
    for t in live["things"]:
        k = _place(cat, t["name"], (t["x"], t["y"]), t.get("direction"))
        if t.get("ghost"):
            ghosts[k] = t
        elif built_first or not t.get("decon"):
            built[k] = t
    out = []
    for i in bad:
        name, x, y = _row_at(cat, rows[i])
        k = _place(cat, name, (x, y), rows[i].get("direction"))
        t = (built.get(k) or ghosts.get(k)) if built_first else (ghosts.get(k) or built.get(k))
        out.append((t["name"], t["x"], t["y"], t.get("direction")) if t is not None
                   else (name, x, y, rows[i].get("direction")))
    return out


def single_ghosts(rows, s, cat, refused, poles=None):
    """What :func:`link.ghosts` places for the rows at indices ``refused``: their blueprint
    entities, and the paste's wires with an end among them, each end as [name, x, y]."""
    alone = set(refused)
    entities = [codec.entity_json(rows[i], k + 1) for k, i in enumerate(refused)]
    wires = codec.wire_list(rows, pole_wires(rows, s, cat, poles),
                            codec.links_of(rows, getattr(s, "wires", ())))

    def end(n):
        row = rows[n - 1]                  # a codec row: its game position, as Lua finds it
        return [row["name"], float(row["x"]), float(row["y"])]
    return entities, [[end(a), ca, end(b), cb] for a, ca, b, cb in wires
                      if a - 1 in alone or b - 1 in alone]


def diff(r, s, cat, area, policy, net_items=None, tag="diff", own=None, force=None,
         confirm=False, placements=None):
    """Snapshot ``area`` and judge it against the design: a ``sense.SenseReport``. With
    ``force`` (2.0.12), the standing entities' settings too (``fkcore.settings``): those that
    differ from the design's are in the report's ``settings``, and so in its hand edits.
    ``confirm`` (2.0.63): what stands on a DNP entity is taken up (``sense``). ``placements``
    (3.1): the registry's records that explain what stands (``placements.explaining``)."""
    live = _scene(link.snapshot(r, s.name, area, tag), cat)
    rep = sense.sense(s, live, cat, list(area), policy, net_items=net_items, own=own,
                      confirm=confirm, placements=placements)
    rep.live = live                    # 68-paste: the classifier reads directions and marks
    if force is not None:
        try:
            have = settingsmod.read(r, s.name, force, area, f"{tag}-settings", cat)
            users = {ownmod.at(t["name"], t["x"], t["y"]): t.get("last_user")
                     for t in live["things"] if not t["ghost"]}
            rep.settings = settingsmod.drifts(
                settingsmod.design(scope_rows(s, area, cat=cat), s, cat), have, rep.verdicts,
                users)
        except (link.LinkError, OSError, ValueError, KeyError, TypeError) as exc:
            rep.settings_error = f"{type(exc).__name__}: {exc}"
    return rep


def keep_standing(plan, before, own, unread=False):
    """5.0.16 keep-settings (exp10: a cumulative stage paste after a trigger's settings-only
    switch wrote the old recipe back). The rows that stand as the design has them (the same
    entity on the row's position, facing its way, built or a ghost: the plan's ``same`` and
    ``settings`` moves) and that this placement pasted (``own``, the placement's own record: the
    row's key there) keep what stands. A ``settings`` move of one becomes ``same`` (nothing written,
    no Lua writer, no recipe swap, no hand-edit line), and the drifts of their fields leave
    ``before.settings`` (the wire drifts stay: wires are laid as in any paste).

    -> ({design key: (local key, what stands, what the file has)} of those whose settings differ
    from the file's, the design keys that leave the paste's blueprint): those that differ, and
    with the settings not read (``unread``, or ``before.settings_error``: a free surface's diff
    reads none) every standing row of the placement.
    The own record keeps the signatures of those that differ."""
    import dataclasses
    drift = {}
    for d in getattr(before, "settings", None) or ():
        if not d.wires:
            drift[d.key] = d
    unread = unread or bool(getattr(before, "settings_error", None))
    verdicts = {v.key: v for v in before.verdicts if v.key}
    def local(key):
        got = _local(key)                         # a paste's row: its key in the file
        return got.split("/", 2)[2] if got.startswith("paste/") and got.count("/") >= 2 else got
    kept, out = {}, set()
    moves = []
    for m in plan.moves:
        mine = (own or {}).get(ownmod.at(m.name, m.x, m.y)) if m.key else None   # by its cell
        if m.verdict not in ("same", "settings") or mine is None or mine.key != m.key:
            moves.append(m)
            continue
        if unread or m.ghost:
            # a ghost's settings are never read (the settings read blueprints built entities)
            # and a recipe is no part of the record's signature: a ghost that stands stays as
            # it stands, out of the blueprint, whatever the file has
            out.add(m.key)
        if m.verdict == "settings":
            d = drift.get(m.key)
            v = verdicts.get(m.key)
            if d is not None:
                want = d.want or "none"
                if d.have.startswith("recipe ") and want.startswith("recipe "):
                    want = want[len("recipe "):]
                kept[m.key] = (local(m.key), d.have, want)
            elif m.ghost:
                kept[m.key] = (local(m.key), "on its ghost as this placement last set it",
                               "other settings")
            elif unread or (v is not None and v.verdict == "settings-changed"):
                kept[m.key] = (local(m.key), "as they stand", m.why or "other settings")
            m = dataclasses.replace(m, verdict="same", why="keep-settings", lua=False)
        moves.append(m)
    plan.moves = moves
    if kept and getattr(before, "settings", None):
        before.settings = [d for d in before.settings if d.wires or d.key not in kept]
    return kept, out | set(kept)


#: 68-paste: the watch policy of a free surface's diff before the paste (nothing is marked there:
#: the diff only feeds the classifier)
FREE_POLICY = {"plots": "keep", "sanctioned": "keep", "notify": "off"}


def apply(r, s, cat, area=None, free=False, force=None, label=None, policy=None, keys=None,
          net_items=None, tag="apply", seed=True, own=None, confirm=False,
          placements=None, over_foreign=False, hold=False, relay_hands=False,
          keep_settings=False) -> ApplyReport:
    """Paste the design inside ``area`` (default: all of ``s``, and the toolkit's own entities it
    dropped) as one named blueprint. ``free``: the surface's property (ghosts revived by Lua,
    nothing built by robots). ``own``: the record of what the applies pasted. ``placements``
    (3.1): the registry's records that are not this design's (``placements.explaining``).

    68-paste: a diff before the paste is sorted by ``fkcore.paste.classify`` into one verdict a
    row, and the executor here carries them out by the surface's property. A foreign thing on a
    design row's tiles holds the row (``refused``: ``foreign`` lines); ``over_foreign`` (``fk
    build --over-foreign``) takes such things as the toolkit's for this build instead. ``hold``
    (make-before-break, from fk-sim's ``replay.hold_gone``): the toolkit's dropped carriers that no
    new row needs the tiles of stay up while the design's rows in their nets are not built yet;
    ``fk wait built`` takes them up (``rep.held_carriers``, written to ``out/held``).

    ``keep_settings`` (5.0.16): the rows that stand as the design has them and that ``own``
    pasted keep their settings (:func:`keep_standing`): those whose settings differ are left
    out of the blueprint (the wire pass lays their wires), and the own record keeps their
    signatures as they were. Everything else goes as in any apply."""
    from . import paste as pastemod
    t0 = time.time()
    given = area
    rows = scope_rows(s, area, keys, cat=cat)
    if area is None:
        area = default_area(s, cat, keys, own)
    force = force or DEFAULT_FORCE
    rep = ApplyReport(s.name, force, bool(free), tuple(area or (0, 0, 0, 0)), design=len(rows))
    if area is None:
        rep.notes.append("nothing designed in this scope")
        return rep
    standing = []
    kept, unpasted = {}, set()         # 5.0.16 keep-settings: rows left as they stand
    rep.keep_settings = bool(keep_settings)
    poles = design_poles(s, cat)
    upped = {}
    after_lua = []                     # settings moves the Lua writer does after the paste
    recipe_moves = []                  # settings and upgrades: their hands are read after it
    was_recipe = {}                    # their recipes before the paste: {key: recipe}
    if not free and policy is not None:
        before = diff(r, s, cat, area, policy, net_items, tag=f"{tag}-before", own=own,
                      force=force, confirm=confirm, placements=placements)
        plan = pastemod.classify(before, s, cat, own=own, free=False, over_foreign=over_foreign)
        if keep_settings:
            kept, unpasted = keep_standing(plan, before, own)
        rep.plan = plan
        # 3.1, 68-paste P4: a design row something foreign stands on is held: its row leaves the
        # paste, and one ``foreign`` line says what stands there, whose it is and the two
        # commands that resolve it (fk adopt, fk own)
        rep.refused = plan.of("refuse")
        bad = {m.key for m in rep.refused}
        if bad:
            rows = [row for row in rows if row["src"] not in bad]
            rep.design = len(rows)
        if over_foreign:
            rep.taken = _taken_foreign(before)
            rep.hand += [f"{u[3] or 'someone'}'s {u[0]} at {u[1]},{u[2]} on "
                         f"{_local(v.key)}'s tiles: taken by --over-foreign, the paste goes over "
                         "it" for v, u in rep.taken]
        rep.dnp_kept = sum(1 for v in before.verdicts if v.verdict == "dnp-standing")
        rep.dnp_taken = sum(1 for v in before.verdicts if v.verdict == "unowned"
                            and v.key and v.detail.startswith(("DNP", "a ghost of a DNP")))
        stock = _scaffold_stock(r, s.name, force, before, cat)
        held = scaffold(before, s, cat, area, stock)
        rep.released = _released(before, s, cat, area, held)
        rep.hand += sense.hand_edits(before, held)
        # 2.1: another entity on a design entity's position goes up to it where the game allows
        cands = [_cand(m, s) for m in plan.of("upgrade")]
        why = _upgrade(r, s.name, force, cands, cat)
        for c in cands:
            got = why.get((c["old"], c["x"], c["y"]))
            if got == "up":
                upped[(c["old"], c["x"], c["y"])] = c
                rep.upgraded.append((c["key"], c["old"], c["new"]))
            elif got in UPGRADE_WHY:
                rep.fresh.append((c["key"], f"{c['old']} stood there, {UPGRADE_WHY[got]}"))
        # replace and clear on a design row: the paste lays its ghost and orders what stands out
        # (a turned one the paste won't lay over is ordered out after it, below)
        rep.fresh += [(m.key, m.why) for m in plan.of("replace", "clear")
                      if not m.dropped and not m.ghost
                      and not m.why.startswith(("held ", "stood turned"))]
        # 68-paste: turned the way the design has it by a direction write, never re-laid
        rep.rotated = _rotate(r, s.name, plan.of("rotate"), cat)
        # what a design row keeps where it stands (an upgrade in flight, a row upgraded or
        # rotated) is that row's, never ordered out as dropped
        under_rows = {_ownat(n, x, y) for m in plan.of("same", "upgrade", "rotate", "settings")
                      for n, x, y, _d in m.under}
        gone = [v for v in before.verdicts if v.verdict == "unowned"
                and (v.name, v.x, v.y) not in held and (v.name, v.x, v.y) not in upped
                and _ownat(v.name, v.x, v.y) not in under_rows]
        if hold:
            rep.held_carriers = hold_carriers(before, s, cat, gone, own)
            keep = {(n, x, y) for n, x, y, _d in rep.held_carriers}
            gone = [v for v in gone if (v.name, v.x, v.y) not in keep]
        # the toolkit's own that still stand stay in the record: ordered out, held up or upgrading
        standing = [ownmod.at(v.name, v.x, v.y) for v in before.verdicts
                    if v.verdict == "unowned" and v.action == "own"]
        # exp10: another placement's paste (sense: "as placement ID pasted it") stays its own
        standing += [ownmod.at(v.name, v.x, v.y) for v in before.verdicts
                     if v.verdict == "ok" and v.action == "own"
                     and (v.detail or "").startswith("as placement ")]
        rep.dropped = sum(1 for v in gone if v.action == "own")
        rep.held = len(held)
        rep.decon = _decon(r, s.name, force, [_verdict_thing(v) for v in gone], cat)
        rep.gone_keys = [v.key for v in gone if v.key]
        # ordered out before the paste, so the paste lays a fresh one on each (a paste over the
        # same entity not ordered out places nothing, and the old items stay)
        rep.relaid = [v for v in before.verdicts if v.renet and v.wrong_items
                      and v.verdict in ("ok", "settings-changed")]
        _decon(r, s.name, force, [_verdict_thing(v) for v in rep.relaid], cat)
        rep.fresh += [(v.key, f"held {', '.join(v.wrong_items)} under net {v.renet} before")
                      for v in rep.relaid]
        # exp10: a recipe written in place leaves the input hand holding the old one's item;
        # the hands are read after the paste has written the recipe (below)
        recipe_moves = plan.of("settings", "upgrade")
        was_recipe = swapped_recipes(before, recipe_moves)
        # 2.1: the paste writes settings in place, on a ghost too (68-paste: measured, so a ghost
        # with old settings is no longer taken out); 68-paste P1: on a drill, a pumpjack or an
        # offshore pump, which take none from a paste, the Lua writer sets them after it
        for m in plan.of("settings"):
            if m.lua:
                after_lua.append(m)
            else:
                rep.written.append((m.key, m.why))
        rep.own = ownmod.update(own, s, cat, None if given is None else area, keys, standing)
        for k, (v, u) in enumerate(getattr(rep, "taken", ()) or ()):
            # taken by --over-foreign: the toolkit's from now on, until robots replace it
            at = ownmod.at(u[0], u[1], u[2])
            if at not in rep.own:
                rep.own[at] = ownmod.Row(f"{s.name}:owned/over-foreign/{u[0]}{k}", u[0],
                                         at[1], at[2], None, None, None)
    elif free:
        # 47-cleanpaste: where things are free the toolkit's own entities that the design dropped
        # are destroyed where they stand (no robots to order), and the record is kept up to
        # date. Before this the free path never set ``rep.own``: a lab surface's record stayed
        # the seed, and a re-routed column's old belts stood on, "kept in the plot until its
        # owner decides" (the T6 flower, 2026-11-09)
        # 68-paste P2: the free executor. A diff before the paste, sorted like a base's; what
        # the game's fast-replace does by hand is done here by Lua, and nothing is silent
        try:
            before = diff(r, s, cat, area, policy or FREE_POLICY, net_items, tag=f"{tag}-before",
                          own=own, placements=placements)
        except (link.LinkError, OSError, ValueError, KeyError, TypeError) as exc:
            before = None
            rep.notes.append(f"free: no diff before the paste ({type(exc).__name__}: {exc}); "
                             "pasted without a plan of what stands")
        plan = pastemod.classify(before, s, cat, own=own, free=True,
                                 over_foreign=over_foreign) if before is not None else None
        if keep_settings and plan is not None:
            kept, unpasted = keep_standing(plan, before, own, unread=True)
        # what a design row upgrades or replaces where it stands is not dropped: it is swapped
        swapped = {ownmod.at(n, x, y) for m in (plan.of("upgrade", "replace") if plan else ())
                   for n, x, y, _d in m.under}
        pasted = _pasted_rows(own, placements, s.name)
        gone = [row for row in ownmod.dropped(own, s)
                if ownmod.in_scope(row, cat, None if given is None else area, keys)
                and ownmod.at(row.name, row.x, row.y) not in swapped
                and ownmod.at(row.name, row.x, row.y) not in pasted]
        if gone:
            rep.dropped = _destroy(r, s.name, [(row.name, row.x, row.y, row.dir) for row in gone],
                                   cat)
            rep.notes.append(f"free: {rep.dropped} of the toolkit's own that the design dropped "
                             f"destroyed where they stood ({len(gone)} in the record)")
        rep.own = ownmod.update(own, s, cat, None if given is None else area, keys,
                                sorted(pasted))
        if plan is not None:
            rep.plan = plan
            rep.refused = plan.of("refuse")
            bad = {m.key for m in rep.refused}
            if bad:
                rows = [row for row in rows if row["src"] not in bad]
                rep.design = len(rows)
            rep.stuck = plan.of("stuck")
            rep.rotated = _rotate(r, s.name, plan.of("rotate"), cat)
            # upgrade: the same box, contents kept (spill=false); replace: another box, the old
            # carrier's items onto the new one (spill=true); clear: what stands goes
            ups = plan.of("upgrade")
            reps = [m for m in plan.of("replace") if not m.ghost]
            got = _batched(r, lambda part: lua_fast_replace(s.name, force, part),
                           [_fast(m, s, False, cat) for m in ups]
                           + [_fast(m, s, True, cat) for m in reps])
            for m, said in zip(ups + reps, got):
                if said == "ok":
                    (rep.upgraded if m.verdict == "upgrade" else rep.replaced).append(
                        (m.key, m.old, m.name))
                else:
                    rep.fresh.append((m.key, f"{m.why}; the game took no fast-replace: "
                                             "destroyed and laid new"))
                    _destroy(r, s.name, m.under, cat)
            clear = [u for m in plan.of("clear") if not m.dropped for u in m.under]
            if clear:
                n = _destroy(r, s.name, clear, cat)
                rep.notes.append(f"free: {n} in the way of design rows (another group) "
                                 "destroyed where they stood")
            rep.written = [(m.key, m.why) for m in plan.of("settings") if not m.lua]
            after_lua = [m for m in plan.of("settings") if m.lua]
            # exp10: as on a base, read after the paste (below)
            recipe_moves = plan.of("settings", "upgrade")
            was_recipe = swapped_recipes(before, recipe_moves)
    if kept and rep.own is not None:
        # 5.0.16 keep-settings: the record keeps the settings that stand (the signature this
        # placement wrote last: by its pastes or a settings-only one), not the file's, so the
        # next paste of a file with other settings sees them as a change
        for k in kept:
            e = s.entities.get(k)
            at = ownmod.at(e.name, e.x, e.y) if e is not None else None  # scan: Placed's cell
            old, new = (own or {}).get(at), rep.own.get(at)
            if old is not None and new is not None:
                rep.own[at] = ownmod.Row(new.key, new.name, new.x, new.y, new.dir, new.net,
                                         old.sig)
    rep.kept = sorted(kept.values(), key=lambda t: natural_key(t[0]))
    if keep_settings and unpasted - set(kept):
        rep.notes.append(f"keep-settings: settings not read, so {len(unpasted)} standing rows of "
                         "this placement were left out of the paste as they stand")
    if not rows:
        rep.notes.append("nothing designed in this scope" if not rep.refused else
                         "nothing pasted: every designed tile in this scope is held by "
                         "something foreign")
        rep.seconds = time.time() - t0
        return rep
    if free:
        rep.chunks = int(r.lua(link.lua_generate_area(s.name, force, area)).strip() or 0)
        ore = {}
        for e in s.entities.values():
            if e.attrs.get("resource") and cat.kind(e.name) == "mining-drill" \
                    and _touches(e.tiles, area):
                ore.setdefault(e.attrs["resource"], []).extend(e.tiles)   # its cells
        if ore and seed:
            rep.seeded = int(r.lua(link.lua_seed(s.name, ore)).strip() or 0)
        elif ore:
            rep.notes.append("no ore seeded: the drills stand on the terrain's ore")
    desc = f"fk apply {s.name} area {cells.area_text(area)} ({len(rows)} entities)"
    # 5.0.16 keep-settings: a standing row whose settings stay is left out of the blueprint (a
    # paste over it would write the file's); the wire pass lays its wires
    bp_rows = [row for row in rows if row["src"] not in unpasted]
    bp = at = None
    if bp_rows:
        bp = paste_blueprint(bp_rows, s, cat, desc, label or f"apply {s.name}", poles=poles)
        at = _anchor(bp_rows, cat)
        rep.pasted = _int(link.paste(r, s.name, force, bp, at))
    row_at = [_row_at(cat, row) for row in rows]
    want = set(row_at)
    rep.rows = rows
    live = _scene(link.snapshot(r, s.name, area, f"{tag}-ghosts"), cat)
    rep.tick = live.get("tick")
    # an entity ordered up stands for its design entity until robots swap it
    up_now = {(c["new"], c["x"], c["y"]) for (o, x, y), c in upped.items()
              if any(t["name"] == o and (t["x"], t["y"]) == (x, y)
                     and not t["ghost"] and not t["decon"] for t in live["things"])}
    seen = _things(live)
    rep.present = len(want & (set(seen) | up_now))
    ghosts = {k for k, gs in seen.items() if any(gs)}
    stray = ghosts - want
    if stray and free and rep.present < len(want) and bp is not None:
        shift = _shift(stray, want)
        if shift:
            r.lua(link.lua_destroy(s.name, area, names=["entity-ghost"]))
            # a shift of whole cells moves every game position by as much
            link.paste(r, s.name, force, bp, (at[0] - shift[0], at[1] - shift[1]))
            rep.corrected = shift
            live = _scene(link.snapshot(r, s.name, area, f"{tag}-ghosts"), cat)
            seen = _things(live)
            rep.present = len(want & set(seen))
            stray = {k for k, gs in seen.items() if any(gs)} - want
    if not free:
        rep.misplaced = len(stray)
    placed = _placed(live) | up_now
    if not rep.misplaced:
        # what the paste left turned goes, and its single ghost takes its place (2.0.5); where
        # things are free it is destroyed where it stands (49-pairleak: no robot takes it up, and
        # every build left the T6 flower's re-routed mesa belts facing their old ways)
        bad = turned_rows(rows, live, cat, built_first=free)
        if bad:
            out = _turned_things(rows, live, cat, bad, built_first=free)
            if free:
                _destroy(r, s.name, out, cat)
            else:
                _decon(r, s.name, force, out, cat)
            rep.turned = [rows[i]["src"] for i in bad]
            rep.fresh += [(k, "stood turned, or as the other underground end")
                          for k in rep.turned]
            placed -= {t[:3] for t in out} | {row_at[i] for i in bad}
        # exp10 (5.0.9): a crafter whose recipe this paste changed in place gets every input
        # hand laid fresh, whatever it holds. 5.0.2 read the hands before the paste and 5.0.8
        # right after the write; a hand the read passed by stalled with the old ingredient
        # (exp10's boot_a: "3 settings written", iron-plate in the hand at 0:08:40, 0 labs).
        # Laying every input hand fresh takes the read's timing out. Ordered up, item and all
        # (taken up where things are
        # free), and laid fresh as a single ghost below: robots move the item, no script does
        # (FAIR-PLAY). Where the recipe stayed, only a hand holding an item it never takes is.
        # Output hands and a burner crafter's fuel hand stay
        # 5.0.10 (Rory 12-08): off by default. Keeping a crafter's inserters right through a
        # recipe swap is the player's in-game job (swap the requests first, then the recipe);
        # the paste only says which crafters it swapped. `apply --relay-hands` turns the re-lay on
        if recipe_moves and not relay_hands:
            swapped = sorted(k for k, old in (was_recipe or {}).items()
                             if old and k in s.entities
                             and s.entities[k].attrs.get("recipe") not in (None, old))
            if swapped:
                shown = ", ".join(f"{_local(k)} ({was_recipe[k]} -> "
                                   f"{s.entities[k].attrs.get('recipe')})" for k in swapped[:6])
                rep.notes.append(
                    f"recipe swapped in place on {len(swapped)} crafters ({shown}"
                    f"{' ...' if len(swapped) > 6 else ''}): their input hands are left as they "
                    "stand, and a hand holding the old recipe's item waits until the game clears it")
        if recipe_moves and relay_hands:
            rep.stale_hands = stale_hands(r, s, recipe_moves, rows, was_recipe, cat)
            out = [(n, x, y) for _k, n, x, y, *_ in rep.stale_hands]
            if out:
                dirs = {at: row.get("direction") for at, row in zip(row_at, rows)}
                gone_hands = [(n, x, y, dirs.get((n, x, y))) for n, x, y in out]
                if free:
                    _destroy(r, s.name, gone_hands, cat)
                else:
                    _decon(r, s.name, force, gone_hands, cat)
                rep.fresh += [(k, _hand_why(held, c, rec, sw))
                              for k, _n, _x, _y, held, c, rec, sw in rep.stale_hands]
                placed -= set(out)
    refused = [i for i, k in enumerate(row_at) if k not in placed]
    if refused and not rep.misplaced:
        entities, wires = single_ghosts(rows, s, cat, refused, poles)
        try:
            got = link.ghosts(r, s.name, force, entities, wires)
            rep.placed_alone, rep.alone_missed = got["n"], got["missed"]
            rep.landfill = got.get("landfill", 0)
        except link.LinkError as exc:
            rep.notes.append(str(exc))
        if rep.placed_alone:
            seen = _things(_scene(link.snapshot(r, s.name, area, f"{tag}-ghosts"), cat))
            rep.present = len(want & (set(seen) | up_now))
    if free:
        said = r.lua(link.lua_revive(s.name, area))
        got = said.split()
        # 2.1.31: a game error ("Cannot execute command ...") stopped the build after its route
        if got and not all(g.isdigit() for g in got[:2]):
            rep.notes.append(f"revive: {said.strip()}")
            got = []
        rep.revived = int(got[0]) if got else 0
        rep.revive_failed = int(got[1]) if len(got) > 1 else 0
        # 68-paste P2: a ghost that would not revive is named before the unmark below takes it
        # (measured: cancelling its obstacle's mark removes a superforced ghost)
        if rep.revive_failed:
            rep.unrevived = _unrevived(r, s.name, area, cat)
        # 47-cleanpaste: what stood in a ghost's way was marked for deconstruction by the
        # superforced paste; no robots come here, so the mark is cancelled (the diff names what
        # stands there), and nothing looks stuck
        rep.unmarked = _int(r.lua(link.lua_unmark(s.name, area)))
        # 47-cleanpaste: a revived machine's modules stand as an item-request proxy that no
        # robot answers here (a player sees module ghosts): the plan goes into its slots
        said = r.lua(link.lua_fulfil(s.name, area)).split()
        rep.filled = int(said[0]) if said and said[0].isdigit() else 0
        if rep.filled:
            missed = int(said[2]) if len(said) > 2 and said[2].isdigit() else 0
            rep.notes.append(f"free: {rep.filled} item requests filled in place ({said[1]} items: "
                             "the machines' modules)" + (f", {missed} stacks refused" if missed else ""))
        if rep.unmarked:
            rep.notes.append(f"free: {rep.unmarked} deconstruction marks the paste left on what "
                             "stands cancelled (nothing takes them up here; the diff says what "
                             "stands in a ghost's way)")
    if after_lua:
        # 68-paste P1: drills, pumpjacks and offshore pumps take no settings from a paste: set
        # by Lua on what stands (or its ghost), nothing ordered out
        things = settings_rows(after_lua, rep.rows)          # the codec rows' game positions
        got = _batched(r, lambda part: lua_settings(s.name, part), things)
        for m, said in zip([m for m in after_lua if m.key in {row["src"] for row in rep.rows}],
                           got):
            if said == "ok":
                rep.written.append((m.key, f"{m.why}; by Lua, a paste writes none on a "
                                           f"{codec.entity_type(m.name)}"))
            else:
                rep.notes.append(f"settings: {_local(m.key)} not written ({said})")
    # 2.1: the wires as the design has them, quietly (the hand edits above named any made by hand)
    rep.wires = wiresmod.run(r, s, cat, area, poles, tag=f"{tag}-wires")
    if not free:
        area_bill(r, rep, cat, s.name, force, area)
    rep.seconds = time.time() - t0
    return rep


def area_bill(r, rep, cat, surface, force, area):
    """4.0.16 (Rory 11-16: "pastes should talk about stock"): what robots must now bring to the
    paste's area (its ghosts and upgrades, by item) against the networks' stock, and its material,
    as ``rep.bill``, ``rep.stock`` and two ``rep.stock_lines``. A report: a failed read is a note."""
    from . import material
    try:
        rep.bill, rep.stock = material.read_area_bill(r, force, surface, area)
        rep.stock_lines = material.paste_lines(cat, rep.bill, rep.stock, "what robots build here")
    except (link.LinkError, OSError, ValueError, TypeError) as exc:
        rep.notes.append(f"stock: not read ({type(exc).__name__}: {exc})")


@dataclass
class SettingsReport:
    """5.0.14: what a settings-only paste (:func:`settings_at`) did. ``written``: [(local key,
    "recipe a -> recipe b")]; ``same``: local keys standing with the file's settings already;
    ``skipped``: [(local key, why)], rows that do not stand as the file has them (never placed);
    ``placed``/``marked``: what the paste put down or ordered out after all (0: a safety read; any
    it finds are taken back and said)."""
    pid: str
    written: list = field(default_factory=list)
    same: list = field(default_factory=list)
    skipped: list = field(default_factory=list)
    swapped: list = field(default_factory=list)   # (local key, old recipe, new recipe)
    wires: object = None
    placed: int = 0
    marked: int = 0
    tick: int | None = None
    notes: list = field(default_factory=list)

    def line(self, file=None, most=6):
        """One line, then a line a note: ``paste FILE as base settings-only: 3 settings written
        (...), 0 rows not standing``."""
        def some(items):
            return ", ".join(items[:most]) + (" ..." if len(items) > most else "")
        head = f"paste {file} as {self.pid}" if file else f"paste {self.pid}"
        bits = [f"{len(self.written)} settings written"
                + (f" ({some([f'{k} {what}' for k, what in self.written])})"
                   if self.written else "")]
        if self.same:
            bits.append(f"{len(self.same)} already as the file has them")
        absent = [k for k, why in self.skipped if why == NOT_STANDING]
        other = [(k, why) for k, why in self.skipped if why != NOT_STANDING]
        bits.append(f"{len(absent)} rows not standing"
                    + (f" (skipped: {some(absent)})" if absent else ""))
        if other:
            bits.append(f"{len(other)} left as they stand ({some([f'{k}: {w}' for k, w in other])})")
        out = [f"{head} settings-only: " + ", ".join(bits)
               + (f" (tick {self.tick})" if self.tick is not None else "")]
        if self.swapped:
            out.append("  recipe swapped in place on "
                       + some([f"{k} ({a} -> {b})" for k, a, b in self.swapped])
                       + ": input hands left as they stand; a hand holding the old recipe's item "
                         "waits until the game clears it")
        wired = self.wires.line() if self.wires is not None else None
        if wired:
            out.append(f"  {wired} (between rows that stand; none cut)")
        if self.placed or self.marked:
            out.append(f"  !! the paste placed {self.placed} ghosts and ordered {self.marked} out "
                       "after all: taken back at once")
        out += [f"  {n}" for n in self.notes]
        return "\n".join(out)


#: a settings-only row with nothing of its name on its position (or only one ordered out)
NOT_STANDING = "not standing"


def _settings_blueprint(rows):
    """The blueprint a settings-only paste lays over what stands: the rows' settings, no wires (the
    wire pass lays the missing ones, adds only) and no item requests (no module or fuel trips)."""
    import base64
    import zlib
    entities = []
    for i, row in enumerate(rows):
        e = codec.entity_json(row, i + 1)
        e.pop("items", None)
        entities.append(e)
    bp = {"item": "blueprint", "entities": entities, "version": codec.BLUEPRINT_VERSION,
          "icons": codec.BLUEPRINT_ICONS, "label": "fk settings-only"}
    text = json.dumps({"blueprint": bp}, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return "0" + base64.b64encode(zlib.compress(text.encode("utf-8"), 9)).decode("ascii")


def _lua_take_back(surface, ghosts, marked):
    """Lua that destroys the ghosts ``ghosts`` [(name, x, y)] and cancels the deconstruction marks
    on ``marked`` [(name, x, y)]: what a settings-only paste must not leave. -> how many."""
    data = json.dumps([ghosts, marked], separators=(",", ":"))
    return f"""
local s = game.get_surface({link._q(surface)})
local d = helpers.json_to_table({link._q(data)})
local n = 0
for _, t in ipairs(d[1]) do
  for _, e in pairs(s.find_entities_filtered{{position = {{t[2], t[3]}}, radius = 0.3,
      type = 'entity-ghost'}}) do
    if e.valid and e.ghost_name == t[1] then e.destroy() n = n + 1 end
  end
end
for _, t in ipairs(d[2]) do
  for _, e in pairs(s.find_entities_filtered{{position = {{t[2], t[3]}}, radius = 0.3,
      name = t[1]}}) do
    if e.valid and e.to_be_deconstructed() then e.cancel_deconstruction(e.force) n = n + 1 end
  end
end
rcon.print(n)
"""


def _stand_index(live):
    """{(name, x, y): [thing]} of a scene's things by their cells, a ghost under its entity's
    name."""
    out = {}
    for t in (live or {}).get("things") or ():
        out.setdefault(ownmod.at(t["name"], t["x"], t["y"]), []).append(t)
    return out


def settings_at(r, surface, pid, rows, cat, area, force=None, own=None, wires=(),
                tag="settings-only"):
    """5.0.14 (exp10): a settings-only paste of ``rows`` (a pasted file's rows, at their places)
    as placement ``pid``. For each row that stands as the file has it (its entity, or its ghost,
    of the row's name on the row's position, not ordered out, facing the row's way, and pasted by
    ``pid``: the own record says so), the settings a paste writes in place: recipe, requests,
    the logistic and circuit conditions, filters, a chest's limit, ``cb``/``bp`` settings. The
    file's circuit wires between rows that stand are laid where missing (the wire pass, adds only).

    Nothing else: no ghost is placed, nothing is ordered out, re-laid, upgraded or turned, and no
    row of another placement (or of ``pid`` that the file lacks) is touched. A row that does not
    stand is skipped and named. The own record keeps every row as it was, the written rows with
    their new settings' signature, so a later full paste of ``pid`` diffs against what stands; the
    caller keeps the placement record as it was. -> (SettingsReport, own record after)."""
    from . import placements as placemod
    force = force or DEFAULT_FORCE
    ps = placemod.paste_surface(surface, pid, rows, cat, wires)
    head = placemod.paste_head(surface, pid)
    rep = SettingsReport(pid)
    own = dict(own or {})
    live = _scene(link.snapshot(r, surface, area, f"{tag}-before"), cat)
    rep.tick = live.get("tick")
    stands = _stand_index(live)
    design = scope_rows(ps, dnp=True, cat=cat)
    standing = []                                   # (codec row, the thing standing)
    for row in design:
        local = row["src"][len(head):]
        if row["attrs"].get("dnp"):
            rep.skipped.append((local, "dnp in the file"))
            continue
        k = ownmod.at(*_row_at(cat, row))
        here = [t for t in stands.get(k, ()) if not t["decon"]]
        if not here:
            rep.skipped.append((local, NOT_STANDING))
            continue
        t = sorted(here, key=lambda t: bool(t["ghost"]))[0]
        mine = own.get(k)
        if mine is None or not (mine.key or "").startswith(head):
            whose = ("no paste's (the kit, a hand or a build)" if mine is None else
                     f"placement {mine.key.split('/', 2)[1]}'s" if ":paste/" in mine.key
                     else "the build's")
            rep.skipped.append((local, f"stands, {whose}, not {pid}'s"))
            continue
        kind = cat.kind(row["name"]) if cat.has_entity(row["name"]) else None
        if kind in sense.TURN_KINDS:
            turned = sense.turn(cat, row["name"], row.get("direction"), row["attrs"].get("ug"),
                                t.get("direction"), t.get("ug"))
        else:
            turned = (int(row.get("direction") or 0) != int(t.get("direction") or 0)
                      and kind not in (None, "container", "logistic-container"))
        if turned:
            rep.skipped.append((local, "stands facing another way"))
            continue
        standing.append((row, t))
    # what stands against what the file has (a ghost reads as nothing set: written all the same)
    want = settingsmod.design([row for row, _t in standing], ps, cat)
    try:
        have = settingsmod.read(r, surface, force, area, f"{tag}-settings", cat)
    except (link.LinkError, OSError, ValueError, KeyError, TypeError) as exc:
        have = {}
        rep.notes.append(f"settings not read before ({type(exc).__name__}: {exc}): every "
                         "standing row's written")
    write, was = [], {}
    for row, t in standing:
        local = row["src"][len(head):]
        k = settingsmod._at(*_row_at(cat, row))
        wf = want[k][0]
        hf = have.get(k, ({}, set()))[0]
        keys = [f for f in list(settingsmod.KEYS) + sorted(set(wf) - set(settingsmod.KEYS))
                if wf.get(f) != hf.get(f)]
        if "recipe" in keys and not hf.get("recipe") and settingsmod._is_furnace(row["name"]) \
                and not t["ghost"]:
            keys.remove("recipe")              # a furnace picks its recipe from what it's fed
        if not keys:
            rep.same.append(local)
            continue
        old = settingsmod.describe({f: hf[f] for f in keys if f in hf}) or "nothing set"
        new = settingsmod.describe({f: wf[f] for f in keys if f in wf}) or "none"
        if old.startswith("recipe ") and new.startswith("recipe "):
            new = new[len("recipe "):]
        write.append((row, t, local, f"{old} -> {new}" + (" (on its ghost)" if t["ghost"]
                                                           else "")))
        if "recipe" in keys and hf.get("recipe") and wf.get("recipe") and not t["ghost"]:
            was[local] = (hf["recipe"], wf["recipe"])
    by_lua = [w for w in write if codec.entity_type(w[0]["name"]) in codec.PASTE_SKIPS]
    by_paste = [w for w in write if w not in by_lua]
    done = set()
    if by_paste:
        bp_rows = [w[0] for w in by_paste]
        placed = _int(link.paste(r, surface, force, _settings_blueprint(bp_rows),
                                 _anchor(bp_rows, cat)))
        after = _scene(link.snapshot(r, surface, area, f"{tag}-after"), cat)
        rep.tick = after.get("tick") if after.get("tick") is not None else rep.tick
        then = _stand_index(after)
        ghosts, marked = [], []
        for k, things in then.items():
            before = stands.get(k, ())
            d = things[0].get("direction")
            if sum(1 for t in things if t["ghost"]) > sum(1 for t in before if t["ghost"]):
                ghosts.append(k + (d,))
            if any(t["decon"] for t in things) and not any(t["decon"] for t in before):
                marked.append(k + (d,))
        if placed or ghosts or marked:
            rep.placed, rep.marked = max(placed, len(ghosts)), len(marked)
            r.lua(_lua_take_back(surface, [list(g) for g in _game_things(cat, ghosts)],
                                 [list(m) for m in _game_things(cat, marked)]))
        done |= {w[2] for w in by_paste}
    if by_lua:
        things = [[w[0]["name"], float(w[0]["x"]), float(w[0]["y"]),     # the game position
                   codec.entity_json(w[0], 1).get("control_behavior") or {}] for w in by_lua]
        got = _batched(r, lambda part: lua_settings(surface, part), things)
        for w, said in zip(by_lua, got):
            if said == "ok":
                done.add(w[2])
            else:
                rep.notes.append(f"settings: {w[2]} not written ({said})")
    rep.written = [(w[2], w[3]) for w in write if w[2] in done]
    rep.swapped = [(k, a, b) for k, (a, b) in sorted(was.items()) if k in done]
    # the file's circuit wires between rows that stand, laid where missing (never a copper wire:
    # the file's poles alone would span another forest than the base's)
    wired = [row for row, _t in standing]
    if wired and (getattr(ps, "wires", None)
                  or any((row["attrs"] or {}).get("wire") for row in wired)):
        rep.wires = wiresmod.run(r, ps, cat, area, (wired, []), tag=f"{tag}-wires", cut=False)
    # the own record: every row as it was, the written ones with their new settings' signature
    sigs = ownmod.rows_of(ps)
    for row, _t in standing:
        k = ownmod.at(*_row_at(cat, row))
        if row["src"][len(head):] in done and k in own and k in sigs:
            own[k] = ownmod.Row(own[k].key, own[k].name, own[k].x, own[k].y, own[k].dir,
                                own[k].net, sigs[k].sig)
    return rep, own


def paste_at(r, surface, pid, rows, cat, area, free=False, force=None, own=None,
             placements=None, over_foreign=False, label=None, tag="paste", relay_hands=False,
             wires=(), settings_only=False, keep_settings=False):
    """68-paste P3: ``fk paste`` on the engine. The pasted ``rows`` (``placements.paste_rows``)
    are a design of their own (``placements.paste_surface``) applied inside ``area`` like a
    build's: a diff before, one verdict a row, upgrades, turns and settings in place, foreign
    things held (``over_foreign`` takes them), the wire pass, and on a free surface the revive,
    fast-replace and fulfil. The own record's rows of this placement are the paste's own; the
    rest of the record (the base's design, other pastes) is foreign to it, so it is never taken
    up by a paste. ``wires`` (5.0.11): a pasted layout's ``w`` records under the rows' own keys
    (``fk sim paste`` of a .fkp); the blueprint carries the ones between pasted rows, and the wire
    pass lays the rest. -> (ApplyReport, the whole own record after it).

    ``settings_only`` (5.0.14): only the settings of the rows that stand as the file has them,
    nothing placed, ordered out or re-laid (:func:`settings_at`). -> (SettingsReport, the whole
    own record after it).

    ``keep_settings`` (5.0.16): a paste as any other, but the rows that stand as the file has
    them (the same entity on the row's position, facing its way) and that this placement pasted
    keep the settings that stand: nothing written on them, none counted as a settings change,
    re-laid for settings or recipe-swapped, and the own record keeps their signatures as they
    were (:func:`keep_standing`). New rows get the file's settings; what the file lacks is
    ordered out, other tiers upgraded, turned rows re-laid and wires laid as before. With
    ``over_foreign``, what another placement had on the tiles is taken as in any ``over`` paste
    and gets the file's settings: only this placement's own rows keep theirs. Refused with
    ``settings_only`` (one writes only settings, the other none on what stands)."""
    from . import placements as placemod
    if settings_only and keep_settings:
        raise ValueError("keep-settings and settings-only contradict each other: settings-only "
                         "writes only the settings of what stands, keep-settings writes none "
                         "there")
    if settings_only:
        return settings_at(r, surface, pid, rows, cat, area, force=force, own=own, wires=wires,
                           tag=tag)
    ps = placemod.paste_surface(surface, pid, rows, cat, wires)
    head = placemod.paste_head(surface, pid)
    own = dict(own or {})
    # its own rows, and what a player gave the toolkit (fk own, fk register) on its tiles
    mine = {k: row for k, row in own.items() if row.key.startswith(head)
            or (sense.taken_row(row) and any(tile in ps.tiles for tile in _row_tiles(row, cat)))}
    rep = apply(r, ps, cat, area=area, free=free, force=force, label=label,
                policy=FREE_POLICY, own=mine, placements=placements,
                over_foreign=over_foreign, tag=tag, relay_hands=relay_hands,
                keep_settings=keep_settings)
    out = {k: row for k, row in own.items() if k not in mine}
    out.update(rep.own if rep.own is not None else mine)
    return rep, out


def _ownat(name, x, y):
    return ownmod.at(name, x, y)


def _pasted_rows(own, placements, surface):
    """exp10: the own-record indexes of rows another placement's paste wrote (key
    ``<surface>:paste/<id>/``, the id in ``placements``): not this design's to drop."""
    from . import placements as placemod
    heads = tuple(placemod.paste_head(surface, rec.id) for rec in placements or ())
    if not heads:
        return set()
    return {k for k, row in (own or {}).items() if (row.key or "").startswith(heads)}


def _row_tiles(row, cat):
    """The cells an own record's row covers (its one cell for a name the catalog lacks)."""
    try:
        return cat.cells(row.name, (row.x, row.y), row.dir)
    except (KeyError, ValueError):
        return [(row.x, row.y)]


def held_path(game, surface):
    """68-paste P4: where ``apply --hold`` leaves the old carriers it kept up."""
    return os.path.join(game, "out", "held", f"{surface}.json")


def release_held(r, game, surface, cat=None):
    """68-paste P4 (make-before-break): once the new rows stand (``fk wait built`` found no
    ghosts), the old carriers ``apply --hold`` kept up are ordered out (taken up where things are
    free) and the file goes. The file holds each as ``[name, x, y, direction]`` at its origin
    cell (``cat`` None takes the default catalog). -> report lines (none when nothing was
    held)."""
    path = held_path(game, surface)
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        got = json.load(fh)
    cat = codec.default_catalog(cat)
    things = [tuple(t) for t in got.get("held") or ()]
    force = got.get("force") or DEFAULT_FORCE
    if got.get("free"):
        n = _destroy(r, surface, things, cat)
    else:
        n = _decon(r, surface, force, things, cat)
    os.remove(path)
    return [f"held: {n} of {len(things)} old carriers kept up by apply --hold "
            + ("taken up" if got.get("free") else "ordered out")
            + " now that the new rows stand"]


def _verdict_thing(v):
    """A verdict as a thing to order out: (name, x, y, d) at its cell."""
    return (v.name, v.x, v.y, getattr(v, "d", None))


def _cand(m, s):
    """An upgrade move as ``lua_upgrade`` takes a candidate: the design row's origin cell
    (``x``, ``y``) and direction, and what stands there (``at``: the old thing's cell and
    direction, as the move's ``under`` has it)."""
    e = s.entities.get(m.key)
    old = next((u for u in m.under if u[0] == m.old), None)
    return {"old": m.old, "x": m.x, "y": m.y, "new": m.name, "key": m.key,
            "dir": e.dir if e is not None else None,     # scan: compose.Placed's direction
            "ug": (e.attrs.get("ug") if e is not None else None),
            "at": old[1:] if old is not None else (m.x, m.y, m.d)}


def _fast(m, s, spill, cat):
    """A move as ``lua_fast_replace`` takes it: the design entity at its game position."""
    e = s.entities.get(m.key)
    d = e.dir if e is not None else None                  # scan: compose.Placed's direction
    ug = {"in": "input", "out": "output"}.get(e.attrs.get("ug")) if e is not None else None
    x, y = _game(cat, m.name, m.x, m.y, d)
    return [m.name, x, y, d, ug, bool(spill)]


def _rotate(r, surface, moves, cat):
    """The ``rotate`` moves by ``lua_rotate``: -> [(key, name, direction)] turned; what the game
    refused stays turned, and the paste's turned pass after it re-lays it. Each is found where it
    stands (its ``under`` thing's game position)."""
    if not moves:
        return []

    def stands(m):
        u = m.under[0] if m.under else (m.name, m.x, m.y, m.d)
        return (m.name,) + tuple(_game(cat, m.name, u[1], u[2], u[3])) + (m.dir,)
    got = _batched(r, lambda part: lua_rotate(surface, part), [stands(m) for m in moves])
    return [(m.key, m.name, m.dir) for m, said in zip(moves, got) if said == "ok"]


def _taken_foreign(before):
    """[(verdict, under thing)] of the built foreign things on design rows' tiles in a diff (the
    ``refuse`` of a build without --over-foreign)."""
    out = []
    for v in before.verdicts:
        if v.verdict != "other-entity" or not v.owner:
            continue
        out += [(v, u) for u in v.under if (not u[5] or u[3]) and not u[4]]
    return out


def hold_carriers(before, s, cat, gone, own):
    """68-paste P4, make-before-break (fk-sim ``replay.hold_gone``): of the things an apply would
    order out (``gone``, unowned verdicts), the toolkit's own carriers whose tiles no design row
    needs, while a design row of the same net in this diff is not built yet (a ghost, not placed,
    or something else on its tiles). -> [(name, x, y, d)] left standing, each at its cell. A
    rerouted main line then keeps running while robots lay the new one."""
    waiting = set()
    for v in before.verdicts:
        if v.verdict in ("ghost", "not-placed", "other-entity") and v.key in s.entities:
            net = s.entities[v.key].attrs.get("net")
            plot = getattr(s.entities[v.key], "plot", None)
            if net:
                waiting.add(f"{plot}/{net}" if plot else net)
    if not waiting:
        return []
    out = []
    for v in gone:
        if v.action != "own" or v.ghost or not cat.has_entity(v.name) \
                or cat.kind(v.name) not in sense._CARRIERS:
            continue
        row = (own or {}).get(ownmod.at(v.name, v.x, v.y))
        if row is None or not row.net or row.net not in waiting:
            continue
        tiles = cat.cells(v.name, (v.x, v.y), row.dir)
        if any(tuple(t) in s.tiles for t in tiles):
            continue
        out.append((v.name, v.x, v.y, row.dir))
    return out


def _unrevived(r, surface, area, cat, most=40):
    """(free) The ghosts in ``area`` still standing after the revive: [(name, x, y)] at their
    cells (``scene.cell_of_thing``), at most ``most``."""
    lua = (f"local s = game.get_surface({link._q(surface)}) local o = {{}} "
           f"for _, g in pairs(s.find_entities_filtered{{area = {link._area(area)}, "
           "type = 'entity-ghost'}) do if #o < " + str(most) + " then "
           "o[#o + 1] = {g.ghost_name, g.position.x, g.position.y, g.direction} end end "
           "rcon.print(helpers.table_to_json(o))")
    try:
        got = json.loads(r.lua(lua).strip() or "[]")
    except (ValueError, link.LinkError, OSError):
        return []
    out = []
    for g in got if isinstance(got, list) else ():
        x, y = scene.cell_of_thing(cat, g[0], g[1], g[2], g[3] if len(g) > 3 else None)
        out.append((g[0], x, y))
    return out


#: why the game won't swap an entity in place (``_upgrade``)
UPGRADE_WHY = {"group": "not in the design entity's fast-replace group",
               "size": "another size", "turned": "facing another way",
               "refused": "and the game refused the upgrade"}


def _skips(name):
    """True for an entity a paste writes no settings on (``codec.PASTE_SKIPS``)."""
    return codec.entity_type(name) in codec.PASTE_SKIPS


def upgrade_candidates(before, s):
    """What could go up to its design entity (2.1): a built entity of another name standing on a
    design entity's origin cell (``other-entity`` in the diff ``before``), not ordered out. 3.1:
    the toolkit's own only (the ``own`` record has it); anything else there is a MISMATCH,
    refused. -> [{old, x, y, new, key, dir, ug, at}], ``at`` the old one's (x, y, d)."""
    out = []
    for v in before.verdicts:
        if v.verdict != "other-entity" or v.owner:
            continue
        e = s.entities.get(v.key)
        for name, x, y, _user, ghost, mine in v.under:
            if ghost or not mine or name == v.name or (x, y) != (v.x, v.y):
                continue
            d = e.dir if e is not None else None          # scan: compose.Placed's direction
            out.append({"old": name, "x": x, "y": y, "new": v.name, "key": v.key,
                        "dir": d, "ug": (e.attrs.get("ug") if e is not None else None),
                        "at": (x, y, d)})
    return out


def lua_upgrade(surface, force, cands, cat=None):
    """Lua that orders each candidate up to its design entity where the game allows a swap in
    place: the same fast-replace group and the same collision box (measured on a laptop server,
    2.1: then a paste orders the same upgrade itself; otherwise it lays a ghost and orders the old
    one out), facing the design's way. Each old one is found at its game position
    (``cat.centre_of`` of its cell, ``cat`` None the default catalog). Replies JSON, per
    candidate: up, group, size, turned, refused or gone."""
    cat = codec.default_catalog(cat)

    def where(c):
        x, y, d = c.get("at") or (c["x"], c["y"], c["dir"])
        return _game(cat, c["old"], x, y, d)
    data = json.dumps([[c["old"], *where(c), c["new"], c["dir"],
                        {"in": "input", "out": "output"}.get(c["ug"])] for c in cands],
                      separators=(",", ":"))
    return f"""
local s = game.get_surface({link._q(surface)})
local F = {link._q(force)}
local function box(p) local c = p.collision_box
  return string.format('%.3f,%.3f,%.3f,%.3f', c.left_top.x, c.left_top.y, c.right_bottom.x, c.right_bottom.y) end
local out = {{}}
for i, t in ipairs(helpers.json_to_table({link._q(data)})) do
  local e = s.find_entity(t[1], {{t[2], t[3]}})
  local pa, pb = prototypes.entity[t[1]], prototypes.entity[t[4]]
  local why
  if not e or not pa or not pb or e.to_be_deconstructed() then why = 'gone'
  elseif not pa.fast_replaceable_group or pa.fast_replaceable_group ~= pb.fast_replaceable_group then why = 'group'
  elseif box(pa) ~= box(pb) then why = 'size'
  elseif (t[5] and t[5] ~= e.direction) or (t[6] and t[6] ~= e.belt_to_ground_type) then why = 'turned'
  elseif e.to_be_upgraded() and e.get_upgrade_target() and e.get_upgrade_target().name == t[4] then why = 'up'
  elseif e.order_upgrade{{target = t[4], force = F}} then why = 'up'
  else why = 'refused' end
  out[i] = why
end
rcon.print(helpers.table_to_json(out))
"""


#: 68-paste: a blueprint control behaviour's fields -> LuaControlBehavior's, for the settings
#: writer (``lua_settings``): drills, pumpjacks and offshore pumps take none from a paste
#: (measured, notes-68-paste 1 and 3); any other field is tried under its own name
CB_FIELDS = {"circuit_enabled": "circuit_enable_disable",
             "circuit_condition": "circuit_condition",
             "connect_to_logistic_network": "connect_to_logistic_network",
             "logistic_condition": "logistic_condition",
             "circuit_read_resources": "circuit_read_resources",
             "circuit_resource_read_mode": "resource_read_mode"}


def settings_rows(moves, rows):
    """[[name, x, y, control behaviour]] for the ``settings`` moves written by Lua (``lua``):
    the row's game position (a codec row's) and the control behaviour it makes
    (``codec.entity_json``), {} for none."""
    by = {row["src"]: row for row in rows}
    out = []
    for m in moves:
        row = by.get(m.key)
        if row is None or not m.lua:
            continue
        cb = codec.entity_json(row, 1).get("control_behavior") or {}
        out.append([m.name, float(row["x"]), float(row["y"]), cb])
    return out


def lua_settings(surface, things):
    """68-paste P1: Lua that writes each thing's control behaviour (``[[name, x, y, cb]]``, the
    blueprint's fields) on the entity, or its ghost, of that name on that position: the setting a
    paste writes none of on a drill, a pumpjack or an offshore pump (``codec.PASTE_SKIPS``), so
    nothing is ordered out for it. A field the design leaves out is set off where the game has an
    off (enable/disable, the logistic condition), as a paste sets ``codec.RESET_CB``. Replies
    JSON, per thing: ok, gone or the error."""
    data = json.dumps(things, separators=(",", ":"), ensure_ascii=True)
    names = json.dumps(CB_FIELDS, separators=(",", ":"))
    return f"""
local s = game.get_surface({link._q(surface)})
local MAP = helpers.json_to_table({link._q(names)})
local function sig(t) if type(t) ~= 'table' or not t.name then return nil end
  return {{type = t.type or 'item', name = t.name, quality = t.quality}} end
local function cond(c) if type(c) ~= 'table' then return nil end
  return {{comparator = c.comparator or '<', first_signal = sig(c.first_signal),
           second_signal = sig(c.second_signal), constant = c.constant}} end
local out = {{}}
for i, t in ipairs(helpers.json_to_table({link._q(data)})) do
  local e
  for _, c in pairs(s.find_entities_filtered{{position = {{t[2], t[3]}}, radius = 0.3}}) do
    if c.name == t[1] or (c.type == 'entity-ghost' and c.ghost_name == t[1]) then e = c break end
  end
  if not e then out[i] = 'gone' else
    local ok, err = pcall(function()
      local cb = e.get_or_create_control_behavior()
      local f = t[4] or {{}}
      if f.circuit_enabled == nil then cb.circuit_enable_disable = false end
      if f.connect_to_logistic_network == nil then pcall(function() cb.connect_to_logistic_network = false end) end
      for k, v in pairs(f) do
        local name = MAP[k] or k
        if k == 'circuit_condition' or k == 'logistic_condition' then v = cond(v) end
        if v ~= nil then cb[name] = v end
      end
    end)
    out[i] = ok and 'ok' or tostring(err)
  end
end
rcon.print(helpers.table_to_json(out))
"""


def lua_rotate(surface, things):
    """68-paste P1: Lua that turns each thing (``[[name, x, y, direction]]``) by a direction write
    where it stands (Rory 11-12: rotating and configuring a standing entity remotely is fair
    play): a belt or an inserter any way, a splitter a half turn, an underground to the reversed
    flow (measured, notes-68-paste 4). Replies JSON, per thing: ok, gone or refused (it faces
    otherwise after the write)."""
    data = json.dumps([[n, float(x), float(y), int(d)] for n, x, y, d in things],
                      separators=(",", ":"))
    return f"""
local s = game.get_surface({link._q(surface)})
local out = {{}}
for i, t in ipairs(helpers.json_to_table({link._q(data)})) do
  local e = s.find_entity(t[1], {{t[2], t[3]}})
  if not e or e.to_be_deconstructed() then out[i] = 'gone' else
    pcall(function() e.direction = t[4] end)
    out[i] = (e.valid and e.direction == t[4]) and 'ok' or 'refused'
  end
end
rcon.print(helpers.table_to_json(out))
"""


def lua_fast_replace(surface, force, things):
    """68-paste P2: where things are free, Lua that builds each design entity over what stands as
    the player's fast-replace does (``[[name, x, y, direction|nil, ug|nil, spill]]``):
    ``create_entity{fast_replace=true}``. Measured (notes-68-paste 2): an assembler keeps its
    recipe, contents, wires and condition (``spill=false``); a splitter over belts takes both and
    the belts' items stay on it (``spill=true``). A ghost the paste laid there first is removed.
    Replies JSON, per thing: ok, or refused (the game built nothing)."""
    data = json.dumps(things, separators=(",", ":"))
    return f"""
local s = game.get_surface({link._q(surface)})
local F = {link._q(force)}
local out = {{}}
for i, t in ipairs(helpers.json_to_table({link._q(data)})) do
  for _, g in pairs(s.find_entities_filtered{{position = {{t[2], t[3]}}, radius = 0.3, type = 'entity-ghost'}}) do
    if g.ghost_name == t[1] then g.destroy() end
  end
  local spec = {{name = t[1], position = {{t[2], t[3]}}, force = F, fast_replace = true,
                spill = t[6] == true, raise_built = false}}
  if t[4] then spec.direction = t[4] end
  if t[5] then spec.type = t[5] end
  local ok, e = pcall(function() return s.create_entity(spec) end)
  out[i] = (ok and e and e.valid and e.name == t[1]) and 'ok' or 'refused'
end
rcon.print(helpers.table_to_json(out))
"""


def _batched(r, builder, items, batch=40):
    """``builder(items)`` Lua run in batches: -> the replies, one per item ('error' where a batch
    failed)."""
    out = []
    for i in range(0, len(items), batch):
        part = items[i:i + batch]
        try:
            got = json.loads(r.lua(builder(part)).strip() or "[]")
        except (ValueError, link.LinkError, OSError):
            got = None
        if not isinstance(got, list) or len(got) != len(part):
            got = ["error"] * len(part)
        out += got
    return out


#: why an old roboport is not held up (2.1.3)
STOCK_OUT = "since the network holds too few roboports to build the design's: theirs build them"


def _kind(cat, name):
    try:
        return cat.kind(name)
    except KeyError:
        return None


def _waiting(before, cat):
    """[(name, x, y, d)] of the design's roboports the paste lays (not built yet), at their
    cells."""
    return [_verdict_thing(v) for v in before.verdicts
            if v.verdict in ("ghost", "not-placed", "other-entity") and _kind(cat, v.name) == "roboport"]


def _waiting_roboports(before, cat):
    """{name: count} of the design's roboports the paste lays (not built yet)."""
    out = {}
    for name, *_where in _waiting(before, cat):
        out[name] = out.get(name, 0) + 1
    return out


def _scaffold_stock(r, surface, force, before, cat):
    """{roboport name: items of it in the networks whose construction areas reach the design's
    roboports waiting to be built}, or None when none waits or the read fails (2.1.3)."""
    waiting = _waiting(before, cat)
    if not waiting:
        return None
    try:
        got = json.loads(r.lua(_lua_build_stock(surface, force,
                                                _game_things(cat, waiting))).strip())
        return {t[0]: int(got.get(t[0], 0)) for t in waiting} if isinstance(got, dict) else \
            {t[0]: 0 for t in waiting}
    except (link.LinkError, OSError, ValueError, KeyError, TypeError, IndexError):
        return None


def _lua_build_stock(surface, force, things):
    """{name: items of it} in the logistic networks whose construction areas reach ``things``
    [(name, x, y)] at their game positions, each network counted once (a free read)."""
    data = json.dumps([[n, float(x), float(y)] for n, x, y in things])
    q = link._q
    return f"""
local s, f = game.get_surface({q(surface)}), game.forces[{q(force)}]
local out, seen = {{}}, {{}}
for _, t in pairs(helpers.json_to_table({q(data)})) do
  out[t[1]] = out[t[1]] or 0
  for _, net in pairs(s.find_logistic_networks_by_construction_area({{t[2], t[3]}}, f)) do
    local k = t[1] .. '/' .. net.network_id
    if not seen[k] then
      seen[k] = true
      out[t[1]] = out[t[1]] + net.get_item_count(t[1])
    end
  end
end
rcon.print(helpers.table_to_json(out))
"""


def _upgrade(r, surface, force, cands, cat, batch=40):
    """``lua_upgrade`` in batches: -> {(old, x, y): why}, at the design row's origin cell; {}
    when the game can't be asked."""
    out = {}
    for i in range(0, len(cands), batch):
        part = cands[i:i + batch]
        try:
            got = json.loads(r.lua(lua_upgrade(surface, force, part, cat)).strip() or "[]")
        except (ValueError, link.LinkError):
            return out
        if not isinstance(got, list):
            return out
        for c, why in zip(part, got):
            out[(c["old"], c["x"], c["y"])] = why
    return out


def _released(before, s, cat, area, held):
    """{why: how many} of the built unowned roboports :func:`scaffold` would have held but for
    the stock rule (2.1.3) and orders out now."""
    old = scaffold(before, s, cat, area)
    out = {}
    for v in before.verdicts:
        if (v.name, v.x, v.y) in old and (v.name, v.x, v.y) not in held:
            out[STOCK_OUT] = out.get(STOCK_OUT, 0) + 1
    return out


def scaffold(before, s, cat, area, stock=None):
    """What an apply leaves standing for now (1.7, Rory 2026-10-21: old poles and roboports stay
    up until the new grid stands, so a rebuild doesn't cut power or the robot network; both
    overnight players lost power to a re-laid grid): the built ``unowned`` poles and roboports on
    no tile of the design, while a pole (or roboport) the design has in ``area`` is not built
    yet (a ghost, missing, or under something else). One under a design tile goes as before (the
    paste needs its ground). ``before``: the diff before the paste. -> {(name, x, y)}.

    3.1 (Rory 11-08): a roboport the design moved or dropped is held like any other old one
    (2.1.3 had ordered the toolkit's own moved roboports out at once, a rule read off the own
    record: the design says where roboports go, what stands is a difference, and the 1.7 rule
    holds it until the design's own stand). ``stock``: {roboport name: items in the network} for
    the design's roboports waiting; no old roboport is held while the network holds fewer than
    they need: the old ones are taken up first and their items build the new (10-29: the
    replacements waited as ghosts for the scaffold's own items, a deadlock). Each is at its
    cell, as the verdict has it."""
    def kind(name):
        return _kind(cat, name)

    waiting = {kind(v.name) for v in before.verdicts
               if v.verdict in ("ghost", "not-placed", "other-entity") and kind(v.name) in SCAFFOLD_KINDS}
    if not waiting:
        return set()
    if stock is not None:
        need = _waiting_roboports(before, cat)
        if any(stock.get(n, 0) < k for n, k in need.items()):
            waiting.discard("roboport")
    taken = set()
    for e in s.entities.values():
        if _touches(e.tiles, area):
            taken |= {tuple(t) for t in e.tiles}
    out = set()
    for v in before.verdicts:
        if v.verdict != "unowned" or v.ghost or kind(v.name) not in waiting:
            continue
        tiles = {tuple(t) for t in cat.cells(v.name, (v.x, v.y), getattr(v, "d", None))}
        if not tiles & taken:
            out.add((v.name, v.x, v.y))
    return out


#: entities per decon order (one RCON command each; pastes go in 3000-character chunks)
DECON_BATCH = 60


def lua_stale_hands(surface, crafters):
    """exp10 (5.0.1; 5.0.8 after the write; 5.0.9 every input hand): Lua that reads, for each
    crafter ``[name, x, y, recipe, other name, swapped]`` standing there (under either name: an
    upgrade ordered, or fast-replaced where things are free) whose recipe is ``recipe`` now, the
    inserters that drop into it and are not ordered out. ``swapped`` (the paste changed the
    recipe): every one of them, whatever it holds, so the read's timing doesn't matter (exp10,
    5.0.8's miss); otherwise one holding an item that is not an ingredient of ``recipe``. A
    burner crafter's fuel hand (holding fuel, or empty: no read tells an empty fuel hand from an
    input hand) is never named. An output hand picks from the crafter and is never named. A
    hand drops into the crafter if its drop target is it, or its
    drop position lies inside the crafter's box and its pickup position doesn't: the game
    reports no drop target for an empty hand in the tick its target's recipe changed (5.0.9,
    measured on the laptop server). It only reads. Each crafter is at its game position. Replies
    JSON ``[[inserter name, x, y, held item or '', crafter index (1-based), direction]]``, x, y
    the hand's game position."""
    data = json.dumps(crafters, separators=(",", ":"), ensure_ascii=True)
    return f"""
local s = game.get_surface({link._q(surface)})
local out = {{}}
for i, t in pairs(helpers.json_to_table({link._q(data)})) do
  local e = s.find_entity(t[1], {{t[2], t[3]}}) or (t[5] ~= '' and s.find_entity(t[5], {{t[2], t[3]}}))
  local want = prototypes.recipe[t[4]]
  if e and e.valid and want then
    local ok_cur, cur = pcall(function() return e.get_recipe() end)
    if ok_cur and cur and cur.name == t[4] then
      local need = {{}}
      for _, ing in pairs(want.ingredients) do need[ing.name] = true end
      local b = e.bounding_box
      local function inside(p)
        return p.x > b.left_top.x and p.x < b.right_bottom.x and p.y > b.left_top.y and p.y < b.right_bottom.y
      end
      for _, ins in pairs(s.find_entities_filtered{{type = 'inserter', area = {{{{b.left_top.x - 3, b.left_top.y - 3}}, {{b.right_bottom.x + 3, b.right_bottom.y + 3}}}}}}) do
        -- an input hand drops into it: drop_target is nil on a hand mid-swing in the tick the
        -- recipe changed (measured, 5.0.9), so the drop position says it too
        local into = ins.drop_target == e or (inside(ins.drop_position) and not inside(ins.pickup_position))
        if into and not ins.to_be_deconstructed() then
          local h = ins.held_stack
          local held = h and h.valid_for_read and h.name or ''
          local fuel = e.burner and (held == '' or h.prototype.fuel_value > 0)
          if not fuel and (t[6] or (held ~= '' and not need[held])) then
            out[#out + 1] = {{ins.name, ins.position.x, ins.position.y, held, i, ins.direction}}
          end
        end
      end
    end
  end
end
rcon.print(helpers.table_to_json(out))
"""


def _hand_why(held, crafter, recipe, swapped):
    """Why an input hand is laid fresh (``ApplyReport.fresh``)."""
    if swapped:
        return (f"{_local(crafter)}'s recipe changed to {recipe}: its input hands are laid "
                "fresh" + (f" (held {held})" if held else ""))
    return f"held {held}, which {_local(crafter)}'s new recipe {recipe} never takes"


def swapped_recipes(before, moves):
    """The recipe each crafter among ``moves`` (settings and upgrades) had before the paste, as
    the diff before it read on what stands (``before.live``; under the move's old name for an
    upgrade). :func:`stale_hands` compares it with the design's. -> {key: recipe}."""
    from . import paste as pastemod, quality as qualmod
    live = pastemod._cell_index(getattr(before, "live", None))
    out = {}
    for m in moves:
        old = m.old if m.verdict == "upgrade" and m.old else m.name
        u = next((u for u in m.under if u[0] == old), (old, m.x, m.y, m.d))
        t = (live.get(pastemod._at(old, u[1], u[2])) or [None])[0]
        if t is not None and m.key and t.get("recipe"):
            out[m.key] = qualmod.split(t["recipe"])[0]
    return out


def stale_hands(r, s, moves, rows, swapped=None, cat=None):
    """exp10: the design's input inserters to lay fresh on a crafter whose recipe this paste
    wrote in place (``moves``: the plan's settings and upgrade moves; an upgrade is found under
    its old name or its new one). ``swapped``: {crafter key: the recipe it had before the
    paste}. 5.0.9: where the recipe changed, every input hand is ordered up and laid fresh,
    whatever it holds, so no read has to catch the hand at the right tick (exp10's boot_a on
    5.0.8: no hand named, iron-plate in it for ever after). Robots take it up with its item and
    build it again: no script moves the item (FAIR-PLAY). Where the recipe is the same, only a
    hand holding an item the recipe never takes is (5.0.8's read). Output hands and a burner crafter's fuel hand are left alone, one
    already ordered out too, and a ghost has no hand. Each crafter is found at its game position
    (``cat.centre_of`` of what stands, ``cat`` None the default catalog), and each hand read back
    is matched to the design's rows by its origin cell (``cat.origin_of``). -> [(inserter key,
    name, x, y, held or '', crafter key, new recipe, swapped)], x, y the hand's origin cell"""
    from . import quality as qualmod
    cat = codec.default_catalog(cat)
    swapped = swapped or {}
    crafters = []
    for m in moves:
        e = s.entities.get(m.key) if m.key else None
        rec = e.attrs.get("recipe") if e is not None else None
        if not rec or m.ghost:
            continue
        rec = qualmod.split(rec)[0]
        old = m.old if m.verdict == "upgrade" and m.old else m.name
        was = swapped.get(m.key)
        u = next((u for u in m.under if u[0] == old), (old, m.x, m.y, m.d))
        gx, gy = _game(cat, old, u[1], u[2], u[3])
        crafters.append([old, gx, gy, rec, m.name if m.name != old else "",
                         bool(was) and was != rec, m.key])
    if not crafters:
        return []
    try:
        got = json.loads(r.lua(lua_stale_hands(s.name, [c[:6] for c in crafters])).strip()
                         or "[]")
    except (ValueError, link.LinkError, OSError):
        return []
    design = {_row_at(cat, row): row["src"] for row in rows}
    out = []
    for hand in got if isinstance(got, list) else ():
        n, gx, gy, held, i = hand[:5]
        d = hand[5] if len(hand) > 5 else None
        try:
            x, y = cat.origin_of(n, float(gx), float(gy), d)
        except (KeyError, ValueError):
            continue
        k = design.get((n, x, y))
        c = crafters[int(i) - 1] if 0 < int(i) <= len(crafters) else None
        if k and c:
            out.append((k, n, x, y, held or "", c[6], c[3], c[5]))
    return out


def _decon(r, surface, force, things, cat=None):
    """Order ``things`` [(name, x, y, d)] at their cells out in batches (each found at its game
    position, ``_game``); -> how many the game took."""
    things = _game_things(codec.default_catalog(cat), things)
    n = 0
    for i in range(0, len(things), DECON_BATCH):
        n += _int(r.lua(link.lua_decon_list(surface, force, things[i:i + DECON_BATCH])))
    return n


def _destroy(r, surface, things, cat=None):
    """Where things are free: destroy ``things`` [(name, x, y, d)] at their cells in batches
    (each found at its game position, ``_game``); -> how many."""
    things = _game_things(codec.default_catalog(cat), things)
    n = 0
    for i in range(0, len(things), DECON_BATCH):
        n += _int(r.lua(link.lua_destroy_list(surface, things[i:i + DECON_BATCH])))
    return n


def rip_points(rep):
    """The cells of what the next apply takes up, from a diff (a ``sense.SenseReport``):
    unowned and other-entity, and the carriers it lays fresh under another net (1.2)."""
    return [(v.x, v.y) for v in rep.verdicts if v.verdict.split()[0] in RIP_VERDICTS
            or (v.renet and v.wrong_items)]


def rip_load(r, surface, force, points, batch=80):
    """``link.lua_rip_load`` over ``points`` (cells: each read at its middle, a game position
    inside the thing standing there) in batches that fit one RCON command (pastes go in
    3000-character chunks for the same reason): the counts summed, the network's numbers from
    the first batch that has them."""
    points = [cells.centre_of(p) for p in points]
    total = {"n": 0, "items": 0}
    for i in range(0, len(points), batch):
        got = json.loads(r.lua(link.lua_rip_load(surface, force, points[i:i + batch])).strip()
                         or "{}")
        total["n"] += int(got.get("n") or 0)
        total["items"] += int(got.get("items") or 0)
        for k in ("robots", "idle", "dist", "speed", "cargo"):
            if got.get(k) is not None and k not in total:
                total[k] = got[k]
    return total


def rip_minutes(load):
    """Robot time to take up a load read by ``link.lua_rip_load``: each structure, and each cargo
    of the items it holds, is a trip to the nearest storage and back, shared by the network's
    construction robots. An estimate: robots also build, charge and queue."""
    n, items = int(load.get("n") or 0), int(load.get("items") or 0)
    if not n:
        return 0.0
    trips = n + math.ceil(items / max(1, int(load.get("cargo") or 1)))  # scan: a count of trips
    dist, speed = float(load.get("dist") or 50.0), float(load.get("speed") or 3.6)
    trip = 2 * max(5.0, dist) / max(0.5, speed)                # scan: seconds a trip takes
    return trips * (trip + 2) / max(1, int(load.get("robots") or 1)) / 60


def moved(rep):
    """How many taken-up structures come back as new ones of the same name (not-placed or ghost)
    in the same diff: the sign of a factory that moved."""
    gone, new = {}, {}
    for v in rep.verdicts:
        head = v.verdict.split()[0]
        if head in RIP_VERDICTS:
            gone[v.name] = gone.get(v.name, 0) + 1
        elif head in ("not-placed", "ghost"):
            new[v.name] = new.get(v.name, 0) + 1
    return sum(min(c, new.get(name, 0)) for name, c in gone.items())


def rip_report(load, moved_n=0):
    """-> (the report line, the taken-up check text or None) for a load from ``link.lua_rip_load``."""
    n, items = int(load.get("n") or 0), int(load.get("items") or 0)
    minutes = rip_minutes(load)
    dist = load.get("dist")
    where = f"storage {dist:.0f} tiles away" if dist is not None else "no storage chest in reach"
    line = (f"rip: the apply takes up {n} structures holding {items} items: about {minutes:.0f} "
            f"min for {int(load.get('robots') or 0)} construction robots ({where}, "
            f"{int(load.get('cargo') or 1)} items a trip)")
    if minutes < RIP_WARN_MIN and n < RIP_WARN_N and moved_n < MOVED_N:
        return line, None
    text = (f"{n} structures holding {items} items come down: about {minutes:.0f} min of robot "
            "time, and builds wait for robots meanwhile. To make it faster, stop what feeds it "
            "first and let it run a few minutes to drain its belts and chests, then build")
    if moved_n >= MOVED_N:
        text += (f". {moved_n} of them come back as new ones of the same name: it looks like a "
                 "factory moved. To join factories, fk merge A,B --into C keeps both where they "
                 "stand")
    return line, text


def _int(text):
    try:
        return int(str(text).strip())
    except ValueError:
        return 0


def _shift(stray, want):
    """The most common step between stray ghosts and design entities of the same name, each at
    its cell."""
    shifts = {}
    for n, x, y in stray:
        for wn, wx, wy in want:
            if wn == n and abs(wx - x) <= 3 and abs(wy - y) <= 3 and (wx, wy) != (x, y):
                shifts[(x - wx, y - wy)] = shifts.get((x - wx, y - wy), 0) + 1
    return max(shifts, key=shifts.get) if shifts else None
