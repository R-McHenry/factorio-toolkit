"""python -m fkcore <command> ...  (each command is one contained tool; only the flow's diff and
apply, look --source world, alerts, stats, chart, read-terrain and the game-link commands below
use the game link, and only with FK_LINK=on)

    check FILE.fk [--module NAME]         netlist checks (report lines, never a gate)
    rates FILE.fk [--unbounded NET,...] [--share appetite|level] [--chain INST,...]
          [--hand N] [--bulk-hand N] [--module NAME]
                                          the nominal rate model and its asserts; n=auto rows
                                          sized first, as the build's size step sizes them;
                                          then the routed rates on FILE.fkp as last laid out
                                          (lanes and inserters: too-thin, WRONG-LANE), when it has
                                          routes. A file that places nothing and defines a sealed
                                          module (rates and check): that module alone, as fk
                                          alone builds it, each open in-port an unlimited supply
                                          and each open out-port a sink (the first line says so);
                                          of several sealed modules the one named like the file,
                                          else --module NAME
    plan ITEM RATE | plan ITEM --machines N [--asm A] [--furnace F] [--mining-productivity L]
         [--recipe ITEM=RECIPE,...] [--raw ITEM,...] [--modules M[|M...]]
         [--beacons N --beacon M]
                                          the other way round: the machines, furnaces and
                                          drills a rate takes, per item of its recipe tree;
                                          modules (at a quality: productivity-module-3@rare)
                                          in every crafter with slots, N beacons around each
    quality ITEM RATE [--to legendary] [--from normal] [--top Q] [--machine M@Q]
            [--modules M] [--final-modules M] [--recycler-modules M] [--once]
                                          the quality calculator: crafters with quality modules,
                                          recyclers on what comes out below --to, per quality,
                                          and the input that RATE of ITEM at --to or above takes
    layout FILE.fk [--render]             expand placed instances into FILE.fkp (the writer
                                          refuses a layout that breaks an invariant)
    compact FILE.fk [MODULE ...] [--write] [--world] [--build FKB --loop N]
                                          squeeze sealed modules round what they hold, re-place
                                          the world, build and keep the best routed round
    explain FILE.fk INST                  one instance as a template and as entities and nets
    explain FILE.fk NET                   one net: its items, its ends, its buffers, and what
                                          limits it (limited "...")
    unfold FILE.fk INST                   INST becomes a Literal; .fk and .fkp rewritten, keys kept
    render FILE.fkp                       ASCII of a factory layout
    build SCRIPT.fkb [--from STEP] [--to STEP]   (STEP:K for the K-th time a step runs)
                                          run the flow; reports in out/, checkpoints out/<step>/
    look GAME_DIR [--source design] [--area X0,Y0,X1,Y1]
                                          the composed surface of a game codebase, as designed
    look GAME_DIR --source world [--area X0,Y0,X1,Y1] [--notify nearby|all|off]
         [--watch ACTION] [--write-marks]
                                          the layout vs the game inside the area: verdicts,
                                          changes here, design and live renders; notify all
                                          pushes the changes to chat and out/inbox.txt
    wait GAME_DIR built [--area X0,Y0,X1,Y1] [--name ENTITY[,...]] [--max 5m] [--poll 10s]
                                          poll the world until the area has no ghosts left (or
                                          the named entity's are gone), or the bound expires:
                                          one line at the end; exit 0 clear, 1 ghosts left,
                                          2 a link error
    sense GAME_DIR CAPTURE.json --area X0,Y0,X1,Y1 [--write-marks]
                                          the layout vs a captured scene inside the area only
    alerts GAME_DIR [--force F]           the game's alert panel: new alerts, reminders (the
                                          surface file's remind), cleared ones; state in
                                          out/alerts.json; pushed to chat when notify is all
    stats GAME_DIR [--items A,B] [--window 5s|1min|10min|1h|10h|50h|250h|1000h] [--fluids]
          [--pollution | --kills | --built | --power [--network ID | --at X,Y]] [--surface S]
          [--series N] [--force F]
                                          production and consumption per item (--fluids: per
                                          fluid) on the surface; --series N adds the window's
                                          graph in N points, oldest first (a free read, never an
                                          alert); 4.3.0: the game's other graphs, pollution
                                          (emitted, absorbed), kills (killed, lost), built
                                          (built, mined) and power (one network's made and used
                                          per entity, or every network's totals), on any surface
    stats GAME_DIR --sample [--now] | --history | --page
                                          the run's history (2.1, fkcore.runstats): --sample
                                          keeps the samples due (the scenario recorder's, or one
                                          RCON read every 5 game minutes) in out/stats/ and the
                                          capital every 10; --history the research, the latest
                                          window and the trend; --page out/stats/index.html
    stock GAME_DIR [--force F]            what the base holds, per item: chests and roboports
                                          apart (a free read, never an alert). A robot in a chest
                                          is idle: the line says how many are where
    chart GAME_DIR [--force F]            the surface's charted chunks: count and bounding box
                                          (a free read, never an alert)
    capital GAME_DIR [--area X0,Y0,X1,Y1] [--brief] [--force F]
                                          working capital: what the base owns, in raw units,
                                          working (machines that ran, robots in the air,
                                          research in use) against idle (stock, machines that
                                          stood, unused research); infrastructure left out
                                          (a free read, never an alert; fkcore.capital)
    material GAME_DIR [FILE.fkp ...] [--against OLD.fkp] [--bill ITEM=N,...] [--stock [--live]]
          [--made [--window W]] [--force F]
                                          what a layout, a stage's difference (FILE against
                                          OLD), a bill or the network's stock is in materials
                                          (iron, copper and steel plates, plastic, stone, coal,
                                          wood) and where each goes, in sentences, beside the
                                          last stock read (--live: read now); --made: the share
                                          of the plates made that went into belts, inserters...
                                          (4.0.16, fkcore.material; a free read)
    capital GAME_DIR --park X0,Y0,X1,Y1 --why TEXT | --unpark N | --weight TECH=W
                                          leave an area out on purpose (always reported), or
                                          weigh a technology (1 counts it fully, 0 not at all)
    split-to-chest GAME_DIR FACTORY NET NAME --at X,Y [--requester --item I [--rate R]]
                                          a chest joins NET as one more endpoint; only NET
                                          is re-routed by the next build

    merge GAME_DIR A,B --into C           two factories become one (source, layout, plots)
    insert GAME_DIR COMPONENT_DIR NAME --into C --at X,Y
                                          a component copied into a factory
    chests-to-net GAME_DIR FACTORY PROVIDER REQUESTER [--net link]
                                          a robot link (two chests) becomes one net
    net-to-chests GAME_DIR FACTORY NET --provider P --requester R
                                          a net becomes a robot link (a full decouple)
    stage GAME_DIR list|horizon|check [N]|next [--apply]|done [N]|rebase|edit N|insert TITLE
                   |drop N|reorder N      the staged plan (2.0): main is what is built, the
                                          plan one commit per stage ahead of it (fkcore.stage)

  with the game link (FK_LINK=on, on the game host):
    measure GAME_DIR --area X0,Y0,X1,Y1 [--seconds 30]
                                          what the machines there make, against the model
    alone GAME_DIR NAME [--surface S] [--from DIR] [--size WxH] [--keep] | NAME --measure SECS
          | NAME --clear | --list         a module built alone on a slot of a surface (3.1;
                                          default lab); then what it really makes there
    clear GAME_DIR AREA [--surface S]       empty an area of a free surface (the lab): all but
                                          characters and resources destroyed, for a clean paste
    standin GAME_DIR NAME supply|feed|ore [--surface S] [ore: --ore R --area A | --copy-ore A
          [--to X,Y] | --clear-ore]       a god-mode stand-in on it, by name: power, stock and
                                          fuel; a source or sink at each open port; ore (free
                                          surfaces only)
    lab GAME_DIR NAME [--from DIR] [--size WxH] [--keep] | NAME --measure S | NAME --clear | --list
                                          the lab alias: alone --surface lab, then the stand-ins
                                          supply and feed
    map GAME_DIR save NAME | saves | load NAME | restart | pause | resume
                                          the live map: saved, loaded (the server restarted on
                                          it), started over, paused (fkcore.mapctl; the host)
    sim GAME_DIR start [NAME] | stop | status | kickoff [NAME] | save NAME | load NAME | saves | speed X |
         run N | until T | place FILE @X,Y | paste FILE @X,Y [as NAME] [on SURFACE] [over] |
         remove AREA | decon AREA |
         play SCRIPT | env      the speedrun planner: the run's own map on this machine, paused
                                          between actions (fkcore.sim)
    sim GAME_DIR game CMD ARGS...         any game command below or above (lab, alone, standin,
                                          measure, lua, tech, research, recipes, stock, look,
                                          request, robots, stats, ...) on the planner: its link,
                                          GAME_DIR as the command's, the command's own output and
                                          exit code; a relative --file is read from GAME_DIR (else
                                          from where you stand). While a play runs, reads and lua
                                          go through and what changes the game waits
    lab GAME_DIR NAME --copy-ore X0,Y0,X1,Y1 [--to X,Y] | --ore R --area X0,Y0,X1,Y1
         [--amount N] | --clear-ore       ore on NAME's slot: the world's, copied, or made
    fresh GAME_DIR --area X0,Y0,X1,Y1     belts there that carry items their net doesn't are
                                          taken up by robots; the next build lays them fresh
    adopt GAME_DIR X,Y[;X,Y...] --into FACTORY/NET
                                          carriers placed by hand become part of a net's route
    chat GAME_DIR [--all]                 the chat lines since the last read (--all: the journal)
    say TEXT...                           one line in the game chat, as [agent]
    poll GAME_DIR                         what every agent command ends with: the game's alerts
                                          (new, reminders, cleared; grouped), new chat lines and
                                          the research state (loud when nothing researches)
    dnp FILE.fk NAME[,NAME] [--off]       do not populate: laid out and routed, not built
    decon GAME_DIR --area X0,Y0,X1,Y1 [--name ENTITY[,...]] [--cancel]
                                          the deconstruction planner: robots take it up
    request GAME_DIR X,Y|KEY ITEM N [--name ENTITY] [--inventory NAME]
                                          an item request: robots bring N of ITEM from the
                                          network to the entity that stands there (a proxy)
    capture GAME_DIR slot NAME [--surface S] | lab NAME | world X0,Y0,X1,Y1 | design [FACTORY/]INST
            [--to FILE]                   something built (a slot of a module alone, an area of the game or
                                          the planner, a laid-out instance) as a Literal file:
                                          Literal<file=...> anywhere, a module included
    lua GAME_DIR CODE | --file F          run a Lua chunk in the game (RCON); its rcon.print is the
                                          reply. For reading and investigating; the link refuses
                                          Lua that registers handlers or commands (unjoinable saves)
    research GAME_DIR [TECH...] [--first] queue research, each after its unfinished prerequisites;
                                          --first: at the front of the queue; without a name, what
                                          can be researched now and its cost (a free read)
    tech GAME_DIR NAME...                 a technology, or what unlocks a recipe or item: cost or
                                          trigger, prerequisites (a free read)
    recipes GAME_DIR [NAME...] [--enabled]
                                          the locked recipes (or the enabled ones) and what
                                          unlocks each (a free read)
    read-terrain GAME_DIR --surface S --area X0,Y0,X1,Y1 [--name map] [--replace] [--entities]
                                          a free read of the bare world (ore, water, cliffs;
                                          trees and rocks counted) into GAME_DIR/<name>.terrain.json;
                                          --entities (3.1): what stands there and the design
                                          does not own becomes blocked tiles too, so the design
                                          routes round it (only when asked; the file says when);
                                          it also records every roboport on the surface, and
                                          floorplan judges robot reach against them offline
    robots GAME_DIR [--area X0,Y0,X1,Y1] [--force F]
                                          3.1: the roboports that stand against the design's
                                          logistic chests: covered chests, redundant roboports,
                                          and how few would do (a free read, changes nothing)
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import math
import os
import re
import sys
import time

from . import compose, expand, fkp, flow, plan, rates
from . import size as sizemod
from . import surface as surfacemod
from .catalog import Catalog
from .elaborate import ElabError, elaborate_file
from .lang import FkSyntaxError


def _fkp_path(path):
    return os.path.splitext(path)[0] + ".fkp"


def _flat(path, layout=None):
    """The file's netlist; its n=auto rows sized as the build's size step sizes them (with the
    surface file beside it, when that places it), the Sizing on ``flat._sizing``."""
    from . import avail as availmod
    availmod.use(os.path.dirname(os.path.abspath(path)))     # inserter=any chooses from out/
    if layout is None and os.path.exists(_fkp_path(path)):
        layout = fkp.load(_fkp_path(path))
    cat = Catalog.load()
    try:
        flat = elaborate_file(path, cat, layout=layout)
        if sizemod.has_auto(flat):
            flat, sz, note = sizemod.size_file(path, cat, layout)
            flat._sizing = (sz, note)
        return flat
    except (FkSyntaxError, ElabError, OSError, surfacemod.SurfaceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(2)


def _area(text):
    if not text:
        return None
    parts = [int(v) for v in text.split(",")]
    if len(parts) != 4 or parts[2] <= parts[0] or parts[3] <= parts[1]:
        raise SystemExit(f"error: an area is X0,Y0,X1,Y1 with X1 > X0 and Y1 > Y0, got {text}")
    return tuple(parts)


def _game_link(what):
    """The game link, or None after saying why (it is used only with FK_LINK=on)."""
    from . import link
    r, why = link.open_from_env()
    if r is None:
        print(f"{what}: skipped, no game link ({why})")
    return r


def _catalog(a):
    """fk catalog learn|show|forget (3.0, fkcore.learn): the run's learned overlay."""
    from . import learn, learned
    path = learned.path() or os.path.join(os.path.abspath(a.game), learned.NAME)
    if a.verb == "show":
        print("\n".join(learn.show(a.names[0] if a.names else None, learned.path())))
        return 0
    if a.verb == "forget":
        if len(a.names) != 1:
            raise SystemExit("error: fk catalog forget NAME")
        print("\n".join(learn.forget(a.names[0], path)))
        return 0
    if not (a.names or a.mod or a.all_mods):
        raise SystemExit("error: fk catalog learn NAME... | --mod MOD | --all-mods")
    how = "fk catalog learn " + (" ".join(a.names) or (f"--mod {a.mod}" if a.mod else "--all-mods"))

    def body(r):
        ov, lines = learn.learn(r, a.names, a.mod, a.all_mods, how=how)
        if ov and not a.dry:
            lines.append(f"wrote {learn.write(ov, path)}: every design step plans with it now")
        return lines
    return _world(a, None, "catalog learn", body)


def _world(a, cat, what, body):
    """Run ``body(r)`` -> lines with the game link open; errors are one line, never a trace."""
    from . import link, look
    r = _game_link(what)
    if r is None:
        return 2
    try:
        with r:
            lines = body(r)
    except (look.LookError, surfacemod.SurfaceError, link.LinkError, OSError) as exc:
        print(f"error: {what}: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print("\n".join(lines))
    return 0


#: PLAN-FOOTPRINT wave 2: look layers that are footprints: --layers terrain / frames
_FP_LAYERS = {"frames": ("frame:*", "hull:*")}     # exp10: terrain is one panel of its own


def _view(a, cat=None):
    """The look's vision.View from --zoom, --layers, --image and (PLAN-FOOTPRINT wave 2) --fp;
    exits with the reason. ``--layers terrain`` and ``frames`` are footprints (``_FP_LAYERS``)."""
    from . import vision
    names = [n.strip() for n in (a.layers or "").split(",") if n.strip()]
    exprs = list(getattr(a, "fp", None) or [])
    for n in [n for n in names if n in _FP_LAYERS]:
        exprs += list(_FP_LAYERS[n])
    terrain = ()
    if "terrain" in names:
        from . import footprint as fpmod
        try:
            terrain = vision.terrain_parts(fpmod.Sources(a.game, cat).terrain)
        except fpmod.FootprintError as exc:
            raise SystemExit(f"error: look --layers terrain: {exc}") from None
    names = [n for n in names if n not in _FP_LAYERS and n != "terrain"]
    try:
        layers = vision.parse_layers(",".join(names))
    except ValueError as exc:
        raise SystemExit(f"error: look --layers: {exc} (or terrain, frames: footprints)")
    fps = []
    if exprs:
        from . import footprint as fpmod
        src = fpmod.Sources(a.game, cat)
        for expr in exprs:
            if fpmod.has_live(expr):
                raise SystemExit(f"error: look --fp {expr}: a look draws no live footprint; "
                                 "fk fp ... --save NAME on the host, then look --fp NAME")
            try:
                f = fpmod.evaluate(expr, src)
            except fpmod.FootprintError as exc:
                raise SystemExit(f"error: look --fp {expr}: {exc}") from None
            fps.append((expr, frozenset(f.tiles())))
    return vision.View(a.zoom, layers, a.image, tuple(fps), terrain)


def _area_or_placement(game, text, surface=None):
    """3.1: ``X0,Y0,X1,Y1`` -> (area, None, None); a placement id -> (its area, its head line,
    its record). The record says which surface it stands on (3.1.1: a placement on another
    surface than the game's own, the lab's say, is read there)."""
    from . import placements
    if not text:
        return None, None, None
    if placements.is_area(text):
        return _area(text), None, None
    try:
        rec, area = placements.resolve(game, text, surface)
    except (KeyError, ValueError) as exc:
        raise SystemExit(f"error: {str(exc).strip(chr(34)).strip(chr(39))}") from None
    return area, placements.head(rec), rec


def _scope(game, cat, surface=None, rec=None):
    """(surface file, composed design) a world command judges against (3.1.1). The game's own
    surface and design, unless ``rec`` (a placement) or ``surface`` names another surface: then
    the surface file is the game's with that name and force, and the design is empty (nothing
    of the game codebase is designed there; what stands is judged by the placements alone)."""
    sf, _surface_lay, _lay_path, s = _composed(game, cat)
    want = rec.surface if rec is not None else surface
    if want and want != sf.name:
        force, _name = _surface_force(game, want)
        sf = dataclasses.replace(sf, name=want, force=force)
        s = compose.Surface(name=want)
    return sf, s


def _surface_force(game, surface=None, force=None):
    """(force, surface) of a command: the run's own, or ``surface`` (its game/<surface>.surface
    names the force; the lab's is ``lab``), ``force`` given wins."""
    from . import alone
    got_force, got_surface = _force_surface(game)
    if surface and surface != got_surface:
        got_surface = surface
        path = os.path.join(game, f"{surface}.surface")
        if os.path.exists(path):
            got_force = surfacemod.load(path, derive=False).force_name
        elif surface == alone.LAB:
            got_force = "lab"
    return force or got_force, got_surface


def _is_free(game, surface):
    from . import alone
    path = os.path.join(game, f"{surface}.surface")
    if os.path.exists(path):
        return surfacemod.load(path, derive=False).free
    return surface == alone.LAB


def _look_world(a, cat):
    from . import look
    area, head, rec = _area_or_placement(a.game, a.area)
    view = _view(a, cat)
    surface = rec.surface if rec is not None else getattr(a, "surface", None)
    force = _surface_force(a.game, surface)[0] if surface else None
    return _world(a, cat, "look --source world", lambda r: ([head] if head else []) + look.run(
        r, a.game, cat, area, a.notify, a.watch, a.write_marks, view=view, surface=surface,
        force=force).lines())


def _paste(a, cat):
    """fk paste FILE --at X,Y [--rot R] [--as NAME] (3.1, fkcore.placements): a captured Literal
    file or a blueprint string pasted as ghosts with its origin (the file's 0,0) at X,Y, turned R
    quarter turns about it, and recorded as a placement."""
    from . import apply as applymod, literal, own as ownmod, placements
    file = a.file if os.path.isabs(a.file) else os.path.join(a.game, a.file)
    if not os.path.exists(file):
        print(f"error: paste: no file {a.file}", file=sys.stderr)
        return 2
    try:
        if a.at:
            x, y = (int(v) for v in a.at.split(","))
        else:
            from . import hand as handmod
            x, y = handmod.file_at(file) or (None, None)
            if x is None:
                raise ValueError
    except ValueError:
        print("error: paste: --at X,Y (whole tiles; only a hand file with an `at X,Y` line "
              "says it itself)", file=sys.stderr)
        return 2
    rot = int(a.rot or 0) % 4
    force, surface = _surface_force(a.game, a.surface, a.force_name)
    stem = a.as_name or re.sub(r"\.(json|bp|txt)$", "", os.path.basename(a.file), flags=re.I)
    stem = re.sub(r"[^A-Za-z0-9_.-]+", "-", stem).strip("-") or "paste"
    try:
        rows = placements.paste_rows(file, stem, cat, (x, y), rot)
    except literal.LiteralError as exc:
        print(f"error: paste: {exc}", file=sys.stderr)
        return 2
    rel = os.path.relpath(file, a.game).replace(os.sep, "/") if not os.path.isabs(a.file) else a.file
    free = _is_free(a.game, surface)
    box = applymod.scope_area(rows, cat, margin=0)
    # the record's area spans the origin too: a paste at the same origin is the rebuild
    area = (min(x, box[0]), min(y, box[1]), max(x + 1, box[2]), max(y + 1, box[3]))
    recs = placements.load(a.game, surface)
    pid = a.as_name or placements.unique_id(recs, stem, stem, (x, y))
    others = {k: rec for k, rec in recs.items() if k != pid}

    def body(r):
        # 68-paste P3: the paste runs on the engine a build runs on (fkcore.paste classifies,
        # apply carries it out), with this placement's rows as its own
        own = ownmod.load(a.game, surface) or {}
        rep, own = applymod.paste_at(r, surface, pid, rows, cat, area, free=free, force=force,
                                     own=own, placements=list(others.values()),
                                     over_foreign=getattr(a, "over_foreign", False),
                                     label=f"fk paste {stem}")
        ownmod.save(a.game, surface, own)
        if rep.stock is not None:
            from . import material
            material.save_stock(a.game, rep.stock, f"fk paste {stem}")
        rec = placements.Record(pid, surface, stem, None, placements.rows_key(rows, (x, y)),
                                [x, y], rot, list(area), rep.tick, f"fk paste {rel}", "paste", rel,
                                len(rows))
        placements.put_all(a.game, surface, [rec])
        out = [f"paste {rel}: {len(rows)} entities on {surface} (force {force}), origin {x},{y}"
               + (f" rot {rot}" if rot else "") + f", {rep.pasted} placed by the game"
               + (f", {rep.revived} revived (free surface)" if free else
                  ("; robots build them" if rep.pasted else "")),
               f"  {placements.head(rec)}"]
        out += rep.lines()[1:]
        out.append(f"  fk look {pid} / fk diff {pid} judge its area; fk capture --from {pid} "
                   "--into FILE writes it as source again, anchored where it stands")
        return out
    return _world(a, cat, "paste", body)


def _own(a, cat):
    """fk own AREA [--surface S] (68-paste P4): what stands built in AREA becomes the toolkit's
    (``fkcore.own.take``): nothing is written into the source; the next build decides it as its
    own: an identical design row mates, the same group is upgraded, another size is replaced,
    and what the design doesn't have is taken up. The plain form of ``fk register``."""
    from . import link, own as ownmod, scene
    area = _area(a.area)
    force, surface = _surface_force(a.game, a.surface)

    def body(r):
        live = scene.from_capture(link.snapshot(r, surface, area, "own"))
        record = ownmod.load(a.game, surface) or {}
        record, added, had = ownmod.take(record, surface, live["things"], area)
        ownmod.save(a.game, surface, record)
        names = {}
        for row in added:
            names[row.name] = names.get(row.name, 0) + 1
        what = ", ".join(f"{n} {k}" for k, n in sorted(names.items(), key=lambda kv: -kv[1]))
        return [f"own {a.area} on {surface}: {len(added)} standing entities are the toolkit's "
                f"now" + (f" ({what})" if what else "") + (f", {had} already were" if had else ""),
                "  the next build mates the ones the design has as they stand, upgrades or "
                "replaces the ones of a row's group, and takes up the rest (fk diff shows which)"]
    return _world(a, cat, "own", body)


def _register(a, cat):
    """fk register AREA MODULE[/INSTANCE] | AREA --as NAME (3.1): what stands in AREA is that
    artifact (built by hand, Lua or an older toolkit): a placement is recorded, and the
    differences against the design are reported (the diff's report). For a factory placed on
    the surface the standing entities become the toolkit's own (``fkcore.own``), so the next
    build converges them."""
    from . import link, own as ownmod, placements, scene, sense
    area = _area(a.area)
    if not a.what and not a.as_name:
        print("error: register AREA MODULE[/INSTANCE], or register AREA --as NAME", file=sys.stderr)
        return 2
    sf, s = _scope(a.game, cat, getattr(a, "surface", None))
    module, _, inst = (a.what or "").partition("/")
    place = None
    if a.as_name:
        pid, module = a.as_name, a.as_name
    else:
        place = sf.places.get(inst or module) \
            or next((p for p in sf.places.values() if p.module == module), None)
        pid = inst or (place.factory if place is not None else module)
        if place is not None:
            module = place.module

    def inside(t):
        return any(area[0] <= tx < area[2] and area[1] <= ty < area[3] for tx, ty in t["tiles"])

    def body(r):
        live = scene.from_capture(link.snapshot(r, sf.name, area, "register"))
        things = [t for t in live["things"] if t["force"] not in ("enemy", "neutral")
                  and inside(t) and not t["ghost"]]
        own = ownmod.load(a.game, sf.name) or {}
        others = [rec for rec in placements.explaining(placements.load(a.game, sf.name), s)
                  if rec.id != pid]
        lines = []
        if place is not None:
            # the standing entities are the factory's: the design's where they match it, the
            # rest under <factory>/registered; the next build lays the differences fresh
            rep = sense.sense(s, live, cat, list(area), sf, own=own, placements=others)
            design = ownmod.rows_of(s)
            matched = {ownmod.at(v.name, v.x, v.y) for v in rep.verdicts
                       if v.verdict in ("ok", "settings-changed")}
            n, k = 0, 0
            for t in things:
                key = ownmod.at(t["name"], t["x"], t["y"])
                if key in own:
                    continue
                if key in matched and key in design:
                    own[key] = design[key]
                else:
                    own[key] = ownmod.Row(f"{sf.name}:{pid}/registered/{t['name']}{k}", t["name"],
                                          t["x"], t["y"], t["direction"], None, None)
                    k += 1
                n += 1
            ownmod.save(a.game, sf.name, own)
            lines.append(f"  own: {n} standing entities are the toolkit's own under {pid} now "
                         f"({k} of them not where the design has them: the next build of {pid} "
                         "takes them up or swaps them, as any difference)")
        rows = [{"name": t["name"], "x": t["x"], "y": t["y"], "direction": t["direction"]}
                for t in things]
        origin = [place.x, place.y] if place is not None else [area[0], area[1]]
        rec = placements.Record(pid, sf.name, module, (inst or place.factory) if place is not None
                                else None, placements.rows_key(rows, origin), origin,
                                int(place.rot) if place is not None else 0, list(area),
                                live.get("tick"), f"fk register {a.area} {a.what or a.as_name}",
                                "register", None, len(things))
        placements.put_all(a.game, sf.name, [rec])
        head = [f"register {a.area} as {pid}: {len(things)} entities stand there, recorded as "
                f"{module}" + (" (a factory of this surface)" if place is not None else
                               " (no factory of this surface places it: a placement only)"),
                f"  {placements.head(rec)}"]
        # a --as placement explains its own entities (placed), a factory's are judged against it
        rep = sense.sense(s, live, cat, list(area), sf, own=ownmod.load(a.game, sf.name),
                          placements=others if place is not None else others + [rec])
        lines = head + lines + ["differences against the design (as fk diff says them):"] \
            + [f"  {ln}" for ln in rep.lines()]
        bad = sense.conflicts(rep)
        if bad:
            lines.append(f"  mismatch: {len(bad)} design tiles something else stands on; the apply "
                         "refuses them:")
            lines += [f"    {c.line()}" for c in bad]
        return lines
    return _world(a, cat, "register", body)


def _diff_cmd(a, cat):
    """fk diff PLACEMENT_ID|AREA (3.1): the diff of the game codebase's design over that area,
    headed by the placement (its module and origin). Cheap: the area is already there."""
    from . import apply as applymod, look, own as ownmod, placements, sense
    area, head, rec = _area_or_placement(a.game, a.what)
    if area is None:
        print("error: diff PLACEMENT_ID | X0,Y0,X1,Y1", file=sys.stderr)
        return 2
    sf, s = _scope(a.game, cat, getattr(a, "surface", None), rec)

    def body(r):
        items, notes = look.net_items(a.game, sf, cat)
        recs = placements.explaining(placements.load(a.game, sf.name), s)
        rep = applymod.diff(r, s, cat, area, sf, items, own=ownmod.load(a.game, sf.name),
                            force=sf.force_name, placements=recs)
        lines = ([head] if head else []) + rep.lines()
        bad = sense.conflicts(rep)
        if bad:
            lines.append(f"mismatch: {len(bad)} design tiles have something standing on them the "
                         "toolkit did not paste; the apply refuses them and pastes the rest:")
            lines += [f"  {c.line()}" for c in bad]
        hand = sense.hand_edits(rep)
        if hand:
            lines.append(f"hand: {len(hand)} hand edits the apply would replace, remove or set back:")
            lines += [f"  {ln}" for ln in hand]
        lines += [f"note: {n}" for n in notes]
        return lines
    return _world(a, cat, "diff", body)


def _placements_cmd(a):
    """fk placements (3.1): the registry, every surface of the game."""
    from . import placements
    folder = os.path.dirname(placements.path(a.game, "x"))      # FK_RECORDS on the planner
    names = sorted(f[:-5] for f in os.listdir(folder) if f.endswith(".json")) \
        if os.path.isdir(folder) else []
    if not names:
        print("\n".join(placements.lines({})))
        return 0
    for name in names:
        print("\n".join(placements.lines(placements.load(a.game, name))).replace(
            "placements:", f"placements on {name}:", 1))
    return 0


def _alerts(a, cat):
    from . import alerts
    return _world(a, cat, "alerts", lambda r: alerts.check(r, a.game, a.force).report())


def _free_read(a, cat):
    from . import freereads
    try:
        sf = surfacemod.load_game(a.game)
    except (surfacemod.SurfaceError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    force = a.force or sf.force_name
    if a.cmd == "stats" and (a.sample or a.history or a.page):
        return _run_stats(a, cat, force, sf.name)
    if a.cmd == "chart":
        return _world(a, cat, "chart", lambda r: freereads.chart_lines(
            freereads.chart(r, force, sf.name)))
    if a.cmd == "stock":
        return _world(a, cat, "stock", lambda r: freereads.stock_lines(
            freereads.stock(r, force, sf.name)))
    if a.window not in freereads.WINDOWS:
        print(f"error: --window is one of {', '.join(freereads.WINDOWS)}", file=sys.stderr)
        return 2
    items = [i for i in (a.items or "").split(",") if i] or None
    picked = [s for s in ("fluids", "pollution", "kills", "built", "power") if getattr(a, s)]
    if len(picked) > 1:
        print(f"error: one graph at a time: {', '.join('--' + s for s in picked)}", file=sys.stderr)
        return 2
    source = {"fluids": "fluid"}.get(picked[0], picked[0]) if picked else "item"
    if a.series and not items and source in ("item", "fluid"):
        print("error: --series needs --items (the graph is per item)", file=sys.stderr)
        return 2
    if (a.network is not None or a.at) and source != "power":
        print("error: --network and --at pick an electric network: they go with --power",
              file=sys.stderr)
        return 2
    if a.network is not None and a.at:
        print("error: --network or --at, not both", file=sys.stderr)
        return 2
    at = _point(a.at) if a.at else None
    if a.at and at is None:
        print(f"error: --at is X,Y, got {a.at!r}", file=sys.stderr)
        return 2
    surface = a.surface or sf.name
    return _world(a, cat, "stats", lambda r: freereads.stats_lines(
        freereads.stats(r, force, surface, items, a.window, False, a.series, source, a.network,
                        at)))


def _point(text):
    try:
        x, y = (float(v) for v in text.split(","))
    except ValueError:
        return None
    return x, y


def _run_stats(a, cat, force, surface):
    """``stats --sample | --history | --page``: the run's history (fkcore.runstats, 2.1). Only
    the sample reads the game; the history and the page read out/stats."""
    from . import runstats
    code = 0
    if a.sample:
        code = _world(a, cat, "stats --sample", lambda r: runstats.sample(
            r, a.game, cat, force, surface, now=a.now))
    if a.history:
        print("\n".join(runstats.history_lines(a.game)))
    if a.page:
        print(f"stats page: {os.path.abspath(runstats.write_page(a.game))}")
    return code


def _bill_arg(text):
    out = {}
    for part in (text or "").split(","):
        part = part.strip()
        if not part:
            continue
        item, _eq, n = part.partition("=")
        out[item.strip()] = out.get(item.strip(), 0) + int(float(n or 1))
    return out


def _material(a, cat):
    """``material`` (4.0.16, fkcore.material): a bill in materials and where they go, beside
    the stock; the network's stock in materials; the share of the plates made."""
    from . import material
    out, bills = [], []
    try:
        for path in a.files:
            full = path if os.path.isabs(path) else os.path.join(a.game, path)
            built, dnp = material.layout_bill(cat, full)
            if a.against:
                old = a.against if os.path.isabs(a.against) else os.path.join(a.game, a.against)
                new_l, old_l = fkp.load(full), fkp.load(old)
                added, dnp_a, kept = material.added_bill(cat, list(new_l.entities.values()),
                                                         list(old_l.entities.values()))
                gone, _gd, _k = material.added_bill(cat, list(old_l.entities.values()),
                                                    list(new_l.entities.values()))
                head = (f"material {os.path.basename(full)} against {os.path.basename(old)}: "
                        f"{material.num(sum(added.values()))} entities new, {material.num(kept)} "
                        f"stand in both, {material.num(sum(gone.values()))} only in the old one")
                bills.append((head, added, "what the new stage adds", True))
                if gone:
                    bills.append((f"  taken up (only in {os.path.basename(old)}): "
                                  f"{material.num(sum(gone.values()))} entities, their items back "
                                  "to the network", gone,
                                  "what the old stage had that the new one drops", False))
            else:
                head = (f"material {os.path.basename(full)}: {material.num(sum(built.values()))} "
                        f"entities to build in {len(built)} kinds"
                        + (f", {sum(dnp.values())} dnp (never built) apart" if dnp else ""))
                bills.append((head, built, "this layout", True))
    except (OSError, fkp.FkpError, ValueError) as exc:
        print(f"error: material: {exc}", file=sys.stderr)
        return 2
    if a.bill:
        try:
            got = _bill_arg(a.bill)
        except ValueError:
            print("error: material --bill ITEM=N,ITEM=N", file=sys.stderr)
            return 2
        bills.append((f"material of the bill: {material.num(sum(got.values()))} items in "
                      f"{len(got)} kinds", got, "this bill", True))
    live = bool(a.live or a.made)
    st = None if live else material.last_stock(a.game)

    def say(st, made=None, when=""):
        lines = []
        for head, bill, what, against in bills:
            bd = material.breakdown(cat, bill)
            lines.append(head)
            if not bill:
                continue
            lines.append(f"  {material.share_text(bd, what, top=6, detail=3)}")
            lines.append("  by material: " + ", ".join(
                f"{m} {material.num(bd.totals[m])}" for m in bd.main() if bd.totals[m] >= 0.5))
            lines.append("  by group: " + ", ".join(
                f"{g} {material.num(n)}" for g, n in sorted(bd.count.items(),
                                                         key=lambda kv: (-kv[1], kv[0]))))
            lines.append(f"  {material.bill_text(bill, st if against else None, most=40)}")
            if against:
                lines.append(f"  against {st.where() if st is not None else 'no stock read'}: "
                             f"{material.short_text(bill, st)}")
        if a.stock or (not bills and not a.made):
            if st is None:
                lines.append("stock: unread (no out/stock.json yet: a paste, a build with the game "
                             "link, or fk material --stock --live writes it)")
            else:
                bd = material.breakdown(cat, st.items)
                lines.append(f"stock: {material.num(sum(st.items.values()))} items in "
                             f"{len(st.items)} kinds, {st.where()}"
                             + (" (only the items a build read)" if st.partial else ""))
                lines.append("  " + material.stock_share_text(bd, "the network holds", top=5,
                                                              detail=3))
        if made is not None:
            got = material.made_text(cat, made, when, top=6)
            lines += got or ["made: no iron or copper plates made yet"]
        return lines

    if not live:
        print("\n".join(say(st)))
        return 0
    force, surface = _surface_force(a.game, None, a.force)

    def body(r):
        from . import freereads
        got = material.read_network(r, force, surface)
        material.save_stock(a.game, got, "fk material --live")
        made, when = None, ""
        if a.made:
            rd = freereads.stats(r, force, surface, None, a.window or "1min")
            made = {row["name"]: float(row.get("made_total") or 0) for row in rd.items
                    if not row.get("unknown")}
            from .sim import hm
            when = hm(rd.tick)
        return say(got, made, when)
    return _world(a, cat, "material", body)


def _capital(a, cat):
    """``capital``: the working capital read (fkcore.capital), or a change to what is parked."""
    from . import capital
    store = capital.Store(a.game, _area(a.area) if a.area else None)
    cfg = store.config
    if a.park or a.unpark or a.weight:
        if a.park:
            if not a.why:
                print("error: capital --park: say why with --why", file=sys.stderr)
                return 2
            cfg["parked"].append({"area": list(_area(a.park)), "why": a.why})
            print(f"parked {len(cfg['parked'])}: {a.park} ({a.why}): left out of the working "
                  "capital, and reported as parked")
        if a.unpark:
            if not 1 <= a.unpark <= len(cfg["parked"]):
                print(f"error: capital --unpark: {len(cfg['parked'])} areas are parked",
                      file=sys.stderr)
                return 2
            p = cfg["parked"].pop(a.unpark - 1)
            print(f"unparked {a.unpark}: {p.get('area')} ({p.get('why')}): counted again")
        if a.weight:
            tech, _, w = a.weight.partition("=")
            try:
                cfg["weights"][tech] = float(w)
            except ValueError:
                print("error: capital --weight TECH=W, W a number", file=sys.stderr)
                return 2
            print(f"weight {tech} = {float(w):g}")
        store.save_config(cfg)
        return 0
    try:
        sf = surfacemod.load_game(a.game)
    except (surfacemod.SurfaceError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    force = a.force or sf.force_name
    return _world(a, cat, "capital", lambda r: capital.run(
        r, a.game, cat, force, sf.name, _area(a.area) if a.area else None, a.brief))


def _fp(a, cat):
    """fk fp EXPR (PLAN-FOOTPRINT, fkcore.footprint): the footprint an expression names, its
    summary line, a text picture, and --image / --save. An expression with a live atom runs with
    the game link."""
    from . import footprint as fpmod
    area = _area(a.area) if a.area else None
    exprs = [a.expr] + list(a.more)
    name = None
    if a.remake:
        try:
            _f, d = fpmod.load(fpmod.path_for(a.game, a.remake))
        except fpmod.FootprintError as exc:
            print(f"error: fp: {exc}", file=sys.stderr)
            return 2
        if not d.get("made"):
            print(f"error: fp --remake {a.remake}: the file says no expression (made)",
                  file=sys.stderr)
            return 2
        exprs, name = [d["made"]], a.remake
        a.save = a.save or a.remake
    exprs = [e for e in exprs if e]
    if not exprs:
        print("error: fp: an expression, or --remake NAME", file=sys.stderr)
        return 2
    if len(exprs) > len(fpmod.PALETTE):
        print(f"error: fp: at most {len(fpmod.PALETTE)} footprints at once", file=sys.stderr)
        return 2

    def body(rcon):
        src = fpmod.Sources(a.game, cat, area=area, rcon=rcon)
        layers = [(e, fpmod.evaluate(e, src)) for e in exprs]
        out = [fpmod.summary(e, f) for e, f in layers]
        boxes = [f.box for _e, f in layers if f.box]
        if area is not None:
            box = area
        elif boxes:
            box = (min(b[0] for b in boxes) - 2, min(b[1] for b in boxes) - 2,
                   max(b[2] for b in boxes) + 2, max(b[3] for b in boxes) + 2)
        else:
            box = None
        if box is not None and not a.quiet:
            zoom = a.zoom or fpmod.auto_zoom(box)
            out.append(f"zoom {zoom}: " + ("# full cell, + part, . none" if len(layers) == 1
                                           else "1..%d the footprints, * where they meet, "
                                                ". none" % len(layers)))
            out += fpmod.render_text(layers, box, zoom)
        if a.image is not None and box is not None:
            design = terrain = None
            if a.over in ("design", "both"):
                try:
                    design = fpmod.evaluate("design", fpmod.Sources(
                        a.game, cat, area=box, surface_file=src._sf, composed=src._s,
                        layouts=src._lays))
                except fpmod.FootprintError:
                    design = None
            if a.over in ("terrain", "both"):
                try:
                    tsrc = fpmod.Sources(a.game, cat, area=box, surface_file=src._sf)
                    terrain = {k: fpmod.evaluate(k, tsrc) for k in ("ore", "water", "cliffs")}
                except fpmod.FootprintError as exc:
                    out.append(f"--over terrain: {exc}")
            stem = re.sub(r"[^A-Za-z0-9_.-]+", "_", name or a.save or exprs[0])[:60].strip("_")
            path = a.image or os.path.join(a.game, "out", f"fp-{stem or 'footprint'}.png")
            got, px = fpmod.render_png(path, layers, box, design=design, terrain=terrain,
                                       title=f"fk fp {box[0]},{box[1]},{box[2]},{box[3]}")
            out.append(f"image: {got} ({px} px a tile)")
        if a.save:
            if len(layers) > 1:
                out.append("--save: one footprint at a time (the first is saved)")
            path = fpmod.path_for(a.game, a.save)
            sname = os.path.basename(path).split(".fp.json")[0]
            surf = src._sf.name if src._sf is not None else None
            fpmod.save(layers[0][1], path, name=sname, surface=surf, made=layers[0][0])
            out.append(f"saved {path} ({layers[0][1].area} tiles; route --avoid {sname} or "
                       f"--within {sname})")
        out += [f"note: {n}" for n in dict.fromkeys(src.notes)]
        if src.used:
            out.append("read: " + ", ".join(sorted(src.used)))
        return out

    try:
        live = any(fpmod.has_live(e) for e in exprs)
    except fpmod.FootprintError as exc:
        print(f"error: fp: {exc}", file=sys.stderr)
        return 2
    try:
        if live:
            return _world(a, cat, "fp", body)
        print("\n".join(body(None)))
    except fpmod.FootprintError as exc:
        print(f"error: fp: {exc}", file=sys.stderr)
        return 2
    return 0


def _look(a, cat):
    if a.source == "world":
        return _look_world(a, cat)
    from . import look
    try:
        sf, _lay, _path, s = look.composed(a.game, cat)
    except surfacemod.SurfaceError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    box, head, _rec = _area_or_placement(a.game, a.area, sf.name)
    if head:
        print(head)
    view = _view(a, cat)
    if not view.plain:
        from . import scene, vision
        box = box or look.default_area(s, cat)
        if box is None:
            print("error: nothing is designed on this surface", file=sys.stderr)
            return 2
        if view.image == "":
            view = vision.View(view.zoom, view.layers, look.image_path(a.game, box, view.zoom))
        tags = vision.design_tags(a.game, sf, s)
        lines, _img = vision.compose_view(view, vision.Frame(box, view.zoom), cat,
                                          scene.design_scene(s, cat, list(box)), plots=tags[0],
                                          tags=tags, title=f"look {sf.name} --source design")
        print(f"look {sf.name} --source design: {len(s.plots)} plots, {len(s.entities)} "
              f"entities, {len(s.problems)} invariant problems; zoom {view.zoom}")
        print("\n".join(lines))
        return 0
    print(f"look {sf.name} --source design: {len(s.plots)} plots, {len(s.entities)} entities, "
          f"{len(s.problems)} invariant problems (. plot, : claim, ! mark, blank sanctioned)")
    print(compose.render(s, cat, box))
    return 0


def _wait(a, cat):
    """``wait built``: a bounded wait for the ghosts in an area (fkcore.wait), through the link.
    The area is the design's, as a look without one, unless given; one line at the end. Then
    (2.1) the wire pass (``fkcore.wires``): a pole robots built joined itself to its neighbours,
    so the wires are set as the design has them, with a count line when any changed."""
    from . import apply as applymod, link, look, wait as waitmod, wires as wiresmod
    try:
        max_s = waitmod.parse_duration(a.max)
        poll_s = waitmod.parse_duration(a.poll)
    except ValueError as exc:
        print(f"error: wait built: {exc}", file=sys.stderr)
        return 2
    if max_s < 0 or poll_s <= 0:
        print("error: wait built: --max is 0 or more and --poll is more than 0 (90s, 5m, 1h)",
              file=sys.stderr)
        return 2
    try:
        sf, _surface_lay, _lay_path, s = look.composed(a.game, cat)
    except (surfacemod.SurfaceError, OSError) as exc:
        print(f"error: wait built: {exc}", file=sys.stderr)
        return 2
    try:
        area = _area(a.area) if a.area else look.default_area(s, cat)
    except SystemExit as exc:
        print(exc.code, file=sys.stderr)          # _area says why; a bad area is no wait
        return 2
    if area is None:
        print("error: wait built: nothing is designed on this surface", file=sys.stderr)
        return 2
    names = [n.strip() for n in (a.name or "").split(",") if n.strip()]
    r = _game_link("wait built")
    if r is None:
        return 2
    try:
        with r:
            code, lines = waitmod.run(r, sf.name, area, names, max_s, poll_s)
            if code == 0 and not names:
                lines += applymod.release_held(r, a.game, sf.name)
            got = wiresmod.run(r, s, cat, area, tag="wait-wires")
            if got.line():
                lines.append(got.line())
            lines += [f"  by-hand: {h}" for h in got.hand]
    except KeyboardInterrupt:
        print("wait built: interrupted; the link is closed and no game call is left running",
              file=sys.stderr)
        return 130
    except (link.LinkError, OSError) as exc:
        print(f"error: wait built: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print("\n".join(lines))
    return code


def _composed(game, cat):
    from . import look
    try:
        return look.composed(game, cat)
    except surfacemod.SurfaceError as exc:
        raise SystemExit(f"error: {exc}") from None


def _sense(a, cat):
    import json
    from . import own, scene, sense
    sf, surface_lay, lay_path, s = _composed(a.game, cat)
    with open(a.capture, encoding="utf-8") as fh:
        live = scene.from_capture(json.load(fh))
    area = [int(v) for v in a.area.split(",")]
    rep = sense.sense(s, live, cat, area, sf, own=own.load(a.game, sf.name))
    print("\n".join(rep.lines()))
    if a.write_marks and rep.marks:
        for m in rep.marks:
            surface_lay.marks[m.name] = m
        fkp.save(surface_lay, lay_path, cat)
        print(f"wrote {len(rep.marks)} mark(s) into {os.path.basename(lay_path)}")
    return 0


def _talk(a):
    from . import chat, link
    r = _game_link(a.cmd)
    if r is None:
        return 2
    with r:
        if a.cmd == "say":
            if isinstance(r, link.Relay):
                # 3.4: on a shared save a line goes on the board under the agent's name (the
                # gateway prints it in the game's chat too)
                from . import commons
                return commons.main(a.game if hasattr(a, "game") else ".", "say", list(a.text))
            chat.say(r, " ".join(a.text))
            return 0
        if a.cmd == "ack":
            tick = chat.ack(r, a.game)
            print(f"ack: chat dismissed up to tick {tick}: nothing unanswered")
            return 0
        if a.cmd == "chat" and a.all:
            got = chat.read(r, 0)
            lines = [f"chat {m.get('name') or '?'}: {m.get('message', '')}" for m in got["messages"]]
        else:
            lines = chat.pending(r, a.game)
        if a.cmd == "poll":
            from . import alerts
            # 2.0.25: the unanswered chat goes LAST, so `| Select-Object -Last N` keeps it
            lines = alerts.poll(r, a.game) + [_research_footer(r, a.game)] + lines
            if isinstance(r, link.Relay):
                from . import commons
                lines += commons.footer(a.game, r.hello.get("you"))
        print("\n".join(lines) if lines else ("chat: nothing unanswered" if a.cmd == "chat" else ""),
              end="\n" if lines or a.cmd == "chat" else "")
    return 0


def _migrate_origins(a, cat):
    """``fk migrate-origins FILE [--write]`` (3.0.1): see ``fkcore.origins``."""
    from . import origins
    fkp_path = os.path.splitext(a.file)[0] + ".fkp"
    layout = fkp.load(fkp_path) if os.path.exists(fkp_path) else None
    try:
        texts, notes = origins.migrate(a.file, cat, layout)
    except Exception as exc:                 # noqa: BLE001 - say why, change nothing
        print(f"error: {exc}", file=sys.stderr)
        return 2
    for note in notes:
        print(f"  {note}")
    for path, text in sorted(texts.items()):
        if a.write:
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        print(f"  {'wrote' if a.write else 'would write'} {path}")
    if not texts:
        print("  no turned hint changes: nothing to write")
    elif not a.write:
        print("  (--write writes them)")
    return 0


def _migrate_frames(a, cat):
    """``fk migrate-frames FILE|FOLDER ... [--write]`` (5.1): see ``fkcore.migrate_frames``. A
    folder is every ``.fk`` in it, read together."""
    from . import migrate_frames
    roots = []
    for f in a.files:
        if os.path.isdir(f):
            roots += sorted(os.path.join(f, n) for n in os.listdir(f)
                            if n.endswith(".fk") and not n.startswith("_"))
        else:
            roots.append(f)
    layouts = {}
    for r in roots:
        fkp_path = os.path.splitext(r)[0] + ".fkp"
        if os.path.exists(fkp_path):
            try:
                layouts[r] = fkp.load(fkp_path)
            except Exception:                # noqa: BLE001 - a .fkp of another level
                pass
    try:
        texts, notes = migrate_frames.migrate(roots, cat, layouts)
    except Exception as exc:                 # noqa: BLE001 - say why, change nothing
        print(f"error: {exc}", file=sys.stderr)
        return 2
    for note in notes:
        print(f"  {note}")
    for path, text in sorted(texts.items()):
        if a.write:
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        print(f"  {'wrote' if a.write else 'would write'} {path}")
    if not texts:
        print("  nothing the 5.1 readings move: nothing to write")
    elif not a.write:
        print("  (--write writes them)")
    return 1 if any(n.startswith("check: MOVED") for n in notes) else 0


def _migrate_surface(a):
    """``fk migrate-surface GAME`` (2.0.43, PLAN-GLOBAL phase B): write the world design
    ``<surface>.fk`` from the surface's ``place`` lines, and put ``design`` in the surface file.
    The place lines stay as commented-out record; nothing else changes. 3.1: afterwards (or
    alone, with ``--mode-only`` or when the design needs no migration), every ``*.surface`` of
    the game with an old ``mode`` line gets it written as the properties it implied (``free``
    and ``force lab``, or nothing)."""
    from . import root as rootmod
    game = a.game
    if getattr(a, "mode_only", False):
        if not _migrate_modes(game):
            print(f"migrate-surface {game}: no surface file has a mode line")
        return 0
    try:
        sf = surfacemod.load_game(game, derive=False)
    except (surfacemod.SurfaceError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if sf.design:
        if _migrate_modes(game):
            return 0
        print(f"error: {sf.name} already has `design {sf.design}`: nothing to migrate",
              file=sys.stderr)
        return 2
    if not sf.places:
        if _migrate_modes(game):
            return 0
        print(f"error: {os.path.basename(sf.path)} has no place lines to migrate", file=sys.stderr)
        return 2
    rootname = f"{sf.name}.fk"
    rootpath = os.path.join(game, rootname)
    if os.path.exists(rootpath):
        print(f"error: {rootname} already exists: move it aside first", file=sys.stderr)
        return 2
    text = rootmod.migrate(sf.places, sf.name)
    with open(rootpath, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    with open(sf.path, encoding="utf-8") as fh:
        was = fh.read()
    with open(sf.path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(surfacemod.migrate_text(was, rootname))
    # 2.0.44: the design must give back exactly the plots the place lines gave, or nothing changes
    try:
        after = surfacemod.load(sf.path)
        lost = _migrate_mismatch(sf.places, after.places)
    except surfacemod.SurfaceError as exc:
        after, lost = None, [str(exc)]
    if lost:
        with open(sf.path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(was)
        os.remove(rootpath)
        print(f"error: the design would not give back the place lines' plots, so nothing was "
              f"changed:", file=sys.stderr)
        for line in lost + (after.design_notes if after is not None else []):
            print(f"  {line}", file=sys.stderr)
        return 2
    print(f"migrate-surface {game}: wrote {rootname} "
          f"({len(sf.places)} plots: {', '.join(sorted(sf.places))})")
    for p in sf.places.values():
        print(f"  {p.factory} = {p.module} @{p.x},{p.y} size {p.w}x{p.h}"
              + (f" rot {p.rot}" if p.rot else "") + (f" gap {p.gap}" if p.gap else "")
              + (f" patch {p.patch}" if p.patch else "") + f" ({p.lifecycle})")
    print(f"  {os.path.basename(sf.path)}: `design {rootname}` added, "
          f"{len(sf.places)} place lines kept as comments")
    if after.design_notes:
        for note in after.design_notes:
            print(f"  note {note}")
    print(f"  the design derives {len(after.places)} plots; "
          f"`fk build` reads it from now on (`place` lines no longer place anything)")
    _migrate_modes(game)
    return 0


def _migrate_modes(game):
    """3.1: every ``*.surface`` of ``game`` with an old ``mode`` line gets it written as the
    properties it implied (``surfacemod.migrate_mode``). -> how many files changed."""
    modes = 0
    for f in sorted(os.listdir(game)):
        if not f.endswith(".surface"):
            continue
        path = os.path.join(game, f)
        with open(path, encoding="utf-8") as fh:
            was = fh.read()
        now, mode = surfacemod.migrate_mode(was)
        if mode is None:
            continue
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(now)
        modes += 1
        print(f"migrate-surface {f}: `mode {mode}` written as "
              + ("`free` and `force lab`" if mode == "lab" else "nothing (it implied none)")
              + " (3.1: a surface has properties, not a mode)")
    return modes


def _migrate_mismatch(was, now):
    """What a migrated design's plot list loses or changes against the place lines' (2.0.44)."""
    out = []
    for name in sorted(set(was) | set(now)):
        p, q = was.get(name), now.get(name)
        if q is None:
            out.append(f"{name}: placed by a place line, not by the design")
        elif p is None:
            out.append(f"{name}: placed by the design, not by a place line")
        elif (p.module, p.x, p.y, p.w, p.h, p.rot, p.gap, p.patch, p.lifecycle) != \
                (q.module, q.x, q.y, q.w, q.h, q.rot, q.gap, q.patch, q.lifecycle):
            out.append(f"{name}: the design places it otherwise")
    return out


def _force_surface(game):
    sf = surfacemod.load_game(game)
    return sf.force_name, sf.name


def dnp_edit(text, names, off=False):
    """``text`` (a .fk file's top level) with ``names`` (dotted refs) put on, or with ``off`` taken
    off, its ``dnp`` lines (2.0.63). The names go on the file's last top-level ``dnp`` line, or a new
    one at the end; ``off`` drops each name wherever it stands, and a line left empty. -> (new
    text, what changed)."""
    lines = text.split("\n")
    pat = re.compile(r"^dnp\s+(.*?)(\s*#.*)?$")
    have = {}
    for i, line in enumerate(lines):
        m = pat.match(line)
        if m:
            have[i] = [n.strip() for n in m.group(1).split(",") if n.strip()]
    on = {n for ns in have.values() for n in ns}
    if off:
        gone = [n for n in names if n in on]
        for i, ns in sorted(have.items(), reverse=True):
            keep = [n for n in ns if n not in names]
            if keep == ns:
                continue
            m = pat.match(lines[i])
            if keep:
                lines[i] = "dnp " + ", ".join(keep) + (m.group(2) or "")
            else:
                del lines[i]
        return "\n".join(lines), gone
    new = [n for n in names if n not in on]
    if not new:
        return text, []
    if have:
        i = max(have)
        m = pat.match(lines[i])
        lines[i] = "dnp " + ", ".join(have[i] + new) + (m.group(2) or "")
    else:
        while lines and lines[-1] == "":
            lines.pop()
        lines += ["dnp " + ", ".join(new) + "   # do not populate: laid out, not built", ""]
    return "\n".join(lines), new


def _dnp(a, cat):
    """fk dnp FILE.fk NAME[,NAME] [--off] (2.0.63): the file's dnp line, edited; then elaborated, so
    a name that matches nothing is said before the next build."""
    names = [n.strip().replace("/", ".") for n in a.names.split(",") if n.strip()]
    with open(a.file, encoding="utf-8") as fh:
        text = fh.read()
    new, changed = dnp_edit(text, names, a.off)
    with open(a.file, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(new)
    try:
        elaborate_file(a.file, cat)
    except (ElabError, FkSyntaxError) as exc:
        with open(a.file, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        print(f"error: dnp: {exc} (the file is as it was)", file=sys.stderr)
        return 2
    verb = "built again (dnp taken off)" if a.off else "DNP: laid out, not built"
    print(f"dnp {os.path.basename(a.file)}: {', '.join(changed) or 'nothing changed'}"
          + (f" {verb}" if changed else "") + "; the next fk build does it"
          + (" (fk build --confirm also takes up what stands built there)" if not a.off
             and changed else ""))
    return 0


def _request_at(a, cat):
    """``fk request``'s ENTITY: ``X,Y`` (map position), or a design key (``world/ab``, as the
    .fkp and ``fk look --design`` name it) found in the composed design. -> (x, y, name or None)."""
    m = re.fullmatch(r"\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*", a.entity)
    if m:
        return float(m.group(1)), float(m.group(2)), a.name or None
    from . import look
    _sf, _lay, _path, s = look.composed(a.game, cat)
    hits = [e for k, e in s.entities.items() if k == a.entity or k.split(":", 1)[-1] == a.entity]
    if len(hits) != 1:
        raise SystemExit(f"error: request: {a.entity} is no X,Y and names "
                         f"{'no' if not hits else len(hits)} entities of the design")
    e = hits[0]
    return float(e.x), float(e.y), a.name or e.name


def _inspect(a, cat):
    """fk inspect [AREA|X,Y] (exp10): what stands there, one line per entity (fkcore.probe)."""
    from . import probe
    text = a.where or a.area
    area = None
    if text:
        try:
            v = [float(p) for p in text.split(",")]
        except ValueError:
            raise SystemExit(f"error: inspect: {text} is no X0,Y0,X1,Y1 or X,Y")
        if len(v) == 2:
            area = (v[0] - 0.49, v[1] - 0.49, v[0] + 0.49, v[1] + 0.49)
        elif len(v) == 4 and v[2] > v[0] and v[3] > v[1]:
            area = tuple(v)
        else:
            raise SystemExit(f"error: inspect: an area is X0,Y0,X1,Y1 with X1 > X0 and Y1 > Y0, "
                             f"or X,Y; got {text}")
    # exp10: the surface's own force (the lab's is lab); --surface lab read 0 of its 261 entities
    force, surface = _surface_force(a.game, a.surface)
    names = [n for n in a.name.split(",") if n]
    types = [t for t in a.type.split(",") if t]
    carry = [c for c in a.carrying.split(",") if c]
    if carry and not types:
        types = list(probe.BELTS)
    if a.room:
        m = re.fullmatch(r"(\d+)x(\d+)", a.room)
        if not m or area is None:
            raise SystemExit("error: inspect --room takes WxH (18x14) and an area to look in")
        w, h = int(m.group(1)), int(m.group(2))

        def body(r):
            return probe.room_lines(probe.room(r, surface, force, area, w, h, max(1, a.step)),
                                    area, w, h, a.limit if a.limit != 150 else 12)
        return _world(a, cat, "inspect", body)

    def body(r):
        dump = probe.read(r, surface, force, area, names, types,
                          light=(a.count or a.ghosts) and not carry, taps=a.taps)
        return probe.lines(dump, area, a.count, a.ghosts, a.limit, carry)
    return _world(a, cat, "inspect", body)


def _request(a, cat):
    """fk request ENTITY ITEM N (2.1.3): an item-request proxy, the game's own way to have robots
    bring items to an entity that stands (robots into a roboport, ammo into a turret, barrels into
    a machine). It only asks, and says what the network doesn't hold."""
    from . import link
    if a.count < 1:
        print("error: request: N is at least 1", file=sys.stderr)
        return 2
    if not cat.is_item(a.item):
        print(f"error: request: no item {a.item}", file=sys.stderr)
        return 2
    x, y, name = _request_at(a, cat)
    force, surface = _force_surface(a.game)

    def body(r):
        got = r.lua(link.lua_request(surface, force, (x, y), a.item, a.count, name,
                                     a.inventory)).strip()
        try:
            d = json.loads(got)
        except ValueError:
            raise link.LinkError(got[:300]) from None
        if not d.get("ok"):
            raise link.LinkError(d.get("why") or got[:300])
        where = ("the ghost of " if d.get("ghost") else "") + f"{d['name']} at {_fmt_xy(d['x'], d['y'])}"
        asked, stock = int(d["asked"]), int(d["stock"])
        if not asked:
            return [f"request: nothing asked: {where} has no room for {a.item} "
                    f"(inventory {d['inventory']})"]
        out = [f"request: robots bring {asked} {a.item} to {where} (inventory {d['inventory']})"
               + (f", with the {d['had']} request(s) it had" if d.get("had") else "")]
        if d.get("ghost"):
            out.append("  it is still a ghost: the request rides on it, and the robots bring the "
                       "items once it is built")
        if asked < a.count:
            out.append(f"  only {asked} of {a.count} fit (room for {d['room']})")
        if stock < asked:
            out.append(f"  SHORT: the network holds {stock} {a.item}; the request waits for the "
                       f"other {asked - stock} (make them, or bring them into the network)")
        else:
            out.append(f"  the network holds {stock} {a.item}")
        if not d.get("reach"):
            out.append(f"  UNREACHED: no powered roboport's construction area reaches {where}: "
                       "no robot comes until one does")
        return out
    return _world(a, cat, "request", body)


def _fmt_xy(x, y):
    return ",".join(str(int(v)) if float(v).is_integer() else f"{float(v):g}" for v in (x, y))


def _decon(a, cat):
    """fk decon (2.0.62): the deconstruction planner over an area, the robots take it up."""
    from . import link
    area = _area(a.area)
    names = [n for n in (a.name or "").split(",") if n]
    unknown = [n for n in names if not cat.has_entity(n)]
    if unknown:
        print(f"error: decon: no entity {', '.join(unknown)}", file=sys.stderr)
        return 2
    force, surface = _force_surface(a.game)

    def body(r):
        got = r.lua(link.lua_decon_area(surface, force, area, names, a.cancel)).strip()
        try:
            data = json.loads(got)
        except ValueError:
            raise link.LinkError(got[:300]) from None
        by = data.get("by") or {}
        if isinstance(by, list):                  # an empty Lua table comes back as []
            by = {}
        n = sum(by.values())
        what = ", ".join(f"{c} {k}" for k, c in sorted(by.items(), key=lambda kv: (-kv[1], kv[0])))
        if a.cancel:
            return [f"decon: {n} orders taken back in {a.area}" + (f": {what}" if what else "")]
        out = [f"decon: {n} entities in {a.area} ordered out, for the robots"
               + (f": {what}" if what else "")]
        if n:
            out.append("  what the design still has there, the next build of its factory lays "
                       "again: take it out of the .fk too, or `fk decon AREA --cancel`")
        if data.get("robots"):
            out.append(f"  the roboports ordered out hold {data['robots']} robots: they go to "
                       "storage as items and do nothing there until an inserter puts them into a "
                       "roboport (fk stock shows them)")
        return out
    return _world(a, cat, "decon", body)


def _capture_from(a, cat):
    """fk capture --from PLACEMENT_ID|AREA --into FILE [--names] (3.1, Rory 11-08: "pull a
    selection of world objects from the registry right into new source"): the selection as a
    Literal file anchored where it stands (its entities relative to the anchor, the placement's
    origin or the area's corner), and the two .fk lines that put it back exactly there, so a
    module written against it mates with the standing objects."""
    from . import capture, link, placements
    try:
        rec, area = placements.resolve(a.game, a.frm)
    except (KeyError, ValueError) as exc:
        print(f"error: capture: {str(exc).strip(chr(34)).strip(chr(39))}", file=sys.stderr)
        return 2
    surface = rec.surface if rec is not None else (a.surface or _force_surface(a.game)[1])
    force, surface = _surface_force(a.game, surface, getattr(a, "force_name", None))
    anchor = (int(rec.origin[0]), int(rec.origin[1])) if rec is not None else (area[0], area[1])
    to = a.into or os.path.join("captured", f"{rec.id if rec is not None else 'area'}.json")
    dest = to if os.path.isabs(to) else os.path.join(a.game, to)
    rel = os.path.relpath(dest, a.game).replace(os.sep, "/")
    stem = re.sub(r"[^A-Za-z0-9_]+", "_", os.path.splitext(os.path.basename(dest))[0]).lower()
    try:
        r = _game_link("capture")
        if r is None:
            return 2
        with r:
            got = capture.from_game(r, surface, force, area)
        if dest.lower().endswith(".txt"):
            # 4.0.32: the selection as hand lines (fkcore.hand), its 0,0 at the anchor
            from . import hand as handmod
            text, n, left = handmod.dump_text(
                got["bp"], got.get("at"), cat, anchor, ports=True,
                head=(f"placement {rec.id}" if rec is not None else
                      f"area {','.join(str(v) for v in area)}") + f" on {surface} (fk capture)")
            os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
            code = _hand_out(text, n, left, dest)
            print(f"  in a module whose frame is the world's: {stem} = Literal<file=\"{rel}\"> "
                  f"@({anchor[0]}, {anchor[1]}); fk paste {rel} puts it back where it stood")
            return code
        data = capture.anchored(got, anchor, cat)
    except (capture.CaptureError, link.LinkError, OSError) as exc:
        print(f"error: capture: {exc}", file=sys.stderr)
        return 2
    data["from"] = (f"placement {rec.id} on {surface}" if rec is not None
                    else f"area {','.join(str(v) for v in area)} on {surface}")
    data["surface"] = surface
    capture.write(dest, data)
    names = got.get("names") or {}
    named = data.get("names") or {}
    print(f"capture: {got['n']} entities into {rel}, anchored at {anchor[0]},{anchor[1]} on "
          f"{surface}: {capture.summary(names)}")
    print("  in a module whose frame is the world's (the world design, or a plot at 0,0):")
    print(f'    {stem} = Literal<file="{rel}"> @({anchor[0]}, {anchor[1]})')
    end = f"{stem}.{sorted(named, key=lambda n: (re.sub(chr(92) + 'd', '', n), int(re.sub(chr(92) + 'D', '', n) or 0)))[0]}" \
        if named else f"{stem}.<port>"
    print(f"    net out: {end} -> <your new instance>")
    print("  on a plot at X,Y: @(%d - X, %d - Y). Placed there, its entities land on the standing "
          "ones (ok, mated) and your new ones are ghosts" % anchor)
    if named and (a.names or len(named) <= 12):
        print(f"  names: {', '.join(sorted(named, key=lambda n: (re.sub(chr(92) + 'd', '', n), int(re.sub(chr(92) + 'D', '', n) or 0))))}")
    elif named:
        print(f"  names: {capture.name_span(named)} (--names lists them)")
    if data.get("ports"):
        print(f"  ports: {', '.join(sorted(data['ports'], key=lambda p: (p[0], int(p[1:]))))}")
    return 0


def _capture(a, cat):
    """fk capture (2.0.62): something built, as a Literal file that can go anywhere
    (fkcore.capture)."""
    from . import alone, capture, link
    if a.frm:
        return _capture_from(a, cat)
    if not a.source or not a.what:
        print("error: capture slot NAME | world X0,Y0,X1,Y1 | design INST, or --from "
              "PLACEMENT_ID|AREA --into FILE", file=sys.stderr)
        return 2
    to = a.to or os.path.join("captured", f"{re.sub(r'[^A-Za-z0-9_-]+', '-', a.what)}.json")
    dest = to if os.path.isabs(to) else os.path.join(a.game, to)
    try:
        if a.source == "design":
            fkp_path = a.fkp
            if not fkp_path:
                factory, _, rest = a.what.partition("/")
                fkp_path = os.path.join(a.game, f"{factory}.fkp")
                path = rest
                if not rest or not os.path.exists(fkp_path):
                    # one plot: every instance is in the world's layout
                    sf = surfacemod.load_game(a.game)
                    only = sorted(sf.places)
                    fkp_path = os.path.join(a.game, f"{only[0]}.fkp") if len(only) == 1 \
                        else fkp_path
                    path = a.what
            else:
                path = a.what
            if not os.path.exists(fkp_path):
                raise capture.CaptureError(f"no layout {fkp_path} (run a build to write_layout "
                                           "first, or name one with --fkp)")
            rows = capture.from_design(fkp.load(fkp_path), cat, path)
            data = {"entities": rows, "from": f"design {path} of {fkp_path}"}
            named = capture.names([row["name"] for row in rows], cat)
            if named:
                data["names"] = named
            edge = capture.ports([(row["name"], float(row["x"]), float(row["y"]),
                                   row.get("direction")) for row in rows], cat)
            if edge:
                data["ports"] = edge
            capture.write(dest, data)
            names = {}
            for row in rows:
                names[row["name"]] = names.get(row["name"], 0) + 1
            n = len(rows)
        else:
            r = _game_link("capture")
            if r is None:
                return 2
            with r:
                if a.source in ("lab", "slot"):
                    # 3.1: a slot of a module built alone on a surface (`lab` is `slot --surface lab`)
                    surface = alone.LAB if a.source == "lab" else (a.surface or alone.LAB)
                    held = alone.slots(a.game, surface)
                    if a.what not in held:
                        raise capture.CaptureError(
                            f"no slot {a.what} on {surface} (slots: "
                            f"{', '.join(sorted(held)) or 'none'})")
                    x, y, w, h = held[a.what]
                    area = (x, y, x + w, y + h)
                    force = alone.surface_of(a.game, a.what, surface).force_name
                    if getattr(a, "force_name", None):
                        force = a.force_name
                else:
                    area = _area(a.what)
                    force, surface = _force_surface(a.game)
                    if getattr(a, "surface", None):
                        surface = a.surface
                        path = os.path.join(a.game, f"{surface}.surface")
                        if os.path.exists(path):
                            force = surfacemod.load(path, derive=False).force_name
                        elif surface == alone.LAB:
                            force = "lab"
                    if getattr(a, "force_name", None):
                        force = a.force_name
                got = capture.from_game(r, surface, force, area)
            n, names = got["n"], got.get("names") or {}
            data = {"bp": got["bp"], "from": f"{a.source} {a.what} on {surface}"}
            listed = capture.world_list(got["bp"], got.get("at"))
            if listed:
                data["entities"] = listed
            named = capture.names_of_bp(got["bp"], cat)
            if named:
                data["names"] = named
            edge = capture.ports_of_bp(got["bp"], cat)
            if edge:
                data["ports"] = edge
            capture.write(dest, data)
    except (capture.CaptureError, link.LinkError, surfacemod.SurfaceError, OSError) as exc:
        print(f"error: capture: {exc}", file=sys.stderr)
        return 2
    rel = os.path.relpath(dest, a.game).replace(os.sep, "/")
    print(f"capture: {n} entities into {rel}: {capture.summary(names)}")
    if named:
        print(f"  names: {capture.name_span(named)}: a net ends on one as X.asm1 when the Literal "
              "is X")
    if edge:
        print(f"  ports: {', '.join(sorted(edge, key=lambda p: (p[0], int(p[1:]))))}: the belts "
              "and pipes that cross the frame's edge; a net ends on one as X.e1 (rename them in "
              "the file)")
    print(f'  use it anywhere, a module included:  X = Literal<file="{rel}"> @(x, y)'
          f"   (or fk sim place game\\{rel.replace('/', chr(92))} @X,Y)")
    if a.source == "design":
        print("  its (0, 0) is the instance's origin: at the instance's own @(x, y) it lays the "
              "tiles the instance laid")
    elif "entities" in data:
        print("  its (0, 0) is the map's (0, 0): the file holds world positions")
    return 0


def _hand_words(a):
    """``fk hand [GAME] check FILE`` / ``fk hand GAME dump``: (game or None, verb, file or None)."""
    w = list(a.words)
    game = None
    if w and w[0] not in ("check", "dump"):
        game = w.pop(0)
    if not w or w[0] not in ("check", "dump") or len(w) > 2 or (w[0] == "check" and len(w) != 2):
        raise SystemExit("error: fk hand [GAME] check FILE.txt | fk hand GAME dump --area "
                         "X0,Y0,X1,Y1 [--to FILE.txt]")
    return game, w[0], (w[1] if len(w) == 2 else None)


def _hand_dump(a, cat, game, area, to=None):
    """The world in ``area`` as hand lines (fkcore.hand.dump_text): centres relative to ``--at``
    (the area's corner when not given), with the ``at`` line that puts them back; printed, or
    written to ``to``."""
    from . import capture, link
    from . import hand as handmod
    try:
        force, surface = _surface_force(game, getattr(a, "surface", None))
    except (surfacemod.SurfaceError, OSError) as exc:
        print(f"error: hand dump: {exc}", file=sys.stderr)
        return 2
    origin = _hand_at(a) if getattr(a, "at", None) else (area[0], area[1])
    r = _game_link("hand dump")
    if r is None:
        return 2
    try:
        with r:
            got = capture.from_game(r, surface, force, area)
    except (capture.CaptureError, link.LinkError, OSError) as exc:
        print(f"error: hand dump: {exc}", file=sys.stderr)
        return 2
    text, n, left = handmod.dump_text(
        got["bp"], got.get("at"), cat, origin, centre=not getattr(a, "corner", False),
        ports=True, head=f"{surface} {','.join(str(v) for v in area)} as it stands (fk hand dump)")
    return _hand_out(text, n, left, to)


def _hand_out(text, n, left, to):
    if to:
        with open(to, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"{to}: {n} entities" + (f", {len(left)} not written (the file's last lines say "
                                       "which)" if left else ""))
    else:
        print(text, end="")
    return 0


def _design_layout(game, what, fkp_path=None):
    """(layout path, instance path) of ``[FACTORY/]INST`` in a game folder, as fk capture design
    finds it."""
    if fkp_path:
        return fkp_path, what
    factory, _, rest = what.partition("/")
    path = os.path.join(game, f"{factory}.fkp")
    if rest and os.path.exists(path):
        return path, rest
    sf = surfacemod.load_game(game)
    only = sorted(sf.places)
    return (os.path.join(game, f"{only[0]}.fkp") if len(only) == 1 else path), what


def _hand_eject(a, cat, game, to=None):
    """fk hand GAME dump --design [FACTORY/]INST: a built instance as hand lines (hand.eject)."""
    from . import capture
    from . import hand as handmod
    try:
        fkp_path, inst = _design_layout(game, a.design, a.fkp)
        if not os.path.exists(fkp_path):
            raise capture.CaptureError(f"no layout {fkp_path} (a build writes it; --fkp names one)")
        text, n, origin = handmod.eject(fkp.load(fkp_path), cat, inst)
    except (capture.CaptureError, surfacemod.SurfaceError, fkp.FkpError, OSError) as exc:
        print(f"error: hand dump --design: {exc}", file=sys.stderr)
        return 2
    code = _hand_out(text, n, [], to)
    if to:
        stem = inst.rsplit("/", 1)[-1]
        print(f"  to own it by hand, in the .fk: {stem} = Literal<file=\"{to}\"> "
              f"@({origin[0]}, {origin[1]}) in place of its instance; the build then finds every "
              "entity standing as written (same). Nets that ended on its ports end on the "
              "file's as= names or port= lines")
    return code


def _hand_at(a):
    try:
        x, y = (int(v) for v in (getattr(a, "at", None) or "0,0").split(","))
    except ValueError:
        raise SystemExit("error: hand: --at X,Y (whole tiles)") from None
    return x, y


def _hand(a):
    """fk hand [GAME] check FILE.txt (fkcore.hand): the checks warn and never gate, so the exit
    is 0. With a GAME folder and the link on, the world around the file is read too (4.0.30)."""
    from . import hand as handmod
    from . import link
    game, verb, file = _hand_words(a)
    cat = Catalog.load()
    if verb == "dump":
        if game is not None and a.design:
            return _hand_eject(a, cat, game, a.to or file)
        if game is None or not a.area:
            raise SystemExit("error: fk hand GAME dump --area X0,Y0,X1,Y1 | --design INST "
                             "[--to FILE.txt]")
        return _hand_dump(a, cat, game, _area(a.area), a.to or file)
    try:
        with open(file, encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    world, void = None, None
    at = _hand_at(a) if a.at else (handmod.parse_file(text).at or (0, 0))
    if game is not None and not a.offline:
        probe = handmod.check(text, cat)
        tiles = set()
        for e in probe.entities:
            tiles |= fkp.tiles_of(cat, e)
        r = _game_link("hand check: the world") if tiles else None
        if r is not None:
            m = a.margin
            area = (min(t[0] for t in tiles) + at[0] - m, min(t[1] for t in tiles) + at[1] - m,
                    max(t[0] for t in tiles) + at[0] + 1 + m,
                    max(t[1] for t in tiles) + at[1] + 1 + m)
            try:
                _force, surface = _surface_force(game, a.surface)
                with r:
                    world = link.snapshot(r, surface, area, tag="hand", keep=False).get("things")
                    world = world if isinstance(world, list) else []
                    # 4.1.2: the drop tiles that destroy what lands (lava, a platform's edge)
                    drops = [(x + at[0], y + at[1]) for x, y in handmod.drop_tiles(probe, cat)]
                    void = link.void_tiles(r, surface, drops)
            except (surfacemod.SurfaceError, link.LinkError, OSError) as exc:
                print(f"hand check: the world was not read ({type(exc).__name__}: {exc})")
                world, void = None, None
    res = handmod.check(text, cat, literal_path=a.literal, world=world, at=at, void=void)
    print("\n".join(res.lines(file, 10 ** 9 if a.all else 6)))
    if a.bp is not None:
        dst = a.bp or os.path.splitext(file)[0] + ".bp"
        with open(dst, "w", encoding="utf-8") as fh:
            fh.write(handmod.blueprint_text(text, cat, file))
        print(f"{dst}: {res.count} entities" + ("" if res.file.old else " (the codec's "
              "blueprint: the file uses more than hand/bp.py's format)"))
    if a.literal:
        print(f"{a.literal}: the Literal file")
    return 0


def _avail(a):
    """What a design's ``inserter=any`` / ``route --hand any`` / ``cover power --pole any`` can
    build now: one read of the families' prototypes, and ``--save`` writes ``out/avail.json`` for
    the next build's design half, which runs where there is no game link (2.0.14)."""
    from . import avail as availmod
    from . import link, supply
    r = _game_link("avail")
    if r is None:
        return 2
    force, surface = _force_surface(a.game)
    try:
        with r:
            sup = supply.read(r, force, surface, availmod.CANDIDATES, tag="avail")
    except (link.LinkError, OSError) as exc:
        print(f"error: avail: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    availmod.install(sup, "fk avail")
    lines = [f"avail: {len(sup.entities)} items read on {surface} (tick {sup.tick})"]
    for fam in sorted(availmod.FAMILIES):
        lines.append(f"  {availmod.choose(fam, 'any', need=1)[1]}")
    if a.save:
        path = availmod.save(a.game, sup, "fk avail --save")
        lines.append(f"  saved {path}: what the next build's any chooses from")
    print("\n".join(lines))
    return 0


def _research_footer(r, game):
    """The research bar a player always sees (a free read): one line, loud when nothing moves."""
    from . import supply
    try:
        force, surface = _force_surface(game)
        return supply.research_line(supply.read(r, force, surface).research)
    except Exception as exc:          # a footnote must never break the command that asked
        return f"research: not read ({type(exc).__name__}: {exc})"


def _lua(a):
    """A Lua chunk through the link: the player's own probe (Rory, 2026-10-20: the player may write
    code and read the game with Lua to investigate). The link still refuses Lua that registers a
    handler, a command or an interface: that made every save unjoinable on 2026-10-18.
    ``--file -`` reads the chunk from stdin (agent/fk.py sends it that way, 1.2). The chunk goes
    with its lines as written (1.2): ``Rcon.lua`` joins lines with spaces, so a comment at the end
    of a line took the rest of the chunk with it, and the game takes newlines in a command (a
    40 kB chunk on a laptop test server, 2.0.77)."""
    from . import link
    code = a.code
    if a.file == "-":
        code = sys.stdin.buffer.read().decode("utf-8")
    elif a.file:
        with open(a.file, encoding="utf-8") as fh:
            code = fh.read()
    if not code or not code.strip():
        print("error: lua needs CODE or --file F", file=sys.stderr)
        return 2
    r = _game_link("lua")
    if r is None:
        return 2
    with r:
        try:
            print(r.call("/sc " + code))
        except link.LinkError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
    return 0


def _research(a):
    """research / tech / recipes: the research screen and the tech tree (v4's research, tech and
    recipes, through fkcore.supply)."""
    from . import supply
    r = _game_link(a.cmd)
    if r is None:
        return 2
    force, surface = _force_surface(a.game)
    with r:
        if a.cmd == "research" and a.techs:
            got = supply.add_research(r, force, surface, a.techs, a.first)
            added, failed, front = (supply._list(got.get(k)) for k in ("added", "failed", "front"))
            pre = [t for t in added if t not in a.techs]
            lines = [f"research: queued {', '.join(added) or 'nothing new'}"
                     + (f" ({', '.join(pre)} first: prerequisites)" if pre else "")]
            if got.get("moved"):
                lines.append(f"  at the front of the queue now: {', '.join(front)}")
            bumped = supply._list(got.get("bumped"))
            if bumped:
                lines.append(f"  off the end of the queue (it holds 7): {', '.join(bumped)}")
            lines += [f"  not queued: {f}" for f in failed]
            if added or got.get("moved"):
                lines.append(supply.research_line(got.get("research")))
        elif a.cmd == "research":
            lines = supply.available_lines(supply.available(r, force, surface),
                                           supply.pack_names(a.packs.split(",")))
        elif a.cmd == "tech":
            lines = supply.tech_lines(supply.tech(r, force, a.names))
        else:
            lines = supply.recipe_lines(supply.recipes(r, force, a.names), a.enabled)
    print("\n".join(lines))
    return 0


def _rewire(a):
    from . import merge
    try:
        if a.cmd == "merge":
            ch = merge.merge(a.game, a.names.split(","), a.into)
        elif a.cmd == "insert":
            ch = merge.insert(a.game, a.component_dir, a.name, a.into,
                              tuple(int(v) for v in a.at.split(",")))
        elif a.cmd == "chests-to-net":
            ch = merge.chests_to_net(a.game, a.factory, a.provider, a.requester, a.net)
        else:
            ch = merge.net_to_chests(a.game, a.factory, a.net, a.provider, a.requester)
    except merge.MergeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(ch)
    return 0


def _flats_and_models(game, sf, cat):
    flats, models = {}, {}
    for p in sf.places.values():
        path = os.path.join(game, f"{p.module}.fk")
        lay_path = os.path.join(game, f"{p.module}.fkp")
        if not os.path.exists(path):
            continue
        flat = elaborate_file(path, cat, name=p.module,
                              layout=fkp.load(lay_path) if os.path.exists(lay_path) else None)
        flats[p.factory] = flat
        models[p.factory] = rates.solve(flat)
    return flats, models


def _measure(a, cat):
    from . import measure
    r = _game_link("measure")
    if r is None:
        return 2
    sf, _surface_lay, _lay_path, s = _composed(a.game, cat)
    flats, models = _flats_and_models(a.game, sf, cat)
    area = tuple(int(v) for v in a.area.split(","))
    with r:
        got = measure.measure(r, s, cat, area, flats, models, a.seconds)
    print("\n".join(got.lines()))
    return 0


def _slots_line(held, surface):
    return f"slots on {surface}: " + (", ".join(f"{n} at {x},{y} ({w}x{h})"
                                              for n, (x, y, w, h) in sorted(held.items()))
                                    or "none in use")


def _alone(a, cat):
    """fk alone (3.1): a module built alone on a slot of a surface (fkcore.alone)."""
    from . import alone
    surface = a.surface or alone.LAB
    if a.list or not a.name:
        print(_slots_line(alone.slots(a.game, surface), surface))
        return 0
    r = _game_link("alone")
    if r is None:
        return 2
    size = tuple(int(v) for v in a.size.lower().split("x")) if a.size else None
    try:
        with r:
            if a.clear:
                lines = alone.clear(r, a.game, a.name, surface)
            elif a.measure is not None:
                lines = alone.measure_alone(r, a.game, a.name, a.measure, cat, surface)
            else:
                lines = alone.build(r, a.game, a.name, a.src, size, cat, extra=a.extra,
                                    keep=a.keep, surface=surface).lines
    except (alone.AloneError, surfacemod.SurfaceError) as exc:
        print(f"error: alone: {exc}", file=sys.stderr)
        return 2
    print("\n".join(lines))
    return 0


def _clear(a):
    """fk clear (3.2.2, 47-cleanpaste): empty an area of a free surface (the lab): everything
    there but characters and resources destroyed, so a paste lands on clean ground
    (``alone.lua_clear``, what ``fk alone`` does to its slot). Refused where things are not free."""
    from . import alone
    surface = a.surface or alone.LAB
    try:
        area = tuple(int(float(v)) for v in a.area.split(","))
        if len(area) != 4 or area[0] >= area[2] or area[1] >= area[3]:
            raise ValueError(area)
    except ValueError:
        print(f"clear AREA: X0,Y0,X1,Y1 in map tiles (x0 < x1, y0 < y1), got {a.area!r}")
        return 2
    free = surface == alone.LAB
    path = os.path.join(os.path.abspath(a.game), f"{surface}.surface")
    if os.path.exists(path):
        from . import surface as surfacemod
        free = surfacemod.load(path, derive=False).free
    if not free:
        print(f"clear: {surface} is not free, nothing destroyed (where robots build, fk decon "
              "--area orders things out)")
        return 2
    r = _game_link("clear")
    if r is None:
        return 2
    with r:
        got = r.lua(alone.lua_clear(surface, area)).strip()
    print(f"clear {surface} area {','.join(str(v) for v in area)}: {got} entities destroyed "
          "(characters and resources kept)")
    return 0


def _standin(a, cat):
    """fk standin (3.1): a god-mode stand-in on a module built alone, by name (fkcore.standin)."""
    from . import alone, standin
    surface = a.surface or alone.LAB
    r = _game_link("standin")
    if r is None:
        return 2
    try:
        sf = alone.surface_of(a.game, a.name, surface)
        standin.require_free(sf, f"standin {a.what}")
        x, y, w, h = alone.slots(a.game, surface)[a.name]
        with r:
            if a.what == "supply":
                line, _got = standin.supply(r, surface, sf.force_name, alone.box(x, y, w, h))
                lines = [line.strip()]
            elif a.what == "feed":
                ctx = alone.layout(a.game, a.name, surface, cat)
                px, py = sf.places[a.name].x, sf.places[a.name].y
                lines = [ln.strip() for ln in standin.feed(r, ctx, a.name, surface, sf.force_name,
                                                           px, py)] or ["no open port to feed"]
            else:
                to = tuple(int(float(v)) for v in a.to.split(","))
                lines = standin.ore(r, a.game, a.name, surface, a.ore, a.area, a.amount,
                                    a.copy_ore, to, a.clear_ore)
    except (alone.AloneError, standin.StandinError, surfacemod.SurfaceError) as exc:
        print(f"error: standin: {exc}", file=sys.stderr)
        return 2
    print("\n".join(lines))
    return 0


def _lab(a, cat):
    """fk lab: the lab alias (fkcore.lab): fk alone --surface lab, then the lab's stand-ins."""
    from . import lab
    if a.list or not a.name:
        print(_slots_line(lab.slots(a.game), lab.SURFACE))
        return 0
    r = _game_link("lab")
    if r is None:
        return 2
    size = tuple(int(v) for v in a.size.lower().split("x")) if a.size else None
    try:
        with r:
            if a.clear:
                lines = lab.clear(r, a.game, a.name)
            elif a.ore or a.copy_ore or a.clear_ore:
                to = tuple(int(float(v)) for v in a.to.split(","))
                lines = lab.ore(r, a.game, a.name, a.ore, a.area, a.amount, a.copy_ore, to,
                                a.clear_ore)
            elif a.measure is not None:
                lines = lab.measure(r, a.game, a.name, a.measure, cat)
            else:
                lines = lab.build(r, a.game, a.name, a.src, size, cat, extra=a.extra, keep=a.keep)
    except (lab.LabError, lab.standin.StandinError, surfacemod.SurfaceError) as exc:
        print(f"lab: {exc}", file=sys.stderr)
        return 2
    print("\n".join(lines))
    return 0


def _map(a):
    """fk map (3.0): the live map's saves, loads, start-over and pause (fkcore.mapctl), on the
    game host."""
    from . import link, mapctl
    from . import pack as packmod
    try:
        print("\n".join(mapctl.run(a.game, a.verb, list(a.rest), pack=packmod.name() or None)))
    except (mapctl.MapError, OSError, link.LinkError) as exc:
        print(f"map: {exc}", file=sys.stderr)
        return 2
    return 0


def _sim(a, cat):
    """fk sim (2.0.61): the speedrun planner (fkcore.sim), on this machine."""
    from . import link
    from . import sim as simmod
    s = simmod.Sim(os.path.dirname(os.path.abspath(a.game)), game=a.game)
    v, rest = a.verb, list(a.rest)

    def one(what):
        if len(rest) != 1:
            raise simmod.SimError(f"fk sim {v} {what}")
        return rest[0]

    def bound():
        """4.0.13: --wait S (wall seconds the command holds, default 30) and --to-end."""
        nonlocal rest
        wait, to_end, keep = simmod.WAIT_S, False, []
        k = 0
        while k < len(rest):
            if rest[k] == "--to-end":
                to_end = True
            elif rest[k] == "--wait" and k + 1 < len(rest):
                wait = float(rest[k + 1])
                k += 1
            else:
                keep.append(rest[k])
            k += 1
        rest = keep
        return wait, to_end

    def say(line):
        print(line, flush=True)
    pb = simmod.Playback(s)
    try:
        # 4.0.13: what moves or changes the game waits while a play runs (its game is the play's)
        if v in ("start", "kickoff", "save", "load", "speed", "run", "until", "place", "paste",
                 "remove", "decon", "explore", "explore-game", "play"):
            pb.refuse_if_running(f"fk sim {v}")
        if v == "start":
            spectate = "--spectate" in rest
            names = [w for w in rest if w != "--spectate"]
            print(s.start(names[0] if names else "start", spectate=spectate))
            for line in simmod.stock_for_design(s):
                print(line)
        elif v == "stop":
            # 4.0.13: a running play is ended first, and the planner stays up where it stopped
            if not pb.stop(say):
                print(s.stop())
        elif v == "kickoff":
            print("\n".join(s.kickoff(rest[0] if rest else "start")))
        elif v == "status":
            st = s.state()
            if st is None:
                print("sim: not running")
            else:
                tick = s.tick()
                print(f"sim: running from {st['save']} since {st['started']}, at tick {tick} "
                      f"({simmod.hm(tick)}), speed {s.lua('rcon.print(game.speed)').strip()}"
                      + (f"; join to watch at {s.address()}" if st.get("spectate") else ""))
            print(pb.status_line())
            print("save states: " + (", ".join(s.names()) or "none"))
        elif v == "read":
            # 4.0.13: the play's lines since the last read, then its status line
            # exp10: --until T (hold until the play reaches game time T: 1h40m, a tick, or +10m
            # from where it is; no --wait bound unless given), --grep RE, --stop (end it there)
            waited = "--wait" in rest
            opts = {}
            for flag in ("--until", "--grep", "--table", "--every"):
                if flag in rest:
                    k = rest.index(flag)
                    if k + 1 >= len(rest):
                        raise simmod.SimError(f"fk sim read {flag} needs a value")
                    opts[flag] = rest[k + 1]
                    del rest[k:k + 2]
            stop = "--stop" in rest
            rest = [w for w in rest if w != "--stop"]
            wait, to_end = bound()
            every = "--all" in rest
            until = None
            if "--until" in opts:
                kind, n = simmod.ticks_of(opts["--until"])
                if kind == "+":
                    now = (pb.info() or {}).get("tick")
                    n += int(now if now is not None else s.tick())
                until = n
                to_end = to_end or not waited
            elif stop:
                raise simmod.SimError("fk sim read --stop goes with --until T")
            import re as _re
            grep = _re.compile(opts["--grep"]) if "--grep" in opts else None
            # exp10: --table FIELD,... (research, ghosts, ghosts:KIND, cbots, lbots, techs, or a
            # made item: red, green, circ) a row a minute, --every 5m a row every 5 game minutes
            table = [f for f in opts.get("--table", "").split(",") if f] or None
            step = None
            if "--every" in opts:
                if not table:
                    raise simmod.SimError("fk sim read --every goes with --table FIELDS")
                step = simmod.ticks_of(opts["--every"].lstrip("+"))[1]
            word = pb.follow(say, wait=wait, to_end=to_end, every=every, until=until, grep=grep,
                             stop=stop, table=table, step=step)
            return 2 if word in ("failed", "dead") else 0
        elif v == "_runner":
            # 4.0.13: the runner Playback.start spawns (fk sim play/run/until)
            fresh = "--fresh" in rest
            rest = [w for w in rest if w != "--fresh"]
            return simmod.run_detached(s, rest[0], cat, kind=rest[1] if len(rest) > 1 else "play",
                                       fresh=fresh)
        elif v == "saves":
            print("save states: " + (", ".join(s.names()) or "none"))
        elif v == "save":
            print(s.save(one("NAME"), records=True))
        elif v == "load":
            print(s.load(one("NAME")))
        elif v == "speed":
            print(s.speed(one("X")))
        elif v in ("run", "until"):
            # 4.0.13: ticks or a time with units, played by the runner as a one-line script
            # (sim\run.sim, its lines in sim\run.log), so it holds the caller --wait S at most
            wait, to_end = bound()
            word = one("N | 90s | 3m20s" if v == "run" else "T | 1h5m")
            kind, n = simmod.ticks_of(word)
            if s.state() is None:
                raise simmod.SimError("the planner is not running (fk sim start)")
            line = f"run {n}" if v == "run" else (f"at +{n}" if kind == "+" else f"at {n}")
            script = os.path.join(s.root, "run.sim")
            with open(script, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(f"# fk sim {v} {word}\n{line}\n")
            proc = pb.start(script, a.game, kind="run")
            word = pb.follow(say, wait=wait, to_end=to_end, proc=proc)
            return 2 if word in ("failed", "dead") else 0
        elif v in ("place", "paste"):
            if len(rest) == 3 and rest[2] not in simmod._PASTE_FLAGS:
                rest = rest[:2] + ["as", rest[2]]          # FILE @X,Y NAME, as before
            words = (simmod._paste_words(rest[2:], keep=True) if len(rest) > 2
                     else (None, False, None, False, False))
            if len(rest) < 2 or words is None or ((words[3] or words[4]) and v == "place"):
                raise simmod.SimError(f"fk sim {v} FILE @X,Y [as NAME] [on SURFACE] [over]"
                                      + (" [keep-settings] (or settings-only in place of over)"
                                         if v == "paste" else ""))
            print((s.place if v == "place" else s.paste)(
                rest[0], simmod._xy(rest[1]), cat, words[0], over=words[1],
                **({"surface": words[2]} if words[2] else {}),
                **({"settings_only": True} if words[3] else {}),
                **({"keep_settings": True} if words[4] else {})))
        elif v in ("remove", "decon"):
            area = simmod._area(one("X0,Y0,X1,Y1"))
            print(s.remove(area) if v == "remove" else s.decon(area))
        elif v == "play":
            # 3.8: checkpoints at every at/run line (--fresh: from the top all the same), and a
            # line a game minute, into SCRIPT's .log and its probes into SCRIPT's .jsonl
            # 4.0.13: the runner plays it (Playback); this command holds --wait S at most
            # (default 30) or to its end with --to-end, then says where the play stands
            fresh = "--fresh" in rest
            rest = [w for w in rest if w != "--fresh"]
            wait, to_end = bound()
            path = os.path.abspath(one("SCRIPT [--fresh] [--wait S | --to-end]"))
            with open(path, encoding="utf-8") as fh:
                steps = simmod.play_lines(fh.read())    # a refused line stops it here
            if not (steps and steps[0][1] == "from") and s.state() is None:
                raise simmod.SimError("the planner is not running (fk sim start), and the script "
                                      "has no from line")
            proc = pb.start(path, a.game, fresh=fresh)
            word = pb.follow(say, wait=wait, to_end=to_end, proc=proc)
            return 2 if word in ("failed", "dead") else 0
        elif v == "explore":
            print("\n".join(_explore(s, rest)))
        elif v == "explore-game":
            # fk sim game CMD ... in explore mode: the command into the episode's trajectory
            s.explore_game(json.loads(one("JSON")))
        elif v == "game":
            # 92-sim-cli: any game command on the planner, its output and exit code as they are.
            # While a play runs: what only reads goes through, and so does lua (said on stderr:
            # what a chunk changes, the play's checkpoints do not know); the rest waits
            if not simmod.game_reads(rest) and pb.running():
                if rest[:1] == ["lua"]:
                    print(f"sim: a play is running ({pb.where(pb.running())}): this Lua runs on "
                          "its game between two of its ticks; what it changes, the play's "
                          "checkpoints do not know", file=sys.stderr)
                else:
                    pb.refuse_if_running(f"fk sim game {' '.join(rest[:1])}")
            return simmod.game_run(s, rest, cwd=os.getcwd())
        elif v == "env":
            print(json.dumps(s.env()))
        elif v == "add-save":
            if len(rest) != 2:
                raise simmod.SimError("fk sim add-save FILE NAME")
            print(s.add_save(rest[0], rest[1]))
        else:
            raise simmod.SimError(f"fk sim {v}: start, stop, status, kickoff, save, load, saves, speed, "
                                  "run, until, place, paste, remove, decon, play, read, explore, "
                                  "game CMD ARGS... (any game command on the planner), env")
    except (simmod.SimError, OSError, link.LinkError, ValueError) as exc:
        print(f"sim: {exc}", file=sys.stderr)
        return 2
    return 0


def _replica(a):
    """fk replica GAME [start|setup|pull] (3.3, fkcore.replica)."""
    from . import link, replica
    from . import sim as simmod
    s = simmod.Sim(os.path.dirname(os.path.abspath(a.game)))
    try:
        if a.verb in ("start", "setup") and (a.verb == "setup" or not os.path.exists(s.exe)):
            print(f"replica: Factorio at {replica.setup(s, a.version)}")
        if a.verb in ("start", "pull"):
            if a.verb == "start" and s.state() is not None:
                raise simmod.SimError("the planner is running (fk sim stop first, or fk replica "
                                      "GAME pull then fk sim load live)")
            print(replica.pull(s, a.name))
        if a.verb == "start":
            print(s.start(a.name))
            print("\n".join(replica.env_lines(s)))
    except (replica.ReplicaError, simmod.SimError, OSError, link.LinkError) as exc:
        print(f"replica: {exc}", file=sys.stderr)
        return 2
    return 0


def _explore(s, rest):
    """fk sim explore on|next|status|off|archive|best|reset (2.0.64, fkcore.explore)."""
    from . import explore
    from . import sim as simmod
    verb = rest[0] if rest else "status"
    opts, args, i = {}, [], 1
    while i < len(rest):
        if rest[i].startswith("--") and i + 1 < len(rest):
            opts[rest[i][2:]] = rest[i + 1]
            i += 2
        else:
            args.append(rest[i])
            i += 1
    num = lambda k, f: f(opts[k]) if k in opts else None     # noqa: E731
    if verb == "on":
        auto = opts.get("auto")
        return s.explore_on(base=num("base", float), dist=num("dist", int),
                            budget=num("budget", int), chunk=num("chunk", int),
                            prior=num("prior", int), seed=num("seed", int),
                            minutes=num("minutes", float),
                            auto=None if auto is None else int(auto not in ("off", "0", "no")),
                            pick=opts.get("pick"), rise=num("rise", float),
                            steps=num("steps", int))
    if verb == "next":
        return s.explore_next(num("seed", int))
    if verb == "off":
        return [s.explore_off()]
    arch = s.archive()
    base = float(arch.settings["base"])
    if verb == "status":
        # the player's view: the round and its manifest, never the cells (2.0.65)
        ep, st = arch.episode, arch.settings
        out = [f"explore: {'on' if arch.on else 'off'}; settings "
               + ", ".join(f"{k} {v}" for k, v in sorted(st.items()))]
        if ep is not None:
            tick = s.tick() if s.state() else ep["start"]
            used = tick - int(ep["start"])
            mins = (time.time() - float(ep.get("wall", time.time()))) / 60
            out.append(f"  round {ep['n']}: {used:,} ticks in"
                       + (f" of {int(st['budget']):,}" if int(st["budget"] or 0) else "")
                       + f", {mins:.0f} min"
                       + (f" of {float(st['minutes']):g}" if float(st.get('minutes') or 0) else "")
                       + (f"; over: {ep['ended']}" if ep.get("ended") else ""))
            out.append(f"  manifest: {arch.goal_text()}")
        return out
    if verb == "archive":
        n = int(args[0]) if args else 15
        pos, path = arch.positions()
        if pos:
            # 2.0.67: the map, highest V first; * marks the best path
            ranked = sorted(arch.cells.items(), key=lambda kv: (-pos[kv[0]][0],
                                                                int(kv[1]["tick"])))[:n]
            out = [f"explore archive: {len(arch.cells)} cells at base {base:g}, highest V first "
                   f"(V: log2 of worth in raw units, research folded in; H: off the best path, "
                   f"{len(path)} cells long, marked *)"]
        else:
            ranked = arch.best(n)
            out = [f"explore archive: {len(arch.cells)} cells at base {base:g}, the furthest first "
                   "(levels in all, then the earliest tick)"]
        on = set(path)
        for k, row in ranked:
            top = sorted(row["levels"].items(), key=lambda kv: -kv[1])[:5]
            vh = (f"V {pos[k][0]:6.2f}  H {pos[k][1]:>3}  {'*' if k in on else ' '} "
                  if pos else "")
            out.append(f"  {row['save']:<6} tick {row['tick']:>8}  {vh}"
                       f"{len(row['traj']):>3} actions  visits {row.get('visits', 0)}  "
                       + ", ".join(f"{i} {explore.count_text(l, base)}" for i, l in top))
        return out
    if verb == "best":
        if args:
            k = next((k for k, row in arch.cells.items() if row["save"] == args[0]), None)
            if k is None:
                raise simmod.SimError(f"no cell {args[0]} (fk sim explore archive)")
        else:
            k = arch.best(1)[0][0]
        text = arch.plan(k)
        to = opts.get("to")
        if to:
            with open(to, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
            return [f"explore: the way to cell {arch.cells[k]['save']} written to {to} "
                    "(fk sim play plays it)"]
        return [text.rstrip("\n")]
    if verb == "reset":
        if arch.on:
            raise simmod.SimError("fk sim explore off first")
        import shutil
        shutil.rmtree(arch.root, ignore_errors=True)
        return ["explore: archive cleared (its save states x<k> stay in sim\\write\\saves)"]
    raise simmod.SimError("fk sim explore on [--base 2] [--dist 4] [--budget 36000] "
                          "[--minutes M] [--auto on|off] [--pick grid|uniform|track] [--rise 0.1] "
                          "[--steps 12] [--chunk 600] "
                          "[--prior K] | next | "
                          "status | off | archive [N] | "
                          "best [CELL] [--to plan.sim] | reset")


def _walk(a, cat):
    """fk walk (3.0, PLAN-3.0 3f): what a machine waits on, up and down its nets (fkcore.walk)."""
    from . import walk
    parts = a.what.split(",")
    box = len(parts) == 4

    frame = _area(a.frame) if a.frame else None

    def body(dump):
        w = walk.infer(dump, cat)
        if frame:
            return walk.summary(w)[:1] + walk.crossings(w, frame)
        if box:
            return walk.summary(w)
        root = walk.find_root(w, a.what)
        if root is None:
            return walk.summary(w)[:1] + [f"walk: nothing to walk at {a.what}"]
        return walk.summary(w)[:1] + walk.tree(w, root, a.up, a.down)

    if a.frm:
        with open(a.frm, encoding="utf-8") as fh:
            print("\n".join(body(json.load(fh))))
        return 0
    if frame:
        # what reaches over the edge from outside: an underground's far end, a long hand
        m = 12
        area = (frame[0] - m, frame[1] - m, frame[2] + m, frame[3] + m)
    elif box:
        area = _area(a.what)
    else:
        try:
            x, y = (float(v) for v in parts)
        except ValueError:
            raise SystemExit("error: walk from the game takes X,Y or X0,Y0,X1,Y1 (a net or a key "
                             "needs --from)")
        r = a.radius
        area = (math.floor(x) - r, math.floor(y) - r, math.floor(x) + r + 1, math.floor(y) + r + 1)

    def run(r):
        dump = walk.read(r, a.surface, area)
        if a.save:
            with open(a.save, "w", encoding="utf-8") as fh:
                json.dump(dump, fh)
        return body(dump)
    return _world(a, cat, "walk", run)


def _adopt_edits(a, cat):
    """fk adopt PLACEMENT_ID|AREA|X,Y[;X,Y] [--write] (3.1): the world edits inside, each turned
    into source as far as a small step goes (fkcore.adopt.propose): a changed setting is a
    proposed set line (a diff of the module source; --write appends it), a carrier next to a net
    is V1's carrier adoption (--into), the rest needs a Literal patch."""
    import math
    from . import adopt, apply as applymod, look, own as ownmod, paste as pastemod, placements
    sf, _surface_lay, _lay_path, s = _composed(a.game, cat)
    text = a.what
    if placements.is_area(text) or not re.fullmatch(r"[-\d.,; ]+", text):
        area, head, rec = _area_or_placement(a.game, text)     # any surface's placement
        if rec is not None and rec.surface != sf.name:
            sf, s = _scope(a.game, cat, None, rec)
    else:
        tiles = [tuple(math.floor(float(v)) for v in t.split(","))
                 for t in text.replace(";", " ").split()]
        xs, ys = [t[0] for t in tiles], [t[1] for t in tiles]
        area, head = (min(xs) - 1, min(ys) - 1, max(xs) + 2, max(ys) + 2), None
    carriers = fkp.CARRIER_TYPES

    def nets_near(t):
        near = set()
        for x, y in t["tiles"]:
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                key = s.tiles.get((nx, ny))
                if key is not None:
                    e = s.entities[key]
                    if e.attrs.get("net") and cat.kind(e.name) in carriers:
                        near.add(f"{e.plot}/{e.attrs['net']}" if e.plot else e.attrs["net"])
        return sorted(near)

    def body(r):
        items, _notes = look.net_items(a.game, sf, cat)
        recs = placements.explaining(placements.load(a.game, sf.name), s)
        own = ownmod.load(a.game, sf.name)
        rep = applymod.diff(r, s, cat, area, sf, items, own=own,
                            force=sf.force_name, placements=recs, tag="adopt")
        modules = {p.factory: p.module for p in sf.places.values()}
        props = adopt.propose(rep.settings or [], cat, modules)
        # 68-paste P4: a design row a foreign machine of its group and size holds (a hand-built
        # T1 under a T2) becomes the instance's building, so the design holds what stands
        held = pastemod.classify(rep, s, cat, own=own).of("refuse")
        tiers = adopt.machine_proposals(held, s, cat, modules)
        lines = ([head] if head else []) + [
            f"adopt {text}: {len(props)} setting changes on standing design entities"]
        texts = {}
        for p in props:
            if p.module and p.module not in texts:
                path = os.path.join(a.game, f"{p.module}.fk")
                texts[p.module] = None
                if os.path.exists(path):
                    with open(path, encoding="utf-8") as fh:
                        texts[p.module] = fh.read()
            lines += [f"  {ln}" for ln in p.diff_lines(texts.get(p.module))]
        if rep.settings_error:
            lines.append(f"  settings not read ({rep.settings_error})")
        if tiers:
            lines.append(f"  {len(tiers)} design machines held by a foreign one of their group "
                         "and size:")
        for p in tiers:
            ln = None
            path = os.path.join(a.game, f"{p.module}.fk") if p.module else None
            if p.line and path and os.path.exists(path):
                with open(path, encoding="utf-8") as fh:
                    src = fh.read()
                at = adopt._inst_line(src, p.inst)
                ln = src.splitlines()[at] if at is not None else None
            if ln is not None:
                lines += [f"  @@ {p.module}.fk ({p.note})", f"  -{ln}",
                          f"  +{adopt.retier(ln, p.line.split('=', 1)[1])}"]
            else:
                lines.append(f"    {p.note}")
        foreign = [v for v in rep.verdicts if v.verdict in ("conflict", "marked", "placed")
                   or (v.verdict == "unowned" and v.action != "own")]
        if foreign:
            lines.append(f"  {len(foreign)} things stand here that the design does not have:")
        for v in foreign:
            t = {"tiles": cat.tiles(v.name, float(v.x), float(v.y), 0) if cat.has_entity(v.name)
                 else [(math.floor(v.x), math.floor(v.y))]}
            who = v.owner or (f"hand edit by {v.actor}" if v.actor and v.actor != "unknown"
                              else "unknown")
            near = nets_near(t) if cat.has_entity(v.name) and cat.kind(v.name) in carriers else []
            where = f"{fkp.fmt(v.x)},{fkp.fmt(v.y)}"
            if near:
                lines.append(f"    {v.name} at {where} ({who}): a carrier next to net "
                             f"{', '.join(near)}: fk adopt {where} --into {near[0]} takes it into "
                             "the net")
            else:
                lines.append(f"    {v.name} at {where} ({who}): needs a Literal patch: fk capture "
                             f"--from {','.join(str(int(c)) for c in area)} --into captured/patch.json, "
                             "then Literal<file=\"captured/patch.json\"> @(x, y) in the module")
        if a.write:
            done = adopt.write_proposals(a.game, props)
            lines += [f"wrote {m}.fk: {ln}" for m, ln in done]
            done_t = adopt.write_retiers(a.game, tiers)
            lines += [f"wrote {m}.fk: {new} (was: {old}); the next build mates what stands"
                      for m, old, new in done_t]
            if not done and not done_t:
                lines.append("  nothing written: no set line or building to write")
        elif any(p.line for p in props) or any(p.line for p in tiers):
            lines.append("  --write " + ("appends these set lines to the module files (after "
                                         "the instance's line)" if any(p.line for p in props)
                                         else "writes these into the module files")
                         + ("; a building goes into its instance's line"
                            if any(p.line for p in tiers) else ""))
        return lines
    return _world(a, cat, "adopt", body)


def _adopt(a, cat):
    import math
    from . import adopt, link, scene
    if not a.into:
        return _adopt_edits(a, cat)
    factory, _, net = a.into.partition("/")
    if not net:
        print("error: --into FACTORY/NET", file=sys.stderr)
        return 2
    # 2.2 (FRICTION ~4480k): a tile is the floor of a position, so -128.5 is tile -129 (int()
    # truncated it to -128, the tile beside it)
    tiles = [tuple(math.floor(float(v)) for v in t.split(",")) for t in a.what.replace(";", " ").split()]
    sf, surface_lay, lay_path, s = _composed(a.game, cat)
    place = next((p for p in sf.places.values() if p.factory == factory), None)
    if place is None or factory not in surface_lay.plots:
        print(f"error: no factory {factory} on {sf.name}", file=sys.stderr)
        return 2
    r = _game_link("adopt")
    if r is None:
        return 2
    xs, ys = [t[0] for t in tiles], [t[1] for t in tiles]
    with r:
        live = scene.from_capture(link.snapshot(r, sf.name, (min(xs) - 1, min(ys) - 1,
                                                            max(xs) + 2, max(ys) + 2), "adopt"))
    things = [t for t in live["things"] if (math.floor(t["x"]), math.floor(t["y"])) in set(tiles)
              and not t["ghost"]]
    if len(things) != len(tiles):
        print(f"error: found {len(things)} built entities on {len(tiles)} tiles", file=sys.stderr)
        return 2
    fpath = os.path.join(a.game, f"{place.module}.fkp")
    lay = fkp.load(fpath)
    try:
        keys, covered = adopt.adopt(lay, surface_lay.plots[factory], things, net, cat,
                                    surface_lay.marks)
    except adopt.AdoptError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    fkp.save(lay, fpath, cat)
    for name in covered:
        surface_lay.marks.pop(name, None)
    fkp.save(surface_lay, lay_path, cat)
    print(f"adopted into {factory}/{net}: {', '.join(keys)}"
          + (f"; marks cleared: {', '.join(covered)}" if covered else ""))
    return 0


def _read_terrain(a):
    """Read the bare world through the game link (FK_LINK=on) into <name>.terrain.json."""
    from . import link, terrain
    if not link.enabled():
        print("read-terrain: skipped, FK_LINK is not on (FK_LINK=on uses the game link)",
              file=sys.stderr)
        return 2
    area = tuple(int(v) for v in a.area.split(","))
    if len(area) != 4 or area[2] <= area[0] or area[3] <= area[1]:
        print(f"error: --area X0,Y0,X1,Y1 with X1 > X0 and Y1 > Y0, got {a.area}", file=sys.stderr)
        return 2
    owned, force, grid_at = None, "player", None
    if a.entities:
        # 3.1: the design's tiles (the diff's business) and the toolkit's own record are not
        # obstacles; everything else built in the area is
        from . import look, own
        cat = Catalog.load()
        try:
            sf, _lay, _path, composed = look.composed(a.game, cat)
            force = sf.force_name or force
            # 3.5 (PLAN-POWER P1, Rory 11-11): the surface's ``power grid X,Y`` names the grid
            grid_at = sf.power_grid if sf.name == a.surface else None
            record = own.load(a.game, sf.name) if sf.name == a.surface else None
            owned = terrain.owned_tiles(composed if sf.name == a.surface else None,
                                        (record or {}).values(), cat)
        except (surfacemod.SurfaceError, OSError, ValueError, KeyError) as exc:
            print(f"read-terrain --entities: no design read ({exc}): every standing entity "
                  "there is an obstacle", file=sys.stderr)
            owned = set()
    try:
        with link.connect() as r:
            data = terrain.read(r, a.surface, area)
            ents = (terrain.read_entities(r, a.surface, area, owned, force=force,
                                          grid_at=grid_at, cat=cat)
                    if a.entities else None)
    except (OSError, link.LinkError) as exc:
        print(f"error: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    os.makedirs(a.game, exist_ok=True)
    path = os.path.join(a.game, f"{a.name}.terrain.json")
    got, note = terrain.from_dict(data), None
    if ents is not None:
        got = terrain.with_entities(got, *ents)
    # 2.1.3: an area is read into the file, never over it (the 10-29 run's north read dropped the
    # whole base's terrain); --replace writes the one area alone, as before
    if os.path.exists(path) and not a.replace:
        try:
            had = terrain.load(path)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            had, note = None, f"the old {a.name}.terrain.json did not load ({exc}): replaced"
        if had is not None and had.surface != got.surface:
            had, note = None, f"the old file is of surface {had.surface}: replaced"
        if had is not None:
            got = terrain.combine(had, got)
            note = f"merged into the old {','.join(str(v) for v in had.area)}"
    terrain.save(got, path)
    print("\n".join(terrain.summary(got, a.name)))
    if note:
        print(note)
    print(f"wrote {path}")
    return 0


def _robots(a, cat):
    """``robots [--area A] [--force F]`` (3.1, fkcore.robots.report): the roboports that stand,
    read once, against the design's logistic chests. A read and a report; it changes nothing."""
    from . import link, robots
    area = _area(a.area)
    sf, s = _scope(a.game, cat, getattr(a, "surface", None))
    force = a.force or sf.force_name
    chests = [(k, e.name, float(e.x), float(e.y)) for k, e in s.entities.items()
              if e.name in robots.LOGISTIC_CHESTS and not e.attrs.get("dnp")]

    def body(r):
        tag = f"robots-{os.getpid()}"
        rows = link.read_output(r, robots.lua_standing(sf.name, force, tag), tag, "roboports",
                                keep=False)
        return robots.report(robots.standing_rows(rows, cat), chests, cat, area).lines(sf.name)
    return _world(a, cat, "robots", body)


def _quality_plan(a, cat):
    """``quality ITEM RATE`` (4.1, fkcore.qualityplan): the quality calculator."""
    from . import qualityplan
    try:
        rate = plan.parse_rate(a.rate)
        p = qualityplan.plan_quality(
            cat, a.item, rate, target=a.to, source=a.frm, top=a.top, machine=a.machine,
            modules=a.modules, final_modules=a.final_modules, recycler=a.recycler,
            recycler_modules=a.recycler_modules, recipe=a.recipe, once=a.once)
    except (plan.PlanError, qualityplan.QualityPlanError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(qualityplan.report(p))
    return 0


def _plan(a, cat):
    """``plan ITEM RATE`` or ``plan ITEM --machines N`` (fkcore.plan): Rory, 2026-10-21, asked
    whether an agent can easily work out how many miners 15 blue science assemblers need."""
    try:
        rate = None if a.rate is None else plan.parse_rate(a.rate)
        p = plan.plan(cat, a.item, rate, a.machines, a.asm, a.furnace, a.mining_productivity,
                      plan.parse_recipes(a.recipe), [x for x in a.raw.split(",") if x],
                      modules=a.modules, beacons=a.beacons, beacon=a.beacon)
    except plan.PlanError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(plan.report(p))
    return 0


def _render(lay, cat):
    w, h = lay.size
    surface = fkp.loads(f"fkp 1 surface view\nplot {lay.name} at 0,0 rot 0 size {w}x{h}\n")
    return compose.render(compose.compose(surface, {lay.name: lay}, cat), cat, (0, 0, w, h))


#: 5.0.1 (exp10): what argparse takes for a negative number, not an option: a coordinate list too
#: (``fk inspect -19,4,-3,14``, ``fk own . -40,-12,-20,0``), as well as -3 and -.5
_NEGATIVE = re.compile(r"^-\d+(\.\d+)?(,-?\d+(\.\d+)?)*$|^-\d*\.\d+$")


def _coords_not_options(parser):
    """Every parser and subparser reads a word like ``-19,4,-3,14`` as a value (argparse's own
    rule knows only ``-3`` and ``-.5``; no option of fkcore looks like a number)."""
    parser._negative_number_matcher = _NEGATIVE
    for act in parser._actions:
        if isinstance(act, argparse._SubParsersAction):
            for p in set(act.choices.values()):
                _coords_not_options(p)


def _glue(argv):
    """argparse reads ``--area -320,-288,256,288`` as two options: glue a coordinate list that
    starts with a minus to its flag (``--area=-320,...``)."""
    if argv and argv[0] == "request":
        # ``request GAME -30,74 ITEM N``: a position that starts with a minus is no option
        opts, pos, i = [], [], 1
        while i < len(argv):
            if argv[i] in ("--name", "--inventory") and i + 1 < len(argv):
                opts += argv[i:i + 2]
                i += 2
            elif argv[i].startswith(("--name=", "--inventory=")) or argv[i] in ("-h", "--help"):
                opts.append(argv[i])
                i += 1
            else:
                pos.append(argv[i])
                i += 1
        return ["request"] + opts + (["--"] + pos if pos else [])
    if argv and argv[0] == "inspect":
        # ``inspect GAME -60,-100,20,20``: an area that starts with a minus is no option
        return ["inspect"] + [f"--where={v}" if re.fullmatch(r"-[\d.]+(,-?[\d.]+)+", v) else v
                               for v in argv[1:]]
    out, i = [], 0
    while i < len(argv):
        if argv[i] in ("--area", "--at") and i + 1 < len(argv) \
                and re.fullmatch(r"-\d+(,-?\d+)+", argv[i + 1]):
            out.append(f"{argv[i]}={argv[i + 1]}")
            i += 2
        else:
            out.append(argv[i])
            i += 1
    return out


def _build_extra(a):
    """``fk build``'s options as ``--with`` specs for the script's lines."""
    extra = list(a.extra) + ([f"route --again {a.reroute}"] if a.reroute else [])
    if a.confirm or a.over_foreign or a.hold:
        from . import togame
        have = {ln.cmd for ln in flow.parse(togame.script_text(a.script), a.script)}
        if a.confirm:
            extra += [f"{s} --confirm" for s in ("diff", "apply") if s in have]
        # 68-paste P4: fk own for this build's foreign things; make-before-break
        if a.over_foreign:
            extra += [f"{s} --over-foreign" for s in ("diff", "apply") if s in have]
        if a.hold and "apply" in have:
            extra.append("apply --hold")
    return extra


def _load_build(path):
    """A ``.py`` build script's module: its ``build(b)`` function, and ``STOP_ON`` and
    ``SIZED`` where it has them (``script.to_python`` writes both)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "fk_build_" + os.path.splitext(os.path.basename(path))[0].replace(".", "_"), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not callable(getattr(mod, "build", None)):
        raise flow.FlowError(f"{path}: a build script defines build(b)")
    return mod


def _build(a, cat):
    """``fk build SCRIPT`` (SPEC B6, B2, B3): the script run as a build here, or started on its
    own (``--background``), waited for (``--wait``) or asked to stop (``--stop``). A ``.py``
    script is ``fkcore.script``'s; a ``.fkb`` is read into the same calls, and its game lines
    run after the build, on the layout it wrote (``fkcore.togame``)."""
    from . import background, script as scriptmod, togame
    root = os.path.dirname(os.path.abspath(a.script))
    if a.stop:
        return background.request_stop(root)
    if not a.fresh and not a.wait and background.stopped_fresh(root):
        # the nets a stopped --fresh build laid are not the committed layout's: fresh again
        print("fk build: the last build here was --fresh and did not reach its end; this one is "
              "--fresh too (the nets it laid were not laid for the committed layout)")
        a.fresh = True
    argv = []
    for flag, val in (("--from", a.frm), ("--to", a.to), ("--reroute", a.reroute)):
        argv += [flag, val] if val else []
    for e in a.extra:
        argv += ["--with", e]
    argv += [f for f, on in (("--confirm", a.confirm), ("--over-foreign", a.over_foreign),
                             ("--hold", a.hold), ("--fresh", a.fresh),
                             ("--no-game", a.no_game)) if on]
    if a.background:
        code, _pid = background.start(a.script, argv)
        return background.wait(root, a.max) if a.wait and code == 0 else code
    if a.wait:
        return background.wait(root, a.max)
    label = " ".join([os.path.basename(a.script)] + argv)
    try:
        with background.Watch(root, label=label) as w:
            try:
                extra = _build_extra(a)
                if a.script.endswith(".py"):
                    if a.frm or a.to or a.extra or a.reroute:
                        raise flow.FlowError("a .py build takes no --from, --to, --with or "
                                             "--reroute: it is its own script, change it there")
                    mod = _load_build(a.script)
                    code, _ctx = scriptmod.run(
                        mod.build, root, name=os.path.basename(a.script), cat=cat, echo=w.echo,
                        stop_on=getattr(mod, "STOP_ON", ()), sized=getattr(mod, "SIZED", True),
                        fresh=a.fresh, watch=w, game=False)
                    # 5.0.1: its GAME lines (none unless it names them) on the layout it wrote
                    if code == 0 and not a.no_game:
                        code = togame.after_build(a.script, cat, extra, echo=w.echo)
                else:
                    if a.frm or a.to:
                        code, _ctx = flow.run(a.script, a.frm, a.to, cat, echo=w.echo,
                                              extra=extra, fresh=a.fresh, watch=w, game=False)
                    else:
                        code, _ctx = scriptmod.run_fkb(a.script, cat, echo=w.echo, extra=extra,
                                                       fresh=a.fresh, watch=w, game=False)
                    if code == 0 and not a.no_game:
                        code = togame.after_build(a.script, cat, extra, a.frm, a.to, echo=w.echo)
            except (flow.FlowError, surfacemod.SurfaceError, OSError) as exc:
                print(f"error: {exc}", file=sys.stderr)
                code = 2
                w.done(code, str(exc))
            else:
                w.done(code)
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return code


def _to_game(a, cat):
    """``fk diff LAYOUT`` and ``fk apply LAYOUT`` (SPEC B3, ``fkcore.togame``): a written
    layout against the game. 2 when there is no layout, or no game link (with ``--script`` a
    line with no link says it was skipped and the exit is 0, as a build's own game lines did)."""
    from . import togame
    layout = a.layout if a.cmd == "apply" else a.game
    how = {"cat": cat}
    try:
        togame.folder(layout)
    except togame.GameError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if a.script:
        extra = list(a.extra)
        path = os.path.join(togame.folder(layout), a.script) if not os.path.isabs(a.script) \
            else a.script
        try:
            have = {ln.cmd for ln in flow.parse(togame.script_text(path), a.script)}
        except (OSError, flow.FlowError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        for s in ("diff", "apply"):
            if s in have:
                extra += [f"{s} --confirm"] if a.confirm else []
                extra += [f"{s} --over-foreign"] if a.over_foreign else []
        if a.yes and "diff" in have:
            extra.append("diff --yes")
        if a.cmd == "apply" and a.hold and "apply" in have:
            extra.append("apply --hold")
        code, ctx = togame.run(a.cmd, layout, script=a.script, extra=extra, frm=a.frm, to=a.to,
                               **how)
    elif a.cmd == "apply":
        code, ctx = togame.apply(layout, confirm=a.confirm, over_foreign=a.over_foreign,
                                 hold=a.hold, area=a.area, plot=a.plot, **how)
    else:
        code, ctx = togame.diff(layout, stock=a.stock, confirm=a.confirm, yes=a.yes,
                                over_foreign=a.over_foreign, area=a.area, plot=a.plot, **how)
    if ctx is not None and ctx.link_error and not a.script:
        return 2                               # nothing was read or written: no game
    return code                                # a script's lines say they were skipped, as ever


def _design(a):
    """3.0 ``fk status|hold|unhold|unroute|seed``: the design database's net files
    (``fkcore.design``), read even while a build runs; a hold written now is taken when the router
    reaches that net."""
    from . import compiled as compiledmod
    from . import design
    out = os.path.join(a.game, "out")
    factories = design.factories(out)
    built = []
    if a.cmd == "status" and a.net is None:
        from . import background
        built = background.status_lines(a.game)          # the build that runs or ran here
        if built:
            print("\n".join(built))
    if not factories and built:
        return 0
    if not factories:
        print(f"error: no net files under {os.path.join(out, 'design')}: no route step has run "
              "since 3.0", file=sys.stderr)
        return 2
    if a.cmd == "status":
        for f in factories:
            if a.net is None or a.net in design.read_all(out, f):
                print("\n".join(design.status_lines(out, f, a.net)))
        if a.net is None:
            print("\n".join(compiledmod.status_lines(out)))    # 3.1: the compile store
        return 0
    where = [f for f in factories if a.net in design.read_all(out, f)]
    if a.cmd == "seed" and a.pieces and not where and len(factories) == 1:
        where = factories
    if not where:
        print(f"error: no net file for {a.net} (fk status {a.game} lists them)", file=sys.stderr)
        return 2
    if a.cmd == "seed":
        ents = None
        if a.pieces:
            try:
                lay = fkp.loads("fkp 1 factory x\n" + "\n".join(
                    f"e ~seed/{k} {p}" for k, p in enumerate(a.pieces)) + "\n")
            except ValueError as exc:
                print(f"error: a piece is 'NAME X,Y DIR [ug=in|out]', as a net file writes "
                      f"its carriers: {exc}", file=sys.stderr)
                return 2
            ents = [lay.entities[f"~seed/{k}"] for k in range(len(a.pieces))]
        for f in where:
            if design.seed(out, f, a.net, ents) is None:
                print(f"error: {f} net {a.net} has no carriers to keep: give the pieces "
                      "(fk seed NET 'splitter 11,30 S')", file=sys.stderr)
                return 2
            n = len(ents) if ents is not None else len(design.read_all(out, f)[a.net]["ents"])
            print(f"{f} net {a.net}: seeded with {n} carriers; the next build lays the rest of "
                  "it through them (fk route NET does it now)")
        return 0
    status, why = {"hold": ("held", ""), "unhold": ("routed", ""),
                   "unroute": ("unrouted", design.UNROUTED_BY_YOU + " (fk unroute)")}[a.cmd]
    for f in where:
        design.set_status(out, f, a.net, status, why)
        print(f"{f} net {a.net}: {status}" + {
            "hold": "; its route stands as it is in every build until fk unhold",
            "unhold": "; the next build judges its route as any other",
            "unroute": "; the next build routes it again"}[a.cmd])
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m fkcore", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("file")
    c.add_argument("--module", default=None, metavar="NAME",
                   help="a file that places nothing: which of its sealed modules to check alone")
    ms = sub.add_parser("migrate-surface", description="write the world design (the root .fk) from "
                                                       "a game codebase's place lines, and add "
                                                       "`design` to its surface file (2.0.43, "
                                                       "PLAN-GLOBAL phase B)")
    ms.add_argument("game")
    ms.add_argument("--mode-only", dest="mode_only", action="store_true",
                    help="3.1: only write an old `mode` line as the surface's properties")
    mo = sub.add_parser("migrate-origins", description="3.0.1: rewrite a design's turned "
                        "@(x, y, rot r) hints from the turned frame's corner to the instance's "
                        "origin, so it lays what it laid before (fkcore.origins)")
    mo.add_argument("file", help="the factory's .fk (its imports are rewritten too)")
    mo.add_argument("--write", action="store_true", help="write the files (default: show)")
    mf = sub.add_parser("migrate-frames", description="5.1: rewrite what the 5.1 readings move "
                        "(single machines turned about their origin, Stacks growing north or west "
                        "from their origin, a Bus's port letters its own) so the design lays what "
                        "it laid before, and check that it does (fkcore.migrate_frames)")
    mf.add_argument("files", nargs="+", help="the factory's .fk (its imports are rewritten too), "
                    "several, or a folder (every .fk in it, read together: run it once)")
    mf.add_argument("--write", action="store_true", help="write the files (default: show)")
    ly = sub.add_parser("layout", description="place the instances that have no @(x, y) hint by "
                        "routability (PLAN-4.0 part P, fkcore.layout): prints one source line per "
                        "instance placed and a routability report; --write puts the hints into the "
                        "file")
    ly.add_argument("file")
    ly.add_argument("module", nargs="?", default=None,
                    help="a sealed module's name: lay out its instances inside its frame")
    ly.add_argument("--all", action="store_true", help="move the placed instances too")
    ly.add_argument("--write", action="store_true", help="write the hints into the file")
    ly.add_argument("--sweeps", type=int, default=None, help="the cap on sweeps (default 150)")
    ly.add_argument("--plot", default=None, metavar="WxH",
                    help="the top level's frame (default: the surface file's plot, else room)")
    ly.add_argument("--avoid", default="", metavar="FP",
                    help="PLAN-FOOTPRINT: no instance or frame may cover this footprint (a saved "
                         "name or an expression, fk fp)")
    ly.add_argument("--within", default="", metavar="FP",
                    help="PLAN-FOOTPRINT: instances and frames stand inside this footprint only")
    ly.add_argument("--from", dest="from_out", nargs="?", const="out", default=None, metavar="OUT",
                    help="a round of the loop from the last build's OUT (default: out beside the "
                         "file): its real carriers per net stand for the estimate in the report "
                         "(real -> estimated), its negotiation history (pressure.json) "
                         "seeds the price field, and the placed instances move (--all); then "
                         "fk build again")
    cm = sub.add_parser("compact", description="52-compact: squeeze sealed modules round what "
                        "they hold (the layout Lagrangian with a pull toward the frame's centre, "
                        "the frame shrunk to its bodies plus a margin, fkcore.compact); --world "
                        "re-places them round what is pinned; --build FKB --loop N builds on "
                        "paper after each round and keeps the best round that routes")
    cm.add_argument("file")
    cm.add_argument("modules", nargs="*", help="the sealed modules to squeeze (default: every "
                    "top-level sealed module with placed instances inside)")
    cm.add_argument("--pull", type=int, default=200, help="milli-tiles per tile per 100 tiles "
                    "of footprint (default 200)")
    cm.add_argument("--gap", type=int, default=1, help="free tiles between two bodies (default 1)")
    cm.add_argument("--margin", type=int, default=2, help="free tiles round the bodies inside "
                    "the frame (default 2)")
    cm.add_argument("--squeezes", type=int, default=20, help="squeezes per module at most")
    cm.add_argument("--jobs", type=int, default=4, help="modules squeezed at once (default 4)")
    cm.add_argument("--write", action="store_true", help="write sizes, ports and hints")
    cm.add_argument("--world", action="store_true", help="then re-place the top level "
                    "(fk layout FILE --all --write)")
    cm.add_argument("--build", default=None, metavar="FKB", help="the loop: build FKB on paper "
                    "(--to write_layout) after every round")
    cm.add_argument("--loop", type=int, default=3, help="rounds of the loop (default 3)")
    ct = sub.add_parser("contract", description="every sealed module's contract: each port's "
                        "direction, item, rate at full speed, where it crosses and what it got "
                        "(fkcore.contract)")
    ct.add_argument("file")
    r = sub.add_parser("rates")
    r.add_argument("file")
    r.add_argument("--module", default=None, metavar="NAME",
                   help="a file that places nothing: which of its sealed modules to model alone")
    r.add_argument("--unbounded", default="")
    r.add_argument("--share", default="appetite", choices=("appetite", "level"))
    r.add_argument("--chain", default="")
    r.add_argument("--hand", type=int, default=None)
    r.add_argument("--bulk-hand", type=int, default=None)
    pl = sub.add_parser("plan", description="the machines, furnaces and drills a rate takes, "
                        "per item of its recipe tree (fkcore.plan)")
    pl.add_argument("item")
    pl.add_argument("rate", nargs="?", help="1/s, 60/min or 0.5/h (a bare number is /s)")
    pl.add_argument("--machines", type=float, metavar="N",
                    help="what N machines of ITEM's recipe make")
    pl.add_argument("--asm", default="assembling-machine-2", choices=plan.ASSEMBLERS)
    pl.add_argument("--furnace", default="stone-furnace", choices=plan.FURNACES)
    pl.add_argument("--mining-productivity", type=int, default=0, metavar="LEVEL",
                    help="the research level: +10%% ore a level")
    pl.add_argument("--recipe", default="", metavar="ITEM=RECIPE,...",
                    help="make ITEM with RECIPE (petroleum-gas=advanced-oil-processing)")
    pl.add_argument("--raw", default="", metavar="ITEM,...",
                    help="items that come in from elsewhere: not planned further")
    pl.add_argument("--modules", default=None, metavar="MODULE[|MODULE...]",
                    help="modules in every crafter with slots (speed-module-3, "
                         "productivity-module-3@rare, or slot by slot a|b|c|d)")
    pl.add_argument("--beacons", type=int, default=0, metavar="N",
                    help="beacons around every crafter (with --beacon MODULE, two each)")
    pl.add_argument("--beacon", default=None, metavar="MODULE")
    qp = sub.add_parser("quality", description="the quality calculator: crafters, recyclers "
                        "and input for a rate of an item at a quality (fkcore.qualityplan)")
    qp.add_argument("item")
    qp.add_argument("rate", help="1/s, 60/min or 0.5/h of the item at --to or above")
    qp.add_argument("--to", default="legendary", help="the target quality (default legendary)")
    qp.add_argument("--from", dest="frm", default="normal",
                    help="the ingredients' quality (default normal)")
    qp.add_argument("--top", default=None,
                    help="the highest quality the force has unlocked (default: all)")
    qp.add_argument("--machine", default=None,
                    help="the crafter, at a quality: assembling-machine-3@legendary (default: "
                         "an assembling-machine-3 where it can, else the machine that crafts it)")
    qp.add_argument("--recipe", default=None, help="the recipe (default: the item's own)")
    qp.add_argument("--modules", default="quality-module-3",
                    help="the crafters' modules below the target (default quality-module-3)")
    qp.add_argument("--final-modules", default=None,
                    help="the crafters' modules at the target (default productivity-module-3 "
                         "where the recipe takes it; none for none)")
    qp.add_argument("--recycler", default="recycler", help="the recycler, at a quality")
    qp.add_argument("--recycler-modules", default="quality-module-3")
    qp.add_argument("--once", action="store_true",
                    help="one pass with no recycling: what comes out below the target is left")
    for name in ("explain", "unfold"):
        p = sub.add_parser(name)
        p.add_argument("file")
        p.add_argument("inst")
    rd = sub.add_parser("render")
    rd.add_argument("file")
    b = sub.add_parser("build")
    b.add_argument("script")
    b.add_argument("--from", dest="frm")
    b.add_argument("--to")
    b.add_argument("--with", dest="extra", action="append", default=[], metavar="'STEP OPTS'",
                   help="options added to STEP for this build only (repeatable)")
    b.add_argument("--reroute", default="", metavar="NET[,NET]",
                   help="route these nets (or every net inside an instance) again: "
                        "--with 'route --again NET'")
    b.add_argument("--confirm", action="store_true",
                   help="take up what stands built on DNP pieces (diff and apply --confirm)")
    b.add_argument("--over-foreign", action="store_true",
                   help="68-paste: what stands foreign on design rows is taken as the toolkit's "
                        "for this build (fk own for one build), and the paste goes over it")
    b.add_argument("--hold", action="store_true",
                   help="68-paste: make-before-break: the old carriers no new row needs stay up "
                        "until the new rows stand; fk wait built takes them up")
    b.add_argument("--fresh", action="store_true",
                   help="read nothing of the builds before (committed .fkp, last routes, failure "
                        "memo, compiled store): a module's test from a clean slate")
    b.add_argument("--background", action="store_true",
                   help="start the build as a process of its own and return (its lines in "
                        "out/build.log, a line a step and a net in out/build.progress)")
    b.add_argument("--wait", action="store_true",
                   help="wait for the build that runs here (with --background: the one "
                        "just started) and give its exit code")
    b.add_argument("--max", type=float, metavar="SECONDS", help="--wait: no longer than this")
    b.add_argument("--stop", action="store_true",
                   help="ask the build that runs here to stop: it does before its next "
                        "step, or its next net in the route step (exit 3)")
    b.add_argument("--no-game", action="store_true",
                   help="the build only; the script's diff, apply and live stock lines are "
                        "left to fk diff / fk apply")
    apl = sub.add_parser("apply", description="paste a written layout into the game (the "
                        "link, FK_LINK=on). LAYOUT is what a build wrote: the game folder or a "
                        "file in it")
    apl.add_argument("layout")
    apl.add_argument("--script", metavar="NAME.build.fkb",
                    help="run that script's game lines (diff, report_bom --stock live, apply) "
                         "in its order, with its options and its stop_on")
    apl.add_argument("--with", dest="extra", action="append", default=[], metavar="'STEP OPTS'")
    apl.add_argument("--from", dest="frm", help="--script: only its game lines from this step")
    apl.add_argument("--to", help="--script: only its game lines up to this step")
    apl.add_argument("--area", metavar="X0,Y0,X1,Y1")
    apl.add_argument("--plot", metavar="NAME[,NAME]")
    apl.add_argument("--confirm", action="store_true")
    apl.add_argument("--over-foreign", action="store_true")
    apl.add_argument("--hold", action="store_true")
    apl.add_argument("--yes", action="store_true", help="--script: the OK to paste over the hand "
                    "edits the diff lists")
    tp = sub.add_parser("to-python", help="5.0.1: a .fkb build script written out as a Python "
                                           "build script (fkcore.script), its game lines as GAME")
    tp.add_argument("script", help="the .fkb")
    tp.add_argument("--out", help="where to write it (default: SCRIPT with .py for .fkb)")
    tp.add_argument("--force", action="store_true", help="write over a .py that is there")
    sp = sub.add_parser("step", help="3.0: one step of the build script alone, on what the steps "
                                       "before it left (fk route NET, fk place)")
    sp.add_argument("script")
    sp.add_argument("step", help="a step of the script: route, place, report_checks, ...")
    sp.add_argument("nets", nargs="?", default="",
                    help="route only: NET[,NET] (or an instance, every net in it) to lay again")
    sp.add_argument("--with", dest="extra", action="append", default=[], metavar="'STEP OPTS'")
    sp.add_argument("--try", dest="try_", nargs=2, metavar="X,Y",
                    help="how a belt would go from tile A to tile B here; nothing laid")
    sp.add_argument("--avoid", metavar="FP", help="route only: the nets laid keep off this "
                    "footprint (a saved name or an fk fp expression)")
    sp.add_argument("--within", metavar="FP", help="route only: the nets laid stand only on this "
                    "footprint (and beside their own ends)")
    sp.add_argument("--for", dest="for_", metavar="NET[,NET]", help="route only: the nets "
                    "--avoid / --within is for (patterns: mall/*)")
    cp = sub.add_parser("compile", help="3.0: a sealed module's insides routed alone and stored "
                                         "(out/compiled, the compile store); the next build "
                                         "lays them from there")
    cp.add_argument("script")
    cp.add_argument("module")
    st = sub.add_parser("status", help="3.0: the nets as the route step left them (out/design) "
                                        "and the compile store (out/compiled)")
    st.add_argument("game")
    st.add_argument("net", nargs="?")
    for name, what in (("hold", "keep a net's route as it stands, whatever the router would do"),
                       ("unhold", "let the router judge a held net again"),
                       ("unroute", "drop a net's route: the next build routes it again")):
        p = sub.add_parser(name, help=f"3.0: {what}")
        p.add_argument("game")
        p.add_argument("net")
    sd = sub.add_parser("seed", help="3.0: pin carriers of a net (a splitter, a belt) for the "
                                     "router to lay the rest of it through")
    sd.add_argument("game")
    sd.add_argument("net")
    sd.add_argument("pieces", nargs="*", metavar="'NAME X,Y DIR'",
                    help="the carriers to pin (default: the net file's carriers as they stand)")
    lk = sub.add_parser("look")
    lk.add_argument("game")
    lk.add_argument("--source", default="design", choices=("design", "world"))
    lk.add_argument("--area")
    lk.add_argument("--surface", help="--source world: another surface than the game's own (a "
                    "placement id brings its own)")
    lk.add_argument("--notify", choices=("nearby", "all", "off"))
    lk.add_argument("--watch", help="strict | keep | revert | mark DUR, or plots=A,sanctioned=B")
    lk.add_argument("--write-marks", action="store_true")
    lk.add_argument("--zoom", type=int, default=1, choices=(1, 2, 4, 8, 16, 32),
                    help="tiles a cell (2.1): 1 draws every tile; from 8 up, a map with plots")
    lk.add_argument("--layers", default="", metavar="NAME[,NAME]|all",
                    help="robots, power, defense, pollution, pipes, recipes, tags, or all; "
                         "terrain (water, cliffs, ore) and frames (every frame and hull) are "
                         "footprints (PLAN-FOOTPRINT)")
    lk.add_argument("--image", nargs="?", const="", default=None, metavar="PATH",
                    help="write a PNG instead of the text renders (default "
                         "<game>/out/look-X0_Y0_X1_Y1-zN.png) and print its path")
    lk.add_argument("--hand", nargs="?", const="", default=None, metavar="FILE.txt",
                    help="4.0.30: what stands in --area as hand lines (fk hand GAME dump), "
                         "printed or written to FILE.txt, instead of the render")
    lk.add_argument("--fp", action="append", default=[], metavar="EXPR",
                    help="PLAN-FOOTPRINT: draw a footprint (a saved name or an expression, fk fp) "
                         "as a layer of its own; give it again for more")
    fp = sub.add_parser("fp", description="PLAN-FOOTPRINT: a footprint (a set of surface tiles) "
                        "named by an expression, drawn as text or a PNG, and saved: fk fp "
                        "\"net:coal^2 - water\" --image --save corridor")
    fp.add_argument("game")
    fp.add_argument("expr", nargs="?", default="", help="atoms (net:N inst:P entity:N plot:F "
                    "frame:P hull:P claim:P territory:P box:X0,Y0,X1,Y1 tiles:X,Y;X,Y design "
                    "water cliffs blocked standing ore[:N] patch:N#k free live[:N] or a saved "
                    "NAME) joined by + - & with spaces round them; atom^N grows by N")
    fp.add_argument("--and", dest="more", action="append", default=[], metavar="EXPR",
                    help="another footprint drawn with it, in its own colour (up to 6)")
    fp.add_argument("--area", help="clip to X0,Y0,X1,Y1 (and the box drawn; live reads it)")
    fp.add_argument("--zoom", type=int, choices=(1, 2, 4, 8, 16, 32),
                    help="tiles a cell of the text (default: the smallest that fits 160x100)")
    fp.add_argument("--image", nargs="?", const="", default=None, metavar="PATH",
                    help="also write a PNG (default <game>/out/fp-<name>.png)")
    fp.add_argument("--over", default="design", choices=("design", "terrain", "both", "none"),
                    help="what the picture draws under the footprint (default design)")
    fp.add_argument("--save", metavar="NAME", help="write footprints/NAME.fp.json (or a path)")
    fp.add_argument("--remake", metavar="NAME", help="evaluate a saved footprint's expression "
                    "again and save it over itself")
    fp.add_argument("--quiet", action="store_true", help="the summary line only, no text picture")
    wt = sub.add_parser("wait", description="a bounded wait for the ghosts in an area (fkcore.wait)")
    wt.add_argument("game")
    wt.add_argument("what", choices=("built",))
    wt.add_argument("--area")
    wt.add_argument("--name", default="", metavar="ENTITY[,...]",
                    help="wait only for these entities' ghosts")
    wt.add_argument("--max", default="5m", metavar="DUR",
                    help="the bound: 90s, 5m or 1h (default 5m)")
    wt.add_argument("--poll", default="10s", metavar="DUR",
                    help="how often to read the world (default 10s)")
    fr = sub.add_parser("fresh")
    fr.add_argument("game")
    fr.add_argument("--area", required=True)
    al = sub.add_parser("alerts")
    al.add_argument("game")
    al.add_argument("--force")
    st = sub.add_parser("stats")
    st.add_argument("game")
    st.add_argument("--items")
    st.add_argument("--window", default="1min")
    st.add_argument("--fluids", action="store_true")
    st.add_argument("--pollution", action="store_true",
                    help="4.3.0: the pollution graph: emitted and absorbed per entity or tile")
    st.add_argument("--kills", action="store_true",
                    help="4.3.0: the kill graph: what the force killed and what it lost")
    st.add_argument("--built", action="store_true",
                    help="4.3.0: the build graph: entities built and mined")
    st.add_argument("--power", action="store_true",
                    help="4.3.0: an electric network's graph (--network ID or --at X,Y); with "
                         "neither, the surface's networks")
    st.add_argument("--network", type=int, help="with --power: the network's id")
    st.add_argument("--at", help="with --power: X,Y of a pole on the network")
    st.add_argument("--surface", help="4.3.0: another surface (a planet, a platform)")
    st.add_argument("--series", type=int, default=0, choices=range(0, 301), metavar="N")
    st.add_argument("--force")
    st.add_argument("--sample", action="store_true",
                    help="take the run's stats sample when one is due (fkcore.runstats)")
    st.add_argument("--now", action="store_true", help="with --sample: take it now")
    st.add_argument("--history", action="store_true",
                    help="the run's history: research, the latest window and the trend")
    st.add_argument("--page", action="store_true",
                    help="write the run's stats page, out/stats/index.html")
    ch = sub.add_parser("chart")
    ch.add_argument("game")
    ch.add_argument("--force")
    sk = sub.add_parser("stock", description="what the base holds, item by item: in chests and "
                                             "in roboports (a free read, never an alert)")
    sk.add_argument("game")
    sk.add_argument("--force")
    mt = sub.add_parser("material", description="4.0.16: a layout, a stage's difference, a bill "
                                                 "or the stock in materials, and where they go")
    mt.add_argument("game")
    mt.add_argument("files", nargs="*", metavar="FILE.fkp")
    mt.add_argument("--against", metavar="OLD.fkp",
                    help="what FILE adds against OLD (a stage difference)")
    mt.add_argument("--bill", metavar="ITEM=N,...")
    mt.add_argument("--stock", action="store_true",
                    help="the network's stock in materials (the last read; --live reads it now)")
    mt.add_argument("--live", action="store_true", help="read the stock now (the game link)")
    mt.add_argument("--made", action="store_true",
                    help="the share of the plates made that went into each group (the game link)")
    mt.add_argument("--window", default="1min")
    mt.add_argument("--force")
    ca = sub.add_parser("capital", description="working capital: what the base owns in raw "
                                               "units, working against idle (a free read, "
                                               "never an alert)")
    ca.add_argument("game")
    ca.add_argument("--area")
    ca.add_argument("--brief", action="store_true")
    ca.add_argument("--force")
    ca.add_argument("--park")
    ca.add_argument("--why")
    ca.add_argument("--unpark", type=int)
    ca.add_argument("--weight")
    se = sub.add_parser("sense")
    se.add_argument("game")
    se.add_argument("capture")
    se.add_argument("--area", required=True)
    se.add_argument("--write-marks", action="store_true")
    sp = sub.add_parser("split-to-chest")
    sp.add_argument("game")
    sp.add_argument("factory")
    sp.add_argument("net")
    sp.add_argument("name")
    sp.add_argument("--at", required=True)
    sp.add_argument("--requester", action="store_true")
    sp.add_argument("--item")
    sp.add_argument("--rate")
    mg = sub.add_parser("merge")
    mg.add_argument("game")
    mg.add_argument("names")
    mg.add_argument("--into", required=True)
    ins = sub.add_parser("insert")
    ins.add_argument("game")
    ins.add_argument("component_dir")
    ins.add_argument("name")
    ins.add_argument("--into", required=True)
    ins.add_argument("--at", required=True)
    c2n = sub.add_parser("chests-to-net")
    c2n.add_argument("game")
    c2n.add_argument("factory")
    c2n.add_argument("provider")
    c2n.add_argument("requester")
    c2n.add_argument("--net", default="link")
    n2c = sub.add_parser("net-to-chests")
    n2c.add_argument("game")
    n2c.add_argument("factory")
    n2c.add_argument("net")
    n2c.add_argument("--provider", required=True)
    n2c.add_argument("--requester", required=True)
    me = sub.add_parser("measure")
    me.add_argument("game")
    me.add_argument("--area", required=True)
    me.add_argument("--seconds", type=float, default=30.0)
    sm = sub.add_parser("sim")
    sm.add_argument("game")
    sm.add_argument("verb")
    sm.add_argument("rest", nargs=argparse.REMAINDER)
    sp = sub.add_parser("spider", description="4.0.39: the robots' body, a vanilla spidertron "
                        "with personal roboports, no mod (fkcore.spider has every verb)")
    sp.add_argument("game")
    sp.add_argument("verb")
    sp.add_argument("rest", nargs=argparse.REMAINDER)
    cm = sub.add_parser("commons", description="3.4: a shared save's board, claims and journal "
                        "(fkcore.commons), through its gateway")
    cm.add_argument("game")
    cm.add_argument("verb")
    cm.add_argument("rest", nargs=argparse.REMAINDER)
    rp = sub.add_parser("replica", description="3.3: a private copy of the shared save on this "
                        "machine (fkcore.replica): Factorio's headless server, the save from "
                        "FK_GATEWAY, run as the planner (fk sim) with full RCON")
    rp.add_argument("game")
    rp.add_argument("verb", nargs="?", default="start", choices=("start", "setup", "pull"))
    rp.add_argument("--name", default="live", help="the save state it becomes (default live)")
    rp.add_argument("--version", help="the Factorio version (default: the gateway's)")
    mp = sub.add_parser("map")
    mp.add_argument("game")
    mp.add_argument("verb")
    mp.add_argument("rest", nargs=argparse.REMAINDER)
    al = sub.add_parser("alone", description="3.1: a module built alone on a slot of a surface "
                        "(fkcore.alone); free surfaces revive the ghosts, others leave them to "
                        "robots. Power, stock and feeds are stand-ins: fk standin")
    al.add_argument("game")
    al.add_argument("name", nargs="?")
    al.add_argument("--surface", help="the surface (default lab); GAME/<surface>.surface gives "
                    "its properties, the lab needs none")
    al.add_argument("--from", dest="src")
    al.add_argument("--size")
    al.add_argument("--measure", type=float, help="what its machines make over SECONDS")
    al.add_argument("--with", dest="extra", action="append", default=[], metavar="'STEP OPTS'",
                    help="a step's options for this build only, as fk build --with")
    al.add_argument("--clear", action="store_true")
    al.add_argument("--keep", action="store_true",
                    help="build over what stands (the slot not emptied)")
    al.add_argument("--list", action="store_true")
    cl = sub.add_parser("clear", description="3.2.2: empty an area of a free surface (the lab): "
                        "everything there but characters and resources destroyed, so a paste "
                        "lands on clean ground (fkcore.alone.lua_clear); refused where things "
                        "are not free")
    cl.add_argument("game")
    cl.add_argument("area", help="X0,Y0,X1,Y1 in map tiles")
    cl.add_argument("--surface", help="the surface (default lab)")
    si = sub.add_parser("standin", description="3.1: a god-mode stand-in on a module built alone "
                        "(fkcore.standin): supply (power, stock, fuel), feed (a source or sink at "
                        "each open port), ore. Only where things are free")
    si.add_argument("game")
    si.add_argument("name")
    si.add_argument("what", choices=("supply", "feed", "ore"))
    si.add_argument("--surface", help="the surface the module stands alone on (default lab)")
    si.add_argument("--ore")                      # 2.0.56: RESOURCE over --area
    si.add_argument("--area")
    si.add_argument("--amount", type=int, default=100000)
    si.add_argument("--copy-ore", dest="copy_ore")    # X0,Y0,X1,Y1 of the world
    si.add_argument("--to", default="0,0")
    si.add_argument("--clear-ore", dest="clear_ore", action="store_true")
    lb = sub.add_parser("lab", description="the lab alias: fk alone NAME --surface lab, then the "
                        "lab's stand-ins (supply, feed); --measure tops the requesters up first")
    lb.add_argument("game")
    lb.add_argument("name", nargs="?")
    lb.add_argument("--from", dest="src")
    lb.add_argument("--size")
    lb.add_argument("--measure", type=float)
    lb.add_argument("--with", dest="extra", action="append", default=[], metavar="'STEP OPTS'",
                    help="a step's options for this build only, as fk build --with")
    lb.add_argument("--clear", action="store_true")
    lb.add_argument("--keep", action="store_true",
                    help="3.0.2-lab: build over what stands (the slot not emptied, nothing stocked)")
    lb.add_argument("--list", action="store_true")
    lb.add_argument("--ore")                      # 2.0.56: RESOURCE over --area
    lb.add_argument("--area")
    lb.add_argument("--amount", type=int, default=100000)
    lb.add_argument("--copy-ore", dest="copy_ore")    # X0,Y0,X1,Y1 of the world
    lb.add_argument("--to", default="0,0")
    lb.add_argument("--clear-ore", dest="clear_ore", action="store_true")
    ad = sub.add_parser("adopt", description="a world edit taken into the source: carriers at X,Y"
                        " into a net (--into FACTORY/NET, V1); 3.1: fk adopt PLACEMENT_ID|AREA "
                        "proposes set lines for changed settings (--write appends them)")
    ad.add_argument("game")
    ad.add_argument("what", help="X,Y[;X,Y] tiles (with --into), or a placement id or area")
    ad.add_argument("--into", help="FACTORY/NET: adopt the carriers on the tiles into it")
    ad.add_argument("--write", action="store_true", help="append the proposed set lines")
    pa = sub.add_parser("paste", description="3.1: a captured Literal file or blueprint string "
                        "pasted with its origin at X,Y, recorded as a placement "
                        "(fkcore.placements); 68-paste: on the build's engine (what stands is "
                        "kept, upgraded, turned or written in place; foreign things hold their "
                        "tiles)")
    pa.add_argument("game")
    pa.add_argument("file", help="a Literal file (.json with bp or entities) or a blueprint string "
                   "file (.bp, .txt), relative to GAME_DIR")
    pa.add_argument("--at", help="X,Y: where the file's origin (0,0) goes (a hand file's "
                    "own `at X,Y` line when left out)")
    pa.add_argument("--rot", type=int, default=0, help="quarter turns clockwise about the origin")
    pa.add_argument("--as", dest="as_name", help="the placement's id (default the file's stem)")
    pa.add_argument("--surface", help="the surface (default the run's own)")
    pa.add_argument("--force", dest="force_name", help="the force (default the surface file's)")
    pa.add_argument("--over-foreign", action="store_true",
                    help="what stands foreign on the paste's tiles is taken as the toolkit's for "
                    "this paste (fk own for one paste), and the paste goes over it")
    ow = sub.add_parser("own", description="68-paste: what stands built in AREA becomes the "
                        "toolkit's (the own record): the next build mates, upgrades, replaces or "
                        "takes it up as it does its own; nothing is written into the source")
    ow.add_argument("game")
    ow.add_argument("area", help="X0,Y0,X1,Y1")
    ow.add_argument("--surface", help="the surface (default the run's own)")
    rg = sub.add_parser("register", description="3.1: what stands in AREA is that artifact (built "
                        "by hand, Lua or an older toolkit): recorded as a placement, differences "
                        "reported")
    rg.add_argument("game")
    rg.add_argument("area", help="X0,Y0,X1,Y1")
    rg.add_argument("what", nargs="?", help="MODULE[/INSTANCE]: a factory of the surface, or a module")
    rg.add_argument("--as", dest="as_name", help="NAME for something no module stands for")
    rg.add_argument("--surface", help="another surface than the game's own (the lab)")
    df = sub.add_parser("diff", description="3.1: the diff over a placement's area (or an area), "
                        "headed by the placement")
    df.add_argument("game")
    df.add_argument("what", nargs="?", help="PLACEMENT_ID or X0,Y0,X1,Y1; left out: the "
                    "whole written layout against the game, as a build's diff step did, and "
                    "GAME may be any file of the layout")
    df.add_argument("--stock", action="store_true", help="the layout's diff: also what is "
                    "still to build against the network's stock and research")
    df.add_argument("--script", metavar="NAME.build.fkb", help="the layout's diff: that "
                    "script's diff and live stock lines, with its options and its stop_on")
    df.add_argument("--with", dest="extra", action="append", default=[], metavar="'STEP OPTS'")
    df.add_argument("--from", dest="frm", help="--script: only its game lines from this step")
    df.add_argument("--to", help="--script: only its game lines up to this step")
    df.add_argument("--area", metavar="X0,Y0,X1,Y1")
    df.add_argument("--plot", metavar="NAME[,NAME]")
    df.add_argument("--confirm", action="store_true")
    df.add_argument("--over-foreign", action="store_true")
    df.add_argument("--yes", action="store_true")
    df.add_argument("--surface", help="for an area: another surface than the game's own (a "
                    "placement id brings its own)")
    pls = sub.add_parser("placements", description="3.1: the registry of what was pasted")
    pls.add_argument("game")
    ch = sub.add_parser("chat")
    ch.add_argument("game")
    ch.add_argument("--all", action="store_true")
    sy = sub.add_parser("say")
    sy.add_argument("text", nargs="+")
    ak = sub.add_parser("ack")
    ak.add_argument("game")
    po = sub.add_parser("poll")
    po.add_argument("game")
    dn = sub.add_parser("dnp", description="do not populate: a piece of the design laid out and "
                        "routed but not built (or --off: built again)")
    dn.add_argument("file")
    dn.add_argument("names", metavar="NAME[,NAME]")
    dn.add_argument("--off", action="store_true")
    dc = sub.add_parser("decon", description="the deconstruction planner over an area: the "
                        "robots take it up (or --cancel the orders)")
    dc.add_argument("game")
    dc.add_argument("--area", required=True)
    dc.add_argument("--name", default="", metavar="ENTITY[,...]", help="only these")
    dc.add_argument("--cancel", action="store_true")
    rq = sub.add_parser("request", description="an item request: robots bring N of ITEM from "
                        "the network to the entity that stands at X,Y (or the design's KEY)")
    rq.add_argument("game")
    rq.add_argument("entity", metavar="X,Y|KEY")
    rq.add_argument("item")
    rq.add_argument("count", type=int, metavar="N")
    rq.add_argument("--name", default="", metavar="ENTITY", help="the entity's prototype there")
    rq.add_argument("--inventory", default="", metavar="NAME",
                    help="a defines.inventory name (default: the one its kind takes ITEM in)")
    ins = sub.add_parser("inspect", description="exp10: what stands in an area, one line per "
                         "entity as the game has it now (recipe, state, contents, lanes, hands, "
                         "requests, ghosts and what they ask for); --count a census, --ghosts "
                         "the ghosts against the network's stock. Reads only.")
    ins.add_argument("game")
    ins.add_argument("area", nargs="?", default=None, metavar="X0,Y0,X1,Y1|X,Y",
                     help="an area, or X,Y (what stands on that tile); none: the whole surface")
    ins.add_argument("--where", default=None, help=argparse.SUPPRESS)
    ins.add_argument("--name", default="", metavar="A,B", help="only these (a ghost by what it "
                     "will be)")
    ins.add_argument("--type", default="", metavar="A,B", help="only these prototype types "
                     "(assembling-machine, inserter, transport-belt, logistic-container ...)")
    ins.add_argument("--count", action="store_true", help="a census: name, recipe or ore, state")
    ins.add_argument("--ghosts", action="store_true", help="ghosts by name, with the stock")
    ins.add_argument("--limit", type=int, default=150)
    ins.add_argument("--surface", default=None)
    ins.add_argument("--taps", action="store_true", help="free spots for a hand and a chest "
                     "beside each machine, chest or belt listed (a belt: its two sides)")
    ins.add_argument("--carrying", default="", metavar="ITEM[,ITEM]",
                     help="only belts with one of these on a lane")
    ins.add_argument("--room", default="", metavar="WxH", help="free WxH rectangles in the "
                     "area: roboport reach and the nearest pole (needs an area)")
    ins.add_argument("--step", type=int, default=2, help="--room's scan step in tiles")
    wk = sub.add_parser("walk", description="the net walker, world mode (fkcore.walk, PLAN-3.0 3f)")
    wk.add_argument("game")
    wk.add_argument("what", help="X,Y (a machine or belt there), an entity key, a net (n7), "
                    "or X0,Y0,X1,Y1 (every net in the area)")
    wk.add_argument("--up", type=int, default=2)
    wk.add_argument("--down", type=int, default=1)
    wk.add_argument("--radius", type=int, default=32, help="tiles read around X,Y (default 32)")
    wk.add_argument("--surface", default="nauvis")
    wk.add_argument("--save", metavar="FILE", help="keep the read as JSON")
    wk.add_argument("--from", dest="frm", metavar="FILE", help="walk a kept read, no game")
    wk.add_argument("--frame", metavar="X0,Y0,X1,Y1", help="a module frame drawn on the base: "
                    "where belts, undergrounds, hands and pipes cross it (the ports it needs)")
    cp = sub.add_parser("capture", description="something built, as a Literal file that can go "
                        "anywhere (fkcore.capture)")
    cp.add_argument("game")
    cp.add_argument("source", nargs="?", choices=("lab", "slot", "world", "design"))
    cp.add_argument("what", nargs="?", help="slot: the NAME of a module built alone (--surface; "
                    "`lab` is slot --surface lab); world: X0,Y0,X1,Y1; design: [FACTORY/]INST")
    cp.add_argument("--to", help="the file (default captured/<what>.json, in GAME_DIR)")
    cp.add_argument("--from", dest="frm", help="3.1: a placement id or X0,Y0,X1,Y1: the selection "
                    "as source, anchored where it stands (fkcore.placements)")
    cp.add_argument("--into", help="--from: the file (default captured/<id>.json)")
    cp.add_argument("--names", action="store_true", help="--from: list every machine name")
    cp.add_argument("--fkp", help="design: the layout to read (default the committed one)")
    cp.add_argument("--surface", help="world, slot: the surface to read (default the run's own); "
                    "its GAME/<surface>.surface names the force")
    cp.add_argument("--force", dest="force_name", help="world, slot: the force whose build it is "
                    "(default the surface file's)")
    lu = sub.add_parser("lua")
    lu.add_argument("game")
    lu.add_argument("code", nargs="?")
    lu.add_argument("--file")
    rs = sub.add_parser("research")
    rs.add_argument("game")
    rs.add_argument("techs", nargs="*")
    rs.add_argument("--first", action="store_true",
                    help="put them (and their prerequisites) at the front of the queue")
    rs.add_argument("--packs", default="", metavar="red,green",
                    help="with no names: only what takes these packs (red green gray blue "
                         "purple yellow white, or item names)")
    th = sub.add_parser("tech")
    th.add_argument("game")
    th.add_argument("names", nargs="+")
    av = sub.add_parser("avail", description="what inserter=any, --hand any and --pole any can "
                        "build now (fkcore.avail); --save writes out/avail.json for the next build")
    av.add_argument("game")
    av.add_argument("--save", action="store_true")
    hd = sub.add_parser("hand", description="a hand-written entity list (NAME X Y [DIR] "
                        "[key=value ...] a line, X Y the top-left tile) read as a Literal and "
                        "checked: unknown names, overlapping footprints, electric entities out of "
                        "every pole's reach, inserters whose pickup or drop holds nothing. "
                        "fk hand check FILE: the file alone. fk hand GAME check FILE: against "
                        "what stands around it in the game (4.0.30). fk hand GAME dump --area A: "
                        "what stands there, as such lines")
    hd.add_argument("words", nargs="+", metavar="[GAME] check FILE | GAME dump")
    hd.add_argument("--bp", nargs="?", const="", metavar="FILE.bp",
                    help="check: also write the blueprint string (default: FILE beside it, .bp)")
    hd.add_argument("--literal", metavar="FILE.json", help="check: also write the Literal's JSON")
    hd.add_argument("--all", action="store_true", help="every problem line, not six of each kind")
    hd.add_argument("--at", metavar="X,Y", help="where the file's 0,0 stands in the world (check; "
                    "default 0,0: the file is in world tiles); dump: lines relative to X,Y")
    hd.add_argument("--margin", type=int, default=10, help="check: tiles read around the file")
    hd.add_argument("--offline", action="store_true", help="check: the file alone, no world read")
    hd.add_argument("--surface", help="another surface than the game's own")
    hd.add_argument("--area", metavar="X0,Y0,X1,Y1", help="dump: the area")
    hd.add_argument("--to", metavar="FILE.txt", help="dump: write the lines there")
    hd.add_argument("--design", metavar="[FACTORY/]INST", help="dump: a built instance of the "
                    "game folder's layout (its machines and its own routes), to own by hand")
    hd.add_argument("--fkp", help="dump --design: the layout to read (default the committed one)")
    hd.add_argument("--corner", action="store_true", help="dump: top-left tiles and n e s w as "
                    "items move (the first hand format), not centres and facings")
    rc = sub.add_parser("recipes")
    rc.add_argument("game")
    rc.add_argument("names", nargs="*")
    rc.add_argument("--enabled", action="store_true")
    rt = sub.add_parser("read-terrain")
    rt.add_argument("game")
    rt.add_argument("--surface", required=True)
    rt.add_argument("--area", required=True)
    rt.add_argument("--name", default="map")
    rt.add_argument("--replace", action="store_true")
    rt.add_argument("--entities", action="store_true",
                    help="3.1: standing entities the design does not own become blocked tiles")
    rb = sub.add_parser("robots", description="3.1: the roboports standing on the surface against "
                        "the design's logistic chests: coverage, redundancy, a minimal set (a free "
                        "read; nothing in the world or the design changes)")
    rb.add_argument("game")
    rb.add_argument("--area")
    rb.add_argument("--force")
    rb.add_argument("--surface", help="another surface than the game's own (the lab)")
    sg = sub.add_parser("stage", add_help=False)
    sg.add_argument("game")
    sg.add_argument("rest", nargs=argparse.REMAINDER)
    cl = sub.add_parser("catalog", description="the run's own catalog overlay (fkcore.learn): "
                        "learn reads buildings from the game into learned.json, show says what "
                        "it holds (or what the catalog knows of NAME), forget takes one out")
    cl.add_argument("game")
    cl.add_argument("verb", choices=("learn", "show", "forget"))
    cl.add_argument("names", nargs="*", metavar="NAME", help="buildings (entity or item names)")
    cl.add_argument("--mod", help="learn: every building this mod adds")
    cl.add_argument("--all-mods", action="store_true",
                    help="learn: every building a mod adds (not base)")
    cl.add_argument("--dry", action="store_true", help="learn: say what it read, write nothing")
    _coords_not_options(ap)
    a = ap.parse_args(_glue(sys.argv[1:] if argv is None else list(argv)))
    if a.cmd == "stage":
        from . import stage
        return stage.main(a.game, a.rest)
    if a.cmd in ("chat", "say", "poll", "ack"):
        return _talk(a)
    if a.cmd in ("research", "tech", "recipes"):
        return _research(a)
    if a.cmd == "avail":
        return _avail(a)
    if a.cmd == "hand":
        return _hand(a)
    if a.cmd == "lua":
        return _lua(a)
    if a.cmd == "read-terrain":
        return _read_terrain(a)
    if a.cmd == "catalog":
        return _catalog(a)
    if a.cmd == "spider":
        from . import spider
        return spider.main(a.game, a.verb, list(a.rest))
    cat = Catalog.load()
    if a.cmd == "robots":
        return _robots(a, cat)
    if a.cmd == "migrate-surface":
        return _migrate_surface(a)
    if a.cmd == "migrate-origins":
        return _migrate_origins(a, cat)
    if a.cmd == "migrate-frames":
        return _migrate_frames(a, cat)
    if a.cmd == "compact":
        from . import compact as compactmod
        return compactmod.main(a, cat)
    if a.cmd in ("merge", "insert", "chests-to-net", "net-to-chests"):
        return _rewire(a)
    if a.cmd == "measure":
        return _measure(a, cat)
    if a.cmd == "sim":
        return _sim(a, cat)
    if a.cmd == "replica":
        return _replica(a)
    if a.cmd == "commons":
        from . import commons
        return commons.main(a.game, a.verb, list(a.rest))
    if a.cmd == "map":
        return _map(a)
    if a.cmd == "lab":
        return _lab(a, cat)
    if a.cmd == "alone":
        return _alone(a, cat)
    if a.cmd == "standin":
        return _standin(a, cat)
    if a.cmd == "clear":
        return _clear(a)
    if a.cmd == "capture":
        return _capture(a, cat)
    if a.cmd == "walk":
        return _walk(a, cat)
    if a.cmd == "decon":
        return _decon(a, cat)
    if a.cmd == "request":
        return _request(a, cat)
    if a.cmd == "inspect":
        return _inspect(a, cat)
    if a.cmd == "dnp":
        return _dnp(a, cat)
    if a.cmd == "adopt":
        return _adopt(a, cat)
    if a.cmd == "paste":
        return _paste(a, cat)
    if a.cmd == "own":
        return _own(a, cat)
    if a.cmd == "register":
        return _register(a, cat)
    if a.cmd == "diff" and a.what:
        return _diff_cmd(a, cat)
    if a.cmd == "placements":
        return _placements_cmd(a)

    if a.cmd == "plan":
        return _plan(a, cat)
    if a.cmd == "quality":
        return _quality_plan(a, cat)
    if a.cmd == "render":
        print(_render(fkp.load(a.file), cat))
        return 0
    if a.cmd == "build":
        return _build(a, cat)
    if a.cmd == "to-python":
        from . import script as scriptmod
        out = a.out or (a.script[:-len(".fkb")] if a.script.endswith(".fkb") else a.script) + ".py"
        if os.path.exists(out) and not a.force:
            print(f"error: {out} is there: --force writes over it", file=sys.stderr)
            return 2
        try:
            with open(a.script, encoding="utf-8") as fh:
                text = scriptmod.to_python(fh.read(), a.script)
        except (OSError, flow.FlowError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        with open(out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        print(f"to-python: {out}, the same steps as {os.path.basename(a.script)} in build(b), its "
              f"game lines as GAME and its stop_on as STOP_ON")
        return 0
    if a.cmd == "apply" or (a.cmd == "diff" and not a.what):
        return _to_game(a, cat)
    if a.cmd in ("status", "hold", "unhold", "unroute", "seed"):
        return _design(a)
    if a.cmd == "compile":
        # 3.0 (PLAN-3.0 §4): the script up to its route step, which routes and stores MODULE's
        # insides alone (route --compile); nothing is pasted
        try:
            code, _ctx = flow.run(a.script, None, "route", cat,
                                  extra=[f"route --compile {a.module}"])
        except (flow.FlowError, surfacemod.SurfaceError, OSError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        return code
    if a.cmd == "step":
        # 3.0 (PLAN-3.0 §2, every step a command): the script's own line for that step, alone;
        # the nets named are laid again, every other route kept from the net files
        try:
            extra = list(a.extra) + ([f"route --again {a.nets}"] if a.nets else [])
            import shlex
            for flag, val in (("avoid", a.avoid), ("within", a.within), ("for", a.for_)):
                if val:
                    if a.step != "route":
                        raise flow.FlowError(f"--{flag} goes with the route step only")
                    extra.append(f"route --{flag} {shlex.quote(val)}")
            if a.nets and a.step != "route":
                raise flow.FlowError("nets go with the route step only")
            if a.try_:
                if a.step != "route" or a.nets:
                    raise flow.FlowError("--try goes alone: fk route --try X,Y X,Y")
                extra.append(f"route --try {a.try_[0]}:{a.try_[1]}")
            code, _ctx = flow.run(a.script, a.step, a.step, cat, extra=extra)
        except (flow.FlowError, surfacemod.SurfaceError, OSError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        return code
    if a.cmd == "look" and a.hand is not None:
        if not a.area:
            raise SystemExit("error: look --hand: --area X0,Y0,X1,Y1")
        return _hand_dump(a, cat, a.game, _area(a.area), a.hand or None)
    if a.cmd == "look":
        return _look(a, cat)
    if a.cmd == "fp":
        return _fp(a, cat)
    if a.cmd == "wait":
        return _wait(a, cat)
    if a.cmd == "alerts":
        return _alerts(a, cat)
    if a.cmd == "fresh":
        from . import fresh
        return _world(a, cat, "fresh", lambda r: fresh.run(r, a.game, cat, _area(a.area)))
    if a.cmd in ("stats", "chart", "stock"):
        return _free_read(a, cat)
    if a.cmd == "capital":
        return _capital(a, cat)
    if a.cmd == "material":
        return _material(a, cat)
    if a.cmd == "sense":
        return _sense(a, cat)
    if a.cmd == "split-to-chest":
        from . import merge
        at = tuple(int(v) for v in a.at.split(","))
        try:
            ch = merge.split_to_chest(a.game, a.factory, a.net, a.name, at,
                                      "requester" if a.requester else "provider", a.item, a.rate)
        except merge.MergeError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        print(ch)
        return 0
    flat = _flat(a.file)
    alone_title = None
    if a.cmd in ("rates", "check"):
        flat, alone_title = _module_alone(a, flat, cat)
    if a.cmd in ("explain", "unfold"):
        previous = fkp.load(_fkp_path(a.file)) if os.path.exists(_fkp_path(a.file)) else None
        lay, notes = expand.expand_factory(flat, cat, previous)
        net = a.inst.replace(".", "/")
        if a.inst not in flat.insts and net in flat.insts:
            a.inst = net                            # fe_line.m as the source writes it
        if a.cmd == "explain" and a.inst not in flat.insts and net in flat.nets:
            print(expand.explain_net(flat, net))      # 2.1: a net, and what limits it
            return 0
        if a.inst not in flat.insts:
            print(f"error: no instance {a.inst}", file=sys.stderr)
            return 2
        if a.cmd == "explain":
            print(expand.explain(flat, lay, a.inst, cat))
            return 0
        with open(a.file, encoding="utf-8") as fh:
            src = fh.read()
        new_src, new_lay = expand.unfold(src, flat, lay, a.inst)
        fkp.save(new_lay, _fkp_path(a.file), cat)
        with open(a.file, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(new_src)
        print(f"unfold {a.inst}: now a Literal; {sum(1 for e in new_lay.entities.values() if e.owner == a.inst)} "
              "entities pinned, every key kept")
        return 0
    if a.cmd == "check":
        checks = flat.checks
        if alone_title:
            # the module alone: its open ports are the premise, not a finding
            checks = [c for c in checks if not (getattr(c, "code", "") == "port"
                                                and "not wired yet" in getattr(c, "msg", ""))]
        print(f"check {alone_title or flat.name}: {len(flat.machines)} machines, "
              f"{len(flat.nets)} nets, {len(checks)} check lines")
        for line in checks:
            print(f"  {line}")
        from .elaborate import advice
        for line in advice(flat):
            print(f"  advice {line}")
        for line in _stack_lines(a.file, flat, cat):
            print(f"  {line}")
        return 0
    if a.cmd == "layout":
        from . import layout as layoutmod
        return layoutmod.main(a, flat, cat)
    if a.cmd == "contract":
        from . import contract as contractmod
        try:
            model = rates.solve(flat)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        lines = contractmod.contract(flat, model)
        print(f"contract {flat.name}: {len(lines)} sealed instances")
        for line in lines:
            print(f"  {line}")
        return 0
    unbounded = [n for n in a.unbounded.split(",") if n]
    try:
        model = rates.solve(flat, share=a.share, unbounded=unbounded)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    title = (alone_title or flat.name) + (f" (unbounded: {', '.join(unbounded)})"
                                          if unbounded else "")
    sizing = getattr(flat, "_sizing", None)
    if sizing is not None:
        sz, note = sizing
        lines, checks = sizemod.report(sz, cat)
        print(f"{lines[0]}\n  sized {note}; fk build --to size writes out/size.txt, what "
              "each count serves")
        for c in checks:
            print(f"  {c}")
        print()
    print(rates.report(model, title))
    from . import circuits
    lim = circuits.limit_lines(flat)
    if lim:
        print("limits:\n" + "\n".join(f"  {ln}" for ln in lim))
    for path in [p for p in a.chain.split(",") if p]:
        if path not in flat.insts:
            print(f"error: no instance {path}", file=sys.stderr)
            return 2
        print()
        print("\n".join("  " + line for line in rates.chain(model, path)))
    checks = flat.checks
    if alone_title:
        checks = [c for c in checks if not (getattr(c, "code", "") == "port"
                                            and "not wired yet" in getattr(c, "msg", ""))]
    if checks:
        print("\n  checks")
        for line in checks:
            print(f"  {line}")
    if alone_title:
        stem = os.path.splitext(os.path.basename(a.file))[0]
        print(f"\n  no routed rates for a module alone: fk lab {stem} builds it with those "
              f"stand-ins, and fk lab {stem} --measure 60 shows this model beside the game")
        return 0
    _routed_rates(a, flat, model, cat)
    return 0


def _stack_lines(path, flat, cat):
    """``fk check``'s line per Stack (P5-NOTES 11): its box, the way it grows and its head, as the
    layout lays the file now (``expand.expand_factory``, the previous .fkp for its Literals)."""
    if not getattr(flat, "stacks", None):
        return []
    previous = fkp.load(_fkp_path(path)) if os.path.exists(_fkp_path(path)) else None
    try:
        lay, _notes = expand.expand_factory(flat, cat, previous)
    except Exception as exc:                 # noqa: BLE001 - check warns, never stops
        return [f"stack (no boxes: the layout failed: {exc})"]
    return [expand.stack_line(flat, lay, p, cat)
            for p in sorted(flat.stacks, key=fkp.natural_key)]


def _module_alone(a, flat, cat):
    """``fk rates`` / ``fk check`` on a file that places nothing and defines a sealed module:
    that module alone, as ``fk alone`` builds it (``alone.flat_alone``), each open in-port an
    unlimited supply and each open out-port a sink (``rates.open_ports``). -> (the flat to
    model, the report's title) or (``flat``, None) for a file modelled as written."""
    from . import alone
    want = getattr(a, "module", None)
    if flat.insts and not want:
        return flat, None
    try:
        got = alone.flat_alone(a.file, cat, want)
    except (alone.AloneError, FkSyntaxError, ElabError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(2)
    if got is None:
        return flat, None
    alone_flat, mod = got
    view, ins, outs = rates.open_ports(alone_flat)
    return view, (f"{mod} alone ({os.path.basename(a.file)} places nothing: its sealed module as "
                  f"fk alone builds it, {rates.open_ports_line(ins, outs)})")


def _routed_rates(a, flat, model, cat):
    """``fk rates``' routed section (2.0, CORE-V2 "Open"): the netlist on FILE.fkp as the last
    build laid it out, through the flow solver, as the build's second ``report_rates`` shows it.
    The hands: ``--hand``/``--bulk-hand``, else the force's as the last diff saved them
    (``out/force.json`` beside the file), else 1."""
    from . import routed
    path = _fkp_path(a.file)
    lay = fkp.load(path) if os.path.exists(path) else None
    if lay is None or not any(e.owner.startswith("~") for e in lay.entities.values()):
        print(f"\n  no routed rates: {os.path.basename(path)} has no routes yet (fk build lays "
              "them; then this shows the lanes and inserters as laid)")
        return
    hand, bulk, note = a.hand, a.bulk_hand, "inserter hands as given"
    if hand is None or bulk is None:
        saved = {}
        try:
            with open(os.path.join(os.path.dirname(os.path.abspath(a.file)), "out",
                                   "force.json"), encoding="utf-8") as fh:
                saved = json.load(fh)
            note = (f"inserter hands {saved['hand']}, bulk {saved['bulk_hand']} (the force's at "
                    "the last diff, out/force.json)")
        except (OSError, ValueError, KeyError, TypeError):
            saved = {}
            note = "inserter hands 1 (no diff has saved the force's yet; --hand N sets them)"
        hand = hand or int(saved.get("hand", 1))
        bulk = bulk or int(saved.get("bulk_hand", 1))
    r_ = routed.solve(flat, lay, cat, model, hand=hand, bulk_hand=bulk)
    lines, checks = routed.report(r_)
    print(f"\n{lines[0]}; on {os.path.basename(path)} as last laid out")
    print("\n".join(lines[1:]))
    if checks:
        print("\n  routed checks")
        for c in checks:
            print(f"  {c}")
    print(f"  {note}")


if __name__ == "__main__":
    raise SystemExit(main())
