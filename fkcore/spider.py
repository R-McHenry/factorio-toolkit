"""fkcore.spider: ``fk spider``, the robots' body (4.0.39: a VANILLA spidertron, no mod).

The swarm's agents have no player character. Their body in the world is a vanilla spidertron: the
kit's one is granted with a fission reactor and two personal roboports in its grid, and more come
from the vanilla recipe (``equip`` asks robots to fill a crafted one's grid). It has no hands:
what it moves, its robots move, through its logistic requests, its trash, and orders for them.
Every command sends ``fkcore/spider.lua`` and one call to it as a console command; nothing is
registered in the save::

    fk spider GAME list                              every spider, where it is and what it holds
    fk spider GAME state NAME
    fk spider GAME go NAME X,Y [X,Y ...] [--wait S]  walk, straight legs through the points (its
                                                     own autopilot; no pathfinder: water is gone
                                                     round with waypoints)
    fk spider GAME stop NAME
    fk spider GAME request NAME ITEM=MIN[:MAX] ... [--clear] [--trash-unrequested on|off]
                                                     its logistic requests (robots fill it)
    fk spider GAME trash NAME ITEM ...               ITEM=0:0: robots take every one away
    fk spider GAME clear NAME [X,Y] [--radius R]     trees, rocks, fish (and cliffs, with explosives
                                                     in its trunk) ordered out for its robots
    fk spider GAME empty NAME [X,Y] [--radius R]     landed pods there ordered out: its robots
                                                     carry what they hold into its trunk
    fk spider GAME equip NAME                        its grid's missing kit equipment as ghosts:
                                                     robots bring it from the network
    fk spider GAME board NAME X,Y                    fold into the rocket of the silo there
    fk spider GAME launch X,Y PLATFORM [--surface S] the silo's launch button: its rocket to the
                                                     hub of the platform overhead
    fk spider GAME drop PLATFORM X,Y [--with ITEM=N,...] [--spiders N]
                                                     a cargo pod from the platform's hub to the
                                                     ground below
    fk spider GAME deploy SURFACE X,Y [--label L]    a spidertron in a landed pod there is placed,
                                                     with the construction robots in that pod
    fk spider GAME pods                              landed pods on every surface, what they hold
    fk spider GAME grant X,Y [--surface S] [--label L] [--robots N]
                                                     the kit's free unit (a kickoff step); N
                                                     construction robots out of the nearest
                                                     roboport's robot slots into its trunk
    fk spider GAME research [TECH ...] [--min N] [--off]
                                                     the research keeper (fkcore.research_keep)

``--json`` after the verb prints the game's answer as it is. Pure but for :func:`main`'s game call.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time

__all__ = ["SpiderError", "parse", "lua_call", "lines", "main", "LIB"]

#: the Lua every command sends (functions I.<fn>, each returning one JSON string)
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "spider.lua")

VERBS = ("list", "state", "go", "stop", "request", "trash", "clear", "empty", "equip",
         "board", "launch", "drop", "deploy", "pods", "grant", "research")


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


def _area(verb, rest):
    pos, opt = _opts(rest, valued=("--radius",))
    if len(pos) not in (1, 2):
        raise SpiderError(f"usage: fk spider GAME {verb} NAME [X,Y] [--radius R]")
    a = {"unit": pos[0]}
    if len(pos) == 2:
        a["x"], a["y"] = _xy(pos[1])
    if "--radius" in opt:
        a["radius"] = float(opt["--radius"])
    return a


def parse(verb, rest):
    """``fk spider`` VERB REST -> (the Lua function, its arguments, local options). Pure."""
    if verb not in VERBS:
        raise SpiderError(f"fk spider: {verb}? ({', '.join(VERBS)})")
    rest = list(rest)
    local = {"json": "--json" in rest}
    rest = [w for w in rest if w != "--json"]
    if verb in ("list", "pods"):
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
    if verb in ("state", "stop", "equip"):
        (name,) = _want(rest, 1, f"{verb} NAME")
        return verb, {"unit": name}, local
    if verb == "go":
        pos, opt = _opts(rest, valued=("--wait",))
        if len(pos) < 2:
            raise SpiderError("usage: fk spider GAME go NAME X,Y [X,Y ...] [--wait S]")
        pts = [list(_xy(p)) for p in pos[1:]]
        if "--wait" in opt:
            local["wait"] = float(opt["--wait"])
        return "go", {"unit": pos[0], "points": pts}, local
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
    if verb in ("clear", "empty"):
        return verb, _area(verb, rest), local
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
        pos, opt = _opts(rest, valued=("--surface", "--label", "--force", "--robots"))
        (at,) = _want(pos, 1, "grant X,Y [--surface S] [--label L] [--robots N]")
        x, y = _xy(at)
        a = {"x": x, "y": y, "surface": opt.get("--surface") or "nauvis"}
        for k in ("label", "force"):
            if f"--{k}" in opt:
                a[k] = opt[f"--{k}"]
        if "--robots" in opt:
            if not opt["--robots"].isdigit():
                raise SpiderError("--robots N is a count")
            a["robots"] = int(opt["--robots"])
        return "grant", a, local
    raise SpiderError(verb)   # pragma: no cover


_LIB_TEXT = None


def lib():
    """The text of ``spider.lua``."""
    global _LIB_TEXT
    if _LIB_TEXT is None:
        with open(LIB, encoding="utf-8") as fh:
            _LIB_TEXT = fh.read()
    return _LIB_TEXT


def lua_call(fn, args):
    """The game call: the library, then ``I.fn`` on ``args`` (one JSON string), its answer printed."""
    payload = json.dumps(json.dumps(args, separators=(",", ":")))
    return (lib() + "\n"
            f"local ok, res = pcall(I.{fn}, helpers.json_to_table({payload}))\n"
            "if ok then rcon.print(res) else rcon.print(J{ok = false, why = 'error: ' .. tostring(res)}) end\n")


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
    if u.get("ammo") and not isinstance(u["ammo"], list):
        out.append(f"  ammo: {_items(u['ammo'])}")
    r = u.get("robots")
    if r:
        out.append(f"  robots: {r['available']} of {r['all']} free, construction radius "
                   f"{_num(r['radius'])}" + (f", {r['charging']} charging" if r.get("charging") else ""))
    else:
        out.append("  robots: none (no construction robots in its trunk, or no roboport in its grid)")
    eq = u.get("equipment")
    gh = u.get("equipment_ghosts")
    line = f"  grid: {_items(eq)}"
    if gh and not isinstance(gh, list):
        line += f"; waiting for robots to bring {_items(gh)}"
    out.append(line)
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
                              "  (inactive: the force has no vehicle logistics yet; logistic-system gives it)"))
    return out


def research_lines(d):
    keep = d.get("keep") or []
    cur = d.get("current")
    out = [f"research keeper: {'keeps ' + ', '.join(keep) + ' with at least ' + str(d.get('min')) + ' queued (each game minute of a play)' if keep else 'off'}",
           f"  researching: {cur + ' level ' + str(d.get('level')) if cur else 'nothing'}",
           f"  queue ({len(d.get('queue') or [])}): {', '.join(d.get('queue') or []) or 'empty'}"]
    if d.get("added"):
        out.append(f"  added now: {', '.join(d['added'])}")
    if d.get("missing"):
        out.append(f"  no such technology: {', '.join(d['missing'])}")
    return out


def lines(fn, d):
    """The game's answer ``d`` to ``fn`` -> lines for a player."""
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
    if fn == "state":
        return unit_lines(d["unit"])
    if fn == "grant":
        out = unit_lines(d["unit"])
        if d.get("robots_from"):
            out.append(f"  {d['robots']} construction robots moved in from {d['robots_from']}")
        if d.get("refused"):
            out.append(f"  the grid refused: {', '.join(d['refused'])}")
        return out
    if fn == "research":
        return research_lines(d)
    if fn == "go":
        return [f"go: walking {' -> '.join(_num(p[0]) + ',' + _num(p[1]) for p in d['points'])} "
                f"from {_num(d['from']['x'])},{_num(d['from']['y'])} ({_num(round(d['metres'], 1))} "
                "tiles to the first point)"]
    if fn == "stop":
        return [f"stop: standing at {_num(d['at']['x'])},{_num(d['at']['y'])}"]
    if fn == "requests":
        out = unit_lines(d["unit"])
        out.append(f"  trash unrequested: {'on' if d.get('trash_unrequested') else 'off'}")
        return out
    if fn == "clear":
        by = d.get("by") or {}
        what = ", ".join(f"{n} {k}" for k, n in sorted(by.items())) if isinstance(by, dict) else ""
        out = [f"clear: {d['ordered']} ordered out for the robots" + (f": {what}" if what else "")]
        if isinstance(by, dict) and by.get("cliff") and not d.get("cliff_explosives"):
            out.append("  the cliffs wait for cliff-explosives in the spider's trunk")
        return out
    if fn == "empty":
        return [f"empty: {d['pods']} landed pod(s) ordered out; its robots carry {_items(d.get('held'))} "
                f"into its trunk ({d.get('free_slots')} slots free)"]
    if fn == "equip":
        out = [f"equip: {_items(d.get('placed'))} asked for as ghosts" if d.get("placed")
               and not isinstance(d["placed"], list) else "equip: the grid has the kit already"]
        if d.get("refused"):
            out.append(f"  no room in the grid for: {', '.join(d['refused'])}")
        return out + unit_lines(d["unit"])[-3:]
    if fn == "board":
        return [f"board: {d['boarded']} is in the rocket: {_items(d.get('rocket'))}"]
    if fn == "launch":
        return [f"launch: the rocket is off to {d['to']}'s hub with {_items(d.get('cargo'))}"]
    if fn == "drop":
        return [f"drop: a pod from the hub to {d['to']} {_num(d['at'][0])},{_num(d['at'][1])} with "
                f"{_items(d.get('sent'))}; once it lands: fk spider GAME deploy {d['to']} "
                f"{_num(d['at'][0])},{_num(d['at'][1])}"]
    if fn == "deploy":
        return [f"deploy: out of {d['from']}, with {d.get('robots', 0)} construction robots"] + unit_lines(d["unit"])
    if fn == "pods":
        ps = d.get("pods") or []
        return [f"pod on {p['surface']} {_num(p['position']['x'])},{_num(p['position']['y'])}: "
                f"{_items(p.get('held'))}" + (" (ordered out)" if p.get("ordered_out") else "")
                for p in ps] or ["no landed pods"]
    return [json.dumps(d)]


def sim_root(game):
    """The sim folder beside the game folder (where a play keeps its files)."""
    root = os.path.join(os.path.dirname(os.path.abspath(game)), "sim")
    if not os.path.isdir(root):
        root = os.path.join(os.path.abspath(game), "sim")
    return root


def main(game, verb, rest):
    """``fk spider GAME VERB ...`` -> exit code."""
    from . import link, research_keep
    try:
        fn, args, local = parse(verb, rest)
    except SpiderError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    cfg = None
    if fn == "research":
        root = sim_root(game)
        if args.get("off") or args.get("techs") or "min" in args:
            cfg = research_keep.save(root, args.get("techs"), args.get("min"), bool(args.get("off")))
            print(f"research keeper: {research_keep.path(root)} "
                  + ("removed (off)" if cfg is None else f"keeps {', '.join(cfg['techs'])}, at least {cfg['min']}"))
        else:
            cfg = research_keep.load(root)
    r, why = link.open_from_env()
    if r is None:
        print(f"spider: no game link ({why})", file=sys.stderr)
        return 2
    try:
        with r:
            if fn == "research":
                d = research_keep.keep(r.lua, cfg or {})
                d["keep"] = (cfg or {}).get("techs") or []
            else:
                d = _call(r, fn, args)
            if local["json"]:
                print(json.dumps(d))
            else:
                print("\n".join(lines(fn, d)))
            if not d.get("ok"):
                return 1
            if fn == "go" and local.get("wait"):
                return _wait(r, args["unit"], local["wait"], local["json"])
    except (link.LinkError, OSError, ValueError) as exc:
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
