"""fkcore.spider: ``fk spider``, the robots' body (4.0.36; the fk-spider mod, ``fkcore/mods``).

The swarm's agents have no player character. Their one body in the world is a small spider: a
mobile roboport with its own free power (a personal roboport mk1 and a 750 kW generator in a
locked grid), a 30-slot trunk with 10 trash slots, no weapons. One comes free in the starter kit;
more are crafted after robotics (the ``fk-spider`` technology). Everything here drives it through
the mod's remote interface, one game call a command::

    fk spider GAME list                              every spider, where it is and what it holds
    fk spider GAME state NAME
    fk spider GAME go NAME X,Y [X,Y ...] [--path] [--wait S]
                                                     walk (its own autopilot, at its own speed);
                                                     --path: the game's pathfinder round water
    fk spider GAME stop NAME
    fk spider GAME request NAME ITEM=MIN[:MAX] ... [--clear] [--trash-unrequested on|off]
                                                     its logistic requests (robots fill it)
    fk spider GAME trash NAME ITEM ...               ITEM=0:0: robots take every one away
    fk spider GAME take NAME X,Y ITEM N [--entity E] [--quality Q]
    fk spider GAME put NAME X,Y ITEM N [--entity E] [--inventory INV] [--trash]
                                                     its hands: an entity within reach (10)
    fk spider GAME place NAME ITEM X,Y [--dir N|E|S|W]
                                                     an item from its trunk, placed by hand
    fk spider GAME clear NAME [X,Y] [--radius R]     trees, rocks, fish (and cliffs, with explosives in
                                                     its trunk) ordered out for its robots
    fk spider GAME board NAME X,Y                    fold into the rocket of the silo there
    fk spider GAME launch X,Y PLATFORM [--surface S] the silo's launch button: its rocket to the
                                                     hub of the platform overhead
    fk spider GAME drop PLATFORM X,Y [--with ITEM=N,...] [--spiders N]
                                                     a cargo pod from the platform's hub to the
                                                     ground below; the spider steps out on landing
    fk spider GAME deploy SURFACE X,Y [--label L]    a spider item in a landing pad or chest there
                                                     steps out
    fk spider GAME grant X,Y [--surface S] [--label L]
                                                     the kit's free unit (a kickoff step)
    fk spider GAME landed                            spiders that stepped out of pods; path results
    fk spider GAME install                           turn the mod on for this folder's sim
    fk spider GAME research [TECH ...] [--min N] [--off]
                                                     the research keeper: when the queue is
                                                     shorter than N (4), it re-adds these
                                                     (infinite) technologies; no TECH: show it

``--json`` after the verb prints the mod's answer as it is. Pure but for :func:`main`'s game call.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time

__all__ = ["MOD", "SpiderError", "parse", "lua_call", "lines", "main"]

MOD = "fk-spider"
#: a character's reach in 2.1, the spider's hands
REACH = 10
DIRS = {"N": 0, "E": 4, "S": 8, "W": 12}

VERBS = ("list", "state", "go", "stop", "request", "trash", "take", "put", "place", "clear",
         "board", "launch", "drop", "deploy", "grant", "landed", "install", "research")


class SpiderError(ValueError):
    pass


def _xy(text):
    m = re.fullmatch(r"\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*", text or "")
    if not m:
        raise SpiderError(f"a position is X,Y, got {text!r}")
    return float(m.group(1)), float(m.group(2))


def _opts(rest, flags=(), valued=()):
    """-> (positional words, {flag: value or True})."""
    pos, opt = [], {}
    k = 0
    while k < len(rest):
        w = rest[k]
        if w in flags:
            opt[w] = True
        elif w in valued:
            if k + 1 >= len(rest):
                raise SpiderError(f"{w} wants a value")
            opt[w] = rest[k + 1]
            k += 1
        elif w.startswith("--"):
            raise SpiderError(f"no option {w} here")
        else:
            pos.append(w)
        k += 1
    return pos, opt


def _want(pos, n, usage):
    if len(pos) != n:
        raise SpiderError(f"usage: fk spider GAME {usage}")
    return pos


def _request_word(w):
    """``ITEM=MIN[:MAX]`` (MAX empty or left out: no limit), ``ITEM=0:0`` trash, ``-ITEM`` drop."""
    if w.startswith("-") and "=" not in w:
        return {"item": w[1:], "drop": True}
    m = re.fullmatch(r"([a-z0-9][a-z0-9_-]*)=(\d+)(?::(\d*))?", w)
    if not m:
        raise SpiderError(f"a request is ITEM=MIN[:MAX] or -ITEM, got {w!r}")
    lo = int(m.group(2))
    hi = int(m.group(3)) if m.group(3) else None
    if hi is not None and hi < lo:
        raise SpiderError(f"{w}: MAX is below MIN")
    r = {"item": m.group(1), "min": lo}
    if hi is not None:
        r["max"] = hi
    return r


def _with(text):
    out = []
    for w in (text or "").split(","):
        w = w.strip()
        if not w:
            continue
        m = re.fullmatch(r"([a-z0-9][a-z0-9_-]*)=(\d+)", w)
        if not m:
            raise SpiderError(f"--with is ITEM=N,..., got {w!r}")
        out.append({"item": m.group(1), "count": int(m.group(2))})
    return out


def parse(verb, rest):
    """``fk spider`` VERB REST -> (the mod's function, its arguments, local options). Pure."""
    if verb not in VERBS:
        raise SpiderError(f"fk spider: {verb}? ({', '.join(VERBS)})")
    rest = list(rest)
    local = {"json": "--json" in rest}
    rest = [w for w in rest if w != "--json"]
    if verb in ("list", "landed"):
        _want(rest, 0, verb)
        return verb, {}, local
    if verb == "install":
        _want(rest, 0, verb)
        return verb, {}, local
    if verb == "research":
        pos, opt = _opts(rest, flags=("--off",), valued=("--min",))
        a = {}
        techs = [t for w in pos for t in w.split(",") if t]
        if opt.get("--off"):
            if techs:
                raise SpiderError("research: --off or TECH ..., not both")
            a["off"] = True
        elif techs:
            a["techs"] = techs
        if "--min" in opt:
            m = opt["--min"]
            if not m.isdigit() or not 1 <= int(m) <= 7:
                raise SpiderError(f"research: --min is 1 to 7, got {m!r}")
            a["min"] = int(m)
        return verb, a, local
    if verb in ("state", "stop"):
        (name,) = _want(rest, 1, f"{verb} NAME")
        return verb, {"unit": name}, local
    if verb == "go":
        pos, opt = _opts(rest, flags=("--path",), valued=("--wait",))
        if len(pos) < 2:
            raise SpiderError("usage: fk spider GAME go NAME X,Y [X,Y ...] [--path] [--wait S]")
        pts = [list(_xy(p)) for p in pos[1:]]
        if opt.get("--path") and len(pts) != 1:
            raise SpiderError("go --path takes one X,Y (the pathfinder lays the way)")
        if "--wait" in opt:
            local["wait"] = float(opt["--wait"])
        return "go", {"unit": pos[0], "points": pts, "path": bool(opt.get("--path"))}, local
    if verb in ("request", "trash"):
        pos, opt = _opts(rest, flags=("--clear",), valued=("--trash-unrequested",))
        if not pos:
            raise SpiderError(f"usage: fk spider GAME {verb} NAME ITEM{'=MIN[:MAX]' if verb == 'request' else ''} ...")
        if verb == "trash":
            items = [{"item": w, "min": 0, "max": 0} for w in pos[1:]]
        else:
            items = [_request_word(w) for w in pos[1:]]
        a = {"unit": pos[0], "items": items, "clear": bool(opt.get("--clear"))}
        tu = opt.get("--trash-unrequested")
        if tu is not None:
            if tu not in ("on", "off"):
                raise SpiderError("--trash-unrequested on|off")
            a["trash_unrequested"] = tu == "on"
        if not items and not a["clear"] and "trash_unrequested" not in a:
            raise SpiderError(f"{verb}: name at least one item")
        return "requests", a, local
    if verb in ("take", "put"):
        pos, opt = _opts(rest, flags=("--trash",), valued=("--entity", "--quality", "--inventory"))
        name, at, item, n = _want(pos, 4, f"{verb} NAME X,Y ITEM N")
        x, y = _xy(at)
        if not n.isdigit() or int(n) < 1:
            raise SpiderError(f"{verb}: N is a count of at least 1, got {n!r}")
        a = {"unit": name, "x": x, "y": y, "item": item, "count": int(n)}
        if "--entity" in opt:
            a["entity"] = opt["--entity"]
        if "--quality" in opt:
            a["quality"] = opt["--quality"]
        if verb == "put":
            if "--inventory" in opt:
                a["inventory"] = opt["--inventory"]
            a["trash"] = bool(opt.get("--trash"))
        elif "--inventory" in opt or "--trash" in opt:
            raise SpiderError("take: --inventory and --trash are put's")
        return verb, a, local
    if verb == "place":
        pos, opt = _opts(rest, valued=("--dir",))
        name, item, at = _want(pos, 3, "place NAME ITEM X,Y [--dir N|E|S|W]")
        x, y = _xy(at)
        d = (opt.get("--dir") or "N").upper()
        if d not in DIRS:
            raise SpiderError("--dir N|E|S|W")
        return "place", {"unit": name, "item": item, "x": x, "y": y, "direction": DIRS[d]}, local
    if verb == "clear":
        pos, opt = _opts(rest, valued=("--radius",))
        if len(pos) not in (1, 2):
            raise SpiderError("usage: fk spider GAME clear NAME [X,Y] [--radius R]")
        a = {"unit": pos[0]}
        if len(pos) == 2:
            a["x"], a["y"] = _xy(pos[1])
        if "--radius" in opt:
            a["radius"] = float(opt["--radius"])
        return "clear", a, local
    if verb == "board":
        name, at = _want(rest, 2, "board NAME X,Y")
        x, y = _xy(at)
        return "board", {"unit": name, "x": x, "y": y}, local
    if verb == "launch":
        pos, opt = _opts(rest, valued=("--surface",))
        at, plat = _want(pos, 2, "launch X,Y PLATFORM [--surface S]")
        x, y = _xy(at)
        return "launch", {"x": x, "y": y, "platform": plat,
                          "surface": opt.get("--surface") or "nauvis"}, local
    if verb == "drop":
        pos, opt = _opts(rest, valued=("--with", "--spiders", "--force"))
        plat, at = _want(pos, 2, "drop PLATFORM X,Y [--with ITEM=N,...] [--spiders N]")
        x, y = _xy(at)
        a = {"platform": plat, "x": x, "y": y, "with": _with(opt.get("--with")),
             "spiders": int(opt.get("--spiders") or 1)}
        if "--force" in opt:
            a["force"] = opt["--force"]
        return "drop", a, local
    if verb == "deploy":
        pos, opt = _opts(rest, valued=("--label", "--radius"))
        surface, at = _want(pos, 2, "deploy SURFACE X,Y [--label L]")
        x, y = _xy(at)
        a = {"surface": surface, "x": x, "y": y}
        if "--label" in opt:
            a["label"] = opt["--label"]
        if "--radius" in opt:
            a["radius"] = float(opt["--radius"])
        return "deploy", a, local
    if verb == "grant":
        pos, opt = _opts(rest, valued=("--surface", "--label", "--force"))
        (at,) = _want(pos, 1, "grant X,Y [--surface S] [--label L]")
        x, y = _xy(at)
        a = {"x": x, "y": y, "surface": opt.get("--surface") or "nauvis"}
        for k in ("label", "force"):
            if f"--{k}" in opt:
                a[k] = opt[f"--{k}"]
        return "grant", a, local
    raise SpiderError(verb)   # pragma: no cover


def lua_call(fn, args):
    """One line of Lua: the mod's ``fn`` with ``args`` as JSON, its JSON answer printed."""
    payload = json.dumps(json.dumps(args, separators=(",", ":")))
    return (f"if not remote.interfaces['{MOD}'] then rcon.print('{{\"ok\":false,\"why\":\"the "
            f"{MOD} mod is not loaded in this game (fk spider GAME install, then start the game "
            f"again)\"}}') else rcon.print(remote.call('{MOD}', '{fn}', {payload})) end")


def _num(v):
    v = float(v)
    return str(int(v)) if v.is_integer() else f"{v:g}"


def _items(d):
    if not d or isinstance(d, list):
        return "nothing"
    return ", ".join(f"{n} {k}" for k, n in sorted(d.items(), key=lambda kv: (-kv[1], kv[0])))


def unit_lines(u):
    p = u.get("position") or {}
    out = [f"{u['name']}: {u.get('surface')} {_num(p.get('x', 0))},{_num(p.get('y', 0))}"
           + (f", walking to {' '.join(_num(d['x']) + ',' + _num(d['y']) for d in u['destinations'])}"
              if u.get("moving") else ", standing")
           + f", health {u.get('health')}"]
    out.append(f"  cargo ({u.get('free_slots')} slots free): {_items(u.get('cargo'))}")
    if u.get("trash") and not isinstance(u["trash"], list):
        out.append(f"  trash: {_items(u['trash'])}")
    r = u.get("robots")
    if r:
        out.append(f"  robots: {r['available']} of {r['all']} free, construction radius "
                   f"{_num(r['radius'])}" + (f", {r['charging']} charging" if r.get("charging") else ""))
    else:
        out.append("  robots: none (no construction robots in its trunk)")
    pw = u.get("power")
    if pw:
        out.append(f"  power: generator {pw['generator_kw']} kW, roboport buffer "
                   f"{_num(pw['roboport_mj'])} of {_num(pw['roboport_max_mj'])} MJ")
    reqs = u.get("requests") or []
    if reqs:
        out.append("  requests: " + ", ".join(
            r["item"] + ("=trash" if r.get("max") == 0 else f"={r.get('min', 0)}"
                         + (f":{r['max']}" if r.get("max") is not None else ""))
            for r in reqs) + ("" if u.get("logistics") else
                              "  (inactive: the force has no vehicle logistics; research fk-spider)"))
    return out


def lines(fn, d):
    """The mod's answer ``d`` to ``fn`` -> lines for a player."""
    if not d.get("ok"):
        return [f"spider {fn}: {d.get('why')}"]
    if fn == "list":
        units = d.get("units") or []
        if not units:
            return ["no spiders in this game"]
        out = []
        for u in units:
            out += unit_lines(u)
        return out
    if fn in ("state", "grant"):
        return unit_lines(d["unit"])
    if fn == "research":
        keep = d.get("keep") or []
        cur = d.get("current")
        out = [f"research keeper: {'keeps ' + ', '.join(keep) + ' with at least ' + str(d.get('min')) + ' queued' if keep else 'off'}",
               f"  researching: {cur + ' level ' + str(d.get('level')) if cur else 'nothing'}",
               f"  queue ({len(d.get('queue') or [])}): {', '.join(d.get('queue') or []) or 'empty'}"]
        if d.get("added"):
            out.append(f"  added now: {', '.join(d['added'])}")
        return out
    if fn == "go":
        if d["asked"] == "path":
            return [f"go: asked the pathfinder for a way to {_num(d['goal'][0])},{_num(d['goal'][1])}; "
                    "the spider sets off when it answers (a tick or a few)"]
        return [f"go: walking {' -> '.join(_num(p[0]) + ',' + _num(p[1]) for p in d['points'])} "
                f"from {_num(d['from']['x'])},{_num(d['from']['y'])} ({_num(round(d['metres'], 1))} "
                "tiles to the first point)"]
    if fn == "stop":
        return [f"stop: standing at {_num(d['at']['x'])},{_num(d['at']['y'])}"]
    if fn == "requests":
        out = unit_lines(d["unit"])
        out.append(f"  trash unrequested: {'on' if d.get('trash_unrequested') else 'off'}")
        return out
    if fn in ("take", "put"):
        verb = "took" if fn == "take" else "put"
        prep = "from" if fn == "take" else "into"
        return [f"{fn}: {verb} {d['moved']} {d['item']} {prep} {d['target']} "
                f"({_num(round(d['gap'], 1))} tiles off)"] + unit_lines(d["unit"])[1:2]
    if fn == "place":
        return [f"place: {d['placed']} at {_num(d['at']['x'])},{_num(d['at']['y'])}"]
    if fn == "clear":
        by = d.get("by") or {}
        what = ", ".join(f"{n} {k}" for k, n in sorted(by.items())) if isinstance(by, dict) else ""
        out = [f"clear: {d['ordered']} ordered out for the robots" + (f": {what}" if what else "")]
        if isinstance(by, dict) and by.get("cliff") and not d.get("cliff_explosives"):
            out.append("  the cliffs wait for cliff-explosives in the spider's trunk")
        return out
    if fn == "board":
        return [f"board: {d['boarded']} is in the rocket: {_items(d.get('rocket'))}"]
    if fn == "launch":
        return [f"launch: the rocket is off to {d['to']}'s hub with {_items(d.get('cargo'))}"]
    if fn == "drop":
        return [f"drop: a pod from the hub to {d['to']} {_num(d['at'][0])},{_num(d['at'][1])} with "
                f"{_items(d.get('sent'))}; the spider steps out where it lands"]
    if fn == "deploy":
        return [f"deploy: out of {d['from']}"] + unit_lines(d["unit"])
    if fn == "landed":
        ls = d.get("landed") or []
        out = [f"landed: {x['name']} on {x['surface']} {_num(x['position']['x'])},"
               f"{_num(x['position']['y'])} at tick {x['tick']}" for x in ls] or ["landed: none yet"]
        ps = d.get("paths") or {}
        if isinstance(ps, dict):
            for k, v in sorted(ps.items()):
                out.append(f"path {k}: " + (f"{v['waypoints']} waypoints at tick {v['tick']}" if v.get("ok")
                                            else f"{v.get('why')} at tick {v['tick']}"))
        return out
    return [json.dumps(d)]


def install(game):
    """``sim\\toolkit-mods.txt`` beside the game folder: its sim starts with the mod."""
    from . import sim as simmod
    root = os.path.join(os.path.dirname(os.path.abspath(game)), "sim")
    if not os.path.isdir(root):
        root = os.path.join(os.path.abspath(game), "sim")
    path = os.path.join(root, simmod.TOOLKIT_MODS_FILE)
    have = []
    if os.path.exists(path):
        have = simmod.toolkit_mods(root)
    if MOD in have:
        return [f"install: {path} has {MOD} already"]
    os.makedirs(root, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(MOD + "\n")
    return [f"install: wrote {path}: the next `fk sim game start` (or load) runs with {MOD}",
            "  a save that has had the mod should keep it: a game started without it loses its spiders"]


def main(game, verb, rest):
    """``fk spider GAME VERB ...`` -> exit code."""
    from . import link
    try:
        fn, args, local = parse(verb, rest)
    except SpiderError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if fn == "install":
        print("\n".join(install(game)))
        return 0
    r, why = link.open_from_env()
    if r is None:
        print(f"spider: no game link ({why})", file=sys.stderr)
        return 2
    try:
        with r:
            d = _call(r, fn, args)
            if local["json"]:
                print(json.dumps(d))
            else:
                print("\n".join(lines(fn, d)))
            if not d.get("ok"):
                return 1
            if fn == "go" and local.get("wait"):
                return _wait(r, args["unit"], local["wait"], local["json"])
    except (link.LinkError, OSError) as exc:
        print(f"error: spider {verb}: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    return 0


def _call(r, fn, args):
    got = r.lua(lua_call(fn, args)).strip()
    try:
        return json.loads(got)
    except ValueError:
        from . import link
        raise link.LinkError(got[:300] or "no answer") from None


def _tick(r):
    try:
        return int(r.lua("rcon.print(game.tick)").strip())
    except ValueError:
        return None


def _wait(r, name, seconds, as_json):
    """Hold up to ``seconds`` of wall time while the spider walks; the game must be running."""
    t0, k0 = time.time(), _tick(r)
    d = {}
    while time.time() - t0 < seconds:
        d = _call(r, "state", {"unit": name})
        if not d.get("ok") or not d["unit"].get("moving"):
            break
        time.sleep(1.0)
    k1 = _tick(r)
    if not d.get("ok"):
        print("\n".join(lines("state", d)))
        return 1
    u = d["unit"]
    p = u["position"]
    took = f"{(k1 - k0) / 60:.1f} game s" if k0 is not None and k1 is not None else "?"
    if as_json:
        print(json.dumps({"arrived": not u["moving"], "ticks": (k1 - k0) if k0 is not None else None, "unit": u}))
    elif u["moving"]:
        print(f"go: still walking after {seconds:g} s wall ({took}), at {_num(p['x'])},{_num(p['y'])}"
              + ("" if k1 != k0 else ": the game is not running (fk sim game run, or speed)"))
    else:
        print(f"go: there, {_num(p['x'])},{_num(p['y'])}, after {took}")
    return 0 if not u["moving"] else 1
